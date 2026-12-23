"""The one Python entry point the page (and the server) calls."""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable

import boot
import bench
from navigator import Navigator

_nav: Navigator | None = None


def start(documents_json: str, on_event: Callable[[str], None] | None = None) -> str:
    """Index the record and get the agent ready. Returns a small status report."""
    global _nav
    listener = (lambda event: on_event(json.dumps(event))) if on_event else (lambda event: None)
    _nav = Navigator(json.loads(documents_json), listener=listener)
    return json.dumps({**boot.about(), "passages": len(_nav.record.chunks)})


async def call(name: str, args_json: str = "{}") -> str:
    """Run one named action with JSON in and JSON out."""
    if _nav is None:
        raise RuntimeError("call start() first")
    actions: dict[str, Callable] = {"match": _nav.match, "ask": _nav.ask, "decide": _nav.decide, **bench.BENCHES}
    if name not in actions:
        raise KeyError(f"unknown action {name!r}")
    result = actions[name](**json.loads(args_json))
    if inspect.isawaitable(result):
        result = await result
    return json.dumps(result)
