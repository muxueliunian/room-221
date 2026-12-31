"""生成模型：python modeling/build.py [--no-bake] [--samples N] [--size 2048] [--work 目录]
读取 modeling/dimensions.json，输出 public/models/ 下的 room.glb、光照贴图和 manifest.json。"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from lib import bunk_setup, dressing, furniture, geom, layout, materials, room, textures, wet  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--no-bake", action="store_true", help="只生成 .blend，不烘焙")
ap.add_argument("--stats", action="store_true", help="列出每个物体的三角面数")
ap.add_argument("--samples", type=int, default=160)
ap.add_argument("--size", type=int, default=2048)
ap.add_argument("--only", default="", help="只烘焙指定图集：room,small,wet")
ap.add_argument("--work", default=os.path.join(HERE, ".work"))
ap.add_argument("--out", default=os.path.join(HERE, "..", "public", "models"))
a = ap.parse_args()

bpy.ops.wm.read_factory_settings(use_empty=True)
os.makedirs(a.work, exist_ok=True)
L = layout.load(os.path.join(HERE, "dimensions.json"))
materials.build(L.D, textures.build(os.path.join(a.work, "tex")))
geom.TEX_SIZE = materials.TEX
for mod in (room, furniture, wet, dressing, bunk_setup):
    n, t = len(geom.OBJECTS), time.time()
    mod.build(L)
    if mod in (dressing, bunk_setup):
        for o in geom.OBJECTS[n:]:
            o["atlas"] = "small"
    print(f"{mod.__name__}: {len(geom.OBJECTS) - n} objects, {time.time() - t:.0f}s", flush=True)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in geom.OBJECTS)
if a.stats:
    for o in sorted(geom.OBJECTS, key=lambda o: -len(o.data.loops)):
        print(f"  {o.name:28s} {sum(len(p.vertices) - 2 for p in o.data.polygons)}")
print(f"objects={len(geom.OBJECTS)} tris={tris}")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.work, "room.blend"))
if not a.no_bake:
    from lib import bake
    bake.run(L, geom.OBJECTS, geom.COLLIDERS, a)
