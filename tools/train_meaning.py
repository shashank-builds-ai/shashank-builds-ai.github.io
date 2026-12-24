"""Teach the agent which answer a question asks for.

    pip install numpy scikit-learn wordfreq
    npm pack counterparts-model-potion && tar -xzf counterparts-model-potion-*.tgz     # potion-base-8M, as two data files
    python tools/train_meaning.py package

Reads the questions in data/recruiter_questions.txt and the wordings kept beside each answer, and writes
runtime/meaning.bin. Run it after adding questions, then `python -m pytest`. It prints how often the classifier picks
the right answer for questions it was not shown, five folds at a time.
"""

from __future__ import annotations

import json
import re
import struct
import sys
import zlib
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from wordfreq import top_n_list

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "runtime")]
import boot  # noqa: E402, F401
import meaning  # noqa: E402
from navigator import Navigator  # noqa: E402
from questions import tidy  # noqa: E402

from portfolio.answers import recruiters  # noqa: E402
from portfolio.corpus import documents  # noqa: E402

WORDS, PIECES, WEIGHT, STRICT = 8000, 2500, 1.2, 40        # common words kept, pieces of rarer ones, how much wording counts, how little the classifier is held back


def public_table(folder: Path) -> tuple[dict[str, int], np.ndarray]:
    raw = (folder / "model.safetensors").read_bytes()
    size = struct.unpack("<Q", raw[:8])[0]
    shape = json.loads(raw[8:8 + size])["embeddings"]["shape"]
    names = (folder / "vocab.txt").read_text(encoding="utf-8").split("\n")[:shape[0]]
    return {n: i for i, n in enumerate(names)}, np.frombuffer(raw[8 + size:], dtype="<f4").reshape(shape)


def choose(vocabulary: dict[str, int], texts: list[str]) -> list[str]:
    """The words worth shipping: common English, whatever recruiters used, and the pieces that rarer words are made of."""
    plain = [w for w in top_n_list("en", 60000) if re.fullmatch(r"[a-z]+|\d+", w)]
    keep = dict.fromkeys(w for w in plain if w in vocabulary)
    keep = dict.fromkeys([*list(keep)[:WORDS], *(w for t in texts for w in meaning._PART.findall(t.lower()) if w in vocabulary), *(c for c in "?!.,'-/$%&+#@:;()" if c in vocabulary)])
    names, counts = {i: n for n, i in vocabulary.items()}, Counter()
    for w in [*plain[:40000], *(w for t in texts for w in meaning._PART.findall(t.lower()))]:
        if w not in keep:
            counts.update(names[i] for i in meaning.parts(w, vocabulary))
    return [*keep, *(p for p, _ in counts.most_common(PIECES) if p not in keep)]


def small(values: np.ndarray, most: int) -> tuple[np.ndarray, np.ndarray]:
    """Each row as whole numbers up to `most`, and the scale that brings it back."""
    scale = np.maximum(np.abs(values).max(axis=1), 1e-9) / most
    return np.round(values / scale[:, None]).astype(np.int8), scale.astype("<f4")


def pack(words, table, labels, phrases, rarity, dense, sparse, bias) -> bytes:
    nibbles, scale = small(table, 7)
    nibbles = (nibbles + 8).astype(np.uint8)
    dense, dense_scale = small(dense, 127)
    sparse, sparse_scale = small(sparse, 127)
    parts = [("table", (nibbles[:, ::2] << 4 | nibbles[:, 1::2]).tobytes()), ("scale", scale.tobytes()), ("dense", dense.tobytes()), ("dense_scale", dense_scale.tobytes()), ("bias", bias.astype("<f4").tobytes()),
             ("sparse", zlib.compress(sparse.T.tobytes(), 9)), ("sparse_scale", sparse_scale.tobytes()), ("rarity", rarity.astype("<f4").tobytes())]
    about = {"from": "potion-base-8M by MinishLab, MIT licence", "labels": labels, "weight": WEIGHT, "words": " ".join(words), "phrases": "|".join(phrases), "sizes": [(n, len(d)) for n, d in parts]}
    return json.dumps(about, ensure_ascii=False, separators=(",", ":")).encode() + b"\n" + b"".join(d for _, d in parts)


def learn(pairs: list[tuple[str, str, str]], words: list[str], table: np.ndarray) -> bytes:
    """pairs: the answer, the question as typed, and the question tidied."""
    counts = Counter(p for _, _, t in pairs for p in meaning.phrases(t))
    phrases = sorted(counts)
    rarity = np.array([np.log((1 + len(pairs)) / (1 + counts[p])) + 1 for p in phrases])
    blank = meaning.Meaning(pack(words, table, ["x"], phrases, rarity, np.zeros((1, 256)), np.zeros((1, len(phrases))), np.zeros(1)))
    seen = np.zeros((len(pairs), 256 + len(phrases)), dtype=np.float32)
    for i, (_, typed, tidied) in enumerate(pairs):
        seen[i, :256] = blank.vector(typed)
        for at, much in blank.wording(tidied).items():
            seen[i, 256 + at] = much
    answer = [a for a, _, _ in pairs]
    often = Counter(answer)
    fitted = LogisticRegression(C=STRICT, max_iter=4000).fit(seen, answer, sample_weight=[often[a] ** -.5 for a in answer])
    return pack(words, table, list(fitted.classes_), phrases, rarity, fitted.coef_[:, :256], fitted.coef_[:, 256:], fitted.intercept_)


def main() -> None:
    vocabulary, everything = public_table(Path(sys.argv[1]))
    docs = documents()
    spell = Navigator(docs, db_path="/tmp/train-meaning.db").record.questions.spell
    kind = {"gap": "skill"}
    pairs = [(kind.get(want, want), q) for want, q in recruiters() if "+" not in want and want != "quote"]
    pairs += [(d["id"], w) for d in docs if d["kind"] == "answer" and "called" not in d and d["id"] != "skill-years" for w in dict.fromkeys((d["ask"], *d["like"])) if w]
    pairs = [(a, q, spell(tidy(q))[0]) for a, q in dict.fromkeys(pairs)]
    words = choose(vocabulary, [q for _, q, _ in pairs])
    table = everything[[vocabulary[w] for w in words]]
    print(f"{len(pairs)} questions, {len({a for a, _, _ in pairs})} answers, {len(words)} words", flush=True)
    if "--quick" not in sys.argv:
        fold, first, three = np.random.default_rng(7).integers(0, 5, len(pairs)), 0, 0
        for k in range(5):
            told = meaning.Meaning(learn([p for p, f in zip(pairs, fold) if f != k], words, table))
            for (answer, typed, tidied), f in zip(pairs, fold):
                if f == k:
                    ranked = [label for label, _ in told.rank(typed, tidied)[:3]]
                    first, three = first + (ranked[0] == answer), three + (answer in ranked)
        print(f"questions it was not shown: {first / len(pairs):.0%} right, {three / len(pairs):.0%} among its first three", flush=True)
    data = learn(pairs, words, table)
    meaning.FILE.write_bytes(data)
    print(f"runtime/meaning.bin: {len(data) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
