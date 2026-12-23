"""Host Python with the site instead of loading it from a CDN.

    python tools/python_runtime.py                   # download the release files
    python tools/python_runtime.py /path/to/pyodide  # or read an unpacked release

By default the browser fetches Python from jsdelivr.net. Some hosts only let a
page load its own files, and some teams prefer it that way. Run this once, and
build.py puts the result in dist/python/ and points the page at it.

Every release file is checked against a known checksum. The library is written
as plain source (library.json, pydantic.json) and the compiled parts as .wasm,
so the folder holds no archives and anyone can read what will run.
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

VERSION = "0.29.5"
CDN = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"
HERE = Path(__file__).resolve().parent
TARGET = HERE.parent / "web" / "python"
RELEASE = {
    "pyodide.js": "7f832a350240263d9946a9c3c877f7bcdab6c37d6dc65f72cd3be5905dca62dd",
    "pyodide.asm.js": "356c42f69e1695397e9d8670bd3c2e678248cde76e18bdae1731e848537b47d7",
    "pyodide.asm.wasm": "54309a5a2cfd757b1f0fdbc9093c92503f7b341500110329d932487183912718",
    "python_stdlib.zip": "831fd1e535084b972f87c6a35275de3d236efd5166f5e77ce89497710635e73c",
    "pyodide-lock.json": "14d2c2dba101277999e17135e653d8f15389ad1437f53eae213bf0c3cdff723d",
}
PACKAGES = ("sqlite3", "pydantic", "pydantic-core", "annotated-types", "typing-extensions", "typing-inspection")
NOTICE = f"""This folder lets the page run Python in the browser.

pyodide.js, pyodide.asm.js and pyodide.asm.wasm are Pyodide {VERSION}, unmodified, under the
Mozilla Public License 2.0 (https://www.mozilla.org/MPL/2.0/). Their source is at
https://github.com/pyodide/pyodide/tree/{VERSION}.

library.json holds the source of the Python 3.13 standard library modules this site imports,
under the Python Software Foundation License below. _sqlite3.wasm is Python's sqlite3 module
with SQLite, which is in the public domain. pydantic.json and _pydantic_core.wasm hold the
packages listed below. Files are unmodified apart from being collected into JSON.
"""


def fetch(name: str, sha256: str, folder: Path | None) -> bytes:
    if folder:
        data = (folder / name).read_bytes()
    else:
        with urllib.request.urlopen(CDN + name, timeout=120) as reply:
            data = reply.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        sys.exit(f"{name} does not match its checksum, so nothing was written")
    return data


def wanted() -> dict[str, list[str]]:
    lists: dict[str, list[str]] = {}
    for line in (HERE / "python_files.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            current = lists.setdefault(line.strip("[]"), [])
        elif line and not line.startswith("#"):
            current.append(line)
    return lists


def main(folder: Path | None) -> None:
    release = {name: fetch(name, sha256, folder) for name, sha256 in RELEASE.items()}
    lock = json.loads(release["pyodide-lock.json"])
    archives = [zipfile.ZipFile(io.BytesIO(release["python_stdlib.zip"]))]
    for package in PACKAGES:
        entry = lock["packages"][package]
        archives.append(zipfile.ZipFile(io.BytesIO(fetch(entry["file_name"], entry["sha256"], folder))))

    files = {name: archive for archive in archives for name in archive.namelist()}
    text = lambda name: files[name].read(name).decode("utf-8")
    out = {name: release[name] for name in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm")}
    for group, names in wanted().items():
        out[f"{group}.json"] = json.dumps({name: text(name) for name in names}, ensure_ascii=False, indent=0).encode()
    for name in files:
        if name.endswith(".so"):
            out["_sqlite3.wasm" if "sqlite3" in name else "_pydantic_core.wasm"] = files[name].read(name)
    out["about.json"] = json.dumps({"lock": {"info": lock["info"], "packages": {}}}, indent=1).encode()
    licences = [f"\n\n{'=' * 78}\n{name.split('/')[0].removesuffix('.dist-info')}\n{'=' * 78}\n\n{text(name).strip()}"
                for name in files if name.rsplit("/", 1)[-1].upper().startswith(("LICENSE", "LICENCE")) and ".dist-info/" in name]
    out["NOTICE.txt"] = (NOTICE + "".join(licences) + "\n").encode()

    TARGET.mkdir(parents=True, exist_ok=True)
    for name, data in out.items():
        (TARGET / name).write_bytes(data)
        print(f"{len(data) / 1024:8,.0f} KB  {name}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
