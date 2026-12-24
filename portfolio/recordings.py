"""Record one real run of every live demo.

    python -m portfolio.recordings

The page plays these back until Python has started in the visitor's browser, and
keeps them if it cannot. They come from the same runtime/ code the browser runs,
and the page always says which one is on screen.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "runtime"))

from .answers import ANSWERS  # noqa: E402
from .corpus import documents  # noqa: E402

SAMPLE_POST = """Forward Deployed Engineer, AI

We put AI systems to work inside large companies. You sit with customers, find the problem worth solving, and ship the answer to production.

What you'll do
- Build LLM agents and RAG systems with human-in-the-loop controls
- Design data pipelines and streaming integrations on GCP or AWS
- Own quality: evals, monitoring and automated tests
- Work directly with customers and their stakeholders

What you'll bring
- 4+ years in software, data or machine learning engineering
- Strong Python and SQL
- Vector databases, MCP and fine-tuning
- Kubernetes, Docker, CI/CD and Terraform
- Kafka or Pub/Sub
- PyTorch is a plus
- Bachelor's degree or higher
- Hybrid role in New York, with some travel"""

STREAMING = "Where have you used streaming?"
QUESTIONS = (                    # the first ones on the page; the rest are in the list below them
    "Tell me about yourself",
    "Do you need visa sponsorship?",
    "When could you start?",
    "What are your salary expectations?",
    "Would you relocate?",
    "Have you worked with LLMs?",
    "Do you know Kafka?",
)


async def _gateway_story(bench) -> list[dict]:
    """A provider goes down, traffic moves, the breaker opens, then it recovers."""
    script = [("reset", {})] + [("send", {})] * 4 + [("close", {"lane": "primary"})] + [("send", {})] * 5
    script += [("open", {"lane": "primary"}), ("wait", {"seconds": 14})] + [("send", {})] * 4
    return [{"action": action, **args, "result": await bench.gateway(action, **args)} for action, args in script]


def asked() -> dict:
    """The agent's answer to every question the page lists. Quick enough to run on every build, so the numbers in them are never old."""
    import boot  # noqa: F401
    from navigator import Navigator

    def short(event: dict) -> dict:                 # only what the page prints
        detail = {k: v for k, v in event["detail"].items() if k in ("step", "output", "goal", "note", "error")}
        steps = event["detail"].get("steps")
        if steps:
            detail["steps"] = [{"id": s["id"]} for s in steps] if isinstance(steps, list) else steps
        return {"kind": event["kind"], "ms": event["ms"], "detail": detail}

    nav, out = Navigator(documents(), db_path="/tmp/portfolio-asked.db"), {}
    for question in dict.fromkeys((*QUESTIONS, *(a.ask for a in ANSWERS if a.topic))):
        run = nav.ask(question)
        cite = lambda q: {k: q[k] for k in ("lead", "quote", "title", "href", "email", "label") if q.get(k)}
        answer = {"refused": run["answer"]["refused"], "citations": [cite(c) for c in run["answer"]["citations"]],
                  "missing": [{"label": m["label"], **({"closest": cite(m["closest"])} if "closest" in m else {})} for m in run["answer"]["missing"]]}
        out[question] = {"steps": [{k: s[k] for k in ("id", "status", "output")} for s in run["steps"]], "trail": [short(e) for e in run["trail"]], "answer": answer}
    return out


def record() -> dict:
    import boot  # noqa: F401
    import bench
    from navigator import Navigator

    nav = Navigator(documents(), db_path="/tmp/portfolio-recording.db")
    match = nav.match(SAMPLE_POST)
    sent = nav.decide(match["run_id"], "approve")
    out = {
        "sample_post": SAMPLE_POST,
        "ranked": {"question": STREAMING, **{k: v for k, v in nav.ask(STREAMING).items() if k in ("rankings", "answer", "checked")}},      # for the RAG project's card and demo
        "match": match, "approved": {k: sent[k] for k in ("status", "steps", "trail", "mailto", "note")},
        "hnsw_build": bench.hnsw_build(),
        "hnsw_search": [bench.hnsw_search(x, y) for x, y in ((.66, .34), (.30, .62), (.82, .78), (.16, .22))],
        "gateway": asyncio.run(_gateway_story(bench)),
        "dispatch": [bench.dispatch(seed) for seed in (7, 3, 19)],
        "drift": [bench.drift(shift, spread) for shift, spread in ((0, 1), (.4, 1), (1, 1), (0, 1.6))],
        "floorplan": bench.floorplan(),
    }
    return out


if __name__ == "__main__":
    data = record()
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    (HERE / "data" / "recordings.json").write_text(text + "\n")
    print(f"recorded {len(text) / 1024:.0f} KB")
    print({k: round(len(json.dumps(v)) / 1024, 1) for k, v in data.items()})
    print([(d["seed"], d["before"]["on_time"], d["after"]["on_time"], d["before"]["late_min"], d["after"]["late_min"]) for d in data["dispatch"]])
    print([(s["recall"], s["compared"]) for s in data["hnsw_search"]])
    for q, a in asked().items():
        print(q, "->", [c["quote"][:70] for c in a["answer"]["citations"]] or a["answer"]["missing"] and a["answer"]["missing"][0]["label"])
