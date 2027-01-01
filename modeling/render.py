"""出静态图：python modeling/render.py [机位...] [--long 2560] [--samples 256] [--mood day|sun]
机位见 modeling/views.json，不写就全部渲染。有 N 卡或 A 卡时自动用显卡。"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from lib import layout, lighting, scene, stills  # noqa: E402

V = json.load(open(os.path.join(HERE, "views.json"), encoding="utf-8"))
ap = argparse.ArgumentParser()
ap.add_argument("views", nargs="*", default=[], help="、".join(V))
ap.add_argument("--long", type=int, default=2560, help="长边像素")
ap.add_argument("--samples", type=int, default=0, help="默认平时 256，阳光 1024（光束需要更多采样才干净）")
ap.add_argument("--mood", choices=["day", "sun"], default="day", help="day 平时；sun 阳光照进来的光束")
ap.add_argument("--haze", type=float, default=.010, help="阳光氛围里浮尘的浓度")
ap.add_argument("--exposure", type=float, default=None)
ap.add_argument("--crop", default="", help="只渲染一块：左,上,右,下，都是 0..1")
ap.add_argument("--plain", action="store_true", help="不加绒毛和镜头效果")
ap.add_argument("--work", default=os.path.join(HERE, ".work"))
ap.add_argument("--reuse", action="store_true", help="直接用上次保存的 room.blend，不重新搭建")
ap.add_argument("--out", default=os.path.join(HERE, "..", "renders"))
a = ap.parse_args()

blend = os.path.abspath(os.path.join(a.work, "room.blend"))
if a.reuse and os.path.exists(blend):
    bpy.ops.wm.open_mainfile(filepath=blend)
    L = layout.load(os.path.join(HERE, "dimensions.json"))
else:
    L = scene.build(a.work)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
if not a.plain:
    stills.fuzz()
    stills.clear()
lighting.setup(L, a.mood)
lighting.hide_backdrop()
sc = lighting.cycles(a.samples or (1024 if a.mood == "sun" else 256))
if a.mood == "sun":
    lighting.haze(L, a.haze)
    sc.cycles.adaptive_threshold = .01
sc.cycles.use_denoising = True
lighting.look(contrast="AgX - Medium High Contrast" if a.mood == "sun" else "AgX - Medium High Contrast", exposure=a.exposure if a.exposure is not None else (1.9 if a.mood == "sun" else .65))
os.makedirs(a.out, exist_ok=True)
for name in a.views or V:
    v, t = V[name], time.time()
    stills.camera(v, a.long)
    if a.crop:
        x0, y0, x1, y1 = map(float, a.crop.split(","))
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0
    roof = [o for o in bpy.data.objects if v.get("top") and (o.name.startswith(("Ceiling", "Light_", "Fan_", "AirCond", "Corridor", "Backdrop")))]
    slot = [(o, i) for o in bpy.data.objects if v.get("top") and o.type == "MESH" and o.name in ("Balcony_Walls", "Bathroom_Walls") for i, m in enumerate(o.data.materials) if m and m.name == "ceiling"]
    for o in roof:
        o.hide_render = True
    if slot:
        import bmesh
        for o, i in slot:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == i], context="FACES")
            bm.to_mesh(o.data)
            bm.free()
    sc.render.film_transparent = bool(v.get("top"))
    f = os.path.abspath(os.path.join(a.out, v["title"] + ("-阳光" if a.mood == "sun" else "") + ".png"))
    sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    if v.get("top"):
        from PIL import Image
        i = Image.open(f).convert("RGBA")
        b = Image.new("RGB", i.size, (228, 231, 234))
        b.paste(i, (0, 0), i)
        b.save(f)
    elif not a.plain:
        stills.lens(f)
    print(f"完成 {os.path.basename(f)}，{time.time() - t:.0f} 秒", flush=True)
