"""Look at every public project on GitHub, run its tests, and write down what is true today.

    python tools/refresh.py                          # copy each repository, test it, update data/
    python tools/refresh.py --repos ~/code --here    # use the copies and the Python already on this computer

GitHub runs this once a week and publishes the site again (.github/workflows/site.yml). It writes

  data/github.json      for each project: the tests that pass, the commit they ran on, the day it last
                        changed, and one line about it from the repository itself
  data/projects.json    the recordings behind the dashboards, for projects whose code has changed

A project whose tests cannot run, or whose new recording does not agree with what the page says, keeps
what it had, and the summary says so. Nothing here changes the words on the page.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from portfolio.content import PROJECTS  # noqa: E402

OUT, RECORDINGS = HERE / "data" / "github.json", HERE / "data" / "projects.json"
ACCOUNT = "shashank-builds-ai"
NOT_PROJECTS = {ACCOUNT, f"{ACCOUNT}.github.io", "interactive-projects-website"}
FEWEST = 5                       # a repository with fewer passing tests than this is not listed
PATIENCE = 600                   # seconds for one project's tests


def run(*command, **how) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in command], capture_output=True, text=True, **how)


# ------------------------------------------------------------------ what is on GitHub
def public() -> list[str]:
    """The account's own public repositories."""
    token, names, page = os.environ.get("GITHUB_TOKEN"), [], 1
    while True:
        ask = urllib.request.Request(f"https://api.github.com/users/{ACCOUNT}/repos?type=owner&per_page=100&page={page}",
                                     headers={"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})})
        with urllib.request.urlopen(ask, timeout=60) as reply:
            part = json.load(reply)
        names += [r["name"] for r in part if not (r["fork"] or r["archived"] or r["private"])]
        if len(part) < 100:
            return names
        page += 1


def copy(names: list[str], into: Path) -> None:
    for name in names:
        got = run("git", "clone", "--quiet", "--depth", 1, f"https://github.com/{ACCOUNT}/{name}", into / name, timeout=300)
        if got.returncode:
            sys.exit(f"could not copy {name}: {got.stderr.strip()[-300:]}")


# ------------------------------------------------------------------ one project
def setup(root: Path, where: Path) -> Path:
    """A clean Python with what this project asks for."""
    made = run(sys.executable, "-m", "venv", where, timeout=300)
    if made.returncode:
        raise RuntimeError(made.stderr[-300:])
    needs, python = ["pytest"], where / "bin" / "python"
    for name in ("requirements.txt", "requirements-dev.txt"):
        if (root / name).is_file():
            needs += ["-r", root / name]
    if (root / "pyproject.toml").is_file():
        extras = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8")).get("project", {}).get("optional-dependencies", {})
        needs += ["-e", f"{root}[{','.join(extras)}]" if extras else root]
    got = run(python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *needs, timeout=900)
    if got.returncode:
        raise RuntimeError(got.stderr.strip()[-300:])
    return python


def test(root: Path, python: Path) -> tuple[int, int]:
    """How many tests pass, and how many do not."""
    with tempfile.TemporaryDirectory() as box:
        report = Path(box) / "report.xml"
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(["src", "."]), PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg")
        env.pop("GITHUB_TOKEN", None)
        done = run(python, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}", "tests", cwd=root, env=env, timeout=PATIENCE)
        if not report.is_file():
            raise RuntimeError((done.stdout + done.stderr).strip()[-300:])
        found = ET.parse(report).getroot()
        suite = (found if found.tag == "testsuite" else found.find("testsuite")).attrib
    total, failed, broken, skipped = (int(suite[k]) for k in ("tests", "failures", "errors", "skipped"))
    if broken:
        raise RuntimeError(f"{broken} test files could not be loaded")
    return total - failed - skipped, failed


def about(root: Path) -> str:
    """One plain line from the project's own description."""
    text = ""
    if (root / "pyproject.toml").is_file():
        text = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8")).get("project", {}).get("description", "")
    if not text and (root / "README.md").is_file():
        body = [p for p in re.split(r"\n\s*\n", (root / "README.md").read_text(encoding="utf-8")) if re.match(r"[A-Za-z]", p.strip())]
        text = " ".join(body[0].split()) if body else ""
    text = re.sub(r"[*`_]|\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(text.split()))
    if len(text) > 130:                                     # stop at the last natural pause that fits
        text = re.split(r"[.:;,(]\s*(?=[^.:;,(]*$)", text[:130])[0].strip()
        if text.count("(") > text.count(")"):
            text = text[:text.rindex("(")].strip()
    return (text if text[-1] in ".!?" else f"{text}.") if text else "Python project with tests."


def claims(root: Path, headline: str) -> list[str]:
    """Which numbers of the page's headline for this project its README still gives."""
    text = (root / "README.md").read_text(encoding="utf-8").replace(",", "") if (root / "README.md").is_file() else ""
    given = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}
    near = lambda x: any(abs(x - g * by) <= .0051 * max(1, abs(x)) for g in given for by in (1, 100, .01, 1e-6))
    return [n for n in re.findall(r"\d[\d,]*(?:\.\d+)?", headline) if near(float(n.replace(",", "")))]


def look(root: Path, python: Path, headline: str = "") -> dict:
    passed, failed = test(root, python)
    said = run("git", "-C", root, "log", "-1", "--format=%H %cs").stdout.split()
    return {"tests": passed, "failed": failed, "commit": said[0][:10], "updated": said[1], "about": about(root), "claims": claims(root, headline)}


# ------------------------------------------------------------------ the dashboards
def record(name: str, repos: Path, python: Path) -> str:
    """Record one dashboard again. It is kept only if the site still passes its own tests."""
    before = RECORDINGS.read_bytes()
    try:
        got = run(python, HERE / "tools" / "record_projects.py", "--repos", repos, "--only", name, timeout=1800)
        if RECORDINGS.read_bytes() == before:
            return "" if not got.returncode and "failed" not in got.stdout else "could not be recorded"
        if run(sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_facts.py", "tests/test_page.py", "tests/test_benches.py", cwd=HERE, timeout=900).returncode == 0:
            return "recorded again"
    except subprocess.TimeoutExpired:
        pass
    RECORDINGS.write_bytes(before)
    return "kept its old recording, because the new one disagrees with the page"


def recorders() -> dict[str, str]:
    """Which recorder belongs to which repository."""
    text = (HERE / "tools" / "record_projects.py").read_text(encoding="utf-8")
    return {repo: name for repo, name in re.findall(r'@records\("([\w-]+)"\)\ndef (\w+)', text)}


# ------------------------------------------------------------------ all of it
def main() -> None:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--repos", type=Path, help="a folder that already holds the repositories")
    args.add_argument("--here", action="store_true", help="use this Python for every project, instead of a clean one each")
    args.add_argument("--no-recordings", action="store_true", help="leave the dashboards alone")
    o = args.parse_args()
    was = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"projects": {}}
    box = Path(tempfile.mkdtemp(prefix="refresh-"))
    repos = (o.repos or box / "repos").resolve()
    if not o.repos:
        copy([n for n in public() if n not in NOT_PROJECTS], repos)
    now, notes, records, headlines = {}, [], recorders(), {p.repo: p.result for p in PROJECTS}
    for root in sorted(p for p in repos.iterdir() if (p / "tests").is_dir() and p.name not in NOT_PROJECTS):
        name, old, python = root.name, was["projects"].get(root.name), Path(sys.executable)
        try:
            if not o.here:
                python = setup(root, box / "env" / name)
            seen = look(root, python, headlines.get(name, ""))
        except (RuntimeError, subprocess.TimeoutExpired) as why:
            seen = None
            notes.append(f"{name}: its tests could not run, so it {'keeps the numbers it had' if old else 'is not listed yet'} ({' '.join(str(why).split())[-200:]})")
        if seen and seen["tests"] < FEWEST and not old:
            continue
        gone = [n for n in (old or {}).get("claims", []) if seen and n not in seen["claims"]]
        if gone:
            notes.append(f"{name}: the page says {' and '.join(gone)}, and its README no longer does. The words need a look")
        if seen and seen["failed"]:
            notes.append(f"{name}: {seen['failed']} tests fail. Only the ones that pass are counted")
        entry = seen or old
        if not entry:
            continue
        entry = {**entry, "recorded": (old or {}).get("recorded", "")}
        if seen and name in records and not o.no_recordings and seen["commit"] != entry["recorded"]:
            did = record(records[name], repos, python)
            if did:
                notes.append(f"{name}: dashboard {did}")
            entry["recorded"] = seen["commit"]
        now[name] = entry
        print(f"{name:42} {entry['tests']:5}  {entry["commit"]}  {entry['updated']}", flush=True)
        shutil.rmtree(box / "env" / name, ignore_errors=True)
    for name in sorted(set(was["projects"]) - set(now)):
        if name in headlines or o.repos:                    # one with a dashboard stays, and so does everything when only a folder was read
            now[name] = was["projects"][name]
            notes.append(f"{name}: it is not public on GitHub any more, or has lost its tests. The page still shows it" if not o.repos else f"{name}: not in the folder, so it keeps the numbers it had")
        else:
            notes.append(f"{name}: it is not public on GitHub any more, or has lost its tests, so it left the list")
    before, after = (sum(p["tests"] for p in d.values()) for d in (was["projects"], now))
    if before and after < .8 * before:
        sys.exit(f"only {after} tests pass, down from {before}. That looks like a fault in this run, so nothing was written")
    OUT.write_text(json.dumps({"checked": f"{datetime.now(ZoneInfo("America/New_York")):%Y-%m-%d}", "projects": dict(sorted(now.items()))}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    new = sorted(set(now) - set(was["projects"])) if was["projects"] else []
    summary = [f"{len(now)} projects, {after:,} passing tests (was {before:,})", *(f"new: {n}. The page lists it in its own words; WORDS in portfolio/content.py can give it better ones" for n in new), *notes]
    print("\n".join(["", *summary]))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as page:
            page.write("\n".join(["### This week's look at GitHub", "", *(f"- {line}" for line in summary)]) + "\n")
    shutil.rmtree(box, ignore_errors=True)


if __name__ == "__main__":
    main()
