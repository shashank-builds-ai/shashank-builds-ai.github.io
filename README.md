# Shashank Narayandas: portfolio

**[shashank-builds-ai.github.io](https://shashank-builds-ai.github.io/)**

[![An AI processor with its lid coming off, beside my name](web/img/cover.jpg)](https://shashank-builds-ai.github.io/)

A portfolio that opens like a chip. Click the processor and its metal lid comes off, the camera drops to the silicon, and my name
lights up in it. On the last page the lid comes back down. Scroll and the next page slides up over the first: a store aisle. From there it is one film through three jobs, in the order of the resume:
Walmart, Google, Microsoft, with a scene for every project. Then an agent that answers what a recruiter asks and checks a job post
against the record, a wall of 26 small dashboards, and a cube of skills that comes apart into its 27 blocks and shatters.

Every scene is real geometry, drawn live at the resolution of the screen it is on, up to 8K. There is no video. Python writes the
page, records the dashboards, and runs inside the page.

## Run it

```bash
python build.py                       # no dependencies, writes dist/
python -m http.server -d dist 8000    # or open dist/index.html directly
```

With the API and the tests:

```bash
pip install -r requirements.txt
python -m pytest -q
python serve.py                       # http://localhost:8000, API docs at /docs
```

## Put it online

**GitHub Pages.** Every push to `main` runs the tests, builds the site and publishes it (`.github/workflows/site.yml`). The repository's
Pages source is set to GitHub Actions. If the site moves to its own domain, set a repository variable called `SITE_URL` to the new
address, so link previews keep their picture.

**Anywhere else.** Upload the contents of `dist/`. It is a static site.

## It keeps itself up to date

Every Monday, early in the morning in New York, GitHub copies every public project, runs its tests in a clean Python and publishes the
site again with what it found. That covers the tests that pass, the day each project last changed, and the dashboards of projects whose
code has changed. A new project with at least five passing tests joins the list under the wall, and the agent can quote it. To do it
any time: Actions, "Test and publish", Run workflow.

A project whose tests cannot run keeps the numbers it had, and so does a dashboard whose new recording disagrees with the claim beside
it. If the total falls by more than a fifth, nothing is published. The summary of each run says what happened. The work is in
`tools/refresh.py`, and what it learns is in `data/github.json`.

It never writes the words. A new project is introduced by the description in its own `pyproject.toml` until it gets a better name and
line in `WORDS`, in `portfolio/content.py`, and a dashboard is still drawn by hand.

## Change it

| To change | Edit |
| --- | --- |
| Name, bio, jobs, projects, skills, contact details | `portfolio/content.py` |
| What I answer recruiters | `portfolio/answers.py` |
| The ways recruiters ask | `data/recruiter_questions.txt`, then `tools/train_meaning.py` |
| What else the agent may quote | `portfolio/corpus.py` |
| Which job-post terms the agent recognises | `runtime/lexicon.py` |
| Colours and type | `portfolio/tokens.py` |
| Words and layout of a section, and how long each moment lasts | `portfolio/sections.py` |
| A 3D scene | `web/js/` (`chip`, `store`, `sorter`, `dock`, `rack`, `plan`, `road`, `marbles`, `hall`, `cube`) |
| A project's dashboard | `web/js/boards-ai.js`, `web/js/boards-ops.js` |

After changing `answers.py`, `corpus.py` or anything in `runtime/`, run `python -m portfolio.recordings`, then `python build.py`. The build stops
if a colour is unreadable, a listed skill has no proof, or a project has no recording. The tests fail if a career number is not on the
resume, a bullet is missing, the jobs are out of order, or a dashboard disagrees with the claim beside it.

## How it fits together

```
portfolio/            facts, design tokens, sections and the generator
web/js/engine.js      one canvas: light, bloom, tone, mirrors, and one page sliding over another
web/js/kit3.js        materials, studio light and the modelling helpers every scene uses
web/js/glide.js       smooth scrolling: the page follows the wheel, and links ease in and out
web/js/show.js        scroll as a timeline; turns the pages, builds what is coming, and keeps up
web/js/chip.js        the first page and the last: one shot, worked out from one number, forwards or backwards
web/js/work.js        the controls beside each scene
web/js/projects.js    the wall, and the window a dashboard opens into; chart.js draws every chart
web/js/lab.js         six projects that run their own Python in the tab
runtime/              Python that runs in the visitor's browser, and in serve.py
  navigator.py        the agent: plan, search, verify, draft, ask permission
  questions.py        finds the answers that fit a question, however it is worded or misspelled
  meaning.py          helps with wording nobody expected: a word table and a classifier, 1.6 MB, a few milliseconds
  bench.py            the six live systems
  packages/           unmodified modules from Shashank's repositories (see PROVENANCE.json)
tools/                recorders and other jobs that run once, not on every build
tests/                facts, order, contrast, agent answers and refusals, dashboards against claims, JavaScript against Python
```

**From one page to the next** there is one move everywhere: the next page slides up over the last, which drops back and dims. It
starts when you cross a line and takes a second, however fast you scroll. It eases in and out, as gently at the end as at the start,
and turning back half-way slows it down first, so there is no jolt. While they move, both pages are finished pictures, so no scene is
drawn until the new one has landed; then it carries on from that same picture. The old scene runs down just before its page leaves, so
nothing freezes. A slow frame makes a turn a little longer, never jumpy. `TURN`, `DROP` and `DIM` in `web/js/show.js` set the feel, and
`ease` in `web/js/kit.js` is the curve.
Menu links to other parts of the page make the same move with the browser's own view transitions. Projects that share a scene each
have a camera of their own.

**The dashboards** are fed by `tools/record_projects.py`, which runs each repository's own functions on synthetic data and keeps what
they answer. Nothing is typed in by hand. Pressing "Run its Python here" on six of them runs the package itself, in the tab.

**The agent** is `agent-orchestration-system` planning and gating, with `rag-hybrid-search-pipeline` finding and verifying quotes.
There is no language model: the planner is rules, so the same post always gives the same answer. It refuses what the record does not
cover, and it cannot open an email until someone approves.

A question goes to the answers in `portfolio/answers.py` first, and one message can get several of them. Patterns settle most of it. For
wording nobody expected, a table of what words mean and a small classifier choose the answer (`runtime/meaning.py`). It learned from
`data/recruiter_questions.txt`: 1,817 ways recruiters ask, each with what must come back, and the tests ask every one. Of the 122 in
`tests/unseen_questions.txt`, which it has never been shown, it gets about 70% right and puts the right question one click away for another
14%. If nothing fits, the agent looks for proof of the skill a question names, then for a sentence that covers it. Failing that, it says so.

**Python in the browser** is CPython compiled to WebAssembly by [Pyodide](https://pyodide.org), loaded from a CDN when a visitor gets
close to the agent. If it cannot start, recorded runs of the same code play instead, and the page says so. Some hosts only let a page
load its own files. For those, run `python tools/python_runtime.py` once before `build.py`: the site then carries its own copy of
Python (about 21 MB, fetched only when needed), as readable source with licences.

**When a machine can't keep up**, the picture's resolution drops first, never the text's. With no WebGL, or on a machine still far
behind at the smallest size, the same page appears over still pictures, one for each project, lit as you reach it. `?flat` shows that
version. Reduced motion is respected: the chip cuts straight to the name, and projects cut from one to the next.

Press **X** on the page to see the frame rate, the picture size, and the Python function behind the section you are looking at.

## Refresh the data

Most of this happens by itself every week. By hand:

```bash
python tools/refresh.py                                                  # everything the weekly run does, about ten minutes
python tools/record_projects.py --repos ../repos                         # all 26 dashboards, about three minutes
python tools/vendor.py ../repos                                          # packages from GitHub checkouts
python -m portfolio.detector ../repos/google-maps-lane-churn-detection   # needs scikit-learn and pandas
python -m portfolio.telemetry ../repos/azure-data-explorer-sla-reporting # needs pandas
python -m portfolio.recordings                                           # needs pydantic
python tools/stills.py                                                   # a picture of every project; needs playwright and pillow
npx esbuild tools/three_entry.js --bundle --minify --format=iife --global-name=THREE --outfile=web/vendor/three.js   # needs three@0.188
```

## Credits

Three.js (MIT), Mona Sans and Geist Mono (SIL Open Font License), Pyodide (MPL 2.0), and potion-base-8M by MinishLab (MIT) for what words mean.
The chip, the cube, the groceries and the places are invented and carry no brand marks. Demos use simulated data. No employer code or
data is included.
