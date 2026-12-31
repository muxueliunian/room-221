"""搭建整个房间。build.py（烘焙）和 render.py（静态图）共用。"""
import os
import time
import bpy
from . import bunk_setup, dressing, furniture, geom, layout, materials, room, textures, wet

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def build(work, stats=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(work, exist_ok=True)
    L = layout.load(os.path.join(ROOT, "dimensions.json"))
    materials.build(L.D, textures.build(os.path.join(work, "tex")))
    geom.OBJECTS.clear()
    geom.COLLIDERS.clear()
    geom.TEX_SIZE = materials.TEX
    for mod in (room, furniture, wet, dressing, bunk_setup):
        n, t = len(geom.OBJECTS), time.time()
        mod.build(L)
        if mod in (dressing, bunk_setup):
            for o in geom.OBJECTS[n:]:
                o["atlas"] = "small"
        print(f"{mod.__name__}: {len(geom.OBJECTS) - n} 件，{time.time() - t:.0f} 秒", flush=True)
    tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    if stats:
        for o in sorted(geom.OBJECTS, key=lambda o: -len(o.data.loops)):
            print(f"  {o.name:28s} {tris(o)}")
    print(f"共 {len(geom.OBJECTS)} 件，{sum(map(tris, geom.OBJECTS))} 个三角面", flush=True)
    return L
