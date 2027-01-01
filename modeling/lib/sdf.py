"""用距离场做一体注塑件：几块形体平滑相接，表面用 surface nets 取出来，再减面。"""
import numpy as np
import bpy
from .sim import cached, inside


def smin(a, b, k):
    """平滑并集，k 是相接处圆角的大小"""
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def dense(P, d=.002, closed=True):
    """把折线按间距 d 加密"""
    P = np.array(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, L[-1], max(3, int(L[-1] / d)))
    return np.column_stack([np.interp(t, L, P[:, k]) for k in range(P.shape[1])])


def chaikin(P, n=3, closed=True):
    """切角，把折线磨圆"""
    P = np.array(P, float)
    for _ in range(n):
        A, B = P, np.roll(P, -1, 0)
        if not closed:
            A, B = P[:-1], P[1:]
        Q = np.stack([A * .75 + B * .25, A * .25 + B * .75], 1).reshape(-1, P.shape[1])
        P = Q if closed else np.vstack([P[:1], Q, P[-1:]])
    return P


def shape2(P, p):
    """点 p 到闭合轮廓 P 的带符号距离，里面为负"""
    from scipy.spatial import cKDTree
    d, _ = cKDTree(dense(P, .0003)).query(p)          # 点要够密，不然边沿会出现细小的锯齿
    return np.where(inside(np.array(P), p), -d, d)


def field(lo, hi, h):
    ax = [np.arange(a, b + h, h, dtype="f4") for a, b in zip(lo, hi)]
    return ax, np.meshgrid(*ax, indexing="ij")


def nets(f, lo, h):
    """surface nets：每个跨过零面的格子出一个点，每条跨过零面的棱出一个面"""
    s = f < 0
    n = np.array(f.shape) - 1
    c = np.zeros(n, "i1")
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c += s[i:n[0] + i, j:n[1] + j, k:n[2] + k]
    on = (c > 0) & (c < 8)
    I = np.argwhere(on)
    idx = np.full(n, -1, "i4")
    idx[on] = np.arange(len(I))
    A, W = np.zeros((len(I), 3)), np.zeros(len(I))
    C = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    val = {q: f[I[:, 0] + q[0], I[:, 1] + q[1], I[:, 2] + q[2]] for q in C}
    for p in C:
        for a in range(3):
            if p[a]:
                continue
            q = tuple(1 if b == a else p[b] for b in range(3))
            u, v = val[p], val[q]
            x = (u < 0) != (v < 0)
            t = np.where(x, u / np.where(x, u - v, 1), 0)
            P = np.tile(np.array(p, float), (len(I), 1))
            P[:, a] = t
            A += P * x[:, None]
            W += x
    V = (I + A / W[:, None]) * h + np.array(lo)
    F = []
    for a in range(3):
        b, c_ = (a + 1) % 3, (a + 2) % 3
        s0 = np.take(s, range(0, f.shape[a] - 1), a)
        s1 = np.take(s, range(1, f.shape[a]), a)
        E = np.argwhere(s0 != s1)
        E = E[(E[:, b] > 0) & (E[:, c_] > 0) & (E[:, b] < n[b]) & (E[:, c_] < n[c_])]
        flip = s0[tuple(E.T)]
        q = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            G = E.copy()
            G[:, b] -= db
            G[:, c_] -= dc
            q.append(idx[tuple(G.T)])
        q = np.column_stack(q)
        q[~flip] = q[~flip][:, ::-1]
        F.append(q)
    return V, np.vstack(F)


def solid(key, fn, lo, hi, h, faces, sig=None, planar=0):
    """fn(X, Y, Z) 给出距离场。结果存进 cache，sig 变了才重算"""
    def run():
        ax, G = field(lo, hi, h)
        f = fn(*G)
        V, F = nets(f, lo, h)
        g = np.gradient(f, h)

        def tri(a, P):
            q = (P - np.array(lo)) / h
            i = np.clip(np.floor(q).astype(int), 0, np.array(f.shape) - 2)
            t = q - i
            r = 0
            for dx in (0, 1):
                for dy in (0, 1):
                    for dz in (0, 1):
                        w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                        r = r + w * a[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
            return r

        for _ in range(3):                       # 把点拉回零面，棱线才干净
            N = np.column_stack([tri(q, V) for q in g])
            V = V - N * (tri(f, V) / np.maximum((N ** 2).sum(1), .25))[:, None] * .8
        me = bpy.data.meshes.new("o")
        me.from_pydata([tuple(p) for p in V], [], [tuple(int(i) for i in q) for q in F])
        ob = bpy.data.objects.new("o", me)
        bpy.context.scene.collection.objects.link(ob)
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = min(1, faces / (len(F) * 2))
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg).to_mesh()
        ev.calc_loop_triangles()
        A = np.empty(len(ev.vertices) * 3)
        ev.vertices.foreach_get("co", A)
        T = np.empty(len(ev.loop_triangles) * 3, "i4")
        ev.loop_triangles.foreach_get("vertices", T)
        bpy.data.objects.remove(ob)
        return dict(V=A.reshape(-1, 3), F=T.reshape(-1, 3))

    d = cached(key, (sig, tuple(lo), tuple(hi), h, faces), run)
    return d["V"].astype(float), d["F"]
