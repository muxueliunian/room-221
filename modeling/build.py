"""给网页生成模型：python modeling/build.py [--samples 256] [--size 2048]
读取 modeling/dimensions.json，把光照贴图、细节贴图、manifest.json 和待压缩的模型写到 modeling/.work/web/。
接着运行 npm run optimize，全部检查通过才会替换 public/models/。一条命令全做完：npm run bake。有 N 卡或 A 卡时自动用显卡。"""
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
ap.add_argument("--skip-light", action="store_true", help="不重新烘焙，沿用上次的光照，只重新导出模型和贴图")
ap.add_argument("--work", default=os.path.join(HERE, ".work"))
ap.add_argument("--out", default=None, help="中间结果目录，默认是 --work 下的 web")
a = ap.parse_args()
a.out = a.out or os.path.join(a.work, "web")

L = scene.build(a.work, a.stats)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.work, "room.blend")))
if not a.no_bake:
    bake.run(L, geom.OBJECTS, geom.COLLIDERS, a)
