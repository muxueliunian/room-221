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
from . import dressing, geom, lighting, materials, parts, textures

ATLAS = ("room", "small", "wet")                       # 固定物件的光照贴图；会动的物件另有一张只存自身遮挡的 move
# 分层：每组灯单独烘一份，网页里按开关和时间加起来。
# (名字, 说明, 尺寸比例, 采样比例)
LAYERS = (("sky", "天光", 1, 1), ("sun", "下午的太阳", 1, .5), ("tube1", "日光灯（靠阳台）", 1, .5), ("tube2", "日光灯（靠大门）", 1, .5),
          ("passage", "通道灯", .5, .5), ("bath", "厕所灯", .5, .5), ("screens", "屏幕的光", .5, .5))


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
    sc.render.compositor_device = "CPU"               # 去噪放在处理器上，没有图形界面的机器也能跑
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


def shrink_pos(pos, n):
    return pos[::max(1, pos.shape[0] // n), ::max(1, pos.shape[0] // n)]


def same_blur(x, ids, ok, g):
    """只在同一块岛里做的高斯模糊，横竖各一遍。x: (高, 宽, 通道)，ok 是可用的像素。返回 (加权和, 权重)"""
    acc, wt = x * ok[..., None], ok.astype("f4")
    for ax in (1, 0):
        a2, w2 = np.zeros_like(acc), np.zeros_like(wt)
        for i, k in enumerate(g):
            d = i - len(g) // 2
            m = (np.roll(ids, d, ax) == ids) if d else True
            w = np.roll(wt, d, ax) * (m * np.float32(k))
            w2 += w
            a2 += np.roll(acc, d, ax) * (m * np.float32(k) if d else np.float32(k))[..., None] if d else acc * np.float32(k)
        acc, wt = a2, w2
    return acc, wt


GAUSS = [math.exp(-d * d / (2 * 1.9 ** 2)) for d in range(-4, 5)]


WIDE = [math.exp(-d * d / (2 * 3.0 ** 2)) for d in range(-7, 8)]
SOFT = [math.exp(-d * d / 2) for d in range(-2, 3)]


def valid(total, ids):
    """哪些像素真的采到了光。压在别的东西底下的像素各层都是黑的，它们看不见，但会从接缝边上渗出黑线，所以当成空洞"""
    lum = total.mean(2)
    ok = ids > 0
    lit, cnt = np.zeros(ids.shape, "f4"), np.zeros(ids.shape, "f4")
    for dy in (-2, 0, 2):
        for dx in (-2, 0, 2):
            m = (np.roll(ids, (dy, dx), (0, 1)) == ids) & ok
            cnt += m
            lit += m & np.roll(lum > 1e-4, (dy, dx), (0, 1))
    top = np.zeros_like(lum)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        top = np.maximum(top, np.where(np.roll(ids, (dy, dx), (0, 1)) == ids, np.roll(lum, (dy, dx), (0, 1)), 0))
    return ok & (lit > .12 * cnt) & (lum > 1e-4) & (lum > .10 * top)


def bake_pos(j, size):
    """每个像素对应的空间位置"""
    me = j.data
    vi, co = np.empty(len(me.loops), "i4"), np.empty(len(me.vertices) * 3, "f4")
    me.loops.foreach_get("vertex_index", vi)
    me.vertices.foreach_get("co", co)
    at = me.color_attributes.new("pos", "FLOAT_COLOR", "CORNER")
    at.data.foreach_set("color", np.column_stack([co.reshape(-1, 3)[vi] + 20, np.ones(len(vi))]).astype("f4").ravel())
    return bake_emit(j, size, lambda nt: ("pos",), 1)


def masks(good, ids, pos):
    """接缝附近用多大比例的岛内模糊，以及空白处该抄哪个像素。
    压在别的东西底下、没有光的面抄空间里离它最近的像素：拼缝偶尔会露出它们一丝，这样看着和旁边一样亮，不会是一条黑线"""
    from scipy import ndimage as nd
    edge = (ids > 0) & ~good
    for ax in (0, 1):
        q = np.roll(ids, 1, ax) != ids
        edge |= q | np.roll(q, -1, ax)
    k = np.clip((nd.distance_transform_edt(~edge) - 4) / 6, 0, 1).astype("f4")[..., None]
    _, wt = same_blur(np.ones((*ids.shape, 1), "f4"), ids, good, GAUSS)
    near = nd.distance_transform_edt(~(wt > .02), return_distances=False, return_indices=True)
    from scipy.spatial import cKDTree
    f = ids.shape[0] // pos.shape[0]
    w2, i2 = wt[::f, ::f] > .02, ids[::f, ::f] > 0
    src, dst = np.argwhere(w2 & i2), np.argwhere(~w2 & i2)
    if f and len(src) and len(dst):
        _, q = cKDTree(pos[src[:, 0], src[:, 1]], balanced_tree=False, compact_nodes=False).query(pos[dst[:, 0], dst[:, 1]], workers=-1)
        m = near[:, ::f, ::f] // f
        m[:, dst[:, 0], dst[:, 1]] = src[q].T
        big = m.repeat(f, 1).repeat(f, 2) * f
        hole = ~(wt > .02) & (ids > 0)
        near[:, hole] = big[:, hole]
    return k, near


def clean(raw, dn, ids, good, k, near):
    """去噪：大面用 OpenImageDenoise 的结果；岛的边缘和小块只在自己的岛里做模糊，不会把旁边别的物体的光抹过来"""
    lum = raw.mean(2, keepdims=True)
    acc, wt = same_blur(raw * np.minimum(1, 9 / np.maximum(lum, 1e-6)), ids, good, GAUSS)
    a = acc / np.maximum(wt, 1e-6)[..., None] * (1 - k) + dn * k
    return a[near[0], near[1]].astype("f4")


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
    """旧化层：把每个材质临时改成输出“旧化后 / 平铺色”的比值，单独存一张图，网页合成光照时乘进去。"""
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


def joined(obs, shift=None):
    """复制并合并成一个临时网格，一次烘完。shift(名字) 返回挪开的距离"""
    sc = bpy.context.scene
    copies = []
    for o in obs:
        c = o.copy()
        c.data = o.data.copy()
        if shift:
            c.location = c.location + Vector(shift(o.name))
        q = c.data.attributes.new("blend", "FLOAT", "POINT")
        q.data.foreach_set("value", np.full(len(c.data.vertices), float(o.name.startswith(BLEND)), "f4"))
        sc.collection.objects.link(c)
        copies.append(c)
    bpy.context.view_layer.update()
    select(copies)
    if len(copies) > 1:
        bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.hide_render = False
    j.data.uv_layers.active = j.data.uv_layers["Lightmap"]
    for m in {s.material for s in j.material_slots if s.material}:
        nt = m.node_tree
        n = nt.nodes.get("__bake") or nt.nodes.new("ShaderNodeTexImage")
        n.name = "__bake"
        nt.nodes.active = n
    b = sc.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color = False
    b.margin, b.margin_type = 5, "EXTEND"
    return j


def bake_light(j, size, samples, path=None, part="all"):
    """烘一次漫反射光照，返回 (高, 宽, 3) 的浮点图，第一行在最上面。part：direct 只要直接照到的，indirect 只要反弹的"""
    b = bpy.context.scene.render.bake
    b.use_pass_direct, b.use_pass_indirect = part != "indirect", part != "direct"
    clamp = bpy.context.scene.cycles.sample_clamp_indirect
    c = lighting.cycles(samples).cycles
    c.sample_clamp_indirect = clamp
    if part == "direct":
        c.max_bounces = c.diffuse_bounces = c.glossy_bounces = 0          # 只算第一下，快很多
    im = bpy.data.images.new("lm", size, size, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    for m in {s.material for s in j.material_slots if s.material}:
        m.node_tree.nodes["__bake"].image = im
        m.node_tree.nodes.active = m.node_tree.nodes["__bake"]
    select([j])
    bpy.ops.object.bake(type="DIFFUSE", use_clear=True)
    if path:
        im.filepath_raw, im.file_format = path, "OPEN_EXR"
        im.save()
    a = np.empty(size * size * 4, "f4")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(size, size, 4)[::-1, :, :3].copy()


def write_exr(a, path):
    n = a.shape[0]
    im = bpy.data.images.new("w", n, n, alpha=True, float_buffer=True)
    im.pixels.foreach_set(np.dstack([a, np.ones((n, n), "f4")])[::-1].astype("f4").ravel())
    im.filepath_raw, im.file_format = path, "OPEN_EXR"
    im.save()
    bpy.data.images.remove(im)


def calm(x, ids):
    """反弹光里偶尔有特别亮的单个像素，压到周围平均的几倍以内，去噪时才不会糊成一团团白斑"""
    for _ in range(2):
        acc, wt = same_blur(x, ids, ids > 0, WIDE)
        m = (acc / np.maximum(wt, 1e-6)[..., None]).mean(2, keepdims=True)
        x = x * np.minimum(1, 3 * m / np.maximum(x.mean(2, keepdims=True), 1e-9))
    return x


def read_exr(path, size):
    d = bpy.data.images.load(path)
    a = np.empty(size * size * 4, "f4")
    d.pixels.foreach_get(a)
    bpy.data.images.remove(d)
    return a.reshape(size, size, 4)[::-1, :, :3].copy()


def show(objects, keep):
    for o in objects:
        o.hide_render = not keep(o)


def shrink(a, n):
    """按块平均缩小到边长 n"""
    k = a.shape[0] // n
    return a if k <= 1 else a[:n * k, :n * k].reshape(n, k, n, k, -1).mean((1, 3))


GAMMA = 3.5                               # 明暗图的编码，比常见的 2.2 更照顾暗处，关灯后放大看也不会出现色块；网页 light.ts 里要一致


def save_gray(x, path, q=94):
    Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype("uint8")).save(path, quality=q, method=6)


def save_light(a, name, out, full):
    """一层光照拆成两张：明暗（大图，灰度）和颜色（小图）。返回网页还原要用的倍数"""
    L_ = a.max(2)
    s = float(np.percentile(L_, 99.93)) * 1.02 + 1e-6
    if not np.isfinite(s):
        raise SystemExit(f"烘焙结果不对（{name} 有坏点），已停止，网页用的文件没有改动")
    e = lambda x: np.clip(x / s, 0, 1) ** (1 / GAMMA)
    n = L_.shape[0]
    f = os.path.join(out, f"light_{name}.webp")
    save_gray(e(L_), f)
    if n > 2048:
        save_gray(e(shrink(L_[..., None], 2048)[..., 0]), f.replace(".webp", "_2k.webp"), 90)
    c = shrink(a, 512)
    c = c / np.maximum(c.max(2, keepdims=True), 1e-7)
    Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8")).save(os.path.join(out, f"tint_{name}.webp"), quality=74, method=6)
    return round(s, 5)


class Steps:
    """进度和断点：每完成一步就记在 bake.json 里。中断以后用同样的参数再运行，做完的步骤直接跳过。
    尺寸、采样数或任何一个建模脚本变了就从头来，避免新旧混在一起。"""

    def __init__(self, a, total):
        import hashlib
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        h = hashlib.sha1(f"{a.size} {a.samples} {bpy.app.version}".encode())
        for d, _, fs in sorted(os.walk(here)):
            if set(os.path.relpath(d, here).split(os.sep)) & {".work", ".venv", "__pycache__", "cache"}:
                continue
            for f in sorted(fs):
                if f.endswith((".py", ".json")):
                    h.update(open(os.path.join(d, f), "rb").read())
        self.path, self.key, self.total, self.n, self.t0, self.did = os.path.join(a.work, "bake.json"), h.hexdigest(), total, 0, time.time(), 0
        try:
            old = json.load(open(self.path, encoding="utf-8"))
        except (OSError, ValueError):
            old = {}
        self.old = old["done"] if old.get("key") == self.key and os.path.isdir(a.out) else {}
        self.done = dict(self.old)
        if self.old:
            print(f"接着上次的烘焙继续，已经做完 {len(self.old)} 步", flush=True)

    def get(self, k):
        return self.old.get(k)

    def start(self, title):
        self.n += 1
        self.t = time.time()
        left = ""
        if self.did >= 3:
            m = (time.time() - self.t0) / self.did * (self.total - self.n + 1) / 60
            left = f"，照这个速度还要约 {max(1, round(m))} 分钟"
        print(f"[{self.n}/{self.total}] {title}{left}", flush=True)

    def end(self, k, v=1):
        self.did += 1
        self.done[k] = v
        json.dump(dict(key=self.key, done=self.done), open(self.path + ".tmp", "w", encoding="utf-8"))
        os.replace(self.path + ".tmp", self.path)
        print(f"        完成，{time.time() - self.t:.0f} 秒", flush=True)


NAMES = dict(room="墙、地面和家具", small="床上和桌上的东西", wet="厕所和阳台")


def bake_static(L, objects, groups, a, man, st):
    """固定物件：每张图集 × 每层灯"""
    lighting.cycles(8)
    show(objects, lambda o: parts.occludes(o.name))
    for g in ATLAS:
        if a.only and g not in a.only.split(","):
            continue
        if st.get(g):
            st.n += len(LAYERS) + 1
            for name, v in st.get(g).items():
                man["layers"].setdefault(name, {})[g] = v
            continue
        for o in groups[g]:
            o.hide_render = True
        st.start(f"{NAMES[g]}：脏旧痕迹")
        j = joined(groups[g])
        ids = bake_ids(j, a.size)
        fa = os.path.join(a.work, f"age_{g}.npy")
        if st.get(g + ".age") and os.path.exists(fa):
            age = np.load(fa)
        else:
            age = np.where((ids > 0)[..., None], bake_age(j, a.size), 1).astype("f2")
            np.save(fa, age)
            st.end(g + ".age")
        pos = bake_pos(j, min(a.size, 2048))
        raws, total = {}, np.zeros((a.size, a.size, 3), "f4")
        grow = lambda z: z.repeat(a.size // z.shape[0], 0).repeat(a.size // z.shape[0], 1)
        for name, title, k, q in LAYERS:
            st.start(f"{NAMES[g]}：{title}")
            f = os.path.join(a.work, f"lm_{g}_{name}")
            n, q, key = max(1024, int(a.size * k)), max(4, int(a.samples * q)), f"{g}.{name}"
            h = n // 2
            if st.get(key) == "dark":
                continue
            if st.get(key) and all(os.path.exists(f + t) for t in ("_raw.exr", "_dn.exr", "_iraw.exr", "_idn.exr")):
                raws[name] = n
                total += grow(read_exr(f + "_raw.exr", n)) + grow(read_exr(f + "_iraw.exr", h))
                continue
            lighting.layer(name)
            probe = bake_light(j, 256, 4)                     # 先用很小的图试一下，这盏灯照不到的图集就跳过
            if np.percentile(probe.max(2), 99.9) < lighting.FAINT[name]:      # 看最亮的千分之一：有的图集只有一面墙被照到
                print("        照不到，跳过", flush=True)
                st.end(key, "dark")
                continue
            # 直接照到的光有清楚的影子，按原尺寸烘；反弹光很柔但噪点多，用一半尺寸、两倍采样，再在同一块面里抹匀
            x = bake_light(j, n, q, f + "_raw.exr", "direct")
            denoise(f + "_raw.exr", f + "_dn", n)
            y = calm(bake_light(j, h, q * 2, None, "indirect"), ids[::a.size // h, ::a.size // h])
            write_exr(y, f + "_iraw.exr")
            denoise(f + "_iraw.exr", f + "_idn", h)
            raws[name] = n
            total += grow(x) + grow(y)
            st.end(key)
        prep = {}
        for n in {m for v in raws.values() for m in (v, v // 2)}:
            i2 = ids[::a.size // n, ::a.size // n]
            good = valid(shrink(total, n), i2)
            prep[n] = (i2, good, *masks(good, i2, shrink_pos(pos, n)))
        for name, n in raws.items():
            s_ = float(np.clip(3 * math.sqrt(12 / (a.samples * next(v[3] for v in LAYERS if v[0] == name))), .8, 3))     # 采样越多，抹得越少
            wide = [math.exp(-d * d / (2 * s_ ** 2)) for d in range(-7, 8)]
            f, h = os.path.join(a.work, f"lm_{g}_{name}"), n // 2
            y = clean(read_exr(f + "_iraw.exr", h), read_exr(f + "_idn.exr", h), *prep[h])
            acc, wt = same_blur(y, prep[h][0], prep[h][0] > 0, wide)
            y = np.where(wt[..., None] > 1e-3, acc / np.maximum(wt, 1e-3)[..., None], y).repeat(2, 0).repeat(2, 1)
            acc, wt = same_blur(y, prep[n][0], prep[n][0] > 0, SOFT)
            y = np.where(wt[..., None] > 1e-3, acc / np.maximum(wt, 1e-3)[..., None], y)
            x = clean(read_exr(f + "_raw.exr", n), read_exr(f + "_dn.exr", n), *prep[n])
            man["layers"].setdefault(name, {})[g] = save_light((x + y).astype("f4"), f"{g}_{name}", a.out, n)
        # 埋住的面积的灰最重，拼缝里露出来也是黑线，同样抄旁边的
        i2, good, _, near = prep[a.size]
        age = np.where(((i2 > 0) & ~good)[..., None], age[near[0], near[1]], age).astype("f4")
        for tag, px in (("", a.size), ("_2k", 2048)):
            if tag == "" or a.size > px:
                Image.fromarray((np.clip(shrink(age, px) / 2, 0, 1) ** .5 * 255 + .5).astype("uint8")).save(os.path.join(a.out, f"age_{g}{tag}.webp"), quality=88, method=6)
        del age, prep
        bpy.data.objects.remove(j)
        for o in groups[g]:
            o.hide_render = False
        st.t = time.time()
        st.end(g, {name: man["layers"][name][g] for name in raws})
        os.remove(fa)
        for name in raws:                                     # 这张图集好了，中间的大图可以删掉，省硬盘
            for t in ("_raw", "_dn", "_iraw", "_idn"):
                os.remove(os.path.join(a.work, f"lm_{g}_{name}{t}.exr"))


def bake_move(objects, obs, a):
    """会动的物件：挪开、单独放在均匀的白光里，只记自己挡住自己多少，再乘上旧化。放到哪里就用哪里的光。"""
    t = time.time()
    n = max(2048, a.size // 2)
    show(objects, lambda o: False)
    lighting.layer("white")
    keys = sorted({parts.WELD.get(o.name, o.name) for o in obs})
    far = {k: ((i % 9) * 9.0 - 36, 40.0 + (i // 9) * 9.0, 0) for i, k in enumerate(keys)}
    j = joined(obs, lambda q: far[parts.WELD.get(q, q)])
    ids = bake_ids(j, n)
    raw = os.path.join(a.work, "lm_move_raw.exr")
    x = bake_light(j, n, max(16, a.samples // 2), raw)
    denoise(raw, raw.replace("_raw", "_dn"), n)
    good = valid(x, ids)
    x = clean(x, read_exr(raw.replace("_raw", "_dn"), n), ids, good, *masks(good, ids, bake_pos(j, n)))
    x = blend_seams(j, x, n)
    age = np.where((ids > 0)[..., None], bake_age(j, n), 1)
    im = np.clip(x.mean(2, keepdims=True), 0, 1.2) * age
    Image.fromarray((np.clip(im / 2, 0, 1) ** .5 * 255 + .5).astype("uint8")).save(os.path.join(a.out, "age_move.webp"), quality=88, method=6)
    bpy.data.objects.remove(j)
    show(objects, lambda o: True)
    print(f"  会动的物件 {len(obs)} 件，{time.time() - t:.0f} 秒", flush=True)


def bake_probes(L, objects, a, man):
    """空间里每隔一段取一个点，记下六个方向各有多少光。会动的物件用它照亮，法线贴图也靠它知道光从哪边来。"""
    t = time.time()
    st = .24
    lo = np.array((L.x0 + .05, L.py0 + .06, .05))
    hi = np.array((L.x1 - .05, L.bal - .06, L.H - .08))
    N = np.ceil((hi - lo) / st).astype(int) + 1
    ax = [np.linspace(lo[i], hi[i], N[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    # 在墙里、柜子里的点不能用：朝各个方向看，看到背面多的就是埋在里面
    V, F = [], []
    for o in objects:
        if not parts.occludes(o.name) or o["atlas"] == "none":
            continue
        k = len(V)
        V += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
        see = [materials.ALPHA.get(s.name, 1) < .6 for s in o.data.materials]
        F += [[k + i for i in p.vertices] for p in o.data.polygons if not see[p.material_index]]
    tree = BVHTree.FromPolygons(V, F)
    rng = np.random.default_rng(0)
    D = rng.normal(size=(32, 3))
    D /= np.linalg.norm(D, axis=1)[:, None]
    bad = np.zeros(len(G), bool)
    for i, p in enumerate(G):
        back = near = 0
        for d in D:
            hit, nr, _, dist = tree.ray_cast(Vector(p), Vector(d), 6)
            if hit is None:
                back += 1 if not inside(L, p, .01) else 0
            elif nr.dot(Vector(d)) > 0:
                back += 1
        bad[i] = back > 9 or not inside(L, p, .0)
    dirs = [Vector(q) for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    S = int(math.ceil(math.sqrt(len(G) * 6)))
    vs, fs, uv = [], [], []
    for i, p in enumerate(G):
        for k, d in enumerate(dirs):
            q = i * 6 + k
            x, y = q % S, q // S
            u, v = d.orthogonal().normalized(), None
            v = d.cross(u)
            c, b = Vector(p) + d * .0012, len(vs)
            vs += [tuple(c + u * s * .0008 + v * r * .0008) for s, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            fs.append((b, b + 1, b + 2, b + 3))
            uv += [((x + .0 + s) / S, 1 - (y + 1 - r) / S) for s, r in ((0, 0), (1, 0), (1, 1), (0, 1))]
    me = bpy.data.meshes.new("probes")
    me.from_pydata(vs, [], fs)
    l_ = me.uv_layers.new(name="Lightmap")
    l_.data.foreach_set("uv", np.array(uv, "f4").ravel())
    m = bpy.data.materials.new("probe")
    m.use_nodes = True
    me.materials.append(m)
    j = bpy.data.objects.new("probes", me)
    bpy.context.scene.collection.objects.link(j)
    n_ = m.node_tree.nodes.new("ShaderNodeTexImage")
    n_.name = "__bake"
    b = bpy.context.scene.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color = False
    b.margin = 0
    show(objects, lambda o: parts.occludes(o.name))
    blob, scale = b"", []
    shape = tuple(N)
    bad3 = bad.reshape(shape)
    from scipy import ndimage as nd
    for name, title, _, _ in LAYERS:
        lighting.layer(name)
        x = bake_light(j, S, max(256, min(1024, a.samples * 4))).reshape(-1, 3)[:len(G) * 6].reshape(*shape, 6, 3)
        x = np.minimum(x, np.percentile(x, 99.9))
        ok = ~bad3
        y = np.where(ok[..., None, None], x, 0)
        for _ in range(8):                       # 埋住的点用旁边能用的点补
            if ok.all():
                break
            w = nd.uniform_filter(ok.astype("f4"), 3, mode="constant")
            z = nd.uniform_filter(y * ok[..., None, None], (3, 3, 3, 1, 1), mode="constant") / np.maximum(w, 1e-6)[..., None, None]
            new = ~ok & (w > .01)
            y[new] = z[new]
            ok |= new
        # 轻轻平滑一下，去掉采样噪点
        y = y * .6 + .4 * nd.uniform_filter(y, (3, 3, 3, 1, 1), mode="nearest")
        s = float(y.max()) + 1e-6
        scale.append(round(s, 5))
        # 网页的排列：x 最快，其次 y（高度），再次 z（朝里），六个方向 +x -x +y -y +z -z
        w = y[:, ::-1].transpose(1, 2, 0, 3, 4)[:, :, :, [0, 1, 4, 5, 3, 2]].transpose(3, 0, 1, 2, 4)
        blob += (np.clip(w / s, 0, 1) ** (1 / GAMMA) * 255 + .5).astype("uint8").tobytes()
    bpy.data.objects.remove(j)
    show(objects, lambda o: True)
    import gzip
    open(os.path.join(a.out, "probes.bin"), "wb").write(gzip.compress(blob, 9))
    man["probes"] = dict(n=[int(N[0]), int(N[2]), int(N[1])], lo=[round(float(v), 4) for v in (lo[0], lo[2], -hi[1])], hi=[round(float(v), 4) for v in (hi[0], hi[2], -lo[1])], layers=[q[0] for q in LAYERS], scale=scale)
    print(f"  {len(G)} 个取光点（{int(bad.sum())} 个埋在东西里，用旁边的补），{time.time() - t:.0f} 秒", flush=True)


def run(L, objects, colliders, a):
    light = not a.skip_light
    st = Steps(a, len(ATLAS) * (len(LAYERS) + 1) + 2) if light else None
    if light and not a.only and not st.old and os.path.isdir(a.out):       # 先清掉上一次的中间结果，避免新旧混在一起
        shutil.rmtree(a.out)
    os.makedirs(a.out, exist_ok=True)
    lighting.setup(L)
    lighting.hide_backdrop()
    groups = {}
    for o in objects:
        if o["atlas"] != "none" and parts.moves(o.name):
            o["atlas"] = "move"
        groups.setdefault(o["atlas"], []).append(o)
    cull(L, [o for o in objects if o["atlas"] != "move"])
    for g in (*ATLAS, "move"):
        unwrap(groups[g], a.size if g != "move" else max(2048, a.size // 2))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.work, "room_uv.blend"))
    man = dict(layers={})
    if light:
        st.t0 = time.time()
        bake_static(L, objects, groups, a, man, st)
        st.start("能动的东西：自己的遮挡")
        if not st.get("move"):
            bake_move(objects, groups["move"], a)
            st.end("move")
        st.start("屋里各处的光，照亮能动的东西")
        if st.get("probes"):
            man["probes"] = st.get("probes")
        else:
            bake_probes(L, objects, a, man)
            st.end("probes", man["probes"])
        json.dump(man, open(os.path.join(a.work, "light.json"), "w"))
    else:
        man = json.load(open(os.path.join(a.work, "light.json")))
    export(L, objects, colliders, a, man)


def export(L, objects, colliders, a, light):
    materials.for_export(L.D)
    for o in objects:
        if o["atlas"] != "none":
            o.data.uv_layers.active = o.data.uv_layers["UVMap"]
            o.data.uv_layers["UVMap"].active_render = True
    lighting.turn_on({"sky", "tube1", "tube2", "passage", "bath", "screens"})       # 屏幕的画面靠自发光，亮度为零时会被导出器丢掉
    select(objects)
    glb = os.path.join(a.work, "room_raw.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_extras=True, export_yup=True, export_apply=False,
                              export_animations=False, export_lights=False, export_cameras=False, export_tangents=False, export_vertex_color="NONE",
                              export_image_format="WEBP", export_image_quality=86)
    d = L.D
    used = {m.name for o in objects for m in o.data.materials}
    # 网页坐标：x=x，z=-y（朝里为正），y=高度
    man = dict(
        layers=light["layers"],
        probes=light.get("probes"),
        lightSize=a.size,
        height=d["room"]["height"],
        bounds=dict(x0=L.x0 - .12, x1=L.x1 + .12, z0=-(L.bal + .12), z1=-L.py0 + .12),
        colliders=[dict(x0=c["x0"], x1=c["x1"], z0=round(-c["y1"], 3), z1=round(-c["y0"], 3), y0=c["z0"], y1=c["z1"], tag=c["tag"]) for c in colliders if c["tag"] not in parts.BODIES],
        solids=parts.solids(L),
        rods=parts.rods(L),
        bodies=parts.bodies({q[0]: q[3] for q in (*dressing.CHAIRS, *dressing.OFFICE)}),
        cloths=geom.CLOTHS,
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
    info = textures.INFO
    man["sets"] = {}
    for n in sorted({v[k] for v in man["details"].values() for k in ("M", "m")}):
        q = info[n]
        im = Image.open(os.path.join(a.work, "tex", n + ".png"))                     # 四格灰度：两格斜率、粗糙度、明暗
        col = Image.open(os.path.join(a.work, "tex", n + "_c.png")).convert("RGB") if q["color"] and any(v["M"] == n and v.get("base") for v in man["details"].values()) else None
        for tag, px in (("", 1024), ("_s", 256)):                                     # _s 是首屏用的小图，进房间以后换成大图
            k = min(q["n"], px)
            quad = [im.crop((x * q["n"], y * q["n"], (x + 1) * q["n"], (y + 1) * q["n"])).resize((k, k), Image.LANCZOS) for y in (0, 1) for x in (0, 1)]
            w = Image.new("L", (2 * k, 2 * k))
            for i, c in enumerate(quad):
                w.paste(c, (i % 2 * k, i // 2 * k))
            w.save(os.path.join(dd, n + tag + ".webp"), quality=90 if px > 256 else 64, method=6)
            if col:
                k = min(col.width, 2048 if px > 256 else 256)
                col.resize((k, k), Image.LANCZOS).save(os.path.join(dd, n + "_c" + tag + ".webp"), quality=90 if px > 256 else 70, method=6)
        man["sets"][n] = dict(size=q["size"], k=q["k"], rough=q["rough"], mul=q["mul"], color=bool(col))
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("exported", os.path.getsize(glb) // 1024, "KB raw glb")
