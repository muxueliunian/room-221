"""展开光照贴图 UV、烘焙、降噪、导出 GLB。"""
import json
import math
import os
import time
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from . import geom, lighting, materials

SCALE = 2.6          # 贴图里 1.0 代表的亮度，网页端乘回来


def select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def inside(L, p, e=.03):
    """点是否在可以走到或看到的空间里"""
    x, y, z = p
    for x0, x1, y0, y1, z1 in ((L.x0, L.x1, L.y0, 0, L.H), (L.x0, L.x1, L.py0, L.y0, L.ph), (L.x0, L.x1, -L.W, L.bal + L.W + .1, L.D["balcony"]["height"])):
        if x0 - e < x < x1 + e and y0 - e < y < y1 + e and -.12 < z < z1 + e:
            return True
    return False


SHELL = ("Wall_", "Floor_", "Ceiling_", "Balcony_Walls", "Bathroom_Walls", "Corridor")


def cull(L, obs):
    """删掉永远看不到的面：墙体外侧、被埋住的接触面。"""
    verts, polys = [], []
    for o in obs:
        if o["atlas"] == "none":
            continue
        n = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        polys += [[n + i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    dirs = [Vector((math.cos(a) * s, math.sin(a) * s, math.sqrt(1 - s * s))) for s in (.25, .7, .95) for a in (.3, 1.87, 3.44, 5.01)]
    total = 0
    for o in obs:
        if o["atlas"] == "none":
            continue
        kill = []
        for p in o.data.polygons:
            pts = [o.matrix_world @ o.data.vertices[i].co for i in p.vertices]
            nrm = p.normal
            c = sum(pts, Vector()) / len(pts)
            if o.name.startswith(SHELL):
                top = nrm.z > .9 and c.z > 1 and o.name.startswith(("Wall_", "Bath"))
                if not top and not inside(L, c + nrm * .06):
                    kill.append(p.index)
                    continue
                if o.name.startswith(("Wall_Left", "Wall_Right")):
                    continue
            q = nrm.to_track_quat("Z", "Y")
            smp = [c] + [c.lerp(v, .9) for v in pts]
            if all(((h := tree.ray_cast(s + nrm * .0004, q @ d, .05))[0] is not None and h[3] < .012 / max(d.z, .3)) for s in smp for d in dirs):
                kill.append(p.index)
        if kill:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context="FACES")
            bm.to_mesh(o.data)
            bm.free()
            total += len(kill)
    print(f"culled {total} faces")


def unwrap(obs, size):
    for o in obs:
        lm = o.data.uv_layers.new(name="Lightmap")
        o.data.uv_layers.active = lm
    select(obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in obs:
        seed = o.data.uv_layers.get("LmSeed")
        if seed:
            n = len(o.data.loops) * 2
            s_, l_ = np.empty(n, "f4"), np.empty(n, "f4")
            seed.data.foreach_get("uv", s_)
            o.data.uv_layers["Lightmap"].data.foreach_get("uv", l_)
            k = s_ > -900
            l_[k] = s_[k]
            o.data.uv_layers["Lightmap"].data.foreach_set("uv", l_)
            o.data.uv_layers.remove(seed)
            o.data.uv_layers.active = o.data.uv_layers["Lightmap"]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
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
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.render.resolution_x = sc.render.resolution_y = size
    s = sc.render.image_settings
    s.file_format, s.color_depth = "OPEN_EXR", "32"
    sc.render.filepath = dst
    bpy.ops.render.render(write_still=True, scene=sc.name)
    bpy.data.scenes.remove(sc)


def bake_age(j, size):
    """旧化层：把每个材质临时改成输出“旧化后 / 平铺色”的比值，烘成一张图，之后乘进光照贴图。"""
    im = bpy.data.images.new("age", size, size, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    back = []
    for m in {s.material for s in j.material_slots if s.material}:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        old = out.inputs["Surface"].links[0].from_socket
        em = nt.nodes.get("__age") or nt.nodes.new("ShaderNodeEmission")
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        nt.nodes["__bake"].image = im
        nt.nodes.active = nt.nodes["__bake"]
        back.append((nt, old, out))
    c = bpy.context.scene.cycles
    n, c.samples = c.samples, 24
    bpy.ops.object.bake(type="EMIT", use_clear=True)
    c.samples = n
    for nt, old, out in back:
        nt.links.new(old, out.inputs["Surface"])
    a = np.empty(size * size * 4, "f4")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return np.clip(a.reshape(size, size, 4)[::-1, :, :3], .15, 3)


def bake_atlas(name, obs, size, samples, work, with_age=True):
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
    raw = os.path.join(work, f"lm_{name}_raw.exr")
    im.filepath_raw, im.file_format = raw, "OPEN_EXR"
    im.save()
    age = bake_age(j, size) if with_age else None
    for m in {s.material for s in j.material_slots if s.material}:
        m.node_tree.nodes.remove(m.node_tree.nodes["__bake"])
    bpy.data.objects.remove(j)
    for o in obs:
        o.hide_render = False
    print(f"  baked {name}: {time.time() - t:.0f}s", flush=True)
    dst = os.path.join(work, f"lm_{name}_dn.exr")
    denoise(raw, dst, size)
    d = bpy.data.images.load(dst)
    a = np.empty(size * size * 4, "f4")
    d.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[::-1, :, :3]
    return a if age is None else a * age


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
    cull(L, objects)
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
    used = {m.name for o in objects for m in o.data.materials}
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
        seat=dict(name="上铺电脑桌", x=round(L.seat[0], 3), y=round(L.seat[2], 3), z=round(-L.seat[1], 3), yaw=-14, pitch=-14, down=dict(x=.2, z=2.35)),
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
        details={k: v for k, v in materials.details(d).items() if k in used},
    )
    dd = os.path.join(a.out, "detail")
    os.makedirs(dd, exist_ok=True)
    for n in {v["n"] for v in man["details"].values()} | {"smudge", "wear"}:
        im = Image.open(os.path.join(a.work, "tex", n + ".png")).convert("RGB")
        im.resize((min(im.width, 512),) * 2, Image.LANCZOS).save(os.path.join(dd, n + ".webp"), quality=90, method=6)
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("exported", os.path.getsize(glb) // 1024, "KB raw glb")
