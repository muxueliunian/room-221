"""展开光照贴图 UV、烘焙、降噪、导出 GLB。"""
import json
import math
import os
import time
import bpy
import numpy as np
from PIL import Image
from . import geom, lighting

SCALE = 2.6          # 贴图里 1.0 代表的亮度，网页端乘回来


def select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def unwrap(obs, size):
    for o in obs:
        lm = o.data.uv_layers.new(name="Lightmap")
        o.data.uv_layers.active = lm
    select(obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="FRACTION", margin=2.2 / size, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def denoise(src, dst, size):
    """用合成器里的 OpenImageDenoise 处理浮点图。"""
    sc = bpy.data.scenes.new("denoise")
    ng = bpy.data.node_groups.new("dn", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    im = ng.nodes.new("CompositorNodeImage")
    im.image = bpy.data.images.load(src)
    dn = ng.nodes.new("CompositorNodeDenoise")
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(im.outputs["Image"], dn.inputs["Image"])
    ng.links.new(dn.outputs["Image"], out.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
    cam = bpy.data.objects.new("dncam", bpy.data.cameras.new("dncam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH" if False else "CYCLES"
    sc.cycles.samples = 1
    sc.render.resolution_x = sc.render.resolution_y = size
    s = sc.render.image_settings
    s.file_format, s.color_depth = "OPEN_EXR", "32"
    sc.render.filepath = dst
    bpy.ops.render.render(write_still=True, scene=sc.name)
    bpy.data.scenes.remove(sc)


def bake_atlas(name, obs, size, samples, work):
    t = time.time()
    sc = lighting.cycles(samples)
    im = bpy.data.images.new(f"lm_{name}", size, size, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    # 合并成一个临时网格，只烘一次
    dg = bpy.context.evaluated_depsgraph_get()
    copies = []
    for o in obs:
        c = o.copy()
        c.data = o.data.copy()
        sc.collection.objects.link(c)
        copies.append(c)
        o.hide_render = True
    select(copies)
    if len(copies) > 1:
        bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.data.uv_layers.active = j.data.uv_layers["Lightmap"]
    for m in {s.material for s in j.material_slots if s.material}:
        nt = m.node_tree
        n = nt.nodes.new("ShaderNodeTexImage")
        n.name, n.image = "__bake", im
        nt.nodes.active = n
    b = sc.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color = False
    b.margin, b.margin_type = 5, "EXTEND"
    select([j])
    bpy.ops.object.bake(type="DIFFUSE", use_clear=True)
    for m in {s.material for s in j.material_slots if s.material}:
        m.node_tree.nodes.remove(m.node_tree.nodes["__bake"])
    raw = os.path.join(work, f"lm_{name}_raw.exr")
    im.filepath_raw, im.file_format = raw, "OPEN_EXR"
    im.save()
    bpy.data.objects.remove(j)
    for o in obs:
        o.hide_render = False
    print(f"  baked {name}: {time.time() - t:.0f}s", flush=True)
    dst = os.path.join(work, f"lm_{name}_dn.exr")
    denoise(raw, dst, size)
    d = bpy.data.images.load(dst)
    a = np.empty(size * size * 4, "f4")
    d.pixels.foreach_get(a)
    return a.reshape(size, size, 4)[::-1, :, :3]


def encode(a, path):
    x = np.clip(a / SCALE, 0, 1)
    s = np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055)
    Image.fromarray((s * 255 + .5).astype("uint8")).save(path, quality=88, method=6)
    print(f"  {os.path.basename(path)} {os.path.getsize(path) // 1024} KB, 95%={np.percentile(a, 95):.2f} max={a.max():.2f}")


def run(L, objects, colliders, a):
    os.makedirs(a.out, exist_ok=True)
    lighting.setup(L)
    lighting.hide_backdrop()
    groups = {}
    for o in objects:
        groups.setdefault(o["atlas"], []).append(o)
    names = [g for g in ("room", "small", "wet") if g in groups]
    for g in names:
        unwrap(groups[g], a.size)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.work, "room_uv.blend"))
    for g in names:
        if a.only and g not in a.only.split(","):
            continue
        encode(bake_atlas(g, groups[g], a.size, a.samples, a.work), os.path.join(a.out, f"light_{g}.webp"))
    export(L, objects, colliders, a)


def export(L, objects, colliders, a):
    for o in objects:
        if o["atlas"] != "none":
            o.data.uv_layers.active = o.data.uv_layers["UVMap"]
            o.data.uv_layers["UVMap"].active_render = True
    select(objects)
    glb = os.path.join(a.work, "room_raw.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_extras=True, export_yup=True, export_apply=False,
                              export_animations=False, export_lights=False, export_cameras=False, export_tangents=False, export_vertex_color="NONE",
                              export_image_format="WEBP", export_image_quality=86)
    d = L.D
    # 网页坐标：x=x，z=-y（朝里为正），y=高度
    man = dict(
        lightScale=SCALE,
        height=d["room"]["height"],
        bounds=dict(x0=L.x0 - .12, x1=L.x1 + .12, z0=-(L.bal + .12), z1=-L.py0 + .12),
        colliders=[dict(x0=c["x0"], x1=c["x1"], z0=round(-c["y1"], 3), z1=round(-c["y0"], 3), y0=c["z0"], y1=c["z1"], tag=c["tag"]) for c in colliders],
        places=[
            dict(id="entry", name="大门通道", x=.45, z=-L.py0 - .45, yaw=0, pitch=-4),
            dict(id="room", name="主房间", x=.05, z=4.35, yaw=0, pitch=-8),
            dict(id="desk", name="书桌区", x=.25, z=2.3, yaw=205, pitch=-10),
            dict(id="balcony", name="阳台", x=-.25, z=-.62, yaw=-90, pitch=-24),
            dict(id="bath", name="厕所", x=L.bx1 - .28, z=-(L.bdoor0 + .30), yaw=125, pitch=-26),
        ],
        doors=[
            dict(node="BalconyDoor_Leaf", x=.04, z=0, near=1.15),
            dict(node="BathroomDoor_Leaf", x=L.pw - .06, z=-(L.bdoor0 + L.bdoor1) / 2, near=.85),
        ],
        rooms=[
            dict(name="主房间", x0=L.x0, x1=L.x1, z0=0, z1=-L.y0),
            dict(name="通道", x0=L.pw, x1=L.x1, z0=-L.y0, z1=-L.py0),
            dict(name="厕所", x0=L.x0, x1=L.pw, z0=-L.py1, z1=-L.py0),
            dict(name="阳台", x0=L.x0, x1=L.x1, z0=-L.bal, z1=0),
        ],
    )
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("exported", os.path.getsize(glb) // 1024, "KB raw glb")
