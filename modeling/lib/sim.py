"""布料、软包、一体成型塑料件的生成工具。结果按参数缓存到 modeling/cache/，参数不变就不重算。"""
import hashlib
import math
import os
import bpy
import numpy as np

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache")


def cached(key, sig, fn):
    tag = hashlib.md5(repr(sig).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".npz")
    if os.path.exists(path):
        z = np.load(path)
        if str(z["tag"]) == tag:
            return {k: z[k] for k in z.files if k != "tag"}
    print("  计算", key, flush=True)
    d = fn()
    os.makedirs(CACHE, exist_ok=True)
    np.savez_compressed(path, tag=tag, **{k: (v.astype("f4") if v.dtype.kind == "f" else v.astype("i4")) for k, v in d.items()})
    return d


# ---------- 裁片 ----------
def inside(poly, p):
    x, y = p[:, 0], p[:, 1]
    c = np.zeros(len(p), bool)
    a = poly
    b = np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        k = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0)
        c ^= k
    return c


def resample(poly, h):
    out = []
    n = len(poly)
    for i in range(n):
        a, b = np.array(poly[i], float), np.array(poly[(i + 1) % n], float)
        k = max(1, int(round(np.linalg.norm(b - a) / h)))
        out += [a + (b - a) * t / k for t in range(k)]
    return np.array(out)


def curve(pts, n=5):
    """闭合 Catmull-Rom，把控制点变成圆滑轮廓。"""
    P = np.array(pts, float)
    m = len(P)
    out = []
    for i in range(m):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def cross2(a, b):
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


def panel(outline, h, lines=()):
    """把轮廓三角化。lines：额外强制布点的缝线。返回 (点, 三角形, 边界点数, 各缝线点的编号)"""
    from scipy.spatial import Delaunay
    poly = resample(outline, h)
    nb = len(poly)
    x0, y0 = poly.min(0)
    x1, y1 = poly.max(0)
    g = [(x0 + (i + (j % 2) * .5) * h, y0 + j * h * .866) for j in range(int((y1 - y0) / h / .866) + 2) for i in range(int((x1 - x0) / h) + 2)]
    g = np.array(g)
    g = g[inside(poly, g)]
    d = np.sqrt(((g[:, None] - poly[None]) ** 2).sum(-1)).min(1)
    g = g[d > h * .62]
    seams, extra = [], []
    for ln in lines:
        ln = np.array(ln, float)
        pts = [ln[0]]
        for a, b in zip(ln[:-1], ln[1:]):
            k = max(1, int(round(np.linalg.norm(b - a) / h)))
            pts += [a + (b - a) * (t + 1) / k for t in range(k)]
        pts = np.array(pts)
        pts = pts[inside(poly, pts)]
        if len(pts):
            pts = pts[np.sqrt(((pts[:, None] - poly[None]) ** 2).sum(-1)).min(1) > h * .5]
        extra.append(pts)
        if len(pts):
            g = g[np.sqrt(((g[:, None] - pts[None]) ** 2).sum(-1)).min(1) > h * .55]
    P = np.vstack([poly, g] + [e for e in extra if len(e)])
    k = nb + len(g)
    for e in extra:
        seams.append(list(range(k, k + len(e))))
        k += len(e)
    T = Delaunay(P).simplices
    c = P[T].mean(1)
    T = T[inside(poly, c)]
    a = cross2(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    T = T[abs(a) > h * h * .02]
    a = cross2(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    T[a < 0] = T[a < 0][:, ::-1]
    return P, T, nb, seams


def two_layer(outline, h, gap=.02, lines=()):
    """上下两层、边缘缝合的软包。返回 点(3D)、面、展开坐标、缝合边、层号"""
    P, T, nb, seams = panel(outline, h, lines)
    n = len(P)
    V = np.zeros((2 * n - nb, 3))
    V[:n, :2] = P
    V[nb:n, 2] = gap / 2
    V[n:, :2] = P[nb:]
    V[n:, 2] = -gap / 2
    B = np.where(T >= nb, T + n - nb, T)[:, ::-1]
    F = np.vstack([T, B])
    sew = [(i, i + n - nb) for s in seams for i in s]
    uv = np.vstack([P, P[nb:]])
    return V, F, uv, sew, len(T)


# ---------- 模拟 ----------
def simulate(V, F, solids=(), frames=40, pressure=0.0, sew=(), pins=(), stiff=12, bend=.1, mass=.3, shrink=0.0, quality=5,
             self_d=.006, friction=25, gravity=1.0, dist=.006, selfcol=True, damp=1.0, self_fr=5):
    """solids: ('box', a, b) 或 ('mesh', V, F)。返回模拟后的点。"""
    from .geom import Mesh
    sc = bpy.data.scenes.new("cloth")
    sc.gravity = (0, 0, -9.81 * gravity)
    me = bpy.data.meshes.new("c")
    me.from_pydata([tuple(p) for p in V], [tuple(e) for e in sew], [tuple(int(i) for i in f) for f in F])
    ob = bpy.data.objects.new("c", me)
    sc.collection.objects.link(ob)
    keep = [ob]
    for s in solids:
        if s[0] == "box":
            q = Mesh("col")
            q.box(s[1], s[2], "x", .012)
            sv, sf = q.v, q.f
        else:
            sv, sf = [tuple(p) for p in s[1]], [tuple(int(i) for i in f) for f in s[2]]
        cm = bpy.data.meshes.new("col")
        cm.from_pydata(sv, [], sf)
        co = bpy.data.objects.new("col", cm)
        sc.collection.objects.link(co)
        co.modifiers.new("Collision", "COLLISION")
        co.collision.thickness_outer = dist
        co.collision.cloth_friction = friction
        keep.append(co)
    md = ob.modifiers.new("Cloth", "CLOTH")
    st, cs = md.settings, md.collision_settings
    st.quality, st.mass, st.air_damping = quality, mass, damp
    st.tension_stiffness = st.compression_stiffness = stiff
    st.shear_stiffness, st.bending_stiffness = stiff * .4, bend
    st.shrink_min = shrink
    if pressure:
        st.use_pressure, st.uniform_pressure_force = True, pressure
    if len(sew):
        st.use_sewing_springs, st.sewing_force_max = True, 8
    if len(pins):
        g = ob.vertex_groups.new(name="pin")
        g.add([int(i) for i in pins], 1, "REPLACE")
        st.vertex_group_mass = "pin"
    cs.use_self_collision, cs.self_distance_min = selfcol, self_d
    cs.distance_min, cs.collision_quality, cs.self_friction = dist, 3, self_fr
    md.point_cache.frame_start, md.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    ev = ob.evaluated_get(sc.view_layers[0].depsgraph)
    co = np.empty(len(ev.data.vertices) * 3)
    ev.data.vertices.foreach_get("co", co)
    for o in keep:
        bpy.data.objects.remove(o)
    bpy.data.scenes.remove(sc)
    return co.reshape(-1, 3)


def relax(V, F, k=1, w=.5):
    """轻微平滑，去掉模拟留下的尖刺。"""
    F = np.asarray(F)
    E = np.vstack([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])])
    E = np.unique(np.sort(E, 1), axis=0)
    for _ in range(k):
        s = np.zeros_like(V)
        c = np.zeros(len(V))
        np.add.at(s, E[:, 0], V[E[:, 1]])
        np.add.at(s, E[:, 1], V[E[:, 0]])
        np.add.at(c, E[:, 0], 1)
        np.add.at(c, E[:, 1], 1)
        V = V * (1 - w) + w * s / np.maximum(c, 1)[:, None]
    return V


def smooth_loop(P, nb, k=4):
    """裁片边缘一圈单独平滑，去掉锯齿。前 nb 个点是边界。"""
    B = P[:nb].copy()
    for _ in range(k):
        B = B * .5 + (np.roll(B, 1, 0) + np.roll(B, -1, 0)) * .25
    P = P.copy()
    P[:nb] = B
    return P


def bend_over(V, p, d, deg, r=.03):
    """把裁片在直线（过 p、方向 d）左侧的部分绕线折起 deg 度。"""
    V = V.copy()
    d = np.array(d, float) / np.linalg.norm(d)
    n = np.array((-d[1], d[0]))
    s = (V[:, 0] - p[0]) * n[0] + (V[:, 1] - p[1]) * n[1]
    a = math.radians(deg)
    L = r * a
    t = np.clip(s / L, 0, 1) * a
    z = V[:, 2]
    over = np.maximum(0, s - L)
    s2 = np.where(s > 0, (r - z) * np.sin(t) + over * math.cos(a), s)
    z2 = np.where(s > 0, r - (r - z) * np.cos(t) + over * math.sin(a), z)
    V[:, 0] += (s2 - s) * n[0]
    V[:, 1] += (s2 - s) * n[1]
    V[:, 2] = z2
    return V


def trace(path, uv, V, F, layer=slice(None), lift=.002):
    """把裁片上的一条线映射到模拟后的曲面上，用来放拉链、缝线。"""
    F = np.asarray(F)[layer]
    A, B, C = uv[F[:, 0]], uv[F[:, 1]], uv[F[:, 2]]
    out = []
    den = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
    den = np.where(abs(den) < 1e-12, 1e-12, den)
    for p in path:
        a = ((B[:, 1] - C[:, 1]) * (p[0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (p[1] - C[:, 1])) / den
        b = ((C[:, 1] - A[:, 1]) * (p[0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (p[1] - C[:, 1])) / den
        m = np.minimum(np.minimum(a, b), 1 - a - b)
        i = int(np.argmax(m))
        if m[i] < -.35:
            continue
        w = np.clip([a[i], b[i], 1 - a[i] - b[i]], 0, 1)
        w /= w.sum()
        q = V[F[i]]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        n /= np.linalg.norm(n) + 1e-9
        out.append(tuple(w @ q + n * lift))
    return out


def line(a, b, n=20):
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


# ---------- 一体成型件 ----------
def organic(key, build, voxel=.005, smooth=6, faces=6000, sig=None):
    """把几块粗形体融合成一体：体素重构、平滑、减面。build(Mesh) 往里加形体。"""
    from .geom import Mesh

    q = Mesh("tmp")
    build(q)
    pts = np.array([tuple(p) for p in q.v])

    def run():
        me = bpy.data.meshes.new("o")
        me.from_pydata([tuple(p) for p in pts], [], q.f)
        ob = bpy.data.objects.new("o", me)
        sc = bpy.context.scene
        sc.collection.objects.link(ob)
        r = ob.modifiers.new("r", "REMESH")
        r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
        s = ob.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = .5, smooth
        dg = bpy.context.evaluated_depsgraph_get()
        n = len(ob.evaluated_get(dg).data.polygons)
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = min(1, faces / (n * 2))
        dg.update()
        ev = ob.evaluated_get(dg).to_mesh()
        ev.calc_loop_triangles()
        V = np.empty(len(ev.vertices) * 3)
        ev.vertices.foreach_get("co", V)
        T = np.empty(len(ev.loop_triangles) * 3, "i4")
        ev.loop_triangles.foreach_get("vertices", T)
        bpy.data.objects.remove(ob)
        return dict(V=V.reshape(-1, 3), F=T.reshape(-1, 3))

    d = cached(key, (np.round(pts, 4).tobytes(), voxel, smooth, faces, sig), run)
    return d["V"].astype(float), d["F"]
