"""给网页生成模型：python modeling/build.py [--samples 256] [--size 2048]
读取 modeling/dimensions.json，输出 public/models/ 下的光照贴图、细节贴图、manifest.json，以及待压缩的模型。
接着运行 npm run optimize。有 N 卡或 A 卡时自动用显卡。"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from lib import bake, geom, scene  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--no-bake", action="store_true", help="只搭建并保存 room.blend")
ap.add_argument("--stats", action="store_true", help="列出每个物体的三角面数")
ap.add_argument("--samples", type=int, default=192)
ap.add_argument("--size", type=int, default=2048)
ap.add_argument("--only", default="", help="只烘焙指定图集：room,small,wet")
ap.add_argument("--work", default=os.path.join(HERE, ".work"))
ap.add_argument("--out", default=os.path.join(HERE, "..", "public", "models"))
a = ap.parse_args()

L = scene.build(a.work, a.stats)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.work, "room.blend")))
if not a.no_bake:
    bake.run(L, geom.OBJECTS, geom.COLLIDERS, a)
