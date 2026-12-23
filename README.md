# Shashank Narayandas: portfolio

**[shashank-builds-ai.github.io](https://shashank-builds-ai.github.io/)**

[![An open laptop on black, with my name on its screen](web/img/cover.jpg)](https://shashank-builds-ai.github.io/)

A portfolio that opens like a laptop. Click it and the lid lifts, the camera moves into the screen, and the page is a name on black.
Scroll and the letters fall, melt into liquid metal and rise into a store aisle. From there it is one film through three jobs, in the
order of the resume: Walmart, Google, Microsoft. Each project is announced: metal wipes the last one off, the next name stands alone
on black, and the lights come up on its scene. Then an agent that checks a job post against the record, a wall of 26 small
dashboards, and a cube of skills that comes apart into its 27 blocks and shatters.

Every scene is real geometry, drawn live at the resolution of the screen it is on, up to 8K. There is no video. Python writes the
page, models the laptop, records the dashboards, and runs inside the page.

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

## Change it

| To change | Edit |
| --- | --- |
| Name, bio, jobs, projects, skills, contact details | `portfolio/content.py` |
| What the agent may quote | `portfolio/corpus.py` |
| Which job-post terms the agent recognises | `runtime/lexicon.py` |
| Colours and type | `portfolio/tokens.py` |
| Words and layout of a section, and how long each moment lasts | `portfolio/sections.py` |
| A 3D scene | `web/js/` (`store`, `sorter`, `dock`, `rack`, `plan`, `road`, `marbles`, `hall`, `cube`) |
| A project's dashboard | `web/js/boards-ai.js`, `web/js/boards-ops.js` |

After changing `corpus.py` or anything in `runtime/`, run `python -m portfolio.recordings`, then `python build.py`. The build stops
if a colour is unreadable, a listed skill has no proof, or a project has no recording. The tests fail if a career number is not on the
resume, a bullet is missing, the jobs are out of order, or a dashboard disagrees with the claim beside it.

## How it fits together

```
portfolio/            facts, design tokens, sections and the generator
web/js/engine.js      one canvas: light, bloom, tone, mirrors, and the metal that carries one project to the next
web/js/kit3.js        materials, studio light and the modelling helpers every scene uses
web/js/show.js        scroll as a timeline; changes one project for the next, builds what is coming, and keeps up
web/js/laptop.js      the opening            web/js/melt.js      letters that fall, melt and flow
web/js/work.js        the controls beside each scene
web/js/projects.js    the wall, and the window a dashboard opens into; chart.js draws every chart
web/js/lab.js         six projects that run their own Python in the tab
runtime/              Python that runs in the visitor's browser, and in serve.py
  navigator.py        the agent: plan, search, verify, draft, ask permission
  bench.py            the six live systems
  packages/           unmodified modules from Shashank's repositories (see PROVENANCE.json)
studio/laptop.py      the laptop, modelled with Blender's Python API and packed as web/models/laptop.js
tools/                recorders and other jobs that run once, not on every build
tests/                facts, order, contrast, agent answers and refusals, dashboards against claims, JavaScript against Python
```

**From one project to the next** the change starts when you cross a line, and then runs on its own clock: 1.8 seconds between
projects, 2.3 between companies, however fast you scroll. Turn back while the metal is still moving and it runs backwards; scroll on
and it announces the project you ended at. `PROJECT`, `COMPANY` and `turn()` in `web/js/show.js` set it, and `mixes.hand` in
`web/js/engine.js` draws the metal. Projects that share a scene each have a camera of their own.

**The dashboards** are fed by `tools/record_projects.py`, which runs each repository's own functions on synthetic data and keeps what
they answer. Nothing is typed in by hand. Pressing "Run its Python here" on six of them runs the package itself, in the tab.

**The agent** is `agent-orchestration-system` planning and gating, with `rag-hybrid-search-pipeline` finding and verifying quotes.
There is no language model: the planner is rules, so the same post always gives the same answer. It refuses what the record does not
cover, and it cannot open an email until someone approves.

**Python in the browser** is CPython compiled to WebAssembly by [Pyodide](https://pyodide.org), loaded from a CDN when a visitor gets
close to the agent. If it cannot start, recorded runs of the same code play instead, and the page says so. Some hosts only let a page
load its own files. For those, run `python tools/python_runtime.py` once before `build.py`: the site then carries its own copy of
Python (about 21 MB, fetched only when needed), as readable source with licences.

**When a machine can't keep up**, the picture's resolution drops first, never the text's. With no WebGL, or on a machine still far
behind at the smallest size, the same page appears over still pictures, one for each project, lit as you reach it. `?flat` shows that
version. Reduced motion is respected: the laptop cuts straight to the name, and projects cut from one to the next.

Press **X** on the page to see the frame rate, the picture size, and the Python function behind the section you are looking at.

## Refresh the data

```bash
python tools/record_projects.py --repos ../repos                         # all 26 dashboards, about three minutes
python tools/vendor.py ../repos                                          # packages from GitHub checkouts
python -m portfolio.detector ../repos/google-maps-lane-churn-detection   # needs scikit-learn and pandas
python -m portfolio.telemetry ../repos/azure-data-explorer-sla-reporting # needs pandas
python -m portfolio.recordings                                           # needs pydantic
python studio/laptop.py                                                  # needs bpy (Blender as a module) and numpy
python tools/stills.py                                                   # a picture of every project; needs playwright and pillow
npx esbuild tools/three_entry.js --bundle --minify --format=iife --global-name=THREE --outfile=web/vendor/three.js   # needs three@0.188
```

## Credits

Three.js (MIT), Mona Sans and Geist Mono (SIL Open Font License), Blender (used to model, GPL), Pyodide (MPL 2.0).
The laptop, the cube, the groceries and the places are invented and carry no brand marks. Demos use simulated data. No employer code or
data is included.
