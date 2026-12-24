"""The built page: links resolve, ids are unique, the browser code agrees with Python."""

import inspect
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

import build
from portfolio import tokens
from portfolio.content import GITHUB, HEADLINE, JOBS, LINKEDIN, NEWER, PROJECTS, SKILLS
from portfolio.markup import h

ROOT = Path(__file__).resolve().parent.parent
node = pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run the page's JavaScript")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.controls, self.labels, self.stack = [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.links.append(a.get("href", ""))
        self.controls += (a.get("aria-controls") or "").split() + (a.get("aria-labelledby") or "").split()
        self.labels += (a.get("for") or "").split()
        if tag not in build.Markup.__mro__ and tag not in {"meta", "link", "input", "br", "path", "img"}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag


@pytest.fixture(scope="module")
def html():
    return build.page()


@pytest.fixture(scope="module")
def page(html):
    p = Page()
    p.feed(html)
    return p


def test_markup_is_balanced_and_ids_are_unique(page):
    assert page.stack == []
    assert len(page.ids) == len(set(page.ids))


def test_every_reference_resolves(page):
    ids = set(page.ids)
    assert {h[1:] for h in page.links if h.startswith("#")} <= ids
    assert set(page.controls) | set(page.labels) <= ids


def test_outside_links_go_only_to_known_places(page):
    allowed = {LINKEDIN, GITHUB, f"{GITHUB}?tab=repositories", "mailto:shashank.n.aiml@gmail.com"} | {p.url for p in (*PROJECTS, *NEWER)}
    assert {h for h in page.links if not h.startswith("#")} <= allowed


def test_sections_follow_the_career_in_order(page):
    wanted = ["top", "walmart", "google", "microsoft", "agent", "systems", "about", "contact"]
    assert [i for i in page.ids if i in wanted] == wanted


def test_every_bullet_has_a_beat_in_the_order_of_the_resume(html):
    beats = [m for m in re.findall(r'<article id="([\w-]+)"', html) if m.split("-")[0] in JOBS]
    assert [b for b in beats if b.endswith("-start")] == [f"{job}-start" for job in JOBS]
    for job in JOBS.values():
        own = [b for b in beats if b.startswith(f"{job.id}-")]
        assert own[0] == f"{job.id}-start" and len(own) == 1 + len(job.work)
        titles = re.findall(r"<h3[^>]*>(.*?)</h3>", html[html.index(f'id="{own[0]}"'):html.index(f'id="{own[-1]}"') + 4000])
        assert titles[:len(job.work)] == [str(h.h3(w.title))[4:-5] for w in job.work]


def test_every_project_says_where_it_stands_in_its_job(html):
    said = re.findall(r'<span><span class="vh">Project (\d+) of (\d+): </span>([\w/ -]+) at (\w+)</span>', html)
    assert said == [(str(i + 1), str(len(job.work)), work.kind, job.id.capitalize()) for job in JOBS.values() for i, work in enumerate(job.work)]
    for bars in re.findall(r'<span class="bars" aria-hidden="true">(.*?)</span>', html):
        marks = re.findall(r"<i(?: class=\"(\w+)\")?>", bars)
        assert marks.count("now") == 1 and marks == ["past"] * marks.index("now") + ["now"] + [""] * (len(marks) - marks.index("now") - 1)


def test_neighbouring_projects_never_show_the_same_picture(html):
    """Two projects can share a scene, but then each looks at it from a side of its own."""
    beats = [(m[1], m[2]) for m in re.finditer(r'<article id="([\w-]+)"[^>]*? data-scene="(\w+)"', html) if m[1].split("-")[0] in JOBS]
    assert len(beats) == sum(1 + len(job.work) for job in JOBS.values())
    hooks = (ROOT / "web" / "js" / "work.js").read_text(encoding="utf-8")

    def view(beat):
        own = hooks[hooks.index(f"on('{beat}'") + 4:].split(" on('")[0]
        return re.search(r"view(?:\(| = )'(\w+)'", own)[1]

    for (one, scene), (two, following) in zip(beats, beats[1:]):
        if scene == following:
            assert view(one) != view(two), f"{one} and {two} look the same"
    stills = [(ROOT / "web" / "img" / f"{beat}.jpg").read_bytes() for beat, _ in beats]
    assert len(set(stills)) == len(beats)


def test_a_menu_jump_and_a_scroll_turn_the_page_the_same_way():
    show, kit = ((ROOT / "web" / "js" / f"{name}.js").read_text(encoding="utf-8") for name in ("show", "kit"))
    css = (ROOT / "web" / "css" / "site.css").read_text(encoding="utf-8")
    seconds, drop, dim = (float(re.search(rf"\b{name} = ([\d.]+)", show)[1]) for name in ("TURN", "DROP", "DIM"))
    assert f"animation:{seconds:g}s var(--turn) both" in css
    for name, way in (("page-drop", "to"), ("page-rise", "from")):
        assert f"@keyframes {name}{{{way}{{translate:0 -{drop:.0%};opacity:{1 - dim:.2g}".replace("0.", ".") in css, name
    points = [float(x) for x in re.findall(r"[\d.]+", tokens.turn())]
    curve = re.search(r"const ease = t => ([t\d\s*+()-]+);", kit)[1]          # plain arithmetic, so Python can read it too
    assert points == pytest.approx([eval(curve, {"t": i / (len(points) - 1)}) for i in range(len(points))], abs=1e-4)
    assert points == sorted(points) and points[0] == 0 and points[-1] == 1
    assert points == pytest.approx([1 - x for x in reversed(points)], abs=1e-3)  # it starts as gently as it stops


def test_every_scene_is_built_somewhere_and_the_cube_and_cover_have_a_still(html):
    built = set(re.findall(r"E\.scenes\.(\w+) = ", "".join(p.read_text(encoding="utf-8") for p in (ROOT / "web" / "js").glob("*.js"))))
    used = set(re.findall(r'data-scene="(\w+)"', html))
    assert used <= built
    assert (ROOT / "web" / "img" / "cube.jpg").is_file() and (ROOT / "web" / "img" / "cover.jpg").is_file()


def test_no_maker_or_toy_is_named(html):
    """The chip and the cube are designs of their own, on a public page."""
    code = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "web" / "js").glob("*.js"))
    for text in (html, code, json.dumps(build.site_data())):
        assert not re.search(r"\b(apple|macbook|rubik)", text, re.I)


def test_the_first_and_last_page_say_what_i_do_and_not_where_i_live(html):
    page = build.page("https://shashank-builds-ai.github.io/")
    first, last = html[html.index('id="top"'):html.index('id="walmart"')], html[html.index('id="contact"'):html.index("</main>")]
    assert str(h.p(HEADLINE, cls="headline")) in first
    for text in (page[:page.index("</head>")], first, last, (ROOT / "web" / "js" / "chip.js").read_text(encoding="utf-8")):
        assert "New York" not in text


def read_code(rows: list[int]) -> str:
    """Read a 29 by 29 QR code (version 3, level M): undo the mask, walk the columns in pairs, and turn the bits into text."""
    n = len(rows)
    dark = [[row >> (n - 1 - x) & 1 for x in range(n)] for row in rows]
    about = [dark[8][x] for x in (0, 1, 2, 3, 4, 5, 7, 8)] + [dark[y][8] for y in (7, 5, 4, 3, 2, 1, 0)]
    about = int("".join(map(str, about)), 2) ^ 0b101010000010010
    assert n == 29 and about >> 13 == 0                                   # level M
    mask = (lambda x, y: (x + y) % 2, lambda x, y: y % 2, lambda x, y: x % 3, lambda x, y: (x + y) % 3, lambda x, y: (y // 2 + x // 3) % 2,
            lambda x, y: x * y % 2 + x * y % 3, lambda x, y: (x * y % 2 + x * y % 3) % 2, lambda x, y: ((x + y) % 2 + x * y % 3) % 2)[about >> 10 & 7]
    fixed = lambda x, y: x == 6 or y == 6 or (x < 9 and (y < 9 or y >= n - 8)) or (x >= n - 8 and y < 9) or (abs(x - 22) < 3 and abs(y - 22) < 3)
    bits, up = "", True
    for right in (*range(n - 1, 6, -2), 5, 3, 1):
        for y in range(n - 1, -1, -1) if up else range(n):
            bits += "".join(str(dark[y][x] ^ (mask(x, y) == 0)) for x in (right, right - 1) if not fixed(x, y))
        up = not up
    assert bits[:4] == "0100"                                             # plain bytes
    return bytes(int(bits[12 + 8 * i:20 + 8 * i], 2) for i in range(int(bits[4:12], 2))).decode()


def test_the_code_on_the_chip_opens_this_site():
    rows = re.search(r"const CODE = '([0-9a-f ]+)'", (ROOT / "web" / "js" / "chip.js").read_text(encoding="utf-8"))[1]
    assert read_code([int(row, 16) for row in rows.split()]) == "https://shashank-builds-ai.github.io/"


def test_evidence_lists_the_current_job_first():
    rank = {f"#{job}": i for i, job in enumerate(("walmart", "google", "microsoft"))}
    for skill, quotes in build.proof().items():
        jobs = [rank[q["href"]] for q in quotes if q["href"] in rank]
        assert jobs == sorted(jobs), skill


def test_no_phone_number_is_published(html):
    data = json.dumps(build.site_data())
    for text in (html, data):
        assert not re.search(r"\(?929\)?[\s.-]*949", text)


def run_js(script: str):
    return json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True, cwd=ROOT).stdout)


@node
def test_lane_detector_matches_scikit_learn():
    rows = run_js("""
      const fs = require('fs'), M = JSON.parse(fs.readFileSync('data/detector.json')), lerp = (a, b, k) => a + (b - a) * k;
      const score = (() => { const SITE = { detector: M }, S = {}; eval(fs.readFileSync('web/js/road.js', 'utf8').match(/S\\.score = off => \\{[\\s\\S]*?\\n  \\};/)[0]); return S.score; })();
      console.log(JSON.stringify(M.probe.map(p => [p.p, score(p.offsets)])));""")
    assert len(rows) == 6 and all(abs(a - b) < 1e-5 for a, b in rows)


def boards() -> str:
    return "".join((ROOT / "web" / "js" / f"boards-{part}.js").read_text(encoding="utf-8") for part in ("ai", "ops"))


def test_every_project_has_a_recording_and_a_dashboard():
    runs, code = build.recorded(), boards()
    assert set(runs) == {p.repo for p in PROJECTS} == set(re.findall(r"B\['([\w-]+)'\] = \{", code))


def test_the_dashboards_show_what_the_project_claims():
    """The runs behind the dashboards must agree with the sentence beside them."""
    r, said = build.recorded(), {p.repo: p.result + " " + " ".join(p.notes) for p in PROJECTS}
    ticket, leak, churn = r["support-ticket-triage-copilot"]["eval"], r["revenue-leakage-detection-engine"]["eval"], r["customer-churn-save-playbook-engine"]
    assert round(ticket["category_accuracy"], 4) == .9425 and "0.943 on 400" in said["support-ticket-triage-copilot"]
    assert round(leak["dollar_capture_rate"], 4) == .9998 and "99.98%" in said["revenue-leakage-detection-engine"]
    supply = r["supply-chain-delay-risk-engine"]
    assert round(max(s["net"] for s in supply["sweep"]) / 1e6, 1) == 7.6 and round(supply["all"] / 1e6, 1) == -33.6
    plan = next(s for s in churn["sweep"] if s["hours"] == 3600)
    assert round(churn["auc"], 2) == .83 and .26 < plan["plan"] / plan["biggest"] - 1 < .30
    migration = r["enterprise-data-migration-validator"]["eval"]
    assert round(migration["overall"]["f1"], 3) == .987 and migration["defects_injected"] == 343
    dispatch = r["field-service-dispatch-optimizer"]["whole"]
    assert [round(dispatch[k]["sla_hit_rate"] * 100, 1) for k in ("optimizer", "nearest_technician_baseline")] == [74.6, 57.6]
    lane = r["google-maps-lane-churn-detection"]
    assert abs(lane["models"][lane["best"]]["recall"] - .92) < .006 and abs(lane["models"][lane["best"]]["accuracy"] - .96) < .006
    fleet = r["gpu-fleet-telemetry-monitor"]
    assert sum(f["lead"] > 0 for f in fleet["faults"]) == len(fleet["faults"]) == 15 and fleet["mean_lead"] == 22.8 and fleet["false"] == 0
    assert all(b["caught"] for b in r["hardware-verification-testbench"]["bugs"]) and len(r["hardware-verification-testbench"]["bugs"]) == 12
    saved = [1 - v["on"]["cycles"] / v["off"]["cycles"] for v in r["riscv-cpu-emulator"].values()]
    assert (round(min(saved) * 100), round(max(saved) * 100)) == (23, 29)
    chip = r["chip-floorplan-placer"]["rows"][-1]
    assert chip["num_blocks"] == 120 and round(chip["vs_random"] * 100, 1) == 65.2
    lora = next(q for q in r["lora-finetuning-from-scratch"]["ranks"] if q["rank"] == 4)
    assert lora["share"] == 8.71 and round(lora["after"], 2) == 1.77 and lora["merged"] == lora["after"]
    hnsw = next(s for s in r["hnsw-vector-database"]["sweep"] if s["ef"] == 50)
    assert abs(hnsw["recall"] - .955) < .01


def test_a_picked_skill_is_highlighted_in_colours_you_can_read():
    css = (ROOT / "web" / "css" / "site.css").read_text(encoding="utf-8")
    pens = re.findall(r"--pen:(#[0-9a-f]{6});--on:(#[0-9a-f]{6})", css)
    assert len(pens) == 3                                                 # one for each layer of the cube
    assert all(tokens.contrast(pen, on) >= 4.5 for pen, on in pens)
    cube = (ROOT / "web" / "js" / "cube.js").read_text(encoding="utf-8")
    assert [pen.upper() for pen, _ in pens] == re.findall(r"(?:BLUE|AMBER|GREEN) = \['(#[0-9A-F]{6})'", cube)   # and it is the block's own colour


def test_the_cube_has_one_block_per_skill():
    names = re.findall(r"^    \['([^']+)', '[^']+', k => ", (ROOT / "web" / "js" / "cube.js").read_text(encoding="utf-8"), re.M)
    known = [s for _, group in SKILLS for s in group]
    assert len(names) == 27 and len(set(names)) == 27 and set(names) <= set(known)


@node
def test_the_page_code_parses():
    for path in sorted((ROOT / "web" / "js").glob("*.js")):
        subprocess.run(["node", "--check", str(path)], check=True, capture_output=True)


@node
def test_scrolling_glides_and_leaves_lists_and_jumps_alone():
    r = run_js("""
      const fs = require('fs'), on = {}; let frames = [], now = 1000;
      const page = { parentElement: null }, list = { parentElement: page, scrollHeight: 500, clientHeight: 200, scrollTop: 0 };
      Object.assign(globalThis, { window: globalThis, innerHeight: 1000, scrollY: 0, document: { documentElement: { scrollHeight: 9000, style: {} }, body: page },
        matchMedia: () => ({ matches: false }), getComputedStyle: () => ({ overflowY: 'auto', overscrollBehaviorY: 'auto' }), addEventListener: (k, f) => { on[k] = f; },
        requestAnimationFrame: f => frames.push(f), scrollTo: o => { scrollY = Math.round(o.top); } });
      for (const f of ['kit', 'glide']) (0, eval)(fs.readFileSync(`web/js/${f}.js`, 'utf8'));
      const run = n => Array.from({ length: n }, () => { now += 1000 / 60; const l = frames; frames = []; l.forEach(f => f(now)); return Glide.y; });
      const wheel = (by, target = page, more) => { const e = { deltaY: by, deltaX: 0, deltaMode: 0, cancelable: true, timeStamp: now, target, preventDefault() { this.defaultPrevented = true; }, ...more }; on.wheel(e); return !!e.defaultPrevented; };
      const rest = () => { run(120); return scrollY; }, out = {};
      wheel(100); out.step = [0, ...run(60)];
      wheel(300); run(8); const y = Glide.y; wheel(-100); out.back = [y, rest()];
      out.list = [wheel(100, list), scrollY]; run(20); list.scrollTop = 300; out.end = wheel(100, list); rest();
      wheel(100); run(3); out.passing = wheel(100, list); list.scrollTop = 0; out.kept = wheel(100, list); rest();
      out.alone = [wheel(50, page, { ctrlKey: true }), wheel(3, page, { deltaX: 40 }), wheel(50, page, { shiftKey: true }), wheel(50, page, { cancelable: false })];
      wheel(800); run(5); scrollY = 4000; out.jump = rest();
      Glide.to(5000); const path = [4000]; while (Glide.on) path.push(run(1)[0]); out.link = path;
      console.log(JSON.stringify(out));""")
    moves = [b - a for a, b in zip(r["step"], r["step"][1:])]
    assert r["step"][-1] == 100 and min(moves) >= 0 and max(moves) < 9              # a wheel step of 100 pixels is never felt as a step
    assert moves[0] < max(moves) / 3 and moves.index(max(moves)) < 8                # it starts gently, and at once
    assert r["back"][1] == pytest.approx(r["back"][0] - 100, abs=1)                 # turning round takes effect at once
    assert r["list"][0] is False and r["end"] is True                               # a list scrolls by itself, and at its end the page takes over
    assert r["passing"] is True and r["kept"] is True                               # a list that comes by does not catch the page
    assert r["alone"] == [False] * 4 and r["jump"] == 4000
    link = [round(x, 3) for x in r["link"]]
    assert link[-1] == 5000 and link == sorted(link) and link[len(link) // 2] == pytest.approx(4500, abs=25)


@node
def test_incident_join_matches_the_python_join():
    found = run_js("""
      const fs = require('fs'), D = JSON.parse(fs.readFileSync('data/telemetry.json'));
      const join = eval(fs.readFileSync('web/js/incident.js', 'utf8').match(/window\\.Correlate = (.*);/)[1]);
      const out = {}; for (const look of Object.keys(D.expected)) { out[look] = {}; for (const c of D.clusters) for (const i of c.incidents) { const hit = join(c.events, i.at, +look)[0]; out[look][i.id] = hit ? hit.id : null; } }
      console.log(JSON.stringify(out));""")
    assert found == json.loads((ROOT / "data" / "telemetry.json").read_text())["expected"]


def test_python_comes_from_the_cdn_unless_the_site_carries_it(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "PYTHON", tmp_path)
    assert build.python_source()["base"].startswith("https://cdn.jsdelivr.net/pyodide/")
    for name in ("pyodide.asm.wasm", "library.json", "_sqlite3.wasm"):
        (tmp_path / name).write_bytes(b"12345")
    (tmp_path / "about.json").write_text('{"lock": {}}')
    table = (build.RUNTIME / "meaning.bin").stat().st_size
    assert build.python_source() == {"base": "python/", "own": True, "bytes": table + 15, "lock": {}}
