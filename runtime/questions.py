"""Which of my answers fits a recruiter's question.

There is no language model here either. A question goes through three steps:

  tidy      "Is he ok w/ on-site, 3 days?" becomes "are you ok with onsite, 3 days". Different words for
            the same thing become one word, and small typing mistakes are put right
  pattern   an answer can name a pattern that settles it, such as a visa type or a notice period.
            One message often asks several things, so several answers can come back
  meaning   if no pattern fits, a small classifier says which answer the wording is closest to (meaning.py).
            Without its table, the question is compared with the wordings kept beside each answer instead
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Iterable

from meaning import Meaning

_WORD = re.compile(r"[a-z0-9+#]+(?:'[a-z]+)?")
# what a recruiter says about their own side, what is addressed to me, and what only makes sense with the sentence before
_OURS = re.compile(r"(?:(?:hi|hello|hey|dear|good \w+)\b[^,.!?]*[,.!] *)?(?:i|we|my|our|one of|this|the|it|there|hope|currently)\b")
_MINE = re.compile(r"\byou(?:r|rs|rself)?\b(?! (?:are |is )?(?:doing )?well\b)|\bplease\b|\bkindly\b|\?\s*$")
_KIND = re.compile(r"\b(?:came across|found|saw|seen|read|review\w*|look\w* at|impressed|love[ds]?|like[ds]?|enjoy\w*|based on)\b.{0,40}\byour (?:\w+ )?(?:profile|resume|cv|background|site|website|portfolio|page|work|experience|projects?)\b(?:(?!\byou)[^?])*$")
_BACK = re.compile(r"\b(?:that|this(?! (?:week|month|year|morning|afternoon|evening)\b)|it|there|those|thoughts|interest\w*|interested|ok(?:ay)?|feasible|possible|doable|problem|workable)\b")
_ENDS = re.compile(r"(?<=[.!?])\s+")
_PARTS = re.compile(r"[?!;,]+|\.(?= |$)|\b(?:also|and)\b")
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

    ENOUGH = .56                    # how alike a question and a wording must be
    LIKELY, CLEAR, SURE, DOUBT = .2, .4, .5, .12          # chance enough to answer; to answer one part of a message; to overrule a pattern; and how little that pattern must have

    def __init__(self, answers: Iterable[dict], known: Iterable[str] = (), meaning: Meaning | None = None) -> None:
        self.meaning = meaning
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
        self._real = self.known | set(meaning.rows if meaning else ())          # a real word is never a slip of the finger
        self._long: dict[str, list[str]] = {}
        for w in sorted(w for w in self.known if len(w) >= 5 and w.isalpha()):
            self._long.setdefault(w[0], []).append(w)

    def spell(self, text: str) -> tuple[str, list[tuple[int, int]]]:
        """Put small typing mistakes right, and say where."""
        out, spots, size, last = [], [], 0, 0
        for match in _WORD.finditer(text):
            word = match[0]
            if len(word) < 5 or word in self._real or not word.isalpha() or (word.endswith("s") and word[:-1] in self._real):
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
        there = {a["id"]: i for _, i, a in hits}
        kept = []
        for at, i, a in hits:
            over = [there[x] for x in a.get("under", ()) if x in there]
            if over and a.get("again"):             # asked for twice, as in "current and expected salary": look past the first
                rest = text
                for x in over:
                    rest = self.patterns[x][1].sub(" ", rest)
                over = () if self.patterns[i][1].search(rest) else over
            if not over:
                kept.append((at, i, a))
        if any(not a.get("broad") for _, _, a in kept):
            kept = [k for k in kept if not k[2].get("broad")]
        elif kept:
            kept = [min(kept, key=lambda k: k[1])]              # of the broad ones, the first in the list
        return [a for _, _, a in sorted(kept, key=lambda k: k[:2])]

    @staticmethod
    def apart(text: str, projects: list[dict]) -> tuple[str, bool]:
        """What a message asks besides the projects it names, and whether a project comes first."""
        parts = [p.strip() for p in _PARTS.split(text) if p.strip()]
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

    def near(self, typed: str, text: str, count: int = 3, but: Iterable[str] = ()) -> list[str]:
        """The questions on the list that come nearest, for when nothing fits, or when the answer was a guess."""
        if self.meaning:
            likely = [self.by_id[label] for label, chance in self.meaning.rank(typed, text)[:8] if chance > .03 and label in self.by_id and label not in but]
            return [a["ask"] for a in likely if a.get("topic")][:count]
        asked, scores = frozenset(words(text)), {}
        for answer, wording in self.wordings:
            shared = sum(self.weight[w] ** 2 for w in asked & wording)
            if shared and answer.get("topic"):
                scores[answer["ask"]] = max(scores.get(answer["ask"], 0.0), shared / math.sqrt(sum(self.weight[w] ** 2 for w in wording)))
        return sorted(scores, key=lambda q: -scores[q])[:count]

    def split(self, message: str) -> tuple[str, str]:
        """What a message asks me, and what it says about the writer's own side: "I have a hybrid role in Dallas. Your rate?"
        All of it is the question if nothing else would be left, or if what is left points back at the rest."""
        parts = [p for p in _ENDS.split(message.strip()) if p]
        aside = [p for p in parts if _KIND.search(tidy(p)) or (_OURS.match(tidy(p)) and not _MINE.search(tidy(p)))]
        asks = " ".join(p for p in parts if p not in aside)
        if not aside or not asks or _BACK.search(tidy(asks)) or not self.matching(tidy(asks)):
            return message, ""
        return asks, " ".join(aside)

    def fitting(self, text: str) -> list[dict]:
        """The answers whose patterns fit. A long message is read one sentence at a time, so that one sentence cannot hide
        what another asks, and a greeting is only answered when there is nothing else."""
        found, sentences = [], [s for s in _ENDS.split(text) if s]
        for sentence in sentences if len(sentences) > 1 and len(text) > 120 else ():
            found += [a for a in self.matching(sentence) if not a.get("broad") and a not in found]
        found = found or self.matching(text)
        return [a for a in found if not a.get("alone")] or found

    def unsaid(self, text: str, found: list[dict]) -> list[dict]:
        """In a message with several parts, what the parts no pattern fits are asking for, where that is clear."""
        parts = [p.strip() for p in _PARTS.split(text) if len(p.split()) > 2]
        more = []
        for part in parts if len(parts) > 1 else ():
            if not self.matching(part):
                top, most = self.meaning.rank(part, part)[0]
                if most >= self.CLEAR and top in self.by_id and self.by_id[top]["apart"] and self.by_id[top] not in found + more:
                    more.append(self.by_id[top])
        return more

    def chance(self, typed: str, text: str, answer: str) -> float:
        """How likely it is that a question asks for one answer, going by its meaning."""
        return dict(self.meaning.rank(typed, text)).get(answer, 0.0) if self.meaning else 0.0

    def find(self, message: str, skilled: Callable[[str], bool] = lambda text: False) -> tuple[list[dict], str, str, bool]:
        """The answers that fit; the question, as typed and as the agent read it; and whether a pattern settled it. `skilled`
        says whether a text names a skill: then the proof of that skill is a better answer than a similar question."""
        question, aside = self.split(message)
        found, text, sure = self.settle(question, skilled)
        return found + [a for a in self.matching(tidy(aside)) if a.get("terms") and a not in found], question, text, sure

    def settle(self, question: str, skilled: Callable[[str], bool]) -> tuple[list[dict], str, bool]:
        text = tidy(question)
        right, spots = self.spell(text)
        found = self.fitting(text)
        if spots:                                   # a corrected word may ask for something more, never for something else
            more = self.matching(right, spots)
            sharp = [a for a in found if not a.get("broad")]
            found = sharp + [a for a in more if a not in sharp and (not sharp or not a.get("broad"))] or found
            text = right
        if not self.meaning:
            best, score = (None, 0.0) if found or skilled(text) else self.closest(text)
            return found or ([best] if best and score >= self.ENOUGH else []), text, bool(found)
        ranked = self.meaning.rank(question, text)
        chance, (top, most) = dict(ranked), ranked[0]
        guess = [self.by_id[top]] if top in self.by_id else []
        overruled = lambda label: top != label and most >= self.SURE and chance.get(label, 0.0) < self.DOUBT
        if found:
            fooled = len(found) == 1 and overruled("project" if "called" in found[0] else found[0]["id"]) and (guess or (top == "skill" and skilled(text)))
            return (guess, text, False) if fooled else (found + self.unsaid(text, found), text, True)
        if skilled(text) and not overruled("skill"):
            return [], text, False
        return self.unsaid(text, []) or (guess if most >= self.LIKELY else []), text, False
