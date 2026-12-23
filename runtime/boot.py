"""Start-up for the Python that runs in the visitor's browser.

The same files run on the server (see serve.py) and in the tests. Two things
differ in a browser, and both are handled here instead of in the packages:

  * WebAssembly Python cannot start threads, so tools run in line. The
    orchestrator's timeout still exists but cannot interrupt a tool.
  * The gateway's HTTP adapters need httpx, which this page never uses, so that
    one subpackage is loaded without them.
"""

from __future__ import annotations

import sys
import types
from concurrent.futures import Future
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for path in (str(ROOT / "packages"), str(ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

IN_BROWSER = sys.platform == "emscripten"


class InlineExecutor:
    """Stands in for ThreadPoolExecutor where threads do not exist."""

    def __init__(self, *args, **kwargs) -> None: ...

    def submit(self, fn, /, *args, **kwargs) -> Future:
        future: Future = Future()
        try:
            future.set_result(fn(*args, **kwargs))
        except BaseException as exc:  # handed back exactly as a thread pool would
            future.set_exception(exc)
        return future

    def shutdown(self, *args, **kwargs) -> None: ...


if IN_BROWSER:
    import agent_orchestration.tools as _tools

    _tools.ThreadPoolExecutor = InlineExecutor

if "llm_gateway.providers" not in sys.modules:
    _stub = types.ModuleType("llm_gateway.providers")
    _stub.__path__ = [str(ROOT / "packages" / "llm_gateway" / "providers")]
    sys.modules["llm_gateway.providers"] = _stub


def about() -> dict:
    return {"python": sys.version.split()[0], "browser": IN_BROWSER}
