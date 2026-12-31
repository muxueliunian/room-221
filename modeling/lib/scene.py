"""搭建整个房间。build.py（烘焙）和 render.py（静态图）共用。"""
import os
import time
import bpy
from . import bunk_setup, dressing, furniture, geom, layout, materials, room, textures, wet

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def eyes(L):
    """参观的人会站到、蹲到、坐到的位置"""
    at = [(x, y, z) for x in (-.35, .1, .55) for y in (-.5, -1.6, -2.8, -4.3) for z in (.3, .9, 1.6, 2.6)]
    at += [(x, L.bal / 2, z) for x in (L.x0 + .4, -.4, .5) for z in (.3, .9, 1.6)]
    at += [((L.pw + L.pc) / 2 + dx, L.py0 + d, z) for dx in (-.1, .25) for d in (.35, 1.1, 1.8) for z in (.3, .9, 1.6)]
    at += [((L.bx0 + L.bx1) / 2 + dx, (L.py0 + L.py1) / 2 + dy, z) for dx in (-.35, .25) for dy in (-.35, .35) for z in (.4, 1.0, 1.6)]
    return at + [tuple(L.seat)]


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
    t = time.time()
    bpy.context.view_layer.update()
    n = geom.orient(geom.OBJECTS, eyes(L), {"glass", "water_bottle", "water", "film_clear"})
    print(f"面的朝向检查：翻正 {n} 个面，{time.time() - t:.0f} 秒", flush=True)
    tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    if stats:
        for o in sorted(geom.OBJECTS, key=lambda o: -len(o.data.loops)):
            print(f"  {o.name:28s} {tris(o)}")
    print(f"共 {len(geom.OBJECTS)} 件，{sum(map(tris, geom.OBJECTS))} 个三角面", flush=True)
    return L
