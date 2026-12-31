"""单个素材的摄影棚：python modeling/studio.py shoes [--angle 35] [--out 文件]
只搭建一个素材并近距离渲染，方便逐个打磨。素材列表见 STUDIO。"""
import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from lib import geom, layout, lighting, materials, textures  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("names", nargs="+")
ap.add_argument("--angle", type=float, default=35)
ap.add_argument("--pitch", type=float, default=22)
ap.add_argument("--zoom", type=float, default=1)
ap.add_argument("--size", default="900x700")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--work", default=os.path.join(HERE, ".work"))
ap.add_argument("--out", default="")
a = ap.parse_args()

from assets import STUDIO  # noqa: E402

tex = os.path.join(a.work, "tex")
if not os.path.exists(os.path.join(tex, "smudge.png")) or os.path.getmtime(os.path.join(HERE, "lib", "textures.py")) > os.path.getmtime(os.path.join(tex, "smudge.png")):
    textures.build(tex)
L = layout.load(os.path.join(HERE, "dimensions.json"))
for name in a.names:
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    geom.OBJECTS.clear()
    materials.build(L.D, tex)
    geom.TEX_SIZE = materials.TEX
    STUDIO[name](L)
    pts = np.array([tuple(o.matrix_world @ Vector(c)) if False else tuple(Vector(o.location) + Vector(c)) for o in geom.OBJECTS for c in o.bound_box])
    lo, hi = pts.min(0), pts.max(0)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in geom.OBJECTS)
    c, r = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo)) / 2
    g = geom.Mesh("Ground")
    g.box((c.x - 30 * r, c.y - 30 * r, lo[2] - .06), (c.x + 30 * r, c.y + 30 * r, lo[2] - .0005), "studio", 0)
    m = bpy.data.materials.new("studio")
    m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.42, .42, .41, 1)
    g.done({})
    sc = lighting.cycles(a.samples)
    sc.cycles.use_denoising = True
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.32, .33, .35, 1)
    for loc, e, s in (((-2.2, -2.0, 3.2), 95, 1.6), ((2.8, -.6, 1.8), 34, 1.2), ((.4, 3.0, 2.6), 60, 1.0)):
        d = bpy.data.lights.new("l", "AREA")
        d.energy, d.size = e * r * r * .95, s * r
        o = bpy.data.objects.new("l", d)
        o.location = c + Vector(loc) * r
        o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new("c")
    cam.lens = 60
    cam.clip_start = .01
    o = bpy.data.objects.new("c", cam)
    W, H = map(int, a.size.split("x"))
    y, p = math.radians(a.angle), math.radians(a.pitch)
    dist = r / math.tan(math.atan(18 / 60 * min(1, H / W))) * 1.02 / a.zoom
    o.location = c + Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * dist
    o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = a.out or os.path.join(a.work, "studio", f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"STUDIO {name}: {len(geom.OBJECTS) - 1} objects, {tris} tris, {time.time() - t:.0f}s", flush=True)
