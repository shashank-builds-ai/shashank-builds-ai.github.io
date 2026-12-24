"""Build the site.

    python build.py                  # writes dist/
    python build.py --url https://…  # adds absolute links for social previews

No dependencies. Python renders every section, bundles the packages that run in
the visitor's browser, and checks the palette before writing a single file.
"""

from __future__ import annotations

import argparse
import inspect
import io
import json
import keyword
import re
import shutil
import sys
import tokenize
from pathlib import Path

from portfolio import sections, tokens
from portfolio.answers import ANSWERS, TOPICS
from portfolio.content import GITHUB, GROUPS, JOBS, LINKEDIN, NAME, PROJECTS, SKILLS
from portfolio.corpus import documents
from portfolio.markup import Markup, h, join, raw
from portfolio.recordings import QUESTIONS, asked
from portfolio.sections import SIGNALS

HERE = Path(__file__).resolve().parent
DATA, WEB, RUNTIME, DIST = HERE / "data", HERE / "web", HERE / "runtime", HERE / "dist"
PYTHON = WEB / "python"                      # filled by tools/python_runtime.py, optional
CDN = {"base": "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/", "own": False, "bytes": 11754517}      # bytes fetched before Python is ready
FILM = ("engine", "kit3", "type", "laptop", "store", "sorter", "dock", "rack", "plan", "car", "road", "marbles", "hall", "cube", "show")
SCRIPTS = ("vendor/three.js", "data/site.js", "js/kit.js", *(f"js/{name}.js" for name in FILM[:3]), "models/laptop.js", *(f"js/{name}.js" for name in FILM[3:]),
           "js/chart.js", "js/work.js", "js/incident.js", "js/skills.js", "js/py.js", "js/agent.js", "js/boards-ai.js", "js/boards-ops.js", "js/lab.js", "data/projects.js", "js/projects.js", "js/page.js")


# --------------------------------------------------------------------------
# checks that run before anything is written
# --------------------------------------------------------------------------
def check_palette() -> None:
    for s in tokens.SURFACES.values():
        for what in ("ink", "soft", "go", "info", "wait", "stop"):
            for ground in ("bg", "panel", "raised"):
                ratio = tokens.contrast(getattr(s, what), getattr(s, ground))
                if ratio < 4.5:
                    sys.exit(f"{s.name}: {what} on {ground} is {ratio:.2f}:1, needs 4.5:1")


# --------------------------------------------------------------------------
# data the page needs
# --------------------------------------------------------------------------
def proof() -> dict[str, list[dict]]:
    """For every skill on the page, the sentences that back it up."""
    sys.path.insert(0, str(RUNTIME))
    import boot  # noqa: F401
    from lexicon import BY_LABEL, Skill
    from navigator import Record
    from rag_hybrid.answering import split_sentences

    known = {"Agents": "Agents", "RAG": "Retrieval-augmented generation", "NLP": "Natural language processing", "Large language models": "Large language models",
             "Claude": "Claude or Anthropic", "Streaming": "Streaming", "Kubernetes": "Kubernetes", "SQL": "SQL", "Azure": "Azure", "Data contracts": "Schema and data contracts"}
    special = {
        "Predictive analytics": r"predictive analytics|predicts", "Time series": r"time series", "GNSS and geospatial data": r"GNSS|geospatial", "Data pipelines": r"pipeline",
        "GCP Pub/Sub": r"Pub/Sub", "Flume": r"Flume", "ETL/ELT": r"\bETL\b", "Data modeling": r"data modeling", "Schema evolution": r"schema evolution|schema change|Liquibase",
        "Orchestration": r"orchestrat", "R": r"\band R\b", "GCP": r"\bGCP\b|Google Cloud", "AWS": r"\bAWS\b", "CI/CD": r"CI/CD", "Feature engineering": r"feature engineering|per-trace features",
        "Java": r"\bJava\b", "KQL": r"\bKQL\b", "Python": r"\bPython\b", "SQL Server": r"SQL Server", "Claude": r"\bClaude\b|Anthropic",
    }
    record, out = Record(documents()), {}
    rank = {"work": 0, "credential": 1, "project": 2, "listed": 3}
    order = {f"#{job}": i for i, job in enumerate(JOBS)}                 # jobs in the resume's order
    for _, names in SKILLS:
        for name in names:
            pattern = re.compile(special.get(name) or (BY_LABEL[known[name]].proof_re.pattern if name in known else re.escape(name)), re.I)
            quotes, sources = [], set()
            for chunk in record.chunks:
                tier = record.tier(chunk.source)
                if tier == "credential" and name not in ("Claude", "Power BI", "Predictive analytics"):
                    continue
                for sentence in split_sentences(chunk.text):
                    if pattern.search(sentence) and (chunk.source, tier) not in sources:
                        sources.add((chunk.source, tier))
                        quotes.append(record.cite(chunk, sentence, tier))
                        break
            quotes.sort(key=lambda q: (rank[q["status"]], order.get(q["href"], 9)))
            strong = [q for q in quotes if q["status"] != "listed"]
            out[name] = [{k: q[k] for k in ("status", "quote", "title", "href")} for q in (strong or quotes)[:4]]
            if not out[name]:
                sys.exit(f"no proof found for the skill {name!r}")
    return out


def runtime_files() -> dict[str, str]:
    """Every Python file the browser loads, as text."""
    return {str(p.relative_to(RUNTIME)): p.read_text(encoding="utf-8") for p in sorted(RUNTIME.rglob("*.py")) if "__pycache__" not in p.parts}


def python_source() -> dict:
    """Where the browser gets Python: the site's own folder if there is one, otherwise the CDN."""
    table = (RUNTIME / "meaning.bin").stat().st_size
    if not (PYTHON / "about.json").is_file():
        return {**CDN, "bytes": CDN["bytes"] + table}
    size = table + sum((PYTHON / name).stat().st_size for name in ("pyodide.asm.wasm", "library.json", "_sqlite3.wasm"))
    return {"base": "python/", "own": True, "bytes": size, **json.loads((PYTHON / "about.json").read_text(encoding="utf-8"))}


def script_json(value) -> str:
    """JSON that is also safe inside a script."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("\u2028", "\\u2028")


def recorded() -> dict:
    """What each repository's own code answered, from tools/record_projects.py."""
    runs = json.loads((DATA / "projects.json").read_text(encoding="utf-8"))
    missing = [p.repo for p in PROJECTS if p.repo not in runs]
    if missing:
        sys.exit(f"no recording for {', '.join(missing)}: run tools/record_projects.py")
    return runs


def site_data() -> dict:
    read = lambda name: json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
    detector = {k: v for k, v in read("detector").items() if k != "probe"}
    telemetry = {k: v for k, v in read("telemetry").items() if k != "expected"}
    return {
        "signals": {k: str(v) for k, v in SIGNALS.items()}, "detector": detector, "telemetry": telemetry, "recordings": {**read("recordings"), "questions": QUESTIONS, "asks": asked()},
        "answered": [[topic, [a.ask for a in ANSWERS if a.topic == topic]] for topic in TOPICS],
        "groups": GROUPS, "projects": [{"repo": p.repo, "name": p.name, "group": p.group, "problem": p.problem, "does": p.does, "result": p.result, "basis": p.basis, "tests": p.tests,
                                        "notes": p.notes, "url": p.url, "bench": p.bench if p.bench != "agent" else ""} for p in PROJECTS],
        "proof": proof(), "documents": documents(), "runtime": runtime_files(), "python": python_source(),
    }


# --------------------------------------------------------------------------
# X-ray: each section carries the function that rendered it
# --------------------------------------------------------------------------
def highlight(source: str) -> Markup:
    """Python source as HTML, coloured with Python's own tokenizer."""
    lines, out, row, col = source.splitlines(keepends=True), [], 1, 0

    def upto(r: int, c: int) -> str:
        nonlocal row, col
        text = ""
        while row < r:
            text += lines[row - 1][col:]
            row, col = row + 1, 0
        text += lines[row - 1][col:c] if row <= len(lines) else ""
        col = c
        return text

    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        out.append(upto(*tok.start))
        text = upto(*tok.end)
        kind = ("k" if tok.type == tokenize.NAME and keyword.iskeyword(tok.string) else "c" if tok.type == tokenize.COMMENT
                else "s" if tok.type in (tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", -1)) else "n" if tok.type == tokenize.NUMBER else "")
        out.append(h.span(text, cls=f"tk-{kind}") if kind else text)
    return join(*out)


def source_of(render, html: str) -> Markup:
    """The function that wrote a section, kept in a <template> until Inspect asks for it."""
    source, name = inspect.getsource(render), re.search(r'id="([\w-]+)"', html[html.index("<section"):]).group(1)
    return h.template(h.p(h.b(f"sections.{render.__name__}()"), f"{len(source.splitlines())} lines of Python wrote {len(html.encode()):,} bytes of HTML."), h.pre(highlight(source), tabindex="0"), data_source=name)


# --------------------------------------------------------------------------
# the page
# --------------------------------------------------------------------------
ABOUT = (f"Portfolio of {NAME}, an AI/ML engineer in New York. Open the laptop and walk through live 3D scenes of his work at Walmart, Google and "
         "Microsoft, dashboards for 26 open-source projects, and an agent that checks a job post against his record in his own Python.")


def page(url: str = "") -> str:
    person = {"@context": "https://schema.org", "@type": "Person", "name": NAME, "jobTitle": "AI/ML Engineer", "sameAs": [LINKEDIN, GITHUB],
              "address": {"@type": "PostalAddress", "addressLocality": "New York", "addressRegion": "NY"}}
    head = h.head(
        h.meta(charset="utf-8"), h.title(NAME),
        None if url else h.meta(name="claude:search", content="A cinematic personal portfolio. A closed laptop opens to a name; page by page, live 3D scenes of the work slide in: a store aisle, a parcel sorter, a "
               "loading bay, a night highway and a server hall. Skills are an exploding puzzle cube, projects are small dashboards, and an agent checks a pasted job post against the record. "
               "Also a resume, CV or personal website for an AI and machine learning engineer."),
        h.meta(name="viewport", content="width=device-width, initial-scale=1"), h.meta(name="description", content=ABOUT), h.meta(name="theme-color", content="#000000"),
        h.meta(property="og:title", content=f"{NAME}, AI/ML engineer"), h.meta(property="og:description", content=ABOUT), h.meta(property="og:type", content="website"),
        [h.link(rel="canonical", href=url), h.meta(property="og:url", content=url), h.meta(property="og:image", content=url.rstrip("/") + "/img/cover.jpg"),
         h.meta(property="og:image:width", content="1200"), h.meta(property="og:image:height", content="630"), h.meta(name="twitter:card", content="summary_large_image")] if url else None,
        h.link(rel="icon", href="data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7'/%3E%3Cpath d='M8 8.5h16v11H8zM4.5 23h23' fill='none' stroke='%23fff' stroke-width='2' stroke-linejoin='round' stroke-linecap='round'/%3E%3C/svg%3E"),
        h.style(raw("\n" + tokens.css() + "\n")), h.link(rel="stylesheet", href="css/site.css"),
        # inline, so nothing waits for it
        h.script(raw("\n" + (WEB / "js" / "early.js").read_text(encoding="utf-8"))),
        h.script(raw(json.dumps(person)), type_="application/ld+json"),
    )
    parts = [render() for render in sections.ORDER]
    body = h.body(
        h.a("Skip to the work", href="#walmart", cls="vh"),
        h.canvas(id="film", aria_hidden="true"),
        sections.bar(), h.main(parts), sections.footer(),
        h.div(id="tip", cls="tip", role="status", hidden=True), h.dialog(id="drawer", cls="drawer night", aria_label="How this section is built"),
        h.dialog(id="project", cls="project night", aria_label="Project"),
        [source_of(render, html) for render, html in zip(sections.ORDER, parts)],
        [h.script("", src=src, defer=True) for src in SCRIPTS],
    )
    return "<!DOCTYPE html>\n" + h.html(head, body, lang="en") + "\n"


def build(url: str = "") -> dict:
    check_palette()
    DIST.mkdir(exist_ok=True)
    for folder in ("css", "js", "fonts", "img", "models", "vendor") + (("python",) if python_source()["own"] else ()):
        shutil.copytree(WEB / folder, DIST / folder, dirs_exist_ok=True)
    (DIST / "data").mkdir(exist_ok=True)
    payload = script_json(site_data())
    for name in ("meaning.bin", "meaning.LICENSE.txt"):
        shutil.copy2(RUNTIME / name, DIST / "data" / name)
    (DIST / "data" / "site.js").write_text(f"window.SITE={payload};\n", encoding="utf-8")
    (DIST / "data" / "projects.js").write_text(f"window.PROJECTS={script_json(recorded())};\n", encoding="utf-8")
    html = page(url)
    (DIST / "index.html").write_text(html, encoding="utf-8")
    return {"html": len(html.encode()), "data": len(payload.encode()), "files": sum(1 for p in DIST.rglob("*") if p.is_file())}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--url", default="", help="where the site will live")
    result = build(args.parse_args().url)
    print(f"dist/ is ready: {result['files']} files, {result['html'] / 1024:.0f} KB of HTML, {result['data'] / 1024:.0f} KB of data and Python")
