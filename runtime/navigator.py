"""The agent on the page.

It runs on two of Shashank's own packages, unmodified:

  agent_orchestration  plans the run, checks tool arguments, keeps the audit
                       trail in SQLite, and stops for a person before any write
  rag_hybrid           finds evidence and verifies every quote word for word

There is no language model here and it does not pretend otherwise. The planner
is a short list of rules, so the same posting always gives the same result.

A question is answered from the first of these that fits: an answer I have written
(portfolio/answers.py), the proof of a skill, or a sentence that covers the question.
If none does, the agent says so.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from pathlib import Path
from urllib.parse import quote as url_quote

from agent_orchestration import Agent, Orchestrator, Tool, ToolRegistry
from agent_orchestration.providers import SUPERVISOR_MARKER
from agent_orchestration.store import RunStore
from rag_hybrid import Citation, Document, ExtractiveAnswerer, HybridRetriever, chunk_documents, verify_citations
from rag_hybrid.answering import split_sentences
from rag_hybrid.tokenize import tokenize

from lexicon import ALIAS, ASK_PATTERNS, BY_LABEL, PRODUCTS, SKILLS, Skill
from meaning import Meaning
from questions import Questions

EMAIL = "shashank.n.aiml@gmail.com"
YEARS = 5
ROLES = ("walmart", "google", "microsoft")             # the resume's order, the current job first
RECENT = {role: i for i, role in enumerate(ROLES)}
FILLER = frozenset(
    "he his him she they shashank narayandas did have has had ever tell me show us know knows any much many "
    "please does work worked working experience experienced use used using good strong candidate person guy "
    "what's whats where's who's really actually kind sort give example examples some much like built build "
    "system systems project projects skill skills familiar comfortable handle handled people things thing happened".split()
)
# words that turn up in the record but never say what a question is about
VAGUE = frozenset("run runs running team teams market markets report reports version second person people time times day days week weeks number numbers list open read set call name long level line state case cost order orders "
                  "store stores change changes work works real live life early free wrong right best good big great whole full small every single make made take takes give giving need needs want ask asks answer answers question questions".split())
# words people use for things the record calls something else
SYNONYMS = {
    "degree": "degree master science", "education": "degree master science", "study": "degree master science",
    "studied": "degree master science", "school": "degree master science", "university": "degree master science university",
    "certified": "certified certificates", "certification": "certified certificates", "certifications": "certified certificates",
    "location": "new york ny", "located": "new york ny", "live": "new york ny", "lives": "new york ny", "based": "new york ny",
    "speed": "faster", "fast": "faster", "email": "email", "roles": "open engineer roles", "hire": "open engineer roles", "available": "open engineer roles",
    "llm": "llm language models", "llms": "llms language models", "k8s": "kubernetes", "current": "current job", "currently": "current job", "now": "current job",
    "years": "years 5", "databases": "databases sql postgresql", "cloud": "gcp aws azure", "tests": "test coverage unit tests",
    "testing": "test coverage unit tests", "maps": "google maps lane", "agents": "agents orchestrator multi-agent", "agent": "agents orchestrator multi-agent",
}


# --------------------------------------------------------------------------
# evidence
# --------------------------------------------------------------------------
class Record:
    """Everything the agent may quote, indexed by the hybrid retriever."""

    def __init__(self, documents: list[dict]) -> None:
        self.meta = {d["source"]: d for d in documents}
        cut = lambda docs: chunk_documents([Document(source=d["source"], text=d["text"]) for d in docs], max_chars=700, overlap=80)
        self.answers = [d for d in documents if d["kind"] == "answer"]
        self.chunks = cut([d for d in documents if d["kind"] != "answer"])          # the evidence
        self.said = {c.source: c for c in cut(self.answers)}                        # what I have written myself
        self.retriever = HybridRetriever(self.chunks, candidate_pool=24)
        self.vocabulary = {w for c in self.chunks for w in tokenize(c.text)}
        self.questions = Questions(self.answers, [d["text"] for d in documents] + [s.asks for s in SKILLS], Meaning.load())

    def uses(self, word: str) -> bool:
        stem = word[:-1] if len(word) > 4 and word.endswith("s") else word
        return word in SYNONYMS or any(v == word or v.startswith(stem) for v in self.vocabulary)

    def spread(self, word: str) -> int:
        """How many passages use a word. One that is everywhere says little."""
        return sum(any(v.startswith(word.removesuffix("s")) for v in tokenize(c.text)) for c in self.chunks)

    def tier(self, source: str) -> str:
        if source in ROLES:
            return "work"
        if source == "profile":
            return "listed"
        return self.meta[source]["kind"]

    def answer(self, id_: str) -> dict:
        """One of my own answers, whole, as a quote like any other."""
        doc = next(d for d in self.answers if d["id"] == id_)
        return {**self.cite(self.said[doc["source"]], doc["say"], "answer"), "id": id_, "open": bool(doc.get("open")), "email": bool(doc.get("email")), "ask": doc["ask"] if doc["topic"] else ""}

    def prove(self, skill: Skill, inside: str = "") -> dict | None:
        """The best verbatim sentence for a skill: a job first, a list last."""
        ranked = [hit.chunk for hit in self.retriever.search(skill.label, top_k=24)]
        seen = {c.chunk_id for c in ranked}
        ranked += [c for c in self.chunks if c.chunk_id not in seen]
        if inside:
            ranked = [c for c in ranked if c.source == inside]
        if skill.prefer:
            ranked.sort(key=lambda c: c.source != skill.prefer)     # stable: the preferred repository leads its tier
        ranked.sort(key=lambda c: RECENT.get(c.source, len(RECENT)))    # and among jobs, the current one leads
        for tier in ("work", "credential", "project", "listed"):
            for chunk in ranked:
                if self.tier(chunk.source) != tier:
                    continue
                for sentence in split_sentences(chunk.text):
                    if skill.proof_re.search(sentence):
                        return self.cite(chunk, sentence, tier)
        return None

    def named(self, name: str, inside: str = "") -> dict | None:
        """The best sentence that says this very name: a job first, the current one before the others."""
        plain = ALIAS.get(name.lower(), name)
        says = re.compile(r"(?<![A-Za-z0-9])" + re.escape(plain.removesuffix("s") if len(plain) > 3 else plain) + r"s?(?![a-z0-9])", re.I)
        chunks = sorted((c for c in self.chunks if not inside or c.source == inside), key=lambda c: RECENT.get(c.source, len(RECENT)))
        for tier in ("work", "credential", "project", "listed"):
            for chunk in chunks:
                if self.tier(chunk.source) == tier:
                    for sentence in split_sentences(chunk.text):
                        if (hit := says.search(sentence)) and not re.search(r"\b(?:without|not|no)\s+$", sentence[:hit.start()], re.I):
                            return self.cite(chunk, sentence, tier)
        return None

    def cite(self, chunk, sentence: str, tier: str) -> dict:
        meta = self.meta[chunk.source]
        return {"status": tier, "quote": sentence, "source": chunk.source, "chunk_id": chunk.chunk_id,
                "title": meta["title"], "href": meta["href"]}

    def sentence(self, source: str, pattern: str) -> dict:
        """A known sentence, looked up rather than typed, so it cannot drift."""
        for chunk in self.chunks:
            if chunk.source == source:
                for sentence in split_sentences(chunk.text):
                    if re.search(pattern, sentence, re.I):
                        return self.cite(chunk, sentence, self.tier(source))
        raise KeyError(pattern)


# --------------------------------------------------------------------------
# reading a job post
# --------------------------------------------------------------------------
BOILERPLATE = re.compile(
    r"equal opportunity|regardless of|401\(?k|dental|vision insurance|parental leave|perks|we are committed to|"
    r"accommodation|privacy (?:policy|notice)|all qualified applicants|unlimited pto|health insurance", re.I)
TITLE = re.compile(
    r"\b((?:senior |sr\.? |staff |lead |principal |junior |founding )?(?:applied )?(?:forward[- ]deployed|ai/?ml|ai|ml|"
    r"machine learning|data|generative ai|genai|llm|mlops|solutions|software|research)(?:[ /&-]+(?:ai|ml|machine learning|"
    r"data|software|solutions|platform|science|and|&))*[ -](?:engineer|scientist|architect|developer|analyst|consultant))\b", re.I)
YEARS_RE = re.compile(r"(\d{1,2})\s*(?:\+|or more|plus)?\s*(?:(?:-|–|to)\s*(\d{1,2})\s*\+?\s*)?(?:years|yrs)", re.I)
DEGREE_RE = re.compile(r"\b(ph\.?d|doctorate|master'?s?|m\.?s\.?c?|bachelor'?s?|b\.?s\.?c?|degree)\b(?! at (?:any|this) time)", re.I)


def read_posting(text: str) -> dict:
    lines = []
    for raw in re.split(r"[\n\r]+|(?<=[a-z)])\.\s+(?=[A-Z])", text):
        line = re.sub(r"^[\s•·*\-–—◦▪●\d.)]+", "", raw).strip()
        if 2 < len(line) and not BOILERPLATE.search(line):
            lines.append(line)
    title = TITLE.search(text)
    asks, seen = [], set()
    for line in lines:
        for skill in SKILLS:
            if skill.label not in seen and skill.asked_in(line):
                seen.add(skill.label)
                asks.append({"label": skill.label, "because": _trim(line), "group": skill.group})
    years = [int(m.group(1)) for m in YEARS_RE.finditer(text) if int(m.group(1)) <= 25]
    degree = [m.group(1).lower() for m in DEGREE_RE.finditer(text)]
    people = [{"label": label, "because": _trim(next((l for l in lines if re.search(p, l, re.I)), "")), "answer": answer}
              for label, p, answer in ASK_PATTERNS if re.search(p, text, re.I)]
    return {
        "title": _title_case(title.group(1)) if title else "",
        "asks": asks,
        "years": max(years) if years else 0,
        "degree": ("phd" if any(d.startswith(("ph", "doc")) for d in degree) and not any(d[0] in "mb" for d in degree)
                   else "yes" if degree else ""),
        "people": people,
        "lines": len(lines),
    }


def _trim(line: str, limit: int = 110) -> str:
    return line if len(line) <= limit else line[: line.rfind(" ", 0, limit)] + "…"


def _title_case(text: str) -> str:
    small = {"and"}
    fix = {"ai": "AI", "ml": "ML", "ai/ml": "AI/ML", "aiml": "AI/ML", "llm": "LLM", "mlops": "MLOps", "genai": "GenAI", "sr.": "Senior", "sr": "Senior"}
    return " ".join(fix.get(w.lower(), w.lower() if w.lower() in small else w[:1].upper() + w[1:].lower()) for w in text.split())


# --------------------------------------------------------------------------
# the crew
# --------------------------------------------------------------------------
AGENTS = {a.name: a for a in (
    Agent("reader", "Turns a job post into a list of requirements.", "List what is asked for. Add nothing."),
    Agent("researcher", "Finds evidence in the record.", "Return only sentences that exist in the record."),
    Agent("checker", "Verifies quotes and refuses what it cannot verify.", "Reject any quote that is not verbatim."),
    Agent("writer", "Drafts a note from verified quotes only.", "Use verified quotes. State the gaps."),
)}


class RulePlanner:
    """Implements the package's Provider interface with plain rules."""

    name = "rules"

    def __init__(self, board: dict) -> None:
        self.board = board

    def complete(self, *, system: str, user: str) -> str:
        if SUPERVISOR_MARKER in system:
            return json.dumps({"steps": self._match_plan() if self.board["mode"] == "match" else self._ask_plan()})
        return self.board["draft"]()

    @staticmethod
    def _match_plan() -> list[dict]:
        return [
            {"id": "read", "agent": "reader", "tool": "read_posting", "instruction": "List every requirement in the post.", "tool_args": {}},
            {"id": "search", "agent": "researcher", "tool": "search_record", "instruction": "Find evidence for each requirement.", "tool_args": {}},
            {"id": "verify", "agent": "checker", "tool": "verify_quotes", "instruction": "Check every quote word for word.", "tool_args": {}},
            {"id": "draft", "agent": "writer", "instruction": "Draft a note to Shashank from the verified quotes."},
            {"id": "contact", "agent": "writer", "tool": "open_email", "instruction": "Open an email with the draft.",
             "tool_args": {"body": "{step:draft}"}, "requires_approval": True},
        ]

    @staticmethod
    def _ask_plan() -> list[dict]:
        return [
            {"id": "search", "agent": "researcher", "tool": "search_question", "instruction": "Search the record two ways and merge the rankings.", "tool_args": {}},
            {"id": "answer", "agent": "researcher", "tool": "answer_from_quotes", "instruction": "Answer using sentences from the record, or refuse.", "tool_args": {}},
            {"id": "verify", "agent": "checker", "tool": "verify_quotes", "instruction": "Check every quote word for word.", "tool_args": {}},
        ]


class LiveStore(RunStore):
    """The package's store, with a listener so the page can watch the audit trail grow."""

    def __init__(self, path: str, listener: Callable[[dict], None], clock: Callable[[], float]) -> None:
        self._listener, self._clock = listener, clock
        super().__init__(path)

    def record_event(self, run_id, kind, detail=None):
        event = super().record_event(run_id, kind, detail)
        self._listener({"id": event.id, "kind": kind, "detail": detail or {}, "ms": round(self._clock(), 2)})
        return event


_NO_ARGS = {"type": "object", "properties": {}, "additionalProperties": False}


class Navigator:
    def __init__(self, documents: list[dict], db_path: str = "/tmp/navigator.db",
                 listener: Callable[[dict], None] = lambda event: None) -> None:
        self.record = Record(documents)
        self.board: dict = {"mode": "match", "draft": self._write_note}
        self.listener = listener
        self.db_path = db_path
        Path(db_path).unlink(missing_ok=True)
        self._orchestrators: dict[str, tuple[Orchestrator, dict]] = {}

    # -- running ----------------------------------------------------------
    def _orchestrator(self, board: dict) -> tuple[Orchestrator, list[dict]]:
        self.board = board
        trail: list[dict] = []
        started = time.perf_counter()
        tools = ToolRegistry()
        for name, about, func, who, schema in (
            ("read_posting", "Extract requirements from the pasted job post.", self._read, {"reader"}, _NO_ARGS),
            ("search_record", "Find evidence for each requirement.", self._search, {"researcher"}, _NO_ARGS),
            ("search_question", "Rank passages for a question.", self._search_question, {"researcher"}, _NO_ARGS),
            ("answer_from_quotes", "Answer with verbatim sentences or refuse.", self._answer, {"researcher"}, _NO_ARGS),
            ("verify_quotes", "Check quotes against their source passages.", self._verify, {"checker"}, _NO_ARGS),
            ("open_email", "Prepare an email. A write, so a person approves it first.", self._email, {"writer"},
             {"type": "object", "properties": {"body": {"type": "string", "minLength": 1, "maxLength": 6000}},
              "required": ["body"], "additionalProperties": False}),
        ):
            tools.register(Tool(name, about, schema, func, allowed_agents=frozenset(who), timeout_seconds=20.0))

        def listen(event: dict) -> None:
            trail.append(event)
            self.listener(event)

        orch = Orchestrator(self.db_path, provider=RulePlanner(board), agents=AGENTS, tools=tools)
        orch.store = LiveStore(self.db_path, listen, lambda: (time.perf_counter() - started) * 1000)
        return orch, trail

    def match(self, posting: str) -> dict:
        board = {"mode": "match", "posting": posting[:20000], "draft": self._write_note}
        orch, trail = self._orchestrator(board)
        run = orch.advance(orch.create_run("Match this job post to the record").id)
        self._orchestrators[run.id] = (orch, board)
        return self._report(run, board, trail)

    def ask(self, question: str) -> dict:
        board = {"mode": "ask", "question": question[:1200], "draft": lambda: ""}
        orch, trail = self._orchestrator(board)
        run = orch.advance(orch.create_run(question[:200] or "?").id)
        return self._report(run, board, trail)

    def decide(self, run_id: str, decision: str, body: str | None = None) -> dict:
        """Approve, edit or reject the waiting step. State comes back from SQLite."""
        orch, board = self._orchestrators[run_id]
        self.board = board
        before = len(orch.store.events(run_id))
        if decision == "reject":
            run = orch.reject(run_id, note="rejected on the page")
        elif body is not None and decision == "edit":
            run = orch.edit_and_approve(run_id, tool_args={"body": body}, note="edited on the page")
        else:
            run = orch.approve(run_id, note="approved on the page")
        events = [{"id": e.id, "kind": e.kind, "detail": e.detail, "ms": 0} for e in orch.store.events(run_id)[before:]]
        return self._report(run, board, events)

    @staticmethod
    def _report(run, board: dict, trail: list[dict]) -> dict:
        keep = ("reading", "results", "answer", "checked", "note", "mailto", "rankings")
        return {
            "run_id": run.id, "status": run.status.value, "error": run.error,
            "steps": [{"id": s.id, "agent": s.agent, "tool": s.tool, "status": s.status.value, "output": s.output,
                       "gate": s.requires_approval} for s in run.steps],
            "trail": trail, **{k: board[k] for k in keep if k in board},
        }

    # -- tools: matching a job post -----------------------------------------
    def _read(self) -> str:
        reading = self.board["reading"] = read_posting(self.board["posting"])
        extra = bool(reading["years"]) + bool(reading["degree"])
        return f"{len(reading['asks']) + extra} requirements in {reading['lines']} lines"

    def _search(self) -> str:
        reading, results = self.board["reading"], []
        if reading["years"]:
            quote = self.record.sentence("profile", r"5 years of experience")
            enough = reading["years"] <= YEARS
            results.append({"label": f"{reading['years']}+ years of experience", "because": "", "group": "people",
                            **(quote | {"status": "work"} if enough else {"status": "gap", "closest": {"label": "5 years", **quote}})})
        if reading["degree"]:
            quote = self.record.sentence("education", r"Master of Science")
            phd = reading["degree"] == "phd"
            results.append({"label": "PhD" if phd else "Degree", "because": "", "group": "people",
                            **({"status": "gap", "closest": {"label": "Master's degree", **quote}} if phd else quote)})
        for ask in reading["asks"]:
            skill = BY_LABEL[ask["label"]]
            proof = self.record.prove(skill)
            entry = dict(ask)
            if proof:
                entry |= proof
            else:
                entry["status"] = "gap"
                if skill.closest:
                    near = self.record.prove(BY_LABEL[skill.closest])
                    if near:
                        entry["closest"] = {"label": skill.closest, **near}
            results.append(entry)
        for ask in reading["people"]:
            ask |= self.record.answer(ask["answer"])
        order = {"work": 0, "credential": 1, "project": 2, "listed": 3, "gap": 4}
        results.sort(key=lambda r: order[r["status"]])
        self.board["results"] = results
        found = sum(r["status"] != "gap" for r in results)
        return f"Evidence for {found} of {len(results)}"

    def _verify(self) -> str:
        if self.board["mode"] == "ask":
            answer = self.board["answer"]
            quotes = answer["citations"] + [m["closest"] for m in answer["missing"] if "closest" in m]
        else:
            quotes = [r for r in self.board["results"] if r["status"] != "gap"]
            quotes += [r["closest"] for r in self.board["results"] if "closest" in r] + self.board["reading"]["people"]
        checks = verify_citations(
            [Citation(chunk_id=q["chunk_id"], source=q["source"], quote=q["quote"]) for q in quotes], [*self.record.chunks, *self.record.said.values()])
        passed = sum(c.valid for c in checks)
        self.board["checked"] = {"quotes": len(checks), "passed": passed}
        if passed != len(checks):
            raise ValueError(next(c.problem for c in checks if not c.valid))
        if not checks:
            return "Nothing to verify"
        return f"{passed} of {len(checks)} quotes are word for word" if len(checks) > 1 else "The quote is word for word"

    def _write_note(self) -> str:
        reading, results = self.board["reading"], self.board["results"]
        role = f"the {reading['title']} role" if reading["title"] else "a role on our team"
        strong = [r for r in results if r["status"] == "work" and "years" not in r["label"]][:5]
        built = [r for r in results if r["status"] == "project"][:4]
        gaps = [r for r in results if r["status"] == "gap"][:4]
        parts = [f"Hi Shashank,\n\nI'm hiring for {role} and matched the job post against your portfolio."]
        if strong:
            parts.append("You have done this at work: " + _join([_soften(r["label"]) for r in strong]) + ".")
        if built:
            parts.append("You have built this in the open: " + _join([_soften(r["label"]) for r in built]) + ".")
        if gaps:
            parts.append("I did not find " + _join([_soften(r["label"]) for r in gaps], "or") + ", so I'd like to ask about that.")
        people = [p for p in reading["people"] if p["open"]]
        if people:
            parts.append("I'd also want to talk through " + _join([_soften(p["label"]) for p in people]) + ".")
        parts.append("Are you free for a call this week?\n")
        self.board["note"] = "\n\n".join(parts)
        return self.board["note"]

    def _email(self, body: str) -> str:
        title = self.board["reading"]["title"]
        subject = f"{title} role" if title else "A role on our team"
        self.board["note"] = body
        self.board["mailto"] = f"mailto:{EMAIL}?subject={url_quote(subject)}&body={url_quote(body)}"
        return "Email ready to open"

    # -- tools: answering a question ------------------------------------------
    def _search_question(self) -> str:
        found, typed, text, sure = self.record.questions.find(self.board["question"], lambda text: any(k.asked_in(text) for k in SKILLS))
        self.board |= {"found": found, "typed": typed, "text": text, "guessed": bool(found) and not sure}
        terms = [w for w in tokenize(text) if w not in FILLER and not w.isdigit()]
        query = " ".join(SYNONYMS.get(w, w) for w in terms)
        self.board["query"], self.board["terms"] = query, terms
        pool = 24
        keyword = self.record.retriever.bm25.search(query, top_k=pool) if terms else []
        vector = self.record.retriever.dense.search(query, top_k=pool) if terms else []
        merged = self.board["hits"] = self.record.retriever.search(query, top_k=8) if terms else []
        self.board["rankings"] = {k: [{"id": h.chunk.chunk_id, "title": self.record.meta[h.chunk.source]["title"], "heading": h.chunk.heading_path[-1] if h.chunk.heading_path else ""} for h in hits[:6]] for k, hits in (("keyword", keyword), ("vector", vector), ("merged", merged))}
        passages = len({h.chunk.chunk_id for h in keyword} | {h.chunk.chunk_id for h in vector})
        ready = f"{len(found)} answer{'s' * (len(found) != 1)} I've written" if found else ""
        return " and ".join(x for x in (ready, f"{passages} passage{'s' * (passages != 1)}" if passages else "") if x) or "nothing"

    def _answer(self) -> str:
        """My own answers first, then the proof of a skill, then a sentence that covers the question, then an honest no."""
        text, found, record = self.board["text"], self.board["found"], self.record
        parts: list[dict] = []
        missing: list[dict] = []
        typed = self.board["typed"]
        named = sorted((a for a in found if "called" in a), key=lambda a: (re.search(rf"\b(?:{a['called']})\b", text) or re.search("$", text)).start())[:3]
        if named:                                               # a project introduces itself, and the rest of the message still counts
            rest, first = record.questions.apart(text, named)
            besides = [a for a in record.questions.matching(rest) if a["apart"]]
            found = [*named, *besides] if first else [*besides, *named]
            asked = [k for k in SKILLS if k.group == "tech" and k.asked_in(rest)] if re.search(r"\b(?:use[ds]?|using|know|experience|familiar|worked|proficient|comfortable|skill\w*)\b", rest) else []
        else:
            covered = {label for a in found for label in a["skills"]}
            asked = [k for k in SKILLS if (k.asked_in(text) or k.asked_in(typed)) and k.label not in covered and k.label not in ("Shipping to production", "Machine learning")]
        company = next((r for r in ROLES if re.search(rf"\b{r}\b", text)), "")
        counted = re.search(r"\bhow (?:many|much)\b.{0,20}\b(?:years?|experience)\b|\byears of\b|\bhow long\b", text)
        if named:
            pass
        elif asked and (all(a["broad"] for a in found) or {a["id"] for a in found} <= {"rating", "years"}):
            # about a skill: "how many years of SQL", "did you use Python at Google"
            found = [a for a in found if a["id"] == "rating"] or ([record.questions.by_id["skill-years"]] if counted else [])
        elif found and not all(a["broad"] or a["id"] in ("tests", "scale", "design", "pipelines") for a in found):
            wide = ("tech", "domain") if re.search(r"\b(?:experience|background|exposure|worked|knowledge) (?:in|with|of)\b", text) else ("tech",)
            asked = [k for k in asked if k.group in wide] if len(found) > 1 or re.search(r"\b(?:and|also)\b|[.?!;] .", text) else []
        elif found:
            asked = []
        if len(found) == 1 and found[0]["id"] in ROLES and not re.search(r"\byour?\b", text):
            own = set(re.findall(r"[a-z]+", re.sub(r"\\[a-zA-Z]", " ", found[0]["when"]))) | {"detail", "details", "job", "role", "responsibilities", "team"}
            if any(w not in own for w in self.board["terms"]) and record.questions.chance(typed, text, found[0]["id"]) < Questions.LIKELY:
                found = []                                      # it names a company, but it is not about me
        for one in found[:8]:
            parts.append(record.answer(one["id"]))
        plain = re.match(r"^(?:(?:and|also|so|ok|okay|hi|hello|hey|great|thanks)[, ]+)*(?:do|did|have|are|can|could|is|any|were|would|got)\b", text) or re.search(r"\b(?:experience|familiar|proficient|knowledge|exposure|comfortable|skilled)\b", text)
        for skill in asked[:6]:
            name = (re.search(skill.asks, text, re.I) or re.search(skill.asks, typed, re.I))[0]
            same = re.search(re.escape(name), typed, re.I)
            name = same[0] if same else name
            proof = (record.named(name, company) or record.prove(skill, company) if company else None) or record.named(name)
            if not proof and PRODUCTS.fullmatch(name) and record.prove(skill):
                # asked for a product by name, such as Airflow: the kind of work is there, the product is not
                missing.append({"label": name, "closest": {"label": _soften(skill.label), **record.prove(skill)}})
                continue
            proof = proof or record.prove(skill)
            if not proof:
                near = record.prove(BY_LABEL[skill.closest]) if skill.closest else None
                missing.append({"label": name, **({"closest": {"label": _soften(skill.closest), **near}} if near else {})})
            elif proof:
                lead = {"work": "yes, at work.", "credential": "yes.", "project": "yes, in my own projects.", "listed": "it's on my resume."}[proof["status"]]
                if company and proof["source"] != company:
                    lead = f"not at {company.capitalize()}, as far as my record says. This is where I used it."
                if len(asked) > 1:
                    parts.append({**proof, "names": [skill.label if skill.label.lower() in name.lower() or not PRODUCTS.fullmatch(name) else name], "lead": lead})
                else:
                    parts.append({**proof, "lead": lead[:1].upper() + lead[1:] if plain else ""})
        reason = ""
        if not parts and not missing:
            # a word the record has never used means the question is about something else
            terms = self.board["terms"]
            strange = [w for w in terms if not self.record.uses(w)]
            telling = [w for w in terms if w not in VAGUE and w not in strange and self.record.spread(w) <= 6]
            result = ExtractiveAnswerer(max_sentences=3, min_coverage=.75 if strange or len(terms) < 3 else .5).answer(self.board["query"], self.board["hits"])
            if result.refused or not telling:
                reason = result.reason or "nothing in the record matches"
            else:
                by_id, terms = {h.chunk.chunk_id: h.chunk for h in self.board["hits"]}, set(tokenize(self.board["query"]))
                share = [len(terms & set(tokenize(c.quote))) / len(terms) for c in result.citations]
                parts = [record.cite(by_id[c.chunk_id], c.quote, record.tier(c.source)) for c, s in zip(result.citations, share) if s >= max(.5, .8 * share[0])][:2]
        unique: list[dict] = []
        for part in parts:
            same = next((u for u in unique if u["quote"] == part["quote"]), None)
            if not same:
                unique.append(part)
            elif same.get("names") and part.get("lead") == same["lead"]:        # one sentence can prove several skills
                same["names"] += part["names"]
        for part in unique:
            if "names" in part:
                part["lead"] = f"{_join(part.pop('names'))}: {part['lead']}"
        self.board["answer"] = {"refused": not unique and not missing, "reason": reason, "citations": unique, "missing": missing,
                                **({"about": self._about(), "near": record.questions.near(typed, text)} if not unique and not missing
                                   else {"near": record.questions.near(typed, text, 2, [a["id"] for a in found])} if self.board["guessed"] and found else {})}
        if not unique:
            return "Nothing on that" if not missing else f"No {_join([m['label'] for m in missing], 'or')} on my record"
        mine = sum(p["status"] == "answer" for p in unique)
        return " and ".join(x for x in (f"{mine} answer{'s' * (mine != 1)} of my own" if mine else "", f"{len(unique) - mine} quote{'s' * (len(unique) - mine != 1)}" if len(unique) > mine else "") if x)

    def _about(self) -> str:
        """What an unanswered question was about, in the visitor's own words, when that is easy to tell."""
        asked = _ABOUT.search(self.board["text"])
        if not asked:
            return ""
        thing = " ".join(asked[1].split()[:5]).strip(" .,;:!?\"'")
        same = re.search(re.escape(thing), self.board["typed"], re.I)
        return (same[0] if same else thing) if thing and not re.fullmatch(r"(?:it|that|this|them|these|those|things?)", thing) else ""


_ABOUT = re.compile(
    r"\b(?:do you (?:know|use|have (?:any |some )?(?:experience|knowledge|exposure|background) (?:with|in|of|on|using|to)|work with|understand)|have you (?:ever |also )?(?:used|worked (?:with|on|in)|done|tried|touched|coded in)|"
    r"(?:experience|experienced|familiar|proficient|comfortable|skilled|expert|exposure|knowledge|good) (?:with|in|of|to|using|on|at))\s+(?:any |the |a |an )?([^?,;]+)")


def _join(items: list[str], word: str = "and") -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + f" {word} " + items[-1]


_KEEP = re.compile(r"^(?:[A-Z]{2,}|Python|Java|Claude|Kubernetes|Docker|Google|Azure|Django|Redis|Postgre|MySQL|Power|Tableau|Terraform|"
                   r"Kafka|Spark|Flink|Snowflake|Databricks|TypeScript|PyTorch|TensorFlow|LangChain|NoSQL|GraphQL|Elasticsearch|"
                   r"OpenAI|Pub/Sub|MLOps|Rust|Scala|Go$|R$|C\+\+|A/B|PhD|Model Context)")


def _soften(label: str) -> str:
    return label if _KEEP.match(label) else label[:1].lower() + label[1:]
