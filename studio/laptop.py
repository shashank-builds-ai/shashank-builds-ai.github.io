"""A slim aluminium laptop, modelled from scratch for the opening. All measurements in centimetres.

It is a design of its own: no maker's logo, only the owner's initials, polished into the lid.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import cut, flat_normals, fresh, slab, text, triangles, write  # noqa: E402

W, D, R = 31.0, 21.2, 1.25              # footprint and corner radius
BASE, LID, GAP = 1.02, .40, .045        # thickness of each half, and the line between them
HINGE = (D / 2 - .52, BASE + .02)       # y, z of the axis the lid turns on
SCREEN = (29.7, 18.56, .75)             # the lit area, and how far it stops from the lid's front edge
PITCH, CAP = 1.86, 1.62
KEYS_AT = (-14.5 * PITCH / 2, 7.95)      # left edge and top edge of the keyboard


def keyboard() -> list[dict]:
    """Every key: where it sits, how big it is, what it says."""
    rows = [
        (.55, [("esc", 1.5)] + [(f"F{i}", 1) for i in range(1, 13)] + [("", 1)]),
        (1, [(c, 1) for c in "`1234567890-="] + [("delete", 1.5)]),
        (1, [("tab", 1.5)] + [(c, 1) for c in "QWERTYUIOP[]\\"]),
        (1, [("caps", 1.8)] + [(c, 1) for c in "ASDFGHJKL;'"] + [("return", 1.7)]),
        (1, [("shift", 2.35)] + [(c, 1) for c in "ZXCVBNM,./"] + [("shift", 2.15)]),
        (1, [("fn", 1), ("ctrl", 1), ("alt", 1), ("cmd", 1.25), ("", 5), ("cmd", 1.25), ("alt", 1), ("left", 1), ("updown", 1), ("right", 1)]),
    ]
    keys, y = [], KEYS_AT[1]
    for tall, row in rows:
        x, h = KEYS_AT[0], PITCH * tall
        for label, wide in row:
            w = PITCH * wide
            if label == "updown":
                for k, name in enumerate(("up", "down")):
                    keys.append({"t": name, "x": x + w / 2, "y": y - h * (.25 + .5 * k), "w": w - (PITCH - CAP), "h": h / 2 - (PITCH - CAP) * .5})
            else:
                keys.append({"t": label, "x": x + w / 2, "y": y - h / 2, "w": w - (PITCH - CAP), "h": h - (PITCH - CAP)})
            x += w
        y -= h
    return keys


def slot(x, y, z, size, radius, depth, axis="x"):
    """A rounded hole to cut into a side."""
    ob = slab("slot", size[0], size[1], -depth, depth, radius, 0, 0, corner=8)
    ob.rotation_euler = (math.pi / 2, 0, math.pi / 2) if axis == "x" else (math.pi / 2, 0, 0); ob.location = (x, y, z)
    bpy.context.view_layer.update(); return ob


def build() -> dict:
    fresh()
    f = {}
    # ---- lower half
    base = slab("base", W, D, 0, BASE, R, top=.10, bottom=.34, corner=16, segments=6)
    for y in (5.6, 3.9):
        cut(base, slot(-W / 2, y, BASE * .52, (.86, .30), .149, .55))
    cut(base, slot(-W / 2, 7.55, BASE * .52, (1.35, .34), .10, .4))
    cut(base, slot(W / 2, 5.6, BASE * .52, (.86, .30), .149, .55)); cut(base, slot(W / 2, 3.95, BASE * .52, (.36, .36), .179, .9))
    notch = slab("notch", 9.4, 1.3, BASE - .30, BASE + .4, .62, 0, .28, corner=12, cy=-D / 2 - .02); cut(base, notch)
    well = slab("well", 14.5 * PITCH + .22, 5.55 * PITCH + .22, BASE - .13, BASE + .5, .38, 0, .03, corner=10, cx=KEYS_AT[0] + (14.5 * PITCH) / 2, cy=KEYS_AT[1] - 5.55 * PITCH / 2); cut(base, well)
    f["base"] = base
    pad = slab("pad", 12.6, 7.3, BASE - .03, BASE + .004, .62, top=.02, bottom=0, corner=12, cy=-D / 2 + 4.5); f["pad"] = pad
    groove = slab("groove", 12.7, 7.4, BASE - .06, BASE + .0012, .68, 0, 0, corner=12, cy=-D / 2 + 4.5); f["groove"] = groove
    # ---- hinge: a dark barrel between the two halves
    bar = slab("hinge", 26.4, .92, -.46, .46, .10, .3, .3, corner=6); bar.location = (0, HINGE[0], HINGE[1] - .06); bpy.context.view_layer.update(); f["hinge"] = bar
    # ---- lid, modelled closed; the page turns it about the hinge
    z0 = BASE + GAP
    lid = slab("lid", W, D, z0, z0 + LID, R, top=.17, bottom=.07, corner=16, segments=6); f["lid"] = lid
    glass = slab("glass", W - .62, D - .62, z0 - .012, z0 + .05, R - .3, 0, .012, corner=14); f["glass"] = glass
    gasket = slab("gasket", W - .36, D - .36, z0 - .022, z0 + .02, R - .16, 0, .02, corner=12); f["gasket"] = gasket
    # ---- the owner's initials, a hair above the metal and polished
    mark = text("SN", Path(__file__).with_name("mona-wide-600.ttf"), 2.9, .004, (0, .2, z0 + LID + .003), spacing=.94, resolution=14); f["mark"] = mark
    # ---- a polished line where the lid meets the hand
    return f


def main():
    parts = {}
    for name, ob in build().items():
        p, n = triangles(ob, 40); parts[name] = flat_normals(p, n) if name not in ("hinge",) else (p, n)
    write("laptop", parts, {"size": {"w": W, "d": D, "base": BASE, "lid": LID, "gap": GAP, "hinge": HINGE, "screen": SCREEN}, "keys": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in key.items()} for key in keyboard()]})


if __name__ == "__main__":
    main()
