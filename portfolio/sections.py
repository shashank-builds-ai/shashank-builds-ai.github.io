"""The page, one function per section, in the order a visitor meets it.

Turn on Inspect on the site to see these functions beside what they render.
"""

from __future__ import annotations

from .content import BIO, CERTS, EDUCATION, EMAIL, GITHUB, JOBS, LINKEDIN, NAME, NEWER, PROJECTS, SKILLS, TESTED_ON, total_tests
from .markup import Markup, h
from .parts import ARROW, CROSS, TICK, act, beat, bullet, button, dial, note, opening, rebuilt, switch


def bar() -> Markup:
    links = [("Work", "#walmart"), ("Agent", "#agent"), ("Projects", "#systems"), ("Skills", "#about"), ("Contact", "#contact")]
    return h.header(
        h.a(NAME, href="#top", cls="name"),
        h.nav([h.a(label, href=href) for label, href in links], id="nav", aria_label="Sections"),
        h.div(h.button(h.i(), h.i(), h.i(), h.i(), h.span("Sound", cls="vh"), type_="button", id="sound", cls="tool", aria_pressed="false", title="Sound"),
              h.button("Inspect", type_="button", id="inspect", cls="tool text", aria_pressed="false", title="See how this page is built (X)"),
              h.button(h.span("Menu"), type_="button", id="menu", cls="tool text", aria_expanded="false", aria_controls="nav"), cls="tools"),
        cls="bar night", id="bar",
    )


def hero() -> Markup:
    first, last = NAME.split()
    return act("top", "Introduction", [("Introduction", beat(
        "hello", "laptop",
        h.div(h.h1(h.span(first), " ", h.span(last), cls="display", data_read="1"), h.p(BIO, cls="bio", data_read="1"), cls="hello"),
        h.div(button("See the work", "#walmart", kind="main"), button("Check my fit for a role", "#agent"), cls="row after"),
        h.p("Or just scroll", cls="hint after"),
        h.button("Open the laptop", type_="button", id="open", cls="opener"),
        kind="intro", long=.3))])


def walmart() -> Markup:
    job = JOBS["walmart"]
    config = h.div(h.pre(id="yaml", aria_live="polite"), cls="code aside")
    return act("walmart", job.company, [
        opening(job),
        bullet(job, 0, "streams", "sorter",
               h.div([h.button(f"Add {m}", type_="button", cls="btn small", data_market=m, aria_pressed="false") for m in ("MX", "CL")],
                     h.button("Break CA", type_="button", cls="btn small", id="break-topic", aria_pressed="false"), cls="row"),
               note("streams-note"), h.p("US and CA are the live markets. MX and CL are examples to add.", cls="note"), beside=config, long=1.9),
        bullet(job, 1, "guard", "dock", h.div(button("Trigger the load", id="trigger", kind="main small"), cls="row"), note("guard-note"), long=1.8),
        bullet(job, 2, "rollout", "rack", h.div(button("Roll it out", id="roll-go", kind="main small"), button("Roll back", id="roll-back", kind="small"), cls="row"), note("roll-note"), long=1.8),
        bullet(job, 3, "plan", "plan", h.div(button("Rebuild the plan", id="rebuild", kind="main small"), switch("Sort the rows", "sorted", True), cls="row"), note("plan-note"),
               h.p("Click a fixture to retire it.", cls="note"), long=1.8),
        bullet(job, 4, "secure", "rack", h.div(button("Run the scan", id="scan", kind="main small"), cls="row"), note("scan-note"), rebuilt(job), long=1.7),
    ])


def google() -> Markup:
    job = JOBS["google"]
    sources = h.fieldset(h.legend("Trace sources"), [h.label(h.input(type_="checkbox", id=f"src-{i}", checked=i == 0), h.span(name), cls="switch") for i, name in enumerate(("Existing", "aGMM", "iGMM"))])
    reader = h.div(h.h4("What a model reads"), h.p(id="trace-in"), h.h4("What it answers"), h.p(id="trace-out", cls="reply"),
                   h.p("A sketch of the idea. The trace is live from the road beside it; this answer is written by rules, not by a language model.", cls="note"), cls="paper-card", aria_live="off")
    return act("google", job.company, [
        opening(job),
        bullet(job, 0, "lane", "road",
               h.div(dial("Move the road", "lane-move", "-4", "4", "0.1", "0", "in place"), dial("Signal noise", "lane-noise", "0.5", "1.7", "0.05", "0.8", "open sky"), cls="dials"), sources, note("lane-note"),
               h.p("Drag the road. Amber is where the map still thinks the lanes are. A small model, trained on 1,200 synthetic traces with my open-source code, judges every car; the 20% and 14% come from production.", cls="note"), long=2.1),
        bullet(job, 1, "read", "road", reader, long=1.6),
        bullet(job, 2, "flume", "marbles",
               h.div(h.button("Load together", type_="button", cls="btn small", data_flume="batch", aria_pressed="false"), h.button("One at a time", type_="button", cls="btn small", data_flume="stream", aria_pressed="true"), cls="row"),
               note("flume-note"), long=1.8),
        bullet(job, 3, "offsets", "road", switch("Correct the offset", "offset"), note("offset-note"), rebuilt(job), long=1.7),
    ])


def microsoft() -> Markup:
    job = JOBS["microsoft"]
    incident = h.div(
        h.div(h.h4("Incident timeline"), h.div(id="clusters", cls="picker", role="group", aria_label="Cluster"), cls="board-top"),
        h.div(h.div(id="timeline", cls="chart"), h.div(id="finding", cls="finding", aria_live="polite"), h.div(h.pre(id="kql"), cls="code"), cls="board-body incident"),
        h.p("Simulated telemetry from my open-source generator.", cls="note"), cls="board")
    levels = h.div(h.div(h.h4("Service levels"), h.div(id="level-filter", cls="picker", role="group", aria_label="Severity"), cls="board-top"),
                   h.div(id="levels", cls="board-body levels"), h.p("Computed in your browser from the same simulated incidents.", cls="note"), cls="board")
    return act("microsoft", job.company, [
        opening(job),
        bullet(job, 0, "incident", "hall", h.p("Drag the window back from the alert until a cause appears.", cls="readout"), beside=incident, long=2.2),
        bullet(job, 1, "levels", "hall", beside=levels, long=1.9),
        bullet(job, 2, "team", "hall", rebuilt(job), long=1.4),
    ])


def agent() -> Markup:
    return h.section(
        h.div(
            h.header(h.h2("Check my fit for your role", cls="head"),
                     h.p("Paste a job post, and my agent finds the evidence in my record and shows you what's missing too. Or ask what you'd ask me on a first call: visa, salary, start date, experience.", cls="lead")),
            h.div(
                h.div(h.div(h.button("Job post", type_="button", role="tab", id="tab-match", aria_selected="true", aria_controls="pane-match"),
                            h.button("Question", type_="button", role="tab", id="tab-ask", aria_selected="false", aria_controls="pane-ask", tabindex="-1"),
                            cls="tabs", role="tablist", aria_label="What to give the agent"),
                      h.p(id="py-status", cls="status", role="status"), cls="console-top"),
                h.div(
                    h.div(h.label("Job post", for_="posting", cls="vh"), h.textarea(id="posting", rows="18", spellcheck="false"),
                          h.div(button("Check the fit", id="run-match", kind="main"), button("Clear", id="clear-post"), cls="row"),
                          h.p(h.span("This one is a sample. Paste your own over it. ", id="sample-note"), "Nothing leaves your browser.", cls="note"), cls="given"),
                    h.div(h.ol(id="route", cls="route", aria_label="Agent run"), h.div(id="match-out", cls="results"), cls="found"),
                    id="pane-match", role="tabpanel", aria_labelledby="tab-match", cls="pane",
                ),
                h.div(
                    h.form(h.label("Ask about my work", for_="question", cls="vh"),
                           h.div(h.input(type_="text", id="question", autocomplete="off", maxlength="1200", placeholder="Ask several things at once if you like"), h.button("Ask", type_="submit", cls="btn main"), cls="ask"),
                           h.div(id="suggested", cls="chips"), id="ask-form"),
                    h.div(id="ask-out", cls="answer", aria_live="polite"),
                    h.details(h.summary("Every question I've answered"), h.div(id="answered", cls="answered"), cls="more-questions"),
                    id="pane-ask", role="tabpanel", aria_labelledby="tab-ask", hidden=True, cls="pane one",
                ), cls="console"),
            h.p("It runs on my own orchestration and retrieval packages, in Python, inside this tab. There is no language model behind it: every line is a sentence from my record or an answer I wrote, checked word for word.", cls="note"),
            cls="wrap",
        ),
        id="agent", cls="solid paper",
    )


def systems() -> Markup:
    live = sum(1 for p in PROJECTS if p.bench)
    return h.section(
        h.div(
            h.header(h.h2("What breaks, and what I built for it", cls="head"),
                     h.p(f"{len(PROJECTS) + len(NEWER)} open-source projects in Python, with {total_tests():,} passing tests when GitHub last checked, on {TESTED_ON}. {len(PROJECTS)} have a dashboard you can play with, and {live - 1} of those run their real Python right here.", cls="lead")),
            h.div(id="projects", cls="projects"),
            h.noscript(h.ul([h.li(h.a(p.name, href=p.url), f": {p.does}") for p in PROJECTS])),
            newest() if NEWER else None,
            cls="wrap",
        ),
        id="systems", cls="solid night",
    )


def newest() -> Markup:
    """What the weekly look at GitHub has found since the dashboards were drawn. The list keeps itself up to date."""
    more = len(NEWER) - 12
    row = lambda p: h.li(h.a(h.b(p.name), h.span(p.does), h.small(f"{p.tests} tests"), href=p.url, target="_blank", rel="noopener"))
    return h.div(h.h3("Newest on my GitHub", cls="head"), h.p("Too new for a dashboard. The code and the tests are there to read.", cls="note"), h.ul([row(p) for p in NEWER[:12]]),
                 h.p(h.a(f"{more} more on GitHub", href=f"{GITHUB}?tab=repositories", target="_blank", rel="noopener"), cls="note") if more > 0 else None, id="newest", cls="newest")


def about() -> Markup:
    degree, school, when = EDUCATION
    words = [h.div(h.h4(group), h.div([h.button(s, type_="button", data_skill=s, aria_pressed="false") for s in names], cls="chipset")) for group, names in SKILLS]
    return act("about", "Skills", [
        ("Skills", beat("about-start", "cube", h.div(h.h2("What I know, and where I used it", cls="head"), h.p("Twenty-seven skills, one to a block. Scroll to take it apart."), cls="words"), long=1.5)),
        ("Pick a skill", beat("about-skills", "cube",
                              h.div(h.h3("Pick a block", cls="head"), h.div(id="proof", cls="proof", aria_live="polite"), h.details(h.summary("All the skills, as a list"), h.div(words, cls="skillset")), cls="words"), long=2.4)),
        ("Education", beat("about-school", "cube", h.div(
            h.h3("Education and certifications", cls="head"),
            h.dl(h.div(h.dt(degree), h.dd(f"{school}, {when}")), [h.div(h.dt(name), h.dd(by) if by else None) for name, by in CERTS], cls="school"), cls="words"), long=1.7)),
    ])


def contact() -> Markup:
    return act("contact", "Contact", [("Contact", beat(
        "goodbye", "laptop",
        h.div(h.h2("Let’s talk", cls="display", data_read="1"), h.p("I'm in New York and open to AI/ML engineer and forward deployed engineer roles.", cls="bio", data_read="1"), cls="hello"),
        h.div(h.a(EMAIL, href=f"mailto:{EMAIL}", cls="btn main"), button("Copy email", id="copy-email", data_copy=EMAIL), h.a("LinkedIn", href=LINKEDIN, cls="btn"), h.a("GitHub", href=GITHUB, cls="btn"), cls="row after"),
        kind="intro", long=1.7))])


def footer() -> Markup:
    return h.footer(
        h.div(h.p("Every scene is real geometry, drawn live at your screen's own resolution. The laptop was modelled in Python, the page is written by Python, and Python runs inside it."),
              h.p("Press X to see how it's built."), cls="wrap"), cls="night foot")


ORDER = (hero, walmart, google, microsoft, agent, systems, about, contact)
SIGNALS = {"arrow": TICK, "cross": CROSS, "go": ARROW}
