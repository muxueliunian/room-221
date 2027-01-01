"""只用于静态图的东西：绒毛、镜头效果、机位。网页不用。"""
import json
import math
import os
import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
# 物体 -> (材质, 每平方米根数, 长度, 粗细, 倒伏)
FUZZ = {
    "Towel_Striped": ("stripes", 330000, .0042, .00034, .9),
    "Blanket": ("plaid_blanket", 120000, .0040, .00022, .8),
    "Door_Mat": ("mat_pile", 160000, .0050, .00050, .4),
    "Clothes_Left_Lower": ("charcoal", 300000, .0013, .00012, .6),
    "Towel_Blue": ("towel_blue", 300000, .0040, .00034, .9),
    "Bedding_Left_Loft": ("sweater", 90000, .0034, .00020, .8),
}


# 透明塑料和水：(侧面折射的强度, 边缘宽窄, 折射率, 反光折射率)，和网页 src/clear.ts 的做法一致
CLEAR = {"pet_clear": (.85, 1.5, 1.2, 1.5), "water": (.8, 1.3, 1.33, 1.2), "water_top": (.7, 1.6, 1.33, 1.5), "water_bottle": (.5, 1.8, 1.2, 1.4), "film_clear": (.18, 1.5, 1.05, 1.45)}


def clear():
    """静态图里的透明塑料：正对着看几乎没有颜色，越往边缘折射和反光越强"""
    for name, (e, p, ior, spec) in CLEAR.items():
        mat = bpy.data.materials.get(name)
        if not mat:
            continue
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        old = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Normal"]
        bump = old.links[0].from_socket if old.is_linked else None
        new = lambda t, **k: [setattr(n, a, b) for n in [nt.nodes.new("ShaderNode" + t)] for a, b in k.items()] and None or nt.nodes[-1]
        tr, rf, gl = new("BsdfTransparent"), new("BsdfRefraction"), new("BsdfAnisotropic")
        rf.inputs["Roughness"].default_value, rf.inputs["IOR"].default_value = 0, ior
        gl.inputs["Roughness"].default_value = .04
        lw, pw, mu = new("LayerWeight"), new("Math", operation="POWER"), new("Math", operation="MULTIPLY_ADD")
        pw.inputs[1].default_value, mu.inputs[1].default_value, mu.inputs[2].default_value = p, e, .03
        nt.links.new(lw.outputs["Facing"], pw.inputs[0])
        nt.links.new(pw.outputs[0], mu.inputs[0])
        fr = new("Fresnel")
        fr.inputs["IOR"].default_value = spec
        a, b = new("MixShader"), new("MixShader")
        for n in (rf, gl, lw, fr):
            if bump:
                nt.links.new(bump, n.inputs["Normal"])
        nt.links.new(mu.outputs[0], a.inputs[0])
        nt.links.new(tr.outputs[0], a.inputs[1])
        nt.links.new(rf.outputs[0], a.inputs[2])
        nt.links.new(fr.outputs[0], b.inputs[0])
        nt.links.new(a.outputs[0], b.inputs[1])
        nt.links.new(gl.outputs[0], b.inputs[2])
        lp, mx, c = new("LightPath"), new("Math", operation="MAXIMUM"), new("MixShader")      # 影子和漫反射光线直接穿过去，不然瓶子里会发黑
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        nt.links.new(lp.outputs["Is Diffuse Ray"], mx.inputs[1])
        nt.links.new(mx.outputs[0], c.inputs[0])
        nt.links.new(b.outputs[0], c.inputs[1])
        nt.links.new(tr.outputs[0], c.inputs[2])
        nt.links.new(c.outputs[0], out.inputs["Surface"])


def fuzz(limit=260000):
    """在布面上种一层短绒：每根是一个细三角片，颜色取自根部的贴图位置。"""
    for name, (mat, dens, ln, wd, lay) in FUZZ.items():
        o = bpy.data.objects.get(name)
        if not o or mat not in o.data.materials:
            continue
        me = o.data
        mi = [m.name for m in me.materials].index(mat)
        me.calc_loop_triangles()
        T = [(t.vertices[:], t.loops[:]) for t in me.loop_triangles if t.material_index == mi]
        if not T:
            continue
        co = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        uvl = np.empty(len(me.loops) * 2, "f4")
        me.uv_layers["UVMap"].data.foreach_get("uv", uvl)
        uvl = uvl.reshape(-1, 2)
        V, U = co[np.array([t[0] for t in T])], uvl[np.array([t[1] for t in T])]
        nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
        ar = np.linalg.norm(nrm, axis=1) / 2
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        n = int(min(limit, ar.sum() * dens))
        r = np.random.default_rng(7)
        k = r.choice(len(T), n, p=ar / ar.sum())
        a, b = r.random((2, n))
        f = a + b > 1
        a[f], b[f] = 1 - a[f], 1 - b[f]
        w = np.stack([1 - a - b, a, b], 1)[..., None]
        P, uv, N = (V[k] * w).sum(1), (U[k] * w).sum(1), nrm[k]
        g = r.normal(0, 1, (n, 3))
        g -= (g * N).sum(1, keepdims=True) * N
        d = N + g * lay * .6 + np.array((0, 0, -.35)) * lay
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        s = np.cross(d, r.normal(0, 1, (n, 3)))
        s /= np.linalg.norm(s, axis=1, keepdims=True)
        L_ = ln * r.uniform(.55, 1.25, (n, 1))
        P0, mid = P - N * .0006, P + d * L_ * .55
        tip = P + d * L_ + N * -.12 * L_ + g * L_ * .12
        X = np.stack([P0 - s * wd, P0 + s * wd, mid + s * wd * .8, mid - s * wd * .8, tip], 1).reshape(-1, 3)
        i = np.arange(n)[:, None] * 5
        F = np.concatenate([i + np.array([[0, 1, 2]]), i + np.array([[0, 2, 3]]), i + np.array([[3, 2, 4]])], 1).reshape(-1, 3)
        m2 = bpy.data.meshes.new("fuzz_" + name)
        m2.from_pydata(X.tolist(), [], F.tolist())
        l2 = m2.uv_layers.new(name="UVMap")
        l2.data.foreach_set("uv", np.repeat(uv, 9, 0).astype("f4").ravel())
        m2.materials.append(me.materials[mi])
        q = bpy.data.objects.new("Fuzz_" + name, m2)
        q.matrix_world = o.matrix_world
        bpy.context.scene.collection.objects.link(q)


def lens(path, grain=.006, vignette=.16, bloom=.045):
    """轻微的暗角、颗粒和高光溢出，像手机或小相机拍的。"""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, "f4") / 255
    h, w = a.shape[:2]
    hi = np.clip(a - .82, 0, 1) / .18
    B = Image.fromarray((np.clip(hi, 0, 1) * 255).astype("uint8"))
    g = sum(np.asarray(B.filter(ImageFilter.GaussianBlur(max(w, h) * s)), "f4") / 255 * k for s, k in ((.004, .5), (.014, .3), (.045, .2)))
    a = 1 - (1 - a) * (1 - np.clip(g * bloom, 0, 1))
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    a *= (1 - vignette * np.clip((x * x + y * y) / 2, 0, 1) ** 1.4)[..., None]
    r = np.random.default_rng(1)
    n = Image.fromarray((r.normal(.5, .17, (h // 2 + 1, w // 2 + 1)).clip(0, 1) * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    a += ((np.asarray(n, "f4") / 255 - .5) * grain * 6 * (1 - a.mean(2) * .6))[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(path)


def views(L):
    """机位：由照片反推的相机，坐标见 modeling/views.json。"""
    return json.load(open(os.path.join(HERE, "..", "views.json"), encoding="utf-8"))


def camera(v, long):
    d = bpy.data.cameras.new("still")
    d.sensor_fit, d.sensor_width, d.lens, d.clip_start = "HORIZONTAL", 36, v["focal"] * 36, .02
    o = bpy.data.objects.new("still", d)
    x, y, z = v["pos"]
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(v["yaw"]), 4, "Z") @ Matrix.Rotation(math.radians(90 + v["pitch"]), 4, "X") @ Matrix.Rotation(math.radians(v.get("roll", 0)), 4, "Z")
    sc = bpy.context.scene
    sc.collection.objects.link(o)
    sc.camera = o
    w, h = v["aspect"]
    k = long / max(w, h)
    sc.render.resolution_x, sc.render.resolution_y = round(w * k), round(h * k)
