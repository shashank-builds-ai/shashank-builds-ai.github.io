"""What a question means, in numbers.

Patterns (questions.py) settle most questions. This helps with wording nobody expected. Every word has 256 numbers
that say what it means, taken from potion-base-8M, a public table by MinishLab. A question is the average of its
words, and a small classifier, trained on data/recruiter_questions.txt by tools/train_meaning.py, says which of my
answers it asks for.

It is a lookup and two sums, so plain Python does it in a few milliseconds. It cannot write a word: all it can do is
choose one of the answers. Without meaning.bin everything else still works.
"""

from __future__ import annotations

import json
import math
import re
import zlib
from array import array
from collections import Counter
from functools import lru_cache
from operator import mul
from pathlib import Path

FILE = Path(__file__).with_name("meaning.bin")
_PART = re.compile(r"[a-z0-9]+|[^\sa-z0-9]")
_WORD = re.compile(r"[a-z0-9+#']+")
_HIGH, _LOW = [(b >> 4) - 8 for b in range(256)], [(b & 15) - 8 for b in range(256)]        # two numbers to a byte


def parts(text: str, rows: dict[str, int]) -> list[int]:
    """The rows of the table a text is made of. A word the table lacks is read as the longest pieces it has."""
    out: list[int] = []
    for word in _PART.findall(text.lower().replace("\u2019", "'")):
        if word in rows:
            out.append(rows[word])
            continue
        found, at = [], 0
        while at < len(word):
            for end in range(len(word), at, -1):
                piece = rows.get(word[at:end] if not at else "##" + word[at:end])
                if piece is not None:
                    found.append(piece)
                    at = end
                    break
            else:
                found = []
                break
        out += found
    return out


def phrases(text: str) -> Counter[str]:
    """Its words, and each pair of neighbours."""
    words = _WORD.findall(text)
    return Counter(words + [f"{a} {b}" for a, b in zip(words, words[1:])])


class Meaning:
    def __init__(self, data: bytes) -> None:
        start = data.index(b"\n")
        about, at = json.loads(data[:start]), start + 1
        self.labels: list[str] = about["labels"]
        self.weight: float = about["weight"]
        self.rows = {w: i for i, w in enumerate(about["words"].split(" "))}
        self.phrases = {p: i for i, p in enumerate(about["phrases"].split("|"))}
        cut = {}
        for name, size in about["sizes"]:
            cut[name], at = data[at:at + size], at + size
        number = lambda name: array("f", cut[name])
        self.table, self.scale = cut["table"], number("scale")
        self.dense, self.dense_scale, self.bias = array("b", cut["dense"]), number("dense_scale"), number("bias")
        self.sparse, self.sparse_scale, self.rarity = array("b", zlib.decompress(cut["sparse"])), number("sparse_scale"), number("rarity")

    @classmethod
    def load(cls) -> Meaning | None:
        return _load(FILE) if FILE.is_file() else None

    def vector(self, text: str) -> list[float]:
        """The average of its words, at length one."""
        out, table = [0.0] * 256, self.table
        for row in parts(text, self.rows):
            scale, piece = self.scale[row], table[row * 128:row * 128 + 128]
            out[::2] = [v + scale * _HIGH[b] for v, b in zip(out[::2], piece)]
            out[1::2] = [v + scale * _LOW[b] for v, b in zip(out[1::2], piece)]
        size = math.sqrt(sum(map(mul, out, out)))
        return [v / size for v in out] if size else out

    def wording(self, text: str) -> dict[int, float]:
        """Which known phrases it uses, the rare ones counting for more."""
        found = {self.phrases[p]: (1 + math.log(n)) for p, n in phrases(text).items() if p in self.phrases}
        found = {i: v * self.rarity[i] for i, v in found.items()}
        size = math.sqrt(sum(v * v for v in found.values()))
        return {i: self.weight * v / size for i, v in found.items()} if size else {}

    def rank(self, typed: str, tidied: str) -> list[tuple[str, float]]:
        """Every answer with its chance, the likeliest first."""
        vector, wording, count = self.vector(typed), self.wording(tidied), len(self.labels)
        score = [b + s * sum(map(mul, vector, self.dense[i * 256:i * 256 + 256])) for i, (b, s) in enumerate(zip(self.bias, self.dense_scale))]
        for phrase, much in wording.items():
            for i, w in enumerate(self.sparse[phrase * count:phrase * count + count]):
                if w:
                    score[i] += much * w * self.sparse_scale[i]
        best = max(score)
        chance = [math.exp(s - best) for s in score]
        whole = sum(chance)
        return sorted(((label, c / whole) for label, c in zip(self.labels, chance)), key=lambda one: -one[1])


@lru_cache(maxsize=1)
def _load(file: Path) -> Meaning:
    return Meaning(file.read_bytes())
