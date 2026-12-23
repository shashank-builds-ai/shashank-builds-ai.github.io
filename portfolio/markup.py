"""A very small HTML builder.

    h.p("Five & counting", cls="lead")  ->  <p class="lead">Five &amp; counting</p>

Text is escaped unless it is already Markup, so content can never break the page.
"""

from __future__ import annotations

from html import escape

VOID = {"br", "hr", "img", "input", "link", "meta", "source"}


class Markup(str):
    """A string that is already safe HTML."""

    def __add__(self, other: str) -> "Markup":
        return Markup(str.__add__(self, _render(other)))


def raw(html: str) -> Markup:
    return Markup(html)


def _render(child) -> str:
    if child is None or child is False:
        return ""
    if isinstance(child, Markup):
        return str(child)
    if isinstance(child, (list, tuple)) or hasattr(child, "__next__"):
        return "".join(_render(c) for c in child)
    return escape(str(child), quote=False)


def _attributes(attrs: dict) -> str:
    out = []
    for key, value in attrs.items():
        if value is None or value is False:
            continue
        name = {"cls": "class", "for_": "for", "type_": "type"}.get(key, key.rstrip("_").replace("_", "-"))
        out.append(f" {name}" if value is True else f' {name}="{escape(str(value))}"')
    return "".join(out)


class _Tags:
    def __getattr__(self, name: str):
        tag = name.rstrip("_")

        def make(*children, **attrs) -> Markup:
            opening = f"<{tag}{_attributes(attrs)}>"
            return Markup(opening if tag in VOID else f"{opening}{_render(children)}</{tag}>")

        return make


h = _Tags()


def join(*parts) -> Markup:
    return Markup(_render(parts))
