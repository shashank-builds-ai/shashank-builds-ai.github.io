"""Models for the page: Blender builds and bevels them, this file packs them small.

Positions become 16-bit steps inside the model's box, normals become 8-bit, and
the browser draws the result as real geometry, so edges are sharp at any size.
"""

from __future__ import annotations

import base64
import json
import math
from pathlib import Path

import bpy
import numpy as np


def fresh(sky=(0, 0, 0), strength=0.):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"
    w = bpy.data.worlds.new("sky"); s.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*sky, 1); bg.inputs[1].default_value = strength
    return s


def slab(name, w, d, z0, z1, r, top=.1, bottom=.1, corner=14, segments=5, cx=0., cy=0.):
    """A rounded plate: straight sides, round corners, and softened top and bottom edges."""
    a = np.concatenate([np.linspace(k * math.pi / 2, (k + 1) * math.pi / 2, corner) for k in range(4)])
    centre = np.repeat([[w / 2 - r, d / 2 - r], [-w / 2 + r, d / 2 - r], [-w / 2 + r, -d / 2 + r], [w / 2 - r, -d / 2 + r]], corner, 0)
    ring = centre + r * np.c_[np.cos(a), np.sin(a)] + [cx, cy]; n = len(ring)
    verts = [(*p, z0) for p in ring] + [(*p, z1) for p in ring]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    big = max(top, bottom)
    if big > 0:
        at = me.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
        for e in me.edges:
            z = [me.vertices[i].co.z for i in e.vertices]
            at.data[e.index].value = top / big if min(z) > (z0 + z1) / 2 else bottom / big if max(z) < (z0 + z1) / 2 else 0
        m = ob.modifiers.new("edge", "BEVEL"); m.width = big; m.segments = segments; m.limit_method = "WEIGHT"; m.use_clamp_overlap = False; m.harden_normals = False
    return ob


def cut(ob, tool, op="DIFFERENCE"):
    m = ob.modifiers.new("cut", "BOOLEAN"); m.operation = op; m.object = tool; m.solver = "EXACT"; tool.hide_render = True
    return ob


def text(body, font, size, depth, at=(0, 0, 0), spacing=1., resolution=6, bevel=0.):
    cu = bpy.data.curves.new(body, "FONT"); cu.body = body; cu.font = bpy.data.fonts.load(str(font)); cu.size = size; cu.extrude = depth; cu.align_x = cu.align_y = "CENTER"; cu.space_character = spacing; cu.resolution_u = resolution; cu.bevel_depth = bevel
    ob = bpy.data.objects.new(body, cu); ob.location = at; bpy.context.scene.collection.objects.link(ob)
    return ob


def triangles(ob, smooth=35.):
    """The finished surface: corner positions and corner normals, three per triangle."""
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    me.transform(ob.matrix_world)
    try:
        me.shade_smooth_by_angle(angle=math.radians(smooth))
    except Exception:
        me.shade_smooth()
    me.calc_loop_triangles()
    loops = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", loops)
    vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    nr = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", nr)
    return co.reshape(-1, 3)[vi[loops]], nr.reshape(-1, 3)[loops]


def flat_normals(p, n, axis=2, limit=.9995):
    """Large flat faces get exactly flat normals, so reflections on them stay straight."""
    a = p.reshape(-1, 3, 3); g = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); size = np.linalg.norm(g, axis=1); g = g / np.maximum(size, 1e-12)[:, None]
    keep = (np.abs(g[:, axis]) > limit) & (size > .02); m = n.reshape(-1, 3, 3).copy(); m[keep] = g[keep][:, None]
    return p, m.reshape(-1, 3)


def pack(parts: dict[str, tuple[np.ndarray, np.ndarray]]) -> dict:
    """{name: (points, normals)} to a compact, shared-vertex form."""
    out = {}
    for name, (p, n) in parts.items():
        lo, hi = p.min(0), p.max(0); span = np.maximum(hi - lo, 1e-6)
        q = np.round((p - lo) / span * 65535).astype(np.uint16); m = np.clip(np.round(n * 127), -127, 127).astype(np.int8)
        key = np.concatenate([q.view(np.uint8).reshape(len(q), -1), m.view(np.uint8).reshape(len(m), -1)], 1)
        uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); idx = rank[inv.ravel()]
        q, m = q[first[order]], m[first[order]]
        idx = idx.astype(np.uint16 if len(q) < 65536 else np.uint32)
        enc = lambda a: base64.b64encode(a.tobytes()).decode()
        out[name] = {"lo": [round(float(v), 5) for v in lo], "span": [round(float(v), 5) for v in span], "p": enc(q), "n": enc(m), "i": enc(idx), "wide": bool(len(q) >= 65536), "count": len(q), "tris": len(idx) // 3}
    return out


def write(name: str, parts: dict, extra: dict | None = None, folder: Path | None = None) -> int:
    folder = folder or Path(__file__).resolve().parent.parent / "web" / "models"; folder.mkdir(parents=True, exist_ok=True)
    data = {"parts": pack(parts), **(extra or {})}; body = f'MODEL("{name}",{json.dumps(data, separators=(",", ":"))});\n'
    (folder / f"{name}.js").write_text(body)
    print(name, len(body) // 1024, "KB", {k: v["tris"] for k, v in data["parts"].items()})
    return len(body)
