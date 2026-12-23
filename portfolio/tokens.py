"""The design system.

Two surfaces and five lights. Night is a dark room with the film running; paper
is the lights coming up to read something. Colour belongs to the picture: the
interface is black and white, and the only colours it uses are the status lights
found on any server rack.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Surface:
    name: str
    bg: str
    ink: str
    soft: str        # secondary text
    line: str
    panel: str       # one step up from the background
    raised: str      # two steps up: controls
    go: str
    info: str
    wait: str
    stop: str


SURFACES: dict[str, Surface] = {
    "night": Surface("night", "#000000", "#f4f6f7", "#a9b1b6", "#2b3135", "#0b0e10", "#191e21", "#6ef0ae", "#8cc8ff", "#ffc46b", "#ff7466"),
    "paper": Surface("paper", "#eef0f1", "#050708", "#4a5257", "#c3c9cc", "#ffffff", "#dfe3e5", "#0a6f44", "#1459b3", "#7c4a00", "#b32113"),
}

# in the order they play; the laptop returns at the end
SCENES = ("laptop", "store", "sorter", "dock", "rack", "plan", "road", "marbles", "hall", "cube")

TYPE = {
    "display": "600 clamp(2.9rem, 10.2vw, 14rem)/.96 var(--wide)",
    "title": "600 clamp(2.3rem, 6.2vw, 7.6rem)/.96 var(--wide)",
    "head": "560 clamp(1.9rem, 3.1vw, 3.5rem)/1.06 var(--face)",
    "sub": "560 clamp(1.35rem, 1.7vw, 1.85rem)/1.16 var(--face)",
    "lead": "420 clamp(1.08rem, 1.24vw, 1.36rem)/1.5 var(--face)",
    "body": "420 1.0625rem/1.6 var(--face)",
    "small": "460 .925rem/1.5 var(--face)",
    "figure": "520 clamp(2.9rem, 4.9vw, 5.2rem)/1 var(--face)",
}


def _linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def luminance(colour: str) -> float:
    r, g, b = (_linear(int(colour[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def turn(pull: float = 9, soft: float = .25, seconds: float = .95, steps: int = 24) -> str:
    """The spring that turns a page (web/js/show.js), as a CSS easing: a soft start, a slow end, and never past it."""
    fine, x, v, path = 10, 0.0, 0.0, [0.0]
    dt = seconds / steps / fine
    for i in range(1, steps * fine + 1):                       # the same steps as the film takes, only smaller
        grip = pull * (soft + (1 - soft) * min(1, i * dt / soft))
        gap, ease = x - 1.004, math.exp(-grip * dt)
        push = (v + grip * gap) * dt
        x, v = 1.004 + (gap + push) * ease, (v - grip * push) * ease
        path.append(min(1.0, x))
    return "linear(" + ",".join(f"{path[i * fine] / path[-1]:.4g}" for i in range(steps + 1)) + ")"


def css() -> str:
    """Every token as a custom property, one block per surface."""
    out = [":root{--face:'Mona Sans',system-ui,sans-serif;--wide:'Mona Wide','Mona Sans',system-ui,sans-serif;--mono:'Geist Mono',ui-monospace,Menlo,monospace;"
           + "".join(f"--{name}:{value};" for name, value in TYPE.items()) + f"--turn:{turn()}" + "}"]
    for name, s in SURFACES.items():
        out.append(f".{name}{{" + "".join(f"--{k}:{getattr(s, k)};" for k in ("bg", "ink", "soft", "line", "panel", "raised", "go", "info", "wait", "stop"))
                   + "background:var(--bg);color:var(--ink)}")
    return "\n".join(out)
