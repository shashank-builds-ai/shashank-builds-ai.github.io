"""Which of my answers fits a recruiter's question.

There is no language model here either. A question goes through three steps:

  tidy      "Is he ok w/ on-site, 3 days?" becomes "are you ok with onsite, 3 days". Different words for
            the same thing become one word, and small typing mistakes are put right
  pattern   an answer can name a pattern that settles it, such as a visa type or a notice period.
            One message often asks several things, so several answers can come back
  compare   if no pattern fits, the question is compared with the wordings kept beside each answer.
            Rare words count for more than common ones, and a weak match is no match
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable

_WORD = re.compile(r"[a-z0-9+#]+(?:'[a-z]+)?")
_COMMON = frozenset(
    "a about an and any are as at be been by can could did do does doing for from get give got had has have how i if in into is it its just "
    "kind know let like many may me might more much my no not of ok on one or our please say share should so some tell than thanks that the their "
    "them then there these they thing this those to up us was we were what when where which who whom whose why will with would you your yourself "
    "am also but hi hello hey really actually currently bit little".split()
)

# the same thing, said in one way
_SAME: tuple[tuple[re.Pattern[str], str], ...] = tuple((re.compile(p), r) for p, r in (
    (r"[\u2018\u2019`\u00b4]", "'"), (r"[\u2010-\u2015]", "-"), (r"\bw/\s*", "with "), (r"\s*&\s*", " and "), (r"r\u00e9sum\u00e9", "resume"),
    (r"\b(what|where|who|when|how|that|there|it)'?s\b(?= )", r"\1 is"), (r"\b(you|they|we)'re\b", r"\1 are"), (r"\byoure\b", "you are"), (r"\b(you|they|we|i)'ve\b", r"\1 have"),
    (r"\b(he|she)'s\b", "you are"), (r"\br (?=u\b|you\b|they\b|we\b)", "are "), (r"\bcan't\b", "cannot"), (r"n't\b", " not"), (r"\bi'm\b", "i am"), (r"\bdont\b", "do not"),
    # the agent answers for me, so everyone means me
    (r"\b(?:the|this) (?:consultant|applicant|resource)\b|(?<!strong )(?<!good )(?<!great )(?<!best )(?<!right )(?<!other )\bcandidate\b(?!s)", "the candidate"), (r"\b(?:the|this|your) the candidate\b", "the candidate"),
    (r"\bthis shashank(?: guy| person)?\b", "shashank"),
    (r"\b(?:shashank(?: narayandas)?|mr\.? narayandas|the candidate|this candidate|this guy|this person)'s\b|\b(?:his|her|their|ur)\b", "your"),
    (r"\b(?:shashank(?: narayandas)?|mr\.? narayandas|the candidate|this candidate|this guy|this person|he|she|they|him|them|u)\b", "you"),
    (r"\b(?:himself|herself|themselves)\b", "yourself"), (r"\bdoes you\b", "do you"), (r"\bis you\b", "are you"), (r"\bhas you\b", "have you"),
    (r"\bwas you\b", "were you"), (r"\byou is\b", "you are"), (r"\byou has\b", "you have"), (r"\byou (need|want|know|work|live|require|speak|expect)s\b", r"you \1"),
    # how people write the usual things
    (r"\bh[\s-]?1[\s-]?b\b|\bh1\b", "h1b"), (r"\bf[\s-]?1\b", "f1"), (r"\bcorp(?:oration)?[\s-]*(?:to|2)[\s-]*corp(?:oration)?\b|\bc[\s-]?2[\s-]?c\b", "c2c"),
    (r"\bw[\s-]?2\b", "w2"), (r"\bon[\s-]?site\b|\bin[\s-](?:the[\s-])?office\b|\bin[\s-]person\b", "onsite"),
    (r"\bwfh\b|\bwork(?:ing)? from (?:home|anywhere)\b|\bremotely\b", "remote"), (r"\brelocat\w+\b", "relocate"), (r"\bfulltime\b", "full-time"),
    (r"\byrs?\b|\byoe\b", "years"), (r"\bexp\b", "experience"), (r"\bpls\b|\bplz\b", "please"), (r"\bjd\b", "job description"), (r"\bk8s\b", "kubernetes"),
    (r"\bnyc\b", "new york"), (r"\bu\.s\.a?\.?|\busa\b|\bunited states\b|\bthe states\b", "us"), (r"\bwalmart(?: global)?(?: tech)?\b", "walmart"), (r"\bmsft\b", "microsoft"),
    (r"\s+", " "),
))


def tidy(question: str) -> str:
    text = question.lower().strip()
    for pattern, new in _SAME:
        text = pattern.sub(new, text)
    return text.strip()


def words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text) if w not in _COMMON]


def slips(a: str, b: str, most: int) -> int:
    """How many slips of the finger turn one word into another: a letter missing, added, wrong, or two swapped."""
    if abs(len(a) - len(b)) > most:
        return most + 1
    before, row = [], list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row, best = row, [i], i
        for j, y in enumerate(b, 1):
            cost = min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                cost = min(cost, before[j - 2] + 1)
            row.append(cost)
            best = min(best, cost)
        if best > most:
            return most + 1
        before = last
    return row[-1]


class Questions:
    """My prepared answers, indexed by the ways people ask for them."""

    ENOUGH = .56        # how alike a question and a wording must be

    def __init__(self, answers: Iterable[dict], known: Iterable[str] = ()) -> None:
        self.answers = list(answers)
        self.by_id = {a["id"]: a for a in self.answers}
        self.patterns = [(a, re.compile(a["when"])) for a in self.answers if a.get("when")]
        self.wordings = [(a, frozenset(words(tidy(w)))) for a in self.answers for w in (a["ask"], *a.get("like", ()))]
        self.wordings = [(a, w) for a, w in self.wordings if w]
        counts = Counter(w for _, wording in self.wordings for w in wording)
        self.weight = {w: math.log(1 + len(self.wordings) / n) for w, n in counts.items()}
        self.rarest = max(self.weight.values(), default=1.0)
        # every word the agent has seen, so that a slip of the finger can be told from a new word
        self.known = set(self.weight) | set(_COMMON) | {w for text in known for w in _WORD.findall(text.lower())}
        self.known |= {w for a in self.answers for w in re.findall(r"[a-z]{4,}", re.sub(r"\\[a-zA-Z]", " ", a.get("when", "")))}
        self._long: dict[str, list[str]] = {}
        for w in sorted(w for w in self.known if len(w) >= 5 and w.isalpha()):
            self._long.setdefault(w[0], []).append(w)

    def spell(self, text: str) -> tuple[str, list[tuple[int, int]]]:
        """Put small typing mistakes right, and say where."""
        out, spots, size, last = [], [], 0, 0
        for match in _WORD.finditer(text):
            word = match[0]
            if len(word) < 5 or word in self.known or not word.isalpha() or (word.endswith("s") and word[:-1] in self.known):
                continue
            most = 1 if len(word) < 10 else 2               # people get the first letter right
            found = min(((slips(word, w, most), abs(len(w) - len(word)), w) for w in self._long.get(word[0], ())), default=(9, 0, ""))
            if found[0] <= most:
                right = found[2]
                out += [text[last:match.start()], right]
                size += match.start() - last
                spots.append((size, size + len(right)))
                size, last = size + len(right), match.end()
        return "".join(out) + text[last:], spots

    def matching(self, text: str, spots: list[tuple[int, int]] | None = None) -> list[dict]:
        """Every answer whose pattern fits, in the order the question asks for them."""
        hits = [(m.start(), i, a) for i, (a, p) in enumerate(self.patterns) if (m := p.search(text))
                and (spots is None or any(m.start() < end and start < m.end() for start, end in spots))]
        there = {a["id"] for _, _, a in hits}
        kept = [(at, i, a) for at, i, a in hits if not there & set(a.get("under", ()))]
        if any(not a.get("broad") for _, _, a in kept):
            kept = [k for k in kept if not k[2].get("broad")]
        elif kept:
            kept = [min(kept, key=lambda k: k[1])]              # of the broad ones, the first in the list
        return [a for _, _, a in sorted(kept, key=lambda k: k[:2])]

    @staticmethod
    def apart(text: str, projects: list[dict]) -> tuple[str, bool]:
        """What a message asks besides the projects it names, and whether a project comes first."""
        parts = [p.strip() for p in re.split(r"[?!;,]+|\.(?= |$)|\b(?:also|and)\b", text) if p.strip()]
        named = [any(re.search(rf"\b(?:{a['called']})\b", p) for a in projects) for p in parts]
        return ", ".join(p for p, mine in zip(parts, named) if not mine), not parts or named[0]

    def closest(self, text: str) -> tuple[dict | None, float]:
        """The answer with the most similar wording, and how similar it is."""
        asked = frozenset(words(text))
        if not asked:
            return None, 0.0
        # a word nobody has used before means the question is about something new, so it counts double
        size = lambda bag: math.sqrt(sum(self.weight.get(w, self.rarest * (1 if w in self.known else 2)) ** 2 for w in bag))
        best, score = None, 0.0
        for answer, wording in self.wordings:
            shared = sum(self.weight[w] ** 2 for w in asked & wording)
            if shared:
                alike = shared / (size(asked) * size(wording))
                if len(wording) == 1 and asked != wording:
                    alike *= .5                         # one shared word is a coincidence, unless it is the whole question
                if alike > score:
                    best, score = answer, alike
        return best, score

    def near(self, text: str, count: int = 3) -> list[str]:
        """The questions on the list that come nearest, for when nothing fits."""
        asked, scores = frozenset(words(text)), {}
        for answer, wording in self.wordings:
            shared = sum(self.weight[w] ** 2 for w in asked & wording)
            if shared and answer.get("topic"):
                scores[answer["ask"]] = max(scores.get(answer["ask"], 0.0), shared / math.sqrt(sum(self.weight[w] ** 2 for w in wording)))
        return sorted(scores, key=lambda q: -scores[q])[:count]

    def find(self, question: str) -> tuple[list[dict], str, bool]:
        """The answers that fit, the question as the agent read it, and whether a pattern settled it."""
        text = tidy(question)
        right, spots = self.spell(text)
        found = self.matching(text)
        if spots:                                   # a corrected word may ask for something more, never for something else
            more = self.matching(right, spots)
            sharp = [a for a in found if not a.get("broad")]
            found = sharp + [a for a in more if a not in sharp and (not sharp or not a.get("broad"))] or found
            text = right
        if found:
            return found, text, True
        best, score = self.closest(text)
        return ([best] if best and score >= self.ENOUGH else []), text, False
