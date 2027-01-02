"""软的东西：枕头、被子、衣服、毛巾、塑料袋、窗帘。全部用布料模拟，再加缝线、拉链、包边。"""
import math
import numpy as np
from lib import parts
from lib.geom import Mesh, at, rot
from lib.sim import bend_over, cached, curve, line, panel, relax, simulate, smooth_loop, trace, two_layer


def apply(M, V):
    A = np.array(M)
    return V @ A[:3, :3].T + A[:3, 3]


def rrect_pts(w, h, r=.03, n=4):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def soft_pack(key, outline, h, lines=(), pressure=6, frames=26, gravity=0.0, solids=(), M=None, bend=.1, stiff=12, sm=1, shrink=0.0, gap=.02, mass=.3, **kw):
    """充气软包（枕头、坐垫、羽绒服、被子）。M 是模拟前的摆放。返回 点、面、展开坐标、上层面数"""
    V, F, uv, sew, nt = two_layer(outline, h, gap, lines)
    if M is not None:
        V = apply(M, V)
    sig = (np.round(V, 4).tobytes(), F.tobytes(), len(sew), pressure, frames, gravity, repr([(s[0], np.round(np.array(s[1], float), 3).tobytes(), np.round(np.array(s[2], float), 3).tobytes()) for s in solids]), bend, stiff, shrink, mass, sorted(kw.items()))
    P = cached(key, sig, lambda: dict(V=simulate(V, F, solids, frames, pressure, sew, (), stiff, bend, mass, shrink, gravity=gravity, **kw)))["V"].astype(float)
    return smooth_loop(relax(P, F, sm), edge_count(F, nt)), F, uv, nt


def normals(P, F):
    n = np.zeros_like(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for i in range(3):
        np.add.at(n, F[:, i], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)


def crease(P, F, uv, amp=.003, size=.07, seed=0, stretch=(1, 1), sharp=.16, keep=.55, mask=None):
    """揉过的折痕：在裁片上撒点划分小块，沿小块的边界顶起或压下一道棱。
    size 是小块大小（米），stretch 拉长成长褶，sharp 越小棱越尖，keep 是保留多少道棱。"""
    r = np.random.default_rng(seed)
    q = uv / np.array(stretch, float)
    lo, hi = q.min(0) - size, q.max(0) + size
    n = max(8, int(np.prod(hi - lo) / size ** 2))
    pts = r.uniform(lo, hi, (n, 2))
    q = q + size * .22 * np.column_stack([np.sin(q[:, 1] / size * 2.1 + 1), np.sin(q[:, 0] / size * 1.7 + 2)])
    d = np.sqrt(((q[:, None] - pts[None]) ** 2).sum(-1))
    o = np.argpartition(d, 1, 1)[:, :2]
    a = np.take_along_axis(d, o, 1)
    gap = np.abs(a[:, 0] - a[:, 1])
    i, j = o.min(1), o.max(1)
    w = np.sin(i * 12.9898 + j * 78.233) * 43758.5453
    w = w - np.floor(w)
    on = w < keep
    w = np.where(w * 7 % 1 < .62, 1.0, -.7) * (.45 + .55 * (w * 31 % 1)) * on
    h = amp * w * np.exp(-np.abs(gap) / (sharp * size))
    if mask is not None:
        h = h * mask
    return P + normals(P, F) * h[:, None]


def edge_count(F, nt):
    """两层软包的边界点排在最前面：上下两层共用的点就是边界。"""
    return len(np.intersect1d(F[:nt], F[nt:]))


def inflate(outline, h, thick, lam=.05, lines=(), wrinkle=.0022, freq=34, flange=0.0, sag=0.0, seed=0, lump=1.0):
    """按离缝线的距离鼓起来的软包，边缘带放射状细褶。用于枕头、坐垫这类规整的东西。"""
    V, F, uv, sew, nt = two_layer(outline, h, .001, lines)
    nb = edge_count(F, nt)
    S = [uv[:nb]] + [uv[[a for a, _ in sew]]] if sew else [uv[:nb]]
    S = np.vstack(S)
    if flange:
        S = np.vstack([uv[[a for a, _ in sew]]])
    d = np.sqrt(((uv[:, None] - S[None]) ** 2).sum(-1))
    j, d = d.argmin(1), d.min(1)
    if flange:
        out = np.sqrt(((uv[:, None] - uv[None, :nb]) ** 2).sum(-1)).min(1) < flange - h * .2
        d = np.where(out, 0, d)
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 6)
    t = 1 - np.exp(-d / lam)
    ang = np.arctan2(uv[:, 1], uv[:, 0])
    per = np.abs(uv[:, 0]) * 1.0 + np.abs(uv[:, 1])
    w = np.sin(S[j][:, 0] * freq * 5 + S[j][:, 1] * freq * 4.3 + ph[0]) * np.exp(-d / (lam * .8)) * np.minimum(1, d / (h * .8))
    big = .10 * np.sin(uv[:, 0] * 11 + ph[1]) * np.cos(uv[:, 1] * 8 + ph[2]) + .06 * np.sin(uv[:, 0] * 23 + uv[:, 1] * 17 + ph[3])
    z = thick / 2 * t ** .62 * (1 + big * lump) + wrinkle * w + .0012
    z -= sag * np.exp(-((uv[:, 0] / .10) ** 2 + (uv[:, 1] / .12) ** 2))
    P = V.copy()
    sg = np.where(np.arange(len(V)) < len(V) - (len(V) - nb) // 2, 1, -1)
    P[:, 2] = z * sg
    P[:nb, 2] = 0
    # 鼓起后边缘内收，四角保持尖一点
    k = 1 - .035 * np.cos(ang * 2) ** 2
    P[:, :2] *= k[:, None]
    P[:, 2] += .012 * np.sin(uv[:, 0] * 6 + ph[4]) + .010 * np.sin(uv[:, 1] * 5 + ph[5])
    return smooth_loop(relax(P, F, 1, .3), nb, 6), F, uv, nt


def put(m, P, F, uv, nt, mat, back=None):
    """上下两层分别展开，光照贴图不重叠。"""
    m.raw(P, F[:nt], mat, True, uv)
    m.raw(P, F[nt:], back or mat, True, np.column_stack([-uv[:, 0], uv[:, 1]]))


def seam(m, path, r, mat, seg=5, closed=False):
    if len(path) < 3:
        return
    # 遇到断开的地方分段
    p = np.array(path)
    d = np.linalg.norm(np.diff(p, axis=0), axis=1)
    cut = [0, *(np.where(d > max(np.median(d) * 2.6, .004))[0] + 1).tolist(), len(p)]
    if len(cut) > 2:
        closed = False
    for a, b in zip(cut[:-1], cut[1:]):
        if b - a > 2:
            m.tube([tuple(q) for q in p[a:b]], r, mat, seg, closed=closed)


# ---------- 枕头 ----------
def pink_cushion(m, M):
    """粉色长抱枕：带飞边，下部一块奶油色拼布。局部 x 宽 y 长 z 厚"""
    w, h = .36, .62
    e = .022
    inner = rrect_pts(w - 2 * e, h - 2 * e, .03)
    P, F, uv, nt = inflate(rrect_pts(w, h, .025), .0105, .165, .06, [inner + [inner[0]]], flange=e, seed=3, lump=1.7, wrinkle=.0042, freq=26)
    # 奶油色拼布：斜放的椭圆，边上压一道绲边
    c = uv[F].mean(1)
    ell = lambda a, k=1: (.012 + k * (.118 * math.cos(a) * .97 - .062 * math.sin(a) * .24), -.182 + k * (.118 * math.cos(a) * .24 + .062 * math.sin(a) * .97))
    dx, dy = c[:, 0] - .012, c[:, 1] + .182
    k = ((dx * .97 + dy * .24) / .118) ** 2 + ((-dx * .24 + dy * .97) / .062) ** 2 < 1
    P = apply(M, P)
    top = np.arange(len(F)) < nt
    m.raw(P, F[top & ~k], "cushion_pink", True, uv)
    m.raw(P, F[top & k], "pillow_cream", True, uv)
    m.raw(P, F[~top], "cushion_pink", True, uv)
    seam(m, trace([ell(a) for a in np.linspace(0, 6.283, 90)], uv, P, F, slice(0, nt), .0014), .0042, "pillow_cream", 6, True)
    seam(m, trace([(x, y) for x, y in inner], uv, P, F, slice(0, nt), .0005), .0011, "cushion_pink", 4, True)


def pillow(m, key, M, w=.46, h=.30, mat="pillow_cream", p=6, seed=0):
    P, F, uv, nt = inflate(rrect_pts(w, h, .03), .014, .13 + .004 * p, .07, (), wrinkle=.003, sag=.018, seed=seed)
    b = rrect_pts(w, h, .03)
    P = apply(M, P)
    put(m, P, F, uv, nt, mat)


def lounge_back(m, M):
    """折叠懒人椅的靠背：灰色绗缝软包"""
    w, h = .54, .74
    lines = [line((-.24, y), (.24, y), 18) for y in (-.19, -.01, .17)]
    P, F, uv, nt = inflate(rrect_pts(w, h, .07, 6), .017, .105, .035, lines, wrinkle=.0035, freq=30, seed=8)
    P[:, 2] += .10 * (np.abs(P[:, 0]) / .27) ** 2 * .35
    P = apply(M, P)
    put(m, P, F, uv, nt, "grey_cloth", "dark_grey")
    for ln in lines:
        seam(m, trace(ln, uv, P, F, slice(0, nt), .0016), .0015, "dark_grey", 4)


# ---------- 被子 ----------
def duvet(m, key, M, size, solids, mat="duvet", folds=(1.5, 1.2), seed=0, squeeze=(.62, .66), p=2.1, frames=56):
    """带厚度的被子：先挤出褶子再落到床上"""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 6)
    V, F, uv, sew, nt = two_layer(rrect_pts(size[0], size[1], .06), .034, .035)
    x, y = V[:, 0] / size[0], V[:, 1] / size[1]
    W = V.copy()
    ax = size[0] * math.sqrt(1 - squeeze[0] ** 2) / (folds[0] * 6.283) * 1.15
    ay = size[1] * math.sqrt(1 - squeeze[1] ** 2) / (folds[1] * 6.283) * 1.15
    W[:, 0] = V[:, 0] * squeeze[0] + .05 * np.sin(y * 5 + ph[0])
    W[:, 1] = V[:, 1] * squeeze[1] + .05 * np.sin(x * 6 + ph[1])
    W[:, 2] += ax * np.sin(x * folds[0] * 6.283 + ph[2] + 1.4 * np.sin(y * 3 + ph[3])) + ay * np.sin(y * folds[1] * 6.283 + ph[4] + np.sin(x * 4 + ph[5]))
    W[:, 2] += -W[:, 2].min() + .02
    W = apply(M, W)
    P = cached(key, (np.round(W, 4).tobytes(), repr(solids), p, frames, "v4"), lambda: dict(V=simulate(W, F, solids, frames, p, (), (), 11, .30, .40, self_d=.010, dist=.010, quality=4)))["V"].astype(float)
    P = smooth_loop(relax(P, F, 2), edge_count(F, nt))
    put(m, P, F, uv, nt, mat)
    b = rrect_pts(size[0] - .05, size[1] - .05, .05)
    for sl in (slice(0, nt), slice(nt, None)):
        seam(m, trace(sum([line(b[i], b[(i + 1) % len(b)], 6) for i in range(len(b))], []), uv, P, F, sl, .001), .0016, mat, 4)
    return P, F


# ---------- 衣服 ----------
def crumple_a(W):
    """一只袖子折到胸前，下摆往上翻一截，整体揉皱。"""
    W = bend_over(W, (.27, 0), (-.25, -1), 200, .035)
    W = bend_over(W, (0, -.20), (-1, -.15), 150, .05)
    W[:, 2] += .035 * np.sin(W[:, 0] * 13 + W[:, 1] * 6) + .03 * np.sin(W[:, 1] * 15 + 1)
    W[:, 0] *= .84
    return W


def crumple_b(W):
    """两袖都收拢，左右对折的一半再散开。"""
    W = bend_over(W, (-.27, 0), (.2, -1), 195, .03)
    W = bend_over(W, (.06, 0), (.12, 1), 140, .07)
    W[:, 2] += .03 * np.sin(W[:, 1] * 12 + 2) + .02 * np.sin(W[:, 0] * 18)
    W[:, 1] *= .84
    return W

JACKET = curve([(-.27, -.44), (0, -.455), (.27, -.44), (.285, -.10), (.30, .13), (.42, -.12), (.555, -.36), (.645, -.32), (.56, -.04), (.43, .25), (.30, .335), (.15, .375),
                (.165, .50), (.135, .635), (0, .69), (-.135, .635), (-.165, .50), (-.15, .375), (-.30, .335), (-.43, .25), (-.56, -.04), (-.645, -.32), (-.555, -.36), (-.42, -.12), (-.30, .13), (-.285, -.10)], 3)


def garment(m, key, M, solids, mat, quilt=False, scale=1.0, frames=60, p=None, bend=.12, fold_fn=None, trim=None, friction=30, sleeves=True, body_mul=1.0, hold=None, h=.0185, gap=.03, sd=.007, wrinkle=None, self_fr=5):
    """带帽外套/卫衣。quilt=True 为横向绗缝的羽绒服。"""
    o = JACKET * scale
    p = p if p is not None else (3.6 if quilt else .7)
    if body_mul != 1.0:
        o = o.copy()
        k = o[:, 1] < -.12 * scale
        k &= abs(o[:, 0]) < .33 * scale
        o[k, 1] = -.12 * scale + (o[k, 1] + .12 * scale) * body_mul
    low = o[:, 1].min()
    lines = []
    if quilt:
        y = low + .075
        while y < .30 * scale:
            lines.append(line((-.5 * scale, y), (.5 * scale, y), 40) if y > -.05 * scale else line((-.28 * scale, y), (.28 * scale, y), 24))
            y += .092
        lines.append(line((-.13 * scale, .385 * scale), (.13 * scale, .385 * scale), 10))
    V, F, uv, sew, nt = two_layer(o, h, gap, lines)
    W = V.copy()
    if fold_fn:
        W = fold_fn(W)
    W = apply(M, W)
    sig = (np.round(W, 4).tobytes(), F.tobytes(), repr([(s[0], np.round(np.array(s[1], float), 3).tobytes(), np.round(np.array(s[2], float), 3).tobytes()) for s in solids]), p, bend, frames, quilt, friction)
    pin = [i for i in range(len(V)) if hold and V[i, 2] <= 0 and hold(V[i, 0] / scale, V[i, 1] / scale)]
    sig += (tuple(pin),) if pin else ()
    sig += (self_fr,) if self_fr != 5 else ()
    P = cached(key, sig, lambda: dict(V=simulate(W, F, solids, frames, p, sew, pin, 10, bend, .25, self_d=sd, dist=sd, quality=4, friction=friction, self_fr=self_fr)))["V"].astype(float)
    P = relax(smooth_loop(relax(P, F, 1), edge_count(F, nt)), F, 1, .25)
    for k in wrinkle or ():
        P = crease(P, F, uv, **k)
    if quilt:        # 绗缝鼓包：沿法线按离缝线的距离鼓起
        n = np.zeros_like(P)
        fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        for i in range(3):
            np.add.at(n, F[:, i], fn)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        ys = np.array(sorted({ln[0][1] for ln in lines}) + [low, .69 * scale])
        d = np.abs(uv[:, 1:2] - ys[None]).min(1)
        t = np.clip(d / .044, 0, 1)
        P = P + n * (.0135 * np.sqrt(1 - (1 - t) ** 2) - .003)[:, None]
    # 帽里和前襟
    c = uv[F].mean(1) / scale
    top = np.arange(len(F)) < nt
    hood = top & (((c[:, 0] / .115) ** 2 + ((c[:, 1] - .515) / .115) ** 2) < 1)
    trim = trim or mat
    rib = c[:, 1] < low / scale + .042
    for sx in (-1, 1):                    # 袖口：沿袖口线往里 5 厘米
        a, b_ = np.array((sx * .555, -.36)), np.array((sx * .645, -.32))
        nrm = np.array((-(b_ - a)[1], (b_ - a)[0]))
        nrm = nrm / np.linalg.norm(nrm) * (1 if nrm[1] > 0 else -1)
        rib |= ((c - a) @ nrm < .050) & (sx * c[:, 0] > .50) & (c[:, 1] < -.18)
    flip = np.column_stack([-uv[:, 0], uv[:, 1]])
    m.raw(P, F[top & ~hood & ~rib], mat, True, uv)
    m.raw(P, F[hood & ~rib], trim, True, uv)
    m.raw(P, F[top & rib], trim, True, uv)
    m.raw(P, F[~top & ~rib], mat, True, flip)
    m.raw(P, F[~top & rib], trim, True, flip)
    T = lambda pts, sl=slice(0, nt), up=.002: trace(pts, uv, P, F, sl, up)
    S = lambda x, y: (x * scale, y * scale)
    # 帽口包边
    seam(m, T([S(.115 * math.cos(a), .515 + .115 * math.sin(a)) for a in np.linspace(0, 6.283, 40)], up=.003), .005 * scale, mat, 6)
    # 拉链：两条布边 + 链牙 + 拉头
    zy = np.linspace(low + .01, .39 * scale, 46)
    for dx, r, mt in ((-.010, .0032, mat), (.010, .0032, mat), (0, .0028, "zipper")):
        seam(m, T([(dx, y) for y in zy], up=.0025), r, mt, 6)
    pull = T([(0, .30 * scale), (0, .27 * scale)], up=.006)
    if len(pull) == 2:
        m.tube([pull[0], pull[1]], .004, "zipper", 6)
    # 袖口、下摆罗纹：几道并排的缝线
    for sx in (-1, 1):
        for k in (.052, .058):
            a, b = np.array(S(sx * (.555 - k * .5), -.36 + k)), np.array(S(sx * (.645 - k * .5), -.32 + k))
            for sl in (slice(0, nt), slice(nt, None)):
                seam(m, T(line(a + (b - a) * .04, a + (b - a) * .96, 10), sl, .0012), .0013, mat, 4)
        # 斜插袋
        for sl in (slice(0, nt),):
            seam(m, T(line(S(sx * .20, -.12), S(sx * .13, -.29), 14), sl, .003), .0030, trim, 5)
        # 肩线、侧缝、袖中线
        for ln in ([S(sx * .150, .372), S(sx * .295, .333)], [S(sx * .284, -.42), S(sx * .283, .10)], [S(sx * .34, .315), S(sx * .47, .19), S(sx * .565, -.02), S(sx * .625, -.27)]):
            for sl in (slice(0, nt), slice(nt, None)):
                q = [p_ for a_, b_ in zip(ln[:-1], ln[1:]) for p_ in line(a_, b_, 16)]
                seam(m, T([(x * .985, y) for x, y in q], sl, .0008), .0012, trim, 4)
        # 袖窿缝
        seam(m, T(curve([S(sx * .30, .33), S(sx * .265, .24), S(sx * .272, .15), S(sx * .30, .12)], 6)[:18], up=.001), .0018, trim, 4)
    for y in (low + .044 * scale, low + .050 * scale):
        for sl in (slice(0, nt), slice(nt, None)):
            seam(m, T(line((-.255 * scale, y), (.255 * scale, y), 30), sl, .0012), .0013, mat, 4)
    if quilt:
        for ln in lines:
            for sl in (slice(0, nt), slice(nt, None)):
                seam(m, T(ln, sl, .0002), .0010, trim, 4)
    return P, F


def flat_throw(W):
    """随手一扔：整体横向挤出几道大褶，一只袖子甩开。"""
    W = bend_over(W, (.25, 0), (-.1, -1), 170, .04)
    x, y = W[:, 0].copy(), W[:, 1].copy()
    W[:, 0] = x * .70 + .03 * np.sin(y * 9)
    W[:, 1] = y * .86
    W[:, 2] += .055 * np.sin(x * 17 + 1.6 * np.sin(y * 5)) + .03 * np.sin(y * 13 + x * 5)
    return W


# ---------- 毯子、床单角 ----------
def blanket(m, key, center, real, squeeze, solids, mat, seed=0, yaw=0, h=.022, waves=(2.2, 1.8), th=.010, frames=64, bend=.9, hem=True, height=.10, hold=None):
    P0, T, nb, _ = panel(rrect_pts(real[0], real[1], .02), h)
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 8)
    a, b = P0[:, 0] / real[0], P0[:, 1] / real[1]
    ax = math.sqrt(max((real[0] / squeeze[0]) ** 2 - 1, 0)) * squeeze[0] / (waves[0] * 6.283) * 1.1
    ay = math.sqrt(max((real[1] / squeeze[1]) ** 2 - 1, 0)) * squeeze[1] / (waves[1] * 6.283) * 1.25
    x = a * squeeze[0] + .05 * np.sin(b * 7 + ph[0])
    y = b * squeeze[1] + .05 * np.sin(a * 6 + ph[1])
    z = ax * np.sin(a * waves[0] * 6.283 + ph[2] + 1.6 * np.sin(b * 4 + ph[3])) + ay * np.sin(b * waves[1] * 6.283 + ph[4] + 1.5 * np.sin(a * 5 + ph[5]))
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    V = np.column_stack([center[0] + x * c - y * s, center[1] + x * s + y * c, center[2] + z - z.min() + height * .2])
    pin = [i for i in range(len(P0)) if hold and hold(a[i], b[i])]      # 被压住的部分，不会滑走
    V[pin, 2] = center[2] + .012 + (V[pin, 2] - center[2]) * .15
    P = cached(key, (np.round(V, 4).tobytes(), repr(solids), bend, frames, tuple(pin)), lambda: dict(V=simulate(V, T, solids, frames, 0, (), pin, 12, bend, .3, self_d=.009, dist=.008, quality=4)))["V"].astype(float)
    P = smooth_loop(relax(P, T, 2), nb)
    shell(m, P, T, P0, nb, th, mat, hem)


def shell(m, P, T, uv, nb, th, mat, hem=True, back=None):
    """给单层布加厚度和卷边"""
    n = np.zeros_like(P)
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for i in range(3):
        np.add.at(n, T[:, i], fn)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    A, B = P + n * th / 2, P - n * th / 2
    m.raw(A, T, mat, True, uv)
    m.raw(B, T[:, ::-1], back or mat, True, np.column_stack([-uv[:, 0], uv[:, 1]]))
    if hem:
        m.tube([tuple(p) for p in P[:nb]], th * .62, mat, 6, closed=True)
    else:
        i = np.arange(nb)
        j = (i + 1) % nb
        m.add([tuple(p) for p in np.vstack([A[:nb], B[:nb]])], [(a, a + nb, b + nb, b) for a, b in zip(i.tolist(), j.tolist())], mat)


# ---------- 毛巾 ----------
def towel_hang(m, key, M, w, h, mat, pins, solids=(), th=.007, frames=46, bands=True, wind=.012, seed=0, gather=1.0, bend=.12, pleats=0.0):
    """吊挂的毛巾：上沿在 pins（0..1）处夹住。局部 x 宽、z 高，正面朝 -y。pins 之间的布会垂下来。"""
    nx = int(w / .014)
    P0, T, nb, _ = panel([(0, 0), (w, 0), (w, h), (0, h)], w / nx)
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 4)
    V = np.column_stack([w / 2 + (P0[:, 0] - w / 2) * gather, wind * np.sin(P0[:, 0] / w * 9 + ph[0]) * (.3 + P0[:, 1] * 0) + .004 * np.sin(P0[:, 1] * 11 + ph[1]), P0[:, 1] - h])
    if pleats:                            # 收拢：褶的深度按多出来的布宽算，越往下越松
        u = P0[:, 0] / w
        k = pleats * 6.283
        A = w * gather / k * 1.25 * math.sqrt(max(gather ** -2 - 1, 0)) * 1.15
        V[:, 1] = A * np.sin(u * k + .5 * np.sin(P0[:, 1] * 4 + ph[2]) + ph[3]) * (1 + .15 * np.sin(u * 11))
    V = apply(M, V)
    pin = [i for i in range(len(P0)) if P0[i, 1] > h - .022 and min(abs(P0[i, 0] / w - p) for p in pins) < .035]
    P = cached(key, (np.round(V, 4).tobytes(), repr(solids), tuple(pin), frames, bend), lambda: dict(V=simulate(V, T, solids, frames, 0, (), pin, 10, bend, .35, self_d=.007, dist=.006, quality=4, damp=4)))["V"].astype(float)
    P = smooth_loop(relax(P, T, 1), nb, 2)
    parts.coarse(m.name, P0, T, P, .026, pins=lambda x, y: y > h - .020 and min(abs(x / w - p) for p in pins) < .045, mass=.45, tear=1)
    shell(m, P, T, P0, nb, th, mat)
    m.tube([tuple(p) for p in P[:nb]], th * .82, mat, 7, closed=True)       # 蓬松的厚边
    if bands:
        for y in (.035, h - .035):
            for up in (th / 2 + .0006, -th / 2 - .0006):
                seam(m, trace(line((.006, y), (w - .006, y), 26), P0, P, T, slice(None), up), .0016, mat, 4)
    return P, T, P0


def clip(m, M, mat="towel_blue"):
    """晾衣夹：两片夹身 + 弹簧。局部夹口朝 -z"""
    with m.under(M):
        for s in (-1, 1):
            with m.under(at(0, s * .004, .012) @ rot("X", s * 9)):
                m.box((-.006, -.0025 + s * .003, -.040), (.006, .0025 + s * .003, .030), mat, .0018)
                for i in range(4):
                    m.box((-.0062, -.003 + s * .0035, .010 + i * .005), (.0062, .003 + s * .0035, .0125 + i * .005), mat, .0008)
        m.tube([(-.0085 + .017 * i / 24, .0065 * math.cos(i * 1.6), .0 + .0065 * math.sin(i * 1.6)) for i in range(25)], .0010, "chrome", 5)


def hanger(m, M, w=.40, mat="alu"):
    """铁丝衣架：挂钩朝 +z，局部 x 为宽"""
    with m.under(M):
        t = [(0, 0, 0), (-w / 2 + .02, 0, -.105), (-w / 2, 0, -.118), (-w / 2 + .012, 0, -.128), (w / 2 - .012, 0, -.128), (w / 2, 0, -.118), (w / 2 - .02, 0, -.105)]
        m.tube(t, .0016, mat, 6, closed=True)
        m.tube([(.003 * math.cos(i * 1.4), .003 * math.sin(i * 1.4), .0 + i * .0018) for i in range(16)] + [(0, 0, .034), (-.004, 0, .052)] + [(.018 * math.cos(a) - .0, 0, .066 + .018 * math.sin(a)) for a in np.linspace(3.5, -1.0, 12)], .0016, mat, 6)


def seed_of(key):
    return sum(map(ord, key))


# ---------- 塑料袋 ----------
def plastic_bag(m, key, M, solids, mat="bag_film", w=.34, h=.36, p=1.0, print_=None, film=False):
    """背心袋：两个提手，瘪下去堆着"""
    o = [(-w / 2, 0), (w / 2, 0), (w / 2 + .01, h * .62), (w / 2, h), (w / 2 - .075, h), (w / 2 - .085, h * .74), (0, h * .66), (-w / 2 + .085, h * .74), (-w / 2 + .075, h), (-w / 2, h), (-w / 2 - .01, h * .62)]
    V, F, uv, sew, nt = two_layer(o, .0095 if film else .017, .03)
    W = V.copy()
    k = V[:, 1] / h
    W[:, 0] *= .72 + .25 * np.sin(k * 3)
    W[:, 2] = V[:, 2] * 1.0 + np.sign(V[:, 2]) * .085 * np.maximum(np.sin(np.clip(k * 1.35, 0, 1) * 3.1416), 0) ** .7 + .010 * np.sin(V[:, 0] * 60 + k * 9)
    W = np.column_stack([W[:, 0], W[:, 2], W[:, 1] * .9 + .02 + .008 * np.sin(V[:, 0] * 45)])
    W = apply(M, W)
    sig = (np.round(W, 4).tobytes(), repr(solids), p)
    P = cached(key, sig, lambda: dict(V=simulate(W, F, solids, 34, p, (), (), 16, .02, .12, self_d=.005, dist=.005, quality=4)))["V"].astype(float)
    P = relax(P, F, 1, .3)
    if film:                              # 薄塑料：先是长的拉折，再是碎的尖褶
        P = crease(P, F, uv, .0075, .060, seed_of(key), (1, 1.9), .20, .8)
        P = crease(P, F, uv, .0036, .028, seed_of(key) + 1, (1, 1.3), .22, .7)
        for sl in (slice(0, nt), slice(nt, None)):      # 袋底和袋口的热封边
            seam(m, trace(line((-w * .48, .010), (w * .48, .010), 40), uv, P, F, sl, .0006), .0009, mat, 4)
    put(m, P, F, uv, nt, mat)
    if print_:
        c = uv[F].mean(1)
        for y, dy in ((h * .30, .016), (h * .22, .010)):
            pass
        for y, r in ((h * .34, .0035), (h * .29, .0035), (h * .24, .0025)):
            seam(m, trace(line((-w * .26, y), (w * .26, y), 26), uv, P, F, slice(0, nt), .001), r, print_, 5)


# ---------- 裤子 ----------
def shorts(m, key, M):
    """卡其裤：两条裤腿、裤腰、裤袢、门襟、斜插袋，裤腰两处夹在衣架上，布自然垂出竖褶。局部 x 宽、z 向下"""
    o = curve([(-.205, 0), (.205, 0), (.214, -.09), (.232, -.24), (.238, -.40), (.236, -.565), (.055, -.575), (.040, -.42), (.012, -.262), (-.012, -.262), (-.040, -.42), (-.055, -.575), (-.236, -.565), (-.238, -.40), (-.232, -.24), (-.214, -.09)], 1)
    V, F, uv, sew, nt = two_layer([tuple(p) for p in np.array(o)[::-1]], .0135, .02)
    x, y = V[:, 0], V[:, 1]
    fall = np.clip(-y / .12, 0, 1)
    ph = 1.0 * np.sin(y * 9) + .5
    fold = .026 * np.sin(x * 62 + ph) * (.35 + .65 * fall) + .010 * np.sin(x * 23 + y * 7)
    W = np.column_stack([x * .66, fold + np.sign(V[:, 2]) * (.006 + .016 * fall), y])
    W = apply(M, W)
    pin = [i for i in range(len(V)) if y[i] > -.014 and abs(abs(x[i]) - .175) < .022]
    P = cached(key, (np.round(W, 4).tobytes(), len(pin), "v2"), lambda: dict(V=simulate(W, F, (), 46, .25, (), pin, 9, .05, .32, self_d=.006, dist=.006, quality=5, damp=2.5)))["V"].astype(float)
    nb = edge_count(F, nt)
    P = smooth_loop(relax(P, F, 3, .5), nb, 3)
    F = F[:, ::-1]                        # 外轮廓是反着走的，把面翻到朝外
    c = uv[F].mean(1)
    top, band = np.arange(len(F)) < nt, c[:, 1] > -.034
    flip = np.column_stack([-uv[:, 0], uv[:, 1]])
    for k, u in ((top, uv), (~top, flip)):
        m.raw(P, F[k], "khaki", True, u)
    T = lambda pts, sl=slice(0, nt), up=.0015: trace(pts, uv, P, F, sl, up)
    for sl in (slice(0, nt), slice(nt, None)):
        seam(m, T(line((-.200, -.036), (.200, -.036), 44), sl), .0017, "khaki", 5)       # 裤腰上下两道
        seam(m, T(line((-.200, -.005), (.200, -.005), 44), sl), .0014, "khaki", 5)
        for q in (-.155, -.07, .07, .155):                                              # 裤袢
            seam(m, T(line((q, -.002), (q, -.043), 6), sl, .0036), .0042, "khaki", 6)
        for s in (-1, 1):
            for dy in (0, .006):                                                        # 裤脚双明线
                seam(m, T(line((s * .058, -.548 + dy), (s * .232, -.540 + dy), 26), sl), .0010, "khaki", 4)
            seam(m, T(line((s * .125, -.040), (s * .208, -.165), 18), sl), .0019, "khaki", 5)    # 斜插袋
            seam(m, T(line((s * .137, -.060), (s * .145, -.555), 60), sl, .0008), .0009, "khaki", 4)  # 裤中缝
        seam(m, T(line((0, -.036), (0, -.255), 26), sl), .0017, "khaki", 5)
    seam(m, T(line((.018, -.036), (.018, -.150), 14)), .0011, "khaki", 4)                # 门襟明线
    b = T([(.004, -.018)], up=.004)
    if len(b):
        m.lathe([(0, -.0018), (.0070, -.0018), (.0078, 0), (.0070, .0018), (0, .0018)], "brown", 16, tuple(b[0]))


# ---------- 窗帘 ----------
def curtain(m, key, rail, x0, x1, bottom, sweep=0.0, tuck=None, solids=(), mat="curtain", hooks=13):
    """打褶的窗帘：顶端按挂钩成褶固定，自然下垂。rail=(y,z)。sweep 把下摆往一侧拨。"""
    y, z = rail
    uu = np.linspace(0, 1, 900)
    top = np.column_stack([x0 + (x1 - x0) * uu, .040 * np.sin(uu * hooks * 6.283)])
    fullw = float(np.linalg.norm(np.diff(top, axis=0), axis=1).sum())      # 布宽等于褶皱展开的弧长
    h = z - bottom
    P0, T, nb, _ = panel([(0, 0), (fullw, 0), (fullw, h), (0, h)], .036)
    u, v = P0[:, 0] / fullw, 1 - P0[:, 1] / h
    rng = np.random.default_rng(len(key))
    ph = rng.uniform(0, 6.28, 5)
    amp = .040 * (1 + .12 * np.sin(u * 17 + ph[0]))
    s = sweep * v ** 1.6
    X = x0 + (x1 - x0) * u + s * (1 - .45 * u)
    Y = y + amp * np.sin(u * hooks * 6.283 + .6 * np.sin(v * 3 + u * 5 + ph[1])) * (1 + .3 * v)
    V = np.column_stack([X, Y, z - h * v])
    pin = [i for i in range(len(P0)) if P0[i, 1] > h - .02]
    P = cached(key, (np.round(V, 4).tobytes(), repr(solids), len(pin)), lambda: dict(V=simulate(V, T, solids, 30, 0, (), pin, 14, .5, .35, self_d=.010, dist=.008, quality=4, damp=4)))["V"].astype(float)
    P = smooth_loop(relax(P, T, 3), nb, 2)
    parts.coarse(m.name, P0, T, P, .062, rail=lambda a, b: b > h - .01, mass=1.1, span=[round(x0, 3), round(x1, 3)])
    shell(m, P, T, P0, nb, .004, mat, True)
    for yy in (h - .055, .055):
        for up in (.0028, -.0028):
            seam(m, trace(line((.01, yy), (fullw - .01, yy), 150), P0, P, T, slice(None), up), .0012, mat, 4)
    # 挂环
    for i in range(hooks):
        x = x0 + (x1 - x0) * (i + .5) / hooks
        m.tube([(x, y + .012 * math.cos(a), z + .014 + .013 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .0015, "white", 5, closed=True)


# ---------- 床垫和床单 ----------
def mattress(m, x0, x1, y0, y1, z, th, mat, seed=0, amp=1.0):
    """铺着床单的床垫：圆边、拉扯出的斜褶、四角收拢的皱。y0 > y1。"""
    w, d = abs(x1 - x0), abs(y0 - y1)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ph = np.random.default_rng(seed).uniform(0, 6.28, 10)
    g = lambda t: .5 + .5 * math.copysign(1 - (1 - abs(2 * t - 1)) ** 1.5, 2 * t - 1)       # 边缘加密

    def fn(u, v):
        a, b = 2 * g(u) - 1, 2 * g(v) - 1
        ex, ey = 1 - abs(a), 1 - abs(b)
        r = .055
        rx, ry = min(1, ex * w / 2 / r), min(1, ey * d / 2 / r)
        e = math.sqrt(max(0, 1 - (1 - rx) ** 2)) * math.sqrt(max(0, 1 - (1 - ry) ** 2))
        X, Y = a * w / 2, b * d / 2
        s = .0045 * math.sin(X * 31 + 3 * math.sin(Y * 3.1 + ph[0]) + ph[1]) * (.4 + .6 * math.sin(Y * 2.3 + ph[2]) ** 2)
        s += .0040 * math.sin(Y * 38 + 4 * math.sin(X * 5 + ph[3]) + ph[4]) * math.exp(-ex * w / 2 / .16)       # 靠边的竖褶
        s += .0050 * math.sin((X + Y) * 26 + 2 * math.sin(Y * 5 + ph[5])) * math.exp(-(ex * w + ey * d) / .5)
        s += .0060 * math.sin(X * 6 + ph[6]) * math.sin(Y * 3.7 + ph[7])
        k = .012 * e                                                  # 鼓出去一点
        return cx + X + math.copysign(k, a) * (1 - rx), cy + Y, z + th * e + amp * s * e

    P = np.array([[fn(i / 40, j / 74) for i in range(41)] for j in range(75)], float)
    m.sheet_grid(P, mat, .003, (w, d), grid=([g(i / 40) for i in range(41)], [g(j / 74) for j in range(75)]))
    m.box((cx - w / 2 + .02, cy - d / 2 + .02, z - .001), (cx + w / 2 - .02, cy + d / 2 - .02, z + .004), mat, 0)


def sheet_edge(m, x, s, y0, y1, ztop, drop, mat, seed=0, w=.16):
    """床单从床沿垂下来的一条。s 为朝外方向，drop(u) 为各处垂下的长度。"""
    ph = np.random.default_rng(seed).uniform(0, 6.28, 5)

    def fn(u, v):
        y = y0 + (y1 - y0) * u
        h = max(.012, drop(u) * (1 + .10 * math.sin(u * 23 + ph[0]) + .05 * math.sin(u * 51 + ph[1])))
        t = v * (w * .45 + h)
        o = min(1, t / .05)
        f = .011 * math.sin(u * 44 + 1.5 * math.sin(u * 13 + ph[2]) + ph[3]) * min(1, v * 1.6)
        if t < w * .45:
            return x - s * (w * .45 - t), y, ztop + .002 + .002 * math.sin(u * 40)
        q = t - w * .45
        return x + s * (.020 * (1 - math.exp(-q / .012)) + f + .006), y, ztop - q - .010 * (1 - math.exp(-q / .02))

    m.sheet(fn, 90, 14, mat, .0028, (abs(y1 - y0), .4))
