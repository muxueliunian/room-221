"""小型网格构建器：把基本形体累积到一个物体里，最后生成 Blender 网格。"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector

OBJECTS = []
TEX_SIZE = {}
COLLIDERS = []
BOXES = {}
CLOTHS = {}                                                   # 网页里能拉动的布：名字 -> 粗网格


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def at(x, y, z):
    return Matrix.Translation((x, y, z))


class Mesh:
    """name 用于导出；pivot 是物体原点（以后做动画时的转轴）。"""

    def __init__(self, name, pivot=(0, 0, 0), props=None, atlas="room"):
        self.name, self.pivot = name, Vector(pivot)
        self.v, self.f, self.uv, self.m, self.s, self.lm = [], [], [], [], [], []
        self.n = []
        self.mats = []
        self.M = Matrix.Identity(4)
        self.props = props or {}
        self.atlas = atlas
        self.boxes = []                                       # 方方正正的板、柱，给网页的物理碰撞用

    # ---- 底层 ----
    def add(self, verts, faces, mat, smooth=False, uvs=None, lm=None, nrm=None):
        """uvs：贴图坐标（米）；lm：光照贴图展开坐标（米），给了就不再自动拆分；nrm：逐顶点法线。"""
        base = len(self.v)
        if mat not in self.mats:
            self.mats.append(mat)
        mi = self.mats.index(mat)
        flip = self.M.determinant() < 0
        self.v += [self.M @ Vector(p) for p in verts]
        if nrm is None:
            self.n += [(0, 0, 0)] * len(verts)
        else:
            R = self.M.to_3x3().inverted().transposed()
            self.n += [tuple((R @ Vector(q)).normalized()) for q in nrm]
            smooth = True
        for i, f in enumerate(faces):
            f = list(f)
            uv = list(uvs[i]) if uvs is not None else None
            lv = list(lm[i]) if lm is not None else None
            if flip:
                f.reverse()
                if uv:
                    uv.reverse()
                if lv:
                    lv.reverse()
            self.f.append([base + k for k in f])
            self.uv.append(uv)
            self.lm.append(lv)
            self.m.append(mi)
            self.s.append(smooth)
        return self

    def under(self, M):
        """返回一个上下文：在 M 变换下添加形体。"""
        me = self

        class Ctx:
            def __enter__(s):
                s.old = me.M.copy()
                me.M = me.M @ M
                return me

            def __exit__(s, *a):
                me.M = s.old

        return Ctx()

    # ---- 形体 ----
    def box(self, a, b, mat, bevel=0.003):
        x0, y0, z0 = (min(a[i], b[i]) for i in range(3))
        x1, y1, z1 = (max(a[i], b[i]) for i in range(3))
        d = min(bevel, (x1 - x0) * 0.4, (y1 - y0) * 0.4, (z1 - z0) * 0.4)
        q = [self.M @ Vector(p) for p in ((x0, y0, z0), (x1, y1, z1), (x1, y0, z0))]
        if abs(q[2][1] - q[0][1]) < 1e-4 or abs(q[2][0] - q[0][0]) < 1e-4:       # 没有斜着放的才算
            self.boxes.append([[min(q[0][i], q[1][i]) for i in range(3)], [max(q[0][i], q[1][i]) for i in range(3)]])
        if d <= 0:
            v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
            f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
            return self.add(v, f, mat)
        v, idx, nn = [], {}, []
        L, H = (x0, y0, z0), (x1, y1, z1)
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    s = (sx, sy, sz)
                    for ax in range(3):
                        p = [(H if s[i] else L)[i] + (0 if i == ax else (-d if s[i] else d)) for i in range(3)]
                        idx[s, ax] = len(v)
                        v.append(p)
                        nn.append([(1 if s[i] else -1) if i == ax else 0 for i in range(3)])
        f = []

        def quad(ids, n):
            p = [Vector(v[i]) for i in ids]
            if (p[1] - p[0]).cross(p[2] - p[0]).dot(Vector(n)) < 0:
                ids = ids[::-1]
            f.append(ids)

        for ax in range(3):
            o = [i for i in range(3) if i != ax]
            for s in (0, 1):
                ids = []
                for u, w in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]
                    k[ax], k[o[0]], k[o[1]] = s, u, w
                    ids.append(idx[tuple(k), ax])
                n = [0, 0, 0]
                n[ax] = 1 if s else -1
                quad(ids, n)
            for u in (0, 1):
                for w in (0, 1):
                    k0, k1 = [0, 0, 0], [0, 0, 0]
                    k0[ax], k1[ax] = 0, 1
                    k0[o[0]] = k1[o[0]] = u
                    k0[o[1]] = k1[o[1]] = w
                    k0, k1 = tuple(k0), tuple(k1)
                    n = [0, 0, 0]
                    n[o[0]], n[o[1]] = (1 if u else -1), (1 if w else -1)
                    quad([idx[k0, o[0]], idx[k1, o[0]], idx[k1, o[1]], idx[k0, o[1]]], n)
        for s in [(a_, b_, c_) for a_ in (0, 1) for b_ in (0, 1) for c_ in (0, 1)]:
            quad([idx[s, 0], idx[s, 1], idx[s, 2]], [1 if k else -1 for k in s])
        # 倒角顶点沿用大面的法线：少量面就能得到圆润的棱边高光
        return self.add(v, f, mat, nrm=nn)

    def tube(self, pts, r, mat, seg=8, closed=False, caps=True, r2=None):
        P = [Vector(p) for p in pts]
        n = len(P)
        rings, v = [], []
        up = None
        length = 0
        for i, p in enumerate(P):
            a = P[(i - 1) % n] if (closed or i > 0) else P[i]
            b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
            t = (b - a).normalized()
            if up is None:
                up = t.orthogonal().normalized()
            up = (up - t * up.dot(t)).normalized()
            side = t.cross(up)
            rad = r if r2 is None else r + (r2 - r) * i / (n - 1)
            rings.append(len(v))
            for k in range(seg):
                an = 2 * math.pi * k / seg
                v.append(p + (up * math.cos(an) + side * math.sin(an)) * rad)
        f, lm = [], []
        w = 2 * math.pi * max(r, r2 or 0) / seg
        for i in range(n if closed else n - 1):
            a, b = rings[i], rings[(i + 1) % n]
            l0 = length
            length += (P[(i + 1) % n] - P[i]).length
            for k in range(seg):
                f.append((a + k, a + (k + 1) % seg, b + (k + 1) % seg, b + k))
                lm.append([(k * w, l0), ((k + 1) * w, l0), ((k + 1) * w, length), (k * w, length)])
        self.add(v, f, mat, smooth=True, lm=lm)
        if caps and not closed:
            self.add([tuple(p) for p in v[:seg]], [tuple(range(seg))[::-1]], mat)
            self.add([tuple(p) for p in v[-seg:]], [tuple(range(seg))], mat)
        return self

    def cyl(self, p0, p1, r, mat, seg=16, r2=None):
        return self.tube([p0, p1], r, mat, seg, r2=r2)

    def lathe(self, prof, mat, seg=24, center=(0, 0, 0), smooth=True):
        """prof: [(半径, z)...] 自下而上，外侧朝外。"""
        v, f, lm = [], [], []
        w = 2 * math.pi * max(p[0] for p in prof) / seg
        arc_len = 0
        cx, cy, cz = center
        for r, z in prof:
            for k in range(seg):
                a = 2 * math.pi * k / seg
                v.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + z))
        for i in range(len(prof) - 1):
            l0 = arc_len
            arc_len += max(math.dist(prof[i], prof[i + 1]), .002)
            for k in range(seg):
                a, b = i * seg, (i + 1) * seg
                k2 = (k + 1) % seg
                t = [(k * w, l0), ((k + 1) * w, l0), ((k + 1) * w, arc_len), (k * w, arc_len)]
                lm.append([t[0], t[2], t[3]] if prof[i][0] < 1e-6 else t[:3] if prof[i + 1][0] < 1e-6 else t)
                if prof[i][0] < 1e-6:
                    f.append((a + k, b + k2, b + k))
                elif prof[i + 1][0] < 1e-6:
                    f.append((a + k, a + k2, b + k))
                else:
                    f.append((a + k, a + k2, b + k2, b + k))
        return self.add(v, f, mat, smooth, lm=lm)

    def prism(self, outline, h, mat, bevel=0.0, smooth_side=False):
        """outline 为 xy 平面逆时针多边形，沿 +z 拉伸 h。"""
        n = len(outline)
        o = [Vector((p[0], p[1], 0)) for p in outline]
        c = sum(o, Vector()) / n

        def ring(z, inset):
            return [(p.x + (c.x - p.x) / max((c - p).length, 1e-6) * inset,
                     p.y + (c.y - p.y) / max((c - p).length, 1e-6) * inset, z) for p in o]

        rs = [ring(0, 0), ring(h, 0)] if bevel <= 0 else [ring(0, bevel), ring(bevel, 0), ring(h - bevel, 0), ring(h, bevel)]
        v = [p for r in rs for p in r]
        f = []
        for i in range(len(rs) - 1):
            for k in range(n):
                k2 = (k + 1) % n
                f.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k))
        self.add(v, f, mat, smooth_side)
        self.add(rs[0], [tuple(range(n))[::-1]], mat)
        return self.add(rs[-1], [tuple(range(n))], mat)

    def sheet(self, fn, nu, nv, mat, th=0.006, size=(1, 1), back=None):
        """fn(u,v)->点，u/v ∈[0,1]；做成有厚度的布。size 是展开后的米数，用于贴图。"""
        return self.sheet_grid(np.array([[fn(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], float), mat, th, size, back)

    def sheet_grid(self, P, mat, th=0.006, size=(1, 1), back=None, grid=None):
        """P: (行, 列, 3) 的点阵。grid=(us, vs)：非均匀取样时各列、各行真正的贴图位置（0..1）。"""
        nv, nu = P.shape[0] - 1, P.shape[1] - 1
        du = np.gradient(P, axis=1)
        dv = np.gradient(P, axis=0)
        N = np.cross(du, dv)
        N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
        w = nu + 1
        A = (P + N * th / 2).reshape(-1, 3).tolist()
        Bk = (P - N * th / 2).reshape(-1, 3).tolist()
        f, uv = [], []
        us, vs = grid or ([i / nu for i in range(nu + 1)], [j / nv for j in range(nv + 1)])
        for j in range(nv):
            for i in range(nu):
                a = j * w + i
                f.append((a, a + 1, a + w + 1, a + w))
                uv.append([(us[i + di] * size[0], vs[j + dj] * size[1]) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))])
        du_, dv_ = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1).mean(), np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).mean()
        lm = [[(c[0] / size[0] * du_, c[1] / size[1] * dv_) for c in q] for q in uv]
        self.add(A, f, mat, True, uv, lm)
        self.add(Bk, [q[::-1] for q in f], back or mat, True, [q[::-1] for q in uv], [q[::-1] for q in lm])
        loop = [i for i in range(w)] + [j * w + nu for j in range(1, nv + 1)] + [nv * w + i for i in range(nu - 1, -1, -1)] + [j * w for j in range(nv - 1, 0, -1)]
        n = len(loop)
        v = [A[i] for i in loop] + [Bk[i] for i in loop]
        return self.add(v, [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], mat, False)

    def pillow(self, size, mat, n=12, p=4.0, noise=0.0, seed=0):
        """以原点为中心、放平的枕头/软包，size=(x,y,z)。"""
        rng = np.random.default_rng(seed)
        ph = rng.uniform(0, 6.28, 6)
        sx, sy, sz = (s / 2 for s in size)

        def h(u, v):
            e = max(0, (1 - abs(u) ** p)) * max(0, (1 - abs(v) ** p))
            w = 1 + noise * (math.sin(5 * u + ph[0]) * math.cos(4 * v + ph[1]) + 0.6 * math.sin(11 * u + 7 * v + ph[2]))
            return sz * e ** 0.45 * w

        v, w = [], n + 1
        for sgn in (1, -1):
            for j in range(w):
                for i in range(w):
                    u_, v_ = math.sin((i / n - .5) * math.pi), math.sin((j / n - .5) * math.pi)
                    v.append((u_ * sx, v_ * sy, sgn * h(u_, v_)))
        f, uv = [], []
        for k in (0, 1):
            for j in range(n):
                for i in range(n):
                    a = k * w * w + j * w + i
                    q = (a, a + 1, a + w + 1, a + w)
                    t = [((v[c][0] + sx), (v[c][1] + sy)) for c in q]
                    f.append(q if k == 0 else q[::-1])
                    uv.append(t if k == 0 else t[::-1])
        return self.add(v, f, mat, True, uv, uv)

    def molding(self, path, prof, mat, closed=True, up=(0, 0, 1)):
        """沿折线扫出线条，拐角按斜接处理。prof: [(离开路径的法向距离, 沿 up 的高度)...]"""
        P = [Vector(p) for p in path]
        n, u = len(P), Vector(up).normalized()
        v = []
        for i in range(n):
            a = (P[i] - P[i - 1]) if (closed or i) else (P[1] - P[0])
            b = (P[(i + 1) % n] - P[i]) if (closed or i < n - 1) else (P[i] - P[i - 1])
            na, nb = u.cross(a).normalized(), u.cross(b).normalized()
            d = (na + nb)
            d = d / max(d.dot(na), .2)
            v += [P[i] + d * o + u * h for o, h in prof]
        k = len(prof)
        f = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for q in range(k - 1):
                f.append((i * k + q, i * k + q + 1, j * k + q + 1, j * k + q))
        return self.add(v, f, mat)

    def warp(self, i0, fn):
        """把第 i0 个点以后的点，在当前局部坐标里整体变形：fn(N×3) -> N×3"""
        I = self.M.inverted()
        P = fn(np.array([tuple(I @ v) for v in self.v[i0:]], float))
        self.v[i0:] = [self.M @ Vector(p) for p in P]

    def raw(self, V, F, mat, smooth=True, uv=None, lm=True):
        """现成网格：uv 为逐顶点展开坐标（米）。"""
        U = [[tuple(uv[i]) for i in f] for f in F] if uv is not None else None
        return self.add([tuple(p) for p in V], [tuple(int(i) for i in f) for f in F], mat, smooth, U, U if lm else None)

    # ---- 输出 ----
    def done(self, tex_size=None):
        tex_size = TEX_SIZE if tex_size is None else tex_size
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([v - self.pivot for v in self.v], [], self.f)
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.pivot
        bpy.context.scene.collection.objects.link(ob)
        for m in self.mats:
            me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.s)
        if any(q != (0, 0, 0) for q in self.n):
            me.normals_split_custom_set([self.n[l.vertex_index] for l in me.loops])
        layer = me.uv_layers.new(name="UVMap")
        for poly, uv in zip(me.polygons, self.uv):
            t = tex_size.get(self.mats[poly.material_index], (1, 1))
            off = t[2:] if len(t) > 2 else (0, 0)
            if uv is None:
                # 按法线方向做平面投影，单位为米
                p = [Vector(self.v[i]) for i in self.f[poly.index]]
                n = (p[1] - p[0]).cross(p[2] - p[0])
                ax = max(range(3), key=lambda i: abs(n[i]))
                pick = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
                uv = [(q[pick[0]], q[pick[1]]) for q in p]
            for li, c in zip(poly.loop_indices, uv):
                layer.data[li].uv = ((c[0] - off[0]) / t[0], (c[1] - off[1]) / t[1])
        if any(q is not None for q in self.lm):
            # 预先展开好的部分：写进 LmSeed，未给的面标成 -1e3
            seed = me.uv_layers.new(name="LmSeed")
            for poly, lv in zip(me.polygons, self.lm):
                for n_, li in enumerate(poly.loop_indices):
                    seed.data[li].uv = lv[n_] if lv else (-1e3, -1e3)
            me.uv_layers.active = me.uv_layers["UVMap"]
        for k, val in self.props.items():
            ob[k] = val
        ob["atlas"] = self.atlas
        BOXES[self.name] = self.boxes
        OBJECTS.append(ob)
        return ob


def collide(x0, y0, x1, y1, z0=0.0, z1=2.0, tag="static"):
    COLLIDERS.append(dict(x0=round(min(x0, x1), 3), y0=round(min(y0, y1), 3), x1=round(max(x0, x1), 3),
                          y1=round(max(y0, y1), 3), z0=round(z0, 3), z1=round(z1, 3), tag=tag))


def spline(pts, k=5, closed=False):
    """Catmull-Rom 样条加密折线，提手、电线、弯管用。"""
    P, n, out = [tuple(p) for p in pts], len(pts), []
    for i in range(n if closed else n - 1):
        a, b, c, d = (P[(i + j) % n] if closed else P[min(max(i + j, 0), n - 1)] for j in (-1, 0, 1, 2))
        for q in range(k):
            t = q / k
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)))
    return out if closed else out + [P[-1]]


def arc(c, r, a0, a1, n, plane="xz"):
    """圆弧点列，角度制。"""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        d = {"xz": (math.cos(a), 0, math.sin(a)), "yz": (0, math.cos(a), math.sin(a)), "xy": (math.cos(a), math.sin(a), 0)}[plane]
        out.append((c[0] + r * d[0], c[1] + r * d[1], c[2] + r * d[2]))
    return out


def rrect(w, h, r, n=4):
    """圆角矩形轮廓，中心在原点，逆时针。"""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def _parts(me):
    """把网格分成“绕向一致、连在一起”的块，返回每个面的块号"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nv, nf, nl = len(me.vertices), len(me.polygons), len(me.loops)
    co, vi, tot = np.empty(nv * 3), np.empty(nl, "i4"), np.empty(nf, "i4")
    me.vertices.foreach_get("co", co)
    me.loops.foreach_get("vertex_index", vi)
    me.polygons.foreach_get("loop_total", tot)
    _, w = np.unique(np.round(co.reshape(-1, 3) * 2e5).astype("i8"), axis=0, return_inverse=True)      # 位置相同的点算同一个
    w = w.ravel()
    f = np.repeat(np.arange(nf), tot)
    start = np.concatenate([[0], np.cumsum(tot)[:-1]])
    nxt = np.arange(nl) + 1
    nxt[start + tot - 1] = start
    key, ei, ej = {}, [], []
    for i, e in enumerate(zip(w[vi].tolist(), w[vi[nxt]].tolist())):
        key.setdefault(e, int(f[i]))
    for (p, q), i in key.items():                      # 同一条边，两个面走的方向相反才算一致
        j = key.get((q, p))
        if j is not None and i < j:
            ei.append(i)
            ej.append(j)
    return connected_components(coo_matrix((np.ones(len(ei), "i1"), (ei, ej)), shape=(nf, nf)), directed=False)[1]


def orient(objects, eyes, clear=(), rays=9000):
    """把朝里的面翻到朝外。Blender 里两面都看得见，网页只画正面、光照也只烘正面，朝里的面在网页里会发黑或者消失。
    做法：站在参观的人会到的位置朝四面八方看，每一块看到的是正面还是背面，背面多就整块翻过来。clear 是看得穿的材质。"""
    from mathutils.bvhtree import BVHTree
    V, F, own, parts = [], [], [], []
    n0 = 0
    for k, o in enumerate(objects):
        me = o.data
        n = len(V)
        V += [tuple(o.matrix_world @ v.co) for v in me.vertices]
        F += [[n + i for i in p.vertices] for p in me.polygons]
        lab = _parts(me)
        parts.append(lab + n0)
        n0 += int(lab.max()) + 1
        see = [m.name in clear for m in me.materials]
        own += [see[p.material_index] for p in me.polygons]
    lab = np.concatenate(parts)
    tree = BVHTree.FromPolygons(V, F)
    good, bad = np.zeros(n0), np.zeros(n0)
    rng = np.random.default_rng(3)
    for e in eyes:
        D = rng.normal(size=(rays, 3))
        D /= np.linalg.norm(D, axis=1)[:, None]
        for d in D:
            d, p = Vector(d), Vector(e)
            for _ in range(6):                          # 遇到玻璃继续往前看
                hit, nrm, i, _t = tree.ray_cast(p, d, 12)
                if i is None:
                    break
                (good if nrm.dot(d) < 0 else bad)[lab[i]] += 1
                if not own[i]:
                    break
                p = hit + d * 1e-4
    flip = bad > good * 1.2
    total = 0
    for o, l in zip(objects, parts):
        k = np.nonzero(flip[l])[0]
        if len(k):
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.reverse_faces(bm, faces=[bm.faces[int(i)] for i in k])
            bm.to_mesh(o.data)
            bm.free()
            total += len(k)
    return total
