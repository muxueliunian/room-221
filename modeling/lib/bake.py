"""展开光照贴图 UV、烘焙、降噪、导出 GLB。"""
import json
import math
import os
import shutil
import time
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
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
        clear = [materials.ALPHA.get(s.name, 1) < .6 for s in o.data.materials]        # 透明的东西挡不住后面
        polys += [[n + i for i in p.vertices] for p in o.data.polygons if not clear[p.material_index]]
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
    def pack(even):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        if even:
            bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="FRACTION", margin=2.2 / size, shape_method="AABB")
        bpy.ops.object.mode_set(mode="OBJECT")

    pack(True)
    # 比两个像素还窄的小岛（板材的侧边、线脚）采不到光，单独放宽到约 3 个像素再排一次
    wide = 0
    for o in obs:
        uv = o.data.uv_layers["Lightmap"].data
        q = np.empty(len(uv) * 2, "f4")
        uv.foreach_get("uv", q)
        q = q.reshape(-1, 2)
        lab = islands(o.data)
        n = lab.max() + 1
        lo, hi = np.full((n, 2), 9.0), np.full((n, 2), -9.0)
        np.minimum.at(lo, lab, q)
        np.maximum.at(hi, lab, q)
        k = np.clip(3.2 / size / np.maximum(hi - lo, 1e-7), 1, 400)
        wide += int((k > 1).any(1).sum())
        mid = (lo + hi) / 2
        uv.foreach_set("uv", (mid[lab] + (q - mid[lab]) * k[lab]).astype("f4").ravel())
    pack(False)
    print(f"  {len(obs)} 件展开完成，放宽 {wide} 块窄岛", flush=True)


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


def islands(me):
    """每个面属于哪块 UV 岛（共用同一个 UV 顶点的面算一块）"""
    n = len(me.loops)
    vi, uv = np.empty(n, "i4"), np.empty(n * 2, "f4")
    me.loops.foreach_get("vertex_index", vi)
    me.uv_layers["Lightmap"].data.foreach_get("uv", uv)
    q = np.round(uv.reshape(-1, 2) * 2 ** 18).astype("i8")
    _, k = np.unique(vi.astype("i8") << 40 | q[:, 0] << 20 | q[:, 1], return_inverse=True)
    ls, lt = np.empty(len(me.polygons), "i4"), np.empty(len(me.polygons), "i4")
    me.polygons.foreach_get("loop_start", ls)
    me.polygons.foreach_get("loop_total", lt)
    f = np.repeat(np.arange(len(ls)), lt)
    order = np.concatenate([np.arange(a, a + b) for a, b in zip(ls, lt)]) if not (np.diff(ls) == lt[:-1]).all() else np.arange(n)
    m = len(ls)
    _, lab = connected_components(coo_matrix((np.ones(n, "i1"), (f, m + k[order])), shape=(m + k.max() + 1,) * 2), directed=False)
    out = np.empty(n, "i4")
    out[order] = lab[:m][f]
    return out


def bake_ids(j, size):
    """每个像素属于哪块 UV 岛：给每块岛一个随机色，按同样的边距烘出来。"""
    lab = islands(j.data)
    rgb = np.random.default_rng(0).integers(1, 255, (lab.max() + 1, 3)) / 255
    at = j.data.color_attributes.new("isl", "FLOAT_COLOR", "CORNER")
    at.data.foreach_set("color", np.column_stack([rgb[lab], np.ones(len(lab))]).astype("f4").ravel())
    a = bake_emit(j, size, lambda nt: ("isl",), 1)
    return np.round(a * 255).astype("i8") @ np.array([1, 256, 65536])


def clean(raw, dn, ids):
    """去噪：大面用 OpenImageDenoise 的结果；岛的边缘和小块只在自己的岛里做模糊，不会把旁边别的物体的颜色抹过来。"""
    from scipy import ndimage as nd
    lum = raw.mean(2, keepdims=True)
    raw = raw * np.minimum(1, 9 / np.maximum(lum, 1e-6))
    ok = ids > 0
    # 压在别的东西底下的像素完全采不到光。它们看不见，但会从接缝边上渗出黑线，所以当成空洞，用旁边的颜色补
    d = dn.mean(2)
    top = np.zeros_like(d)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        top = np.maximum(top, np.where(np.roll(ids, (dy, dx), (0, 1)) == ids, np.roll(d, (dy, dx), (0, 1)), 0))
    # 采样少的时候暗处也会有零星的 0，所以看一小片里有光的比例，不看单个像素
    lit, cnt = np.zeros(ids.shape, "f4"), np.zeros(ids.shape, "f4")
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            m = (np.roll(ids, (dy, dx), (0, 1)) == ids) & ok
            cnt += m
            lit += m & np.roll(lum[..., 0] > 1e-4, (dy, dx), (0, 1))
    good = ok & (lit > .12 * cnt) & ((lum[..., 0] > 1e-4) | (d > .35 * top)) & (d > .16 * top)
    acc, wt = np.zeros_like(raw), np.zeros(ids.shape, "f4")
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            g = math.exp(-(dx * dx + dy * dy) / (2 * 1.9 ** 2))
            if g < .02:
                continue
            m = np.roll(good, (dy, dx), (0, 1)) & (np.roll(ids, (dy, dx), (0, 1)) == ids) & ok
            acc += np.roll(raw, (dy, dx), (0, 1)) * (m * np.float32(g))[..., None]
            wt += m * np.float32(g)
    soft = acc / np.maximum(wt, 1e-6)[..., None]
    have = wt > .02
    edge = ok & ~good                      # 空洞边上也不用大面去噪的结果
    for ax in (0, 1):
        q = np.roll(ids, 1, ax) != ids
        edge |= q | np.roll(q, -1, ax)
    k = np.clip((nd.distance_transform_edt(~edge) - 4) / 6, 0, 1).astype("f4")[..., None]
    a = soft * (1 - k) + dn * k
    # 空白处填最近的颜色，远看缩小时不会渗出黑边
    i = nd.distance_transform_edt(~have, return_distances=False, return_indices=True)
    return a[i[0], i[1]].astype("f4")


def bake_emit(j, size, pick, samples):
    """临时把每个材质改成自发光再烘。pick(节点树) 返回发光节点，或 ("属性名",)。"""
    im = bpy.data.images.new("emit", size, size, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    back = []
    for m in {s.material for s in j.material_slots if s.material}:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        old = out.inputs["Surface"].links[0].from_socket
        em = pick(nt)
        if isinstance(em, tuple):
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name = em[0]
            em = nt.nodes.new("ShaderNodeEmission")
            nt.links.new(at.outputs["Color"], em.inputs[0])
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        nt.nodes["__bake"].image = im
        nt.nodes.active = nt.nodes["__bake"]
        back.append((nt, old, out))
    c = bpy.context.scene.cycles
    n, c.samples, ad, c.use_adaptive_sampling = c.samples, samples, c.use_adaptive_sampling, False
    bpy.ops.object.bake(type="EMIT", use_clear=True)
    c.samples, c.use_adaptive_sampling = n, ad
    for nt, old, out in back:
        nt.links.new(old, out.inputs["Surface"])
    a = np.empty(size * size * 4, "f4")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(size, size, 4)[::-1, :, :3]


def bake_age(j, size):
    """旧化层：把每个材质临时改成输出“旧化后 / 平铺色”的比值，烘成一张图，之后乘进光照贴图。"""
    return np.clip(bake_emit(j, size, lambda nt: nt.nodes.get("__age") or nt.nodes.new("ShaderNodeEmission"), 24), .15, 3)


# 一体注塑的椅子、软包和长裤是一整片连续曲面，光照贴图却要拆成很多块，块与块交界处的明暗差会沿着三角形的边露出锯齿。
# 这几件把光照先平均到顶点上，再画回贴图，跨过交界也是连续的；同时去掉低采样留下的斑。
BLEND = ("Chair_", "Pants_Chair", "Backpack_Hung", "Sling_Bag")


def blend_seams(j, a, size):
    me = j.data
    me.calc_loop_triangles()
    nl, nt = len(me.loops), len(me.loop_triangles)
    on = np.empty(len(me.vertices), "f4")
    me.attributes["blend"].data.foreach_get("value", on)
    L, V = np.empty(nt * 3, "i4"), np.empty(nt * 3, "i4")
    me.loop_triangles.foreach_get("loops", L)
    me.loop_triangles.foreach_get("vertices", V)
    L, V = L.reshape(-1, 3), V.reshape(-1, 3)
    k = on[V].min(1) > .5
    if not k.any():
        return a
    L, V = L[k], V[k]
    uv = np.empty(nl * 2, "f4")
    me.uv_layers["Lightmap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)[L]
    co = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    ar = np.linalg.norm(np.cross(co[V[:, 1]] - co[V[:, 0]], co[V[:, 2]] - co[V[:, 0]]), axis=1)
    # 位置相同的点算同一个
    _, same = np.unique(np.round(co * 2e4).astype("i8"), axis=0, return_inverse=True)
    V = same.ravel()[V]
    n = V.max() + 1
    s, w = np.zeros((n, 3)), np.zeros(n)
    for i in range(3):
        for b in (.45, .75):                           # 往三角形里面缩一点取样，不碰岛的边缘
            q = uv[:, i] * b + uv[:, [(i + 1) % 3, (i + 2) % 3]].mean(1) * (1 - b)
            x, y = np.clip((q[:, 0] * size).astype(int), 0, size - 1), np.clip(((1 - q[:, 1]) * size).astype(int), 0, size - 1)
            np.add.at(s, V[:, i], a[y, x] * ar[:, None])
            np.add.at(w, V[:, i], ar)
    s /= np.maximum(w, 1e-12)[:, None]
    E = np.unique(np.sort(np.vstack([V[:, [0, 1]], V[:, [1, 2]], V[:, [2, 0]]]), 1), axis=0)
    for _ in range(3):
        t, c = np.zeros_like(s), np.zeros(n)
        for u, v in ((0, 1), (1, 0)):
            np.add.at(t, E[:, u], s[E[:, v]])
            np.add.at(c, E[:, u], 1)
        s = s * .5 + .5 * t / np.maximum(c, 1)[:, None]
    col = np.zeros((nl, 4), "f4")
    for i in range(3):
        col[L[:, i], :3], col[L[:, i], 3] = s[V[:, i]], 1
    at = me.color_attributes.new("vl", "FLOAT_COLOR", "CORNER")
    at.data.foreach_set("color", col.ravel())
    m = me.color_attributes.new("vm", "FLOAT_COLOR", "CORNER")
    m.data.foreach_set("color", np.repeat(col[:, 3:], 4, 1).ravel())
    b = bake_emit(j, size, lambda nt: ("vl",), 4)
    m = bake_emit(j, size, lambda nt: ("vm",), 1)[..., :1] > .5
    print(f"  {int(k.sum())} 个三角面的光照改成跨接缝连续", flush=True)
    return np.where(m & (b.sum(2, keepdims=True) > 0), b, a).astype("f4")


def bake_atlas(name, obs, size, samples, work, with_age=True, reuse=False):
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
        q = c.data.attributes.new("blend", "FLOAT", "POINT")
        q.data.foreach_set("value", np.full(len(c.data.vertices), float(o.name.startswith(BLEND)), "f4"))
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
    raw, dst = (os.path.join(work, f"lm_{name}_{k}.exr") for k in ("raw", "dn"))
    if not reuse:                          # reuse：只重做后期，用上次烘好的原始光照
        bpy.ops.object.bake(type="DIFFUSE", use_clear=True)
        im.filepath_raw, im.file_format = raw, "OPEN_EXR"
        im.save()
    age = bake_age(j, size) if with_age else None
    ids = bake_ids(j, size)
    print(f"  baked {name}: {time.time() - t:.0f}s", flush=True)
    if not reuse:
        denoise(raw, dst, size)
    d = bpy.data.images.load(dst)
    a = np.empty(size * size * 4, "f4")
    d.pixels.foreach_get(a)
    r = np.empty(size * size * 4, "f4")
    (bpy.data.images.load(raw) if reuse else im).pixels.foreach_get(r)
    r, a = (q.reshape(size, size, 4)[::-1, :, :3] for q in (r, a))
    if age is not None:                    # 旧化也只在岛内有值，空白处当 1
        age = np.where((ids > 0)[..., None], age, 1)
        r, a = r * age, a * age
    select([j])
    a = blend_seams(j, clean(r, a, ids), size)
    for m in {s.material for s in j.material_slots if s.material}:
        m.node_tree.nodes.remove(m.node_tree.nodes["__bake"])
    bpy.data.objects.remove(j)
    for o in obs:
        o.hide_render = False
    return a


def encode(a, path):
    x = np.clip(a / SCALE, 0, 1)
    s = np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055)
    if not np.isfinite(s).all() or np.median(s) < .02:
        raise SystemExit(f"烘焙结果不对（{os.path.basename(path)} 几乎全黑或有坏点），已停止，网页用的文件没有改动")
    im = Image.fromarray((s * 255 + .5).astype("uint8"))
    im.save(path, quality=90, method=6)
    if im.width > 2048:                    # 手机用、也是首屏先加载的小图
        im.resize((2048, 2048), Image.LANCZOS).save(path.replace(".webp", "_2k.webp"), quality=86, method=6)
    print(f"  {os.path.basename(path)} {os.path.getsize(path) // 1024} KB, 95%={np.percentile(a, 95):.2f} max={a.max():.2f}")


def run(L, objects, colliders, a):
    if not a.only and os.path.isdir(a.out):       # 先清掉上一次的中间结果，避免新旧混在一起
        shutil.rmtree(a.out)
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
    materials.for_export(L.D)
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
        lightSize=a.size,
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
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".textures", "SOURCES.md")
    if materials.SCAN and os.path.exists(src):      # 用了扫描贴图，把来源和许可一起放进网页目录
        shutil.copy(src, os.path.join(a.out, "SOURCES.md"))
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("exported", os.path.getsize(glb) // 1024, "KB raw glb")
