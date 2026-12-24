"""Shared parts: acts and beats of the film, buttons, switches and dials."""

from __future__ import annotations

from .content import Job, project
from .markup import Markup, h, raw

TICK = raw('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.6 4.6 4.6L19.4 7.4" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
CROSS = raw('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6.4 6.4 11.2 11.2M17.6 6.4 6.4 17.6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>')
ARROW = raw('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M12.5 6 18.5 12l-6 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def button(label: str, href: str = "", *, kind: str = "", **attrs) -> Markup:
    """A link when it goes somewhere, a real button when it does something."""
    cls = f"btn {kind}".strip()
    return h.a(label, cls=cls, href=href, **attrs) if href else h.button(label, cls=cls, type_="button", **attrs)


def beat(id_: str, scene: str, *children, long: float = 1.6, kind: str = "work", name: str = "") -> Markup:
    """One moment of an act: the 3D scene behind it, and how many screens of scrolling it lasts."""
    return h.article(*children, id=id_, cls=f"beat {kind}", data_scene=scene, data_long=long, data_name=name or None)


def act(id_: str, label: str, beats: list[tuple[str, Markup]]) -> Markup:
    """A section that stays put while its beats play, with a tick for each beat."""
    ticks = h.nav([h.a(h.span(name), href=f"#{html_id(b)}") for name, b in beats], cls="ticks", aria_label=f"Parts of {label}") if len(beats) > 1 else None
    return h.section(h.div([b for _, b in beats], ticks, cls="stick"), id=id_, cls="act night", aria_label=label)


def html_id(markup: Markup) -> str:
    return markup.split('id="', 1)[1].split('"', 1)[0]


def opening(job: Job) -> tuple[str, Markup]:
    """The title of a chapter: where, what, when, and what it came to."""
    figures = h.dl([h.div(h.dt(figure), h.dd(meaning)) for figure, meaning in job.figures], cls="figures") if job.figures else None
    return "Overview", beat(f"{job.id}-start", job.scene, h.div(
        h.div(h.div(h.h2(job.company, cls="title")), cls="naming"),
        h.div(h.p(h.b(job.title), h.span(job.dates), h.span(job.where), cls="facts"), h.p(job.summary, cls="lead"), cls="about"),
        figures, cls="words"), kind="opening", long=1.5)


def naming(job: Job, index: int) -> Markup:
    """A project's name, under the kind of work it was. The marks show where it stands among the others."""
    work, total = job.work[index], len(job.work)
    bars = h.span([h.i(cls="past" if i < index else "now" if i == index else None) for i in range(total)], cls="bars", aria_hidden="true")
    return h.div(h.div(h.p(bars, h.span(h.span(f"Project {index + 1} of {total}: ", cls="vh"), f"{work.kind} at {job.id.capitalize()}"), cls="count"), h.h3(work.title, cls="head")), cls="naming")


def bullet(job: Job, index: int, id_: str, scene: str, *play, long: float = 1.7, beside: Markup | None = None) -> tuple[str, Markup]:
    """One line of the resume, in its own words, with the scene that shows it and the controls that change it."""
    work = job.work[index]
    return work.title, beat(f"{job.id}-{id_}", scene, h.div(naming(job, index), h.p(work.how), h.div(*play, cls="play") if play else None, cls="words"), beside, long=long)


def switch(label: str, id_: str, on: bool = False) -> Markup:
    return h.label(h.input(type_="checkbox", id=id_, checked=on), h.span(label), cls="switch")


def dial(label: str, id_: str, low: str, high: str, step: str, value: str, shown: str) -> Markup:
    return h.label(h.span(label), h.input(type_="range", id=id_, min=low, max=high, step=step, value=value), h.output(shown, id=f"{id_}-out", for_=id_), cls="dial")


def note(id_: str) -> Markup:
    """A line that says what the scene is doing, for eyes and for screen readers."""
    return h.p(id=id_, cls="readout", aria_live="polite")


def rebuilt(job: Job) -> Markup:
    """Where the same ideas can be read as code."""
    links = [h.a(project(r).name, href=project(r).url) for r in job.repos]
    joined = [x for i, item in enumerate(links) for x in ((" and " if i == len(links) - 1 else ", ") if i else "", item)]
    return h.p("I rebuilt the ideas in the open, on synthetic data: ", *joined, ". No employer code or data.", cls="note")
