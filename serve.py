"""Serve the site, and the same agent over HTTP.

    pip install -r requirements.txt
    python build.py && python serve.py        # http://localhost:8000

The page never needs this API: it runs the agent in the browser. It is here so
the agent can also be called from a script, a Slack bot or an applicant tracker.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "runtime"))

import boot  # noqa: E402
from navigator import Navigator  # noqa: E402

from portfolio.corpus import documents  # noqa: E402

app = FastAPI(title="Shashank Narayandas", description="Ask about his work, or match a job post against his record.")
RECORD = documents()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1200)


class Posting(BaseModel):
    posting: str = Field(min_length=1, max_length=20_000)


def navigate(action: str, **args) -> dict:
    """A fresh agent and a fresh database per request, so visitors never share state."""
    with tempfile.TemporaryDirectory() as folder:
        return getattr(Navigator(RECORD, db_path=str(Path(folder) / "run.db")), action)(**args)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "documents": len(RECORD), **boot.about()}


@app.post("/api/ask")
def ask(body: Question) -> dict:
    run = navigate("ask", question=body.question)
    return {"answer": run["answer"], "quotes_checked": run["checked"]}


@app.post("/api/match")
def match(body: Posting) -> dict:
    """Returns the evidence and a drafted note. It never sends anything."""
    run = navigate("match", posting=body.posting)
    return {"title": run["reading"]["title"], "results": run["results"], "ask_a_person": run["reading"]["people"],
            "quotes_checked": run["checked"], "note": run["note"], "status": run["status"]}


app.mount("/", StaticFiles(directory=HERE / "dist", html=True), name="site")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")))
