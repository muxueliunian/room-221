"""照着 2026-12-31 晚上那张照片补的东西：竹凉席、棉被收纳袋、网布办公椅、皮斜挎包、套着袋子的碗、桌垫、雨伞、包装盒、地上的碎屑。"""
import math
import numpy as np
from lib.geom import at, collide, rot, rrect, spline
from lib.sim import cached, curve, line, panel, relax, simulate, smooth_loop, trace, two_layer
from . import soft


# ---------- 竹凉席 ----------
def bamboo_mat(m, x0, x1, y0, y1, z, zfn=None):
    """篾条沿 x 方向。四周布包边，靠近人的一角微微翘。y0 > y1。"""
    w, d = x1 - x0, y0 - y1

    def fn(u, v):
        x, y = x0 + w * u, y1 + d * v
        c = max(0, 1 - math.hypot((1 - u) * w, v * d) / .16)
        k = .0035 * math.sin(y * 9 + 1.2) * math.sin(x * 5 + .4) + .0022 * math.sin(y * 21 + x * 6)
        return x, y, z + .007 + k + .030 * c * c

    m.sheet(fn, 26, 60, "bamboo", .0032, (w, d))
    e = [(u, 0) for u in np.linspace(0, 1, 27)[:-1]] + [(1, v) for v in np.linspace(0, 1, 61)[:-1]] + [(u, 1) for u in np.linspace(1, 0, 27)[:-1]] + [(0, v) for v in np.linspace(1, 0, 61)[:-1]]
    P = [np.array(fn(*q)) for q in e]
    c = np.array(((x0 + x1) / 2, (y0 + y1) / 2, 0))

    def inset(p, a):                      # 往里收 a 米
        return (p[0] + math.copysign(min(a, abs(c[0] - p[0])), c[0] - p[0]) * (abs(p[0] - c[0]) > w / 2 - 1e-3), p[1] + math.copysign(a, c[1] - p[1]) * (abs(p[1] - c[1]) > d / 2 - 1e-3), p[2])

    n = len(P)
    rows = [[inset(p, .013) + np.array((0, 0, .0030)) for p in P], [p + (0, 0, .0036) for p in P], [np.array(inset(p, -.002)) for p in P], [p - (0, 0, .0030) for p in P]]
    V = [tuple(q) for r in rows for q in r]
    m.add(V, [(r * n + i, (r + 1) * n + i, (r + 1) * n + (i + 1) % n, r * n + (i + 1) % n) for r in range(3) for i in range(n)], "mat_edge", True)
    m.tube([tuple(np.array(inset(p, .0112)) + (0, 0, .0032)) for p in P], .0008, "mat_edge", 4, closed=True)


# ---------- 棉被收纳袋 ----------
def quilt_bag(m, M, w=.50, d=.46, h=.27, seed=6, handle=True):
    """一只塞满被子的薄膜收纳袋：四角捏成尖，从角上放射出长折痕，面上有印子一样的灰影；边上一圈黑包边和拉链"""
    n, o = 12, []
    for k in range(4):                    # 四条边微微内凹，角就显得尖
        a, b = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)][k:k + 2] if k < 3 else ((-w / 2, d / 2), (-w / 2, -d / 2))
        t = np.array((b[0] - a[0], b[1] - a[1])) / math.dist(a, b)
        for i in range(n):
            u = i / n
            p = np.array(a) * (1 - u) + np.array(b) * u + np.array((-t[1], t[0])) * .034 * math.sin(math.pi * u) ** .8
            o.append(tuple(p))
    P, F, uv, nt = soft.inflate(o, .0135, h, .105, (), wrinkle=.0015, freq=9, seed=seed, lump=.7)
    c = np.array([(sx * w / 2, sy * d / 2) for sx in (-1, 1) for sy in (-1, 1)])
    D = np.linalg.norm(uv[:, None] - c[None], axis=2)
    j, dd = D.argmin(1), D.min(1)
    ang = np.arctan2(*(c[j] - uv).T[::-1])
    N = soft.normals(P, F)
    ray = np.abs(((ang * 5.1 + j * 1.3) % 1) - .5) * 2                    # 角上放射的折痕
    P = P + N * (.0085 * (ray ** 2.2 - .35) * np.exp(-((dd - .09) / .085) ** 2))[:, None]
    P = soft.crease(P, F, uv, .0070, .150, seed, (1.0, 2.6), .30, .70)
    P = soft.crease(P, F, uv, .0022, .060, seed + 1, (1, 2.6), .34, .50)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "quilt_film")
    nb = soft.edge_count(F, nt)
    edge = np.array(P[:nb])
    m.tube([tuple(p) for p in edge], .0042, "webbing", 6, closed=True)
    A = np.array(M)[:3, :3]
    T = lambda pts, sl=slice(0, nt), up=.0016: trace(pts, uv, P, F, sl, up)
    for q in (.030, .044):                                                # 拉链两侧的黑布边
        soft.seam(m, T([(x, -d / 2 + q + .034 * math.sin(math.pi * (x / w + .5)) ** .8) for x in np.linspace(-w * .42, w * .44, 46)]), .0026, "webbing", 5)
    soft.seam(m, T([(x, -d / 2 + .037 + .034 * math.sin(math.pi * (x / w + .5)) ** .8) for x in np.linspace(-w * .42, w * .44, 46)]), .0030, "bag_film", 5)
    if handle:
        up = A[:, 2]
        for s in (-1, 1):
            e = T([(x, s * .035 + d * .24) for x in np.linspace(-.080, .080, 15)], up=.004)
            strap(m, [tuple(np.array(p) + up * .070 * math.sin(i / 14 * math.pi) ** .7 + A[:, 1] * s * .012 * math.sin(i / 14 * math.pi)) for i, p in enumerate(e)], A[:, 1], .030, .0032)


def strap(m, pts, side, w, th, mat="webbing", twist=None):
    """织带：沿折线铺一条扁带，side 为带宽方向"""
    P = np.array(pts, float)
    side = np.array(side, float)
    n = len(P)
    G = np.zeros((3, n, 3))
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t /= np.linalg.norm(t) + 1e-9
        s = side if twist is None else side * math.cos(twist[i]) + np.cross(t, side) * math.sin(twist[i])
        s = s - t * s.dot(t)
        s /= np.linalg.norm(s) + 1e-9
        for j in range(3):
            G[j, i] = P[i] + s * w * (j - 1) / 2
    L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    m.sheet_grid(G, mat, th, (L, w))
    for j in (0, 2):
        m.tube([tuple(p) for p in G[j]], th * .55, mat, 5)


# ---------- 网布办公椅 ----------
def office_chair(m, x, y, deg, headrest=True, turn=18, name=None):
    """五星脚、气杆、网布坐垫和靠背、腰托、扶手、头枕。局部 +y 为坐着时的前方。返回碰撞用的网格。"""
    c, net = "chair_black", "net_black"
    n0, f0 = len(m.v), len(m.f)
    with m.under(at(x, y, 0) @ rot("Z", deg)):
        # 底座
        for k in range(5):
            with m.under(rot("Z", turn + 72 * k)):
                m.tube(spline([(0, 0, .098), (.10, 0, .092), (.20, 0, .078), (.290, 0, .064)], 4), .021, c, 10, r2=.0125)
                m.box((.03, -.0035, .070), (.24, .0035, .080), c, .001)
                a = (37 * k) % 70 - 35
                with m.under(at(.292, 0, 0) @ rot("Z", a)):
                    m.lathe([(0, .050), (.012, .050), (.013, .062), (.009, .072), (0, .072)], c, 14)
                    m.sheet(lambda u, v: ((.030 + .001) * math.cos(math.pi * u) - .010, (v - .5) * .052, .026 + .031 * math.sin(math.pi * u)), 12, 2, c, .003)
                    for s in (-1, 1):
                        with m.under(at(-.010, s * .0145, .0265) @ rot("X", 90)):
                            m.lathe([(0, -.0085), (.021, -.0085), (.0258, -.006), (.0265, 0), (.0258, .006), (.021, .0085), (.012, .0085), (.011, .0070), (0, .0070)], "rubber", 24)
        m.lathe([(0, .060), (.040, .062), (.044, .075), (.042, .105), (.032, .118), (.0285, .122)], c, 28)
        m.lathe([(.0275, .118), (.0275, .250), (.0255, .252), (.0170, .254), (.0145, .256), (.0145, .400)], c, 22)
        m.cyl((0, 0, .254), (0, 0, .405), .0140, "chrome", 18)
        # 托盘和调节杆
        m.box((-.085, -.125, .392), (.085, .105, .432), c, .012)
        for s, yy in ((-1, .02), (1, -.03)):
            m.tube(spline([(s * .07, yy, .410), (s * .16, yy, .404), (s * .235, yy + .006, .408)], 4), .0050, c, 8)
            with m.under(at(s * .245, yy + .006, .409)):
                m.box((-.028, -.010, -.005), (.028, .010, .006), c, .003)
        # 坐垫：边框 + 网面，前沿下弯
        def seat(u, v, k=1.0, dz=0.0):
            a, b = 2 * u - 1, 2 * v - 1
            q = max(abs(a), abs(b)) / (1e-9 + (abs(a) ** 5 + abs(b) ** 5) ** .2)
            px, py = a * q * .245 * k, b * q * .235 * k
            return px * (1 - .07 * max(0, -b)), py, .478 + dz - .012 * (1 - a * a) * (1 - b * b) + .012 * a * a - .034 * max(0, b - .45) ** 1.5 / .41 + .008 * max(0, -b - .5)

        m.sheet(lambda u, v: seat(u, v), 22, 22, net, .010)
        rim = [(u, 0) for u in np.linspace(0, 1, 17)[:-1]] + [(1, v) for v in np.linspace(0, 1, 17)[:-1]] + [(u, 1) for u in np.linspace(1, 0, 17)[:-1]] + [(0, v) for v in np.linspace(1, 0, 17)[:-1]]
        m.tube([seat(u, v, 1.0, -.004) for u, v in rim], .0125, c, 10, closed=True)
        m.sheet(lambda u, v: seat(.10 + .8 * u, .10 + .8 * v, 1, -.040), 10, 10, c, .012)
        for s in (-1, 1):
            m.tube(spline([(s * .075, .04, .425), (s * .15, .03, .432), (s * .225, .02, .462)], 3), .013, c, 8)

        # 靠背：上宽下窄的一圈框，网面绷在里面
        def back(a, k=1.0):
            sx, sz = math.cos(a), math.sin(a)
            px = math.copysign(abs(sx) ** .62, sx) * .232 * k
            pz = math.copysign(abs(sz) ** .70, sz) * .255 * k
            px *= 1 + .10 * (pz / .255) - .16 * max(0, -pz / .255) ** 2
            zz = .800 + pz
            return px, -.232 - .050 * ((pz / .255) * .5 + .5) ** 1.5 - .030 * math.cos((pz / .255 + .55) * 2.1) + .85 * px * px, zz

        A = np.linspace(0, 2 * math.pi, 61)
        m.tube([back(a) for a in A[:-1]], .0135, c, 12, closed=True)
        m.tube([tuple(np.array(back(a, .955)) + (0, .004, 0)) for a in A[:-1]], .0050, "rubber", 8, closed=True)
        m.sheet(lambda u, v: back(2 * math.pi * u, max(.0006, 1 - v) * .97), 60, 9, net, .0035, (1.5, .26))
        # 腰托和背后的支架
        m.sheet(lambda u, v: (lambda p: (p[0], p[1] - .022, p[2]))((lambda px, zz: (px, -.250 + .85 * px * px, zz))((u - .5) * .33, .655 + .095 * v)), 16, 6, c, .014)
        m.tube(spline([(0, -.10, .412), (0, -.215, .425), (0, -.300, .500), (0, -.318, .640), (0, -.330, .820), (0, -.345, .985)], 5), .0205, c, 12, r2=.0150)
        for s in (-1, 1):
            m.tube(spline([(0, -.330, .800), (s * .09, -.322, .860), (s * .185, -.262, .930), (s * .222, -.232, .965)], 5), .0125, c, 10, r2=.0100)
            m.tube(spline([(0, -.318, .660), (s * .10, -.295, .640), (s * .185, -.232, .660)], 5), .0115, c, 10)
        if headrest:
            m.tube(spline([(0, -.342, .960), (0, -.352, 1.050), (0, -.330, 1.130), (0, -.292, 1.165)], 5), .0125, c, 10)
            m.cyl((-.030, -.300, 1.160), (.030, -.300, 1.160), .0135, c, 14)

            def head(a, k=1.0):
                sx, sz = math.cos(a), math.sin(a)
                px, pz = math.copysign(abs(sx) ** .7, sx) * .158 * k, math.copysign(abs(sz) ** .8, sz) * .076 * k
                return px, -.262 + 2.4 * px * px - .30 * max(0, pz) - 2.0 * pz * pz, 1.160 + pz

            m.tube([head(a) for a in A[:-1:2]], .0110, c, 10, closed=True)
            m.sheet(lambda u, v: head(2 * math.pi * u, max(.0006, 1 - v)), 44, 7, net, .010, (.8, .1))
        # 扶手
        for s in (-1, 1):
            m.tube(spline([(s * .10, -.03, .418), (s * .215, -.035, .424), (s * .272, -.030, .470), (s * .282, -.022, .560), (s * .282, -.015, .655)], 5), .0155, c, 12)
            m.lathe([(.0210, .525), (.0225, .530), (.0225, .600), (.0200, .606)], c, 16, (s * .282, -.018, 0))
            with m.under(at(s * .280, .025, .655)):
                m.prism(rrect(.086, .255, .034, 6), .026, "chair_black", .008, True)
            m.box((s * .280 - .030, -.045, .646), (s * .280 + .030, .075, .657), c, .003)
    if name:
        collide(x - .25, y - .25, x + .25, y + .25, 0, 1.0, tag=name)
    return "mesh", np.round(np.array([tuple(p) for p in m.v[n0:]]), 3), [(f[0] - n0, f[k] - n0, f[k + 1] - n0) for f in m.f[f0:] for k in range(1, len(f) - 1)]


# ---------- 包、衣物 ----------
def sling_bag(m, M, tail):
    """黑色软面斜挎包：光滑的面料，几道大褶，斜拉链、压线；tail 为肩带走过的折线（世界坐标）"""
    o = curve([(-.225, -.060), (-.215, .070), (-.150, .125), (.02, .118), (.16, .085), (.235, .035), (.232, -.030), (.15, -.085), (-.02, -.118), (-.165, -.112)], 6)
    P, F, uv, nt = soft.inflate([tuple(p) for p in o], .0115, .215, .060, (), wrinkle=.0030, freq=5, seed=14, lump=1.1)
    P[:, 2] = np.where(P[:, 2] < 0, P[:, 2] * .66, P[:, 2])
    P[:, 0] = P[:, 0] * .76 + .035
    P[:, 2] = np.where(P[:, 2] > 0, P[:, 2] * (1.42 - .9 * np.clip(P[:, 0], -.2, .2)), P[:, 2])        # 左头撑得高，往右收
    for x0, y0, dx, dy, w_, a_, ln in ((-.10, .035, 1, -.10, .013, .013, .085), (.00, .010, 1, .22, .015, .012, .075), (-.02, -.035, 1, -.30, .012, .010, .060), (.10, -.010, 1, .35, .013, .012, .060), (-.15, -.010, .2, 1, .014, .010, .045), (.09, .045, 1, .05, .010, .008, .070)):      # 几道长褶：一边是棱，一边是沟，中间是光滑的软面
        l = math.hypot(dx, dy)
        s_, d_ = ((uv[:, 0] - x0) * dx + (uv[:, 1] - y0) * dy) / l, ((uv[:, 0] - x0) * dy - (uv[:, 1] - y0) * dx) / l
        d_ = d_ + .012 * np.sin(s_ * 21 + x0 * 40)
        P[:, 2] += np.where(P[:, 2] > 0, 1, 0) * a_ * (np.exp(-((d_ - w_) / w_) ** 2) * .8 - np.exp(-(d_ / (w_ * .8)) ** 2)) * np.exp(-(s_ / ln) ** 2)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "pu_soft")
    T = lambda pts, up=.0015: trace(pts, uv, P, F, slice(0, nt), up)
    nb = soft.edge_count(F, nt)
    m.tube([tuple(p) for p in P[:nb]], .0028, "pu_soft", 6, closed=True)
    z = [(-.185 + .36 * t, .045 - .055 * t + .020 * math.sin(t * 3)) for t in np.linspace(0, 1, 36)]
    for dy, r, mt in ((-.008, .0022, "pu_soft"), (.008, .0022, "pu_soft"), (0, .0026, "zipper")):
        soft.seam(m, T([(a, b + dy) for a, b in z]), r, mt, 6)
    for dy in (-.013, .013):
        soft.seam(m, T([(a, b + dy) for a, b in z], .0006), .0006, "dark_grey", 4)
    q = T([z[-1], (z[-1][0] + .030, z[-1][1] - .016)], .006)
    if len(q) == 2:
        m.tube(q, .0034, "zipper", 6)
    soft.seam(m, T([(.150, y) for y in np.linspace(-.075, .080, 16)]), .0016, "pu_soft", 5)
    strap(m, spline(tail, 6), (0, 1, 0), .036, .0030)


def buckle(m, M, mat="chair_black"):
    """日字扣"""
    with m.under(M):
        m.tube([(p[0], p[1], 0) for p in rrect(.052, .034, .006, 3)], .0032, mat, 6, closed=True)
        m.cyl((-.024, 0, 0), (.024, 0, 0), .0028, mat, 8)


# 棉布：先是几道拉长的褶，再是细碎的
LIGHT = (dict(amp=.0016, size=.060, seed=3, stretch=(1, 2.0), sharp=.30, keep=.5),)
COTTON = (dict(amp=.0055, size=.110, seed=3, stretch=(1, 2.2), sharp=.12, keep=.60), dict(amp=.0022, size=.045, seed=4, stretch=(1.4, 1), sharp=.16, keep=.45))


def dropped(W, a=.030, kx=.66, ky=.80):
    """脱下来随手一丢：衣身往中间收成几道长褶，一只袖子搭在胸前，另一只伸出去，下摆翻起一角"""
    W = soft.bend_over(W, (.235, 0), (-.16, -1), 174, .008)
    x, y = W[:, 0].copy(), W[:, 1].copy()
    body = np.exp(-(x / .30) ** 4)
    sx = kx + (.90 - kx) * (1 - body)                      # 袖子少收一点
    W[:, 0] = x * sx + .016 * np.sin(y * 11 + 1)
    W[:, 1] = y * ky + .018 * np.sin(x * 12 + 1)
    u = x + .30 * y + .030 * np.sin(y * 8 + 1) + .012 * np.sin(y * 21)
    v = y - .35 * x + .030 * np.sin(x * 9)
    W[:, 2] += a * (np.sin(u * 6.283 / .105) * (.35 + .65 * np.sin(y * 6.5 + 2.2 * np.sin(x * 5)) ** 2) + .55 * np.sin(v * 6.283 / .150 + 1) * np.sin(x * 8 + 2) ** 2) + a * 1.2
    return W


PANTS = [(-.20, 0), (.20, 0), (.215, -.22), (.235, -.55), (.215, -.99), (.075, -.99), (.050, -.62), (.012, -.27), (-.012, -.27), (-.050, -.62), (-.075, -.99), (-.215, -.99), (-.235, -.55), (-.215, -.22)]


def pants(m, key, M, solids, mat, fold, scale=.92, frames=60, hold=None, gap=.010, wrinkle=((.0068, .105, (1, 2.0), .11, .65), (.0032, .042, (1.5, 1), .16, .50)), calm=1):
    """长裤：裤腰、裤袢、扣子、门襟、斜插袋、后袋、内外侧缝、双明线裤脚。fold 把平铺的裤子先叠起来，再落到 solids 上"""
    o = [(a * scale, b * scale) for a, b in PANTS][::-1]
    V, F, uv, sew, nt = two_layer(o, .0135, gap)
    W = soft.apply(M, fold(V.copy()))
    pin = [i for i in range(len(V)) if hold and hold(uv[i, 0], uv[i, 1])]
    P = cached(key, (np.round(W, 4).tobytes(), repr([(s[0], len(s[1]), np.round(np.array(s[1], float), 3).tobytes()) for s in solids]), tuple(pin), frames, "v3"), lambda: dict(V=simulate(W, F, solids, frames, 0, (), pin, 12, .06, .32, self_d=.0035, dist=.004, quality=4)))["V"].astype(float)
    nb = soft.edge_count(F, nt)
    P = smooth_loop(relax(P, F, calm, .4), nb, 2 + calm)
    for i, (amp, size, st, sh, keep) in enumerate(wrinkle):
        P = soft.crease(P, F, uv, amp, size, 4 + i, st, sh, keep)
    soft.put(m, P, F, uv, nt, mat)
    S = lambda x, y: (x * scale, y * scale)
    for sl in (slice(0, nt), slice(nt, None)):
        front = sl.start == 0
        T = lambda pts, up=.0012, sl=sl: trace(pts, uv, P, F, sl, up)
        for y, r in ((-.040, .0019), (-.036, .0008), (-.004, .0019), (-.009, .0008)):       # 裤腰上下两道
            soft.seam(m, T(line(S(-.196, y), S(.196, y), 44)), r, mat, 5)
        for q in (-.15, -.07, .07, .15):
            for dx in (-.0045, .0045):
                soft.seam(m, T(line(S(q + dx, .000), S(q + dx, -.047), 7), .0030), .0022, mat, 5)
        for s in (-1, 1):
            if front:
                for dx in (0, .007):
                    soft.seam(m, T(line(S(s * (.118 - dx), -.044), S(s * (.206 - dx), -.172), 20)), .0016 if dx == 0 else .0008, mat, 5)
            else:                                                            # 后袋
                for a_, b_ in (((.055, -.105), (.150, -.105)), ((.055, -.105), (.057, -.215)), ((.150, -.105), (.148, -.215)), ((.057, -.215), (.102, -.232)), ((.102, -.232), (.148, -.215))):
                    soft.seam(m, T(line(S(s * a_[0], a_[1]), S(s * b_[0], b_[1]), 12)), .0014, mat, 4)
            for y in (-.968, -.962):
                soft.seam(m, T(line(S(s * .080, y), S(s * .210, y), 16)), .0009, mat, 4)
            soft.seam(m, T([S(s * x, y) for x, y in ((.045, -.62), (.035, -.50), (.022, -.38), (.004, -.275))]), .0013, mat, 4)
            soft.seam(m, T([S(s * (.066 + .010 * k), -.62 - .33 * k) for k in np.linspace(0, 1, 24)]), .0010, mat, 4)
            for dx, r in ((0, .0017), (.008, .0007)):
                soft.seam(m, T([S(s * (.210 - dx + .016 * math.sin(k * math.pi)), -.05 - .91 * k) for k in np.linspace(0, 1, 60)], .0008), r, mat, 4)
        soft.seam(m, T(line(S(0, -.040), S(0, -.262), 26)), .0015, mat, 5)
        if front:
            soft.seam(m, T([S(.030, -.042 - .13 * k) if k < .8 else S(.030 - (k - .8) * .15, -.146 - (k - .8) * .12) for k in np.linspace(0, 1, 18)]), .0008, mat, 4)
            b = [T([S(.004 + a, -.021 + c)], .0012) for a, c in ((0, 0), (.012, 0), (0, .012))]
            if all(len(q) for q in b):                       # 扣子，朝向跟着布面
                p0, p1, p2 = (np.array(q[0]) for q in b)
                nn = np.cross(p1 - p0, p2 - p0)
                nn = nn if nn.dot(p0 - np.array(trace([S(.004, -.021)], uv, P, F, slice(nt, None), .0012)[0])) > 0 else -nn
                V3 = __import__("mathutils").Vector
                with m.under(at(*p0) @ V3(nn).to_track_quat("Z", "Y").to_matrix().to_4x4()):
                    m.lathe([(0, -.0014), (.0090, -.0014), (.0100, .0006), (.0088, .0026), (.0066, .0018), (0, .0018)], "chrome", 20)


def folded_cloth(m, M, ln=.44, w=.125, mat="white_cloth", seed=3):
    """随手叠平的一条白衣服：三层，边上看得到叠层和毛边"""
    r = np.random.default_rng(seed).uniform(0, 6.28, 9)
    g = .0052                                   # 层距
    prof = []
    for k in range(3):
        a, b = (-1, 1) if k % 2 == 0 else (1, -1)
        for t in np.linspace(0, 1, 15)[(1 if k else 0):]:
            prof.append((a + (b - a) * t, k * g))
        if k < 2:                               # 折边圆角
            for t in (.25, .5, .75):
                prof.append((b * (1 + .035 * math.sin(math.pi * t)), k * g + g * t))
    nv = 34
    P = np.zeros((nv + 1, len(prof), 3))
    for i in range(nv + 1):
        v = i / nv
        ww = w / 2 * (1 + .14 * math.sin(v * 5 + r[0]) - .25 * math.exp(-((v - .55) / .05) ** 2) + .10 * math.exp(-((1 - v) / .10) ** 2))
        for j, (x, z) in enumerate(prof):
            sh = (z / g - 1) * .012 * math.sin(v * 4 + r[1])
            lift = .010 * math.exp(-((v - .55) / .07) ** 2) + .004 * math.sin(v * 17 + r[2]) ** 2 + .003 * math.sin(x * 4 + v * 11 + r[3]) ** 2
            P[i, j] = x * ww + sh + .030 * math.sin(v * 2.7 + r[4]), (v - .5) * ln + .010 * x * math.sin(z * 300 + r[5]), .003 + z * (1 + lift * 60) + lift * (.3 + z / g * .35)
    G = P.reshape(-1, 3)
    nu = len(prof) - 1
    F = np.array([t for i in range(nv) for j in range(nu) for a in [i * (nu + 1) + j] for t in ((a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1))])
    uv = np.array([(j / nu * w * 3, i / nv * ln) for i in range(nv + 1) for j in range(nu + 1)])
    G = soft.crease(G, F, uv, .0030, .045, seed, (1, 1.4), .16, .6)
    G[:, 2] = np.maximum(G[:, 2], .0015)
    P = soft.apply(M, G).reshape(nv + 1, nu + 1, 3)
    m.sheet_grid(P, mat, .0016, (w * 3, ln))
    for i in (0, nv):
        for k, q in ((0, .0013), (1, .0007)):
            m.tube([tuple(p) for p in P[abs(i - k * 2)]], q, mat, 5)


def tote(m, M, w=.40, h=.42):
    """橄榄绿帆布袋：垂挂着，底部微微撑开"""
    P, F, uv, nt = soft.inflate(soft.rrect_pts(w, h, .012), .0125, .034, .07, (), wrinkle=.0050, freq=9, seed=17, lump=1.2)
    k = .5 - uv[:, 1] / h
    P[:, 2] = P[:, 2] * (.25 + .9 * k) + .011 * np.sin(uv[:, 0] * 26 + 2.2 * np.sin(uv[:, 1] * 9)) * (1 - .4 * k) + .010 * np.sin(uv[:, 0] * 11 + 1)
    P = soft.crease(P, F, uv, .0050, .110, 8, (1, 2.0), .12, .6)
    P = soft.crease(P, F, uv, .0020, .045, 9, (1, 1.3), .16, .45)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "olive")
    nb = soft.edge_count(F, nt)
    m.tube([tuple(p) for p in P[:nb]], .0022, "olive", 5, closed=True)
    for y in (h * .5 - .028, h * .5 - .034):
        for sl in (slice(0, nt), slice(nt, None)):
            soft.seam(m, trace(line((-w * .48, y), (w * .48, y), 30), uv, P, F, sl, .001), .0010, "olive", 4)


# ---------- 桌面小物 ----------
def bagged_bowl(m, M, r=.084, h=.059):
    """外卖圆纸碗（红底国潮贴图、卷边碗沿、内凹圈足、竖向纸缝），外面套一只透明塑料袋，袋口朝左歪着收成一个尖"""
    n = 64
    lo = r * .955                                      # 圆纸桶：只收一点点底
    with m.under(M):
        V, F, U = [], [], []
        for i in range(n + 1):
            t = 2 * math.pi * i / n
            for q, z in ((lo, .0), (lo + (r - lo) * .5, h * .5), (r, h)):
                V.append((q * math.cos(t), q * math.sin(t), z))
        for i in range(n):
            for k in range(2):
                F.append((i * 3 + k, (i + 1) * 3 + k, (i + 1) * 3 + k + 1, i * 3 + k + 1))
                U.append([(i / n, k / 2), ((i + 1) / n, k / 2), ((i + 1) / n, (k + 1) / 2), (i / n, (k + 1) / 2)])
        m.add(V, F, "bowl_guochao", True, U)
        m.lathe([(lo - .0035, .006), (lo - .0035, .0), (lo, .0)], "book_cream", n)          # 圈足内凹
        m.lathe([(0, .0062), (lo - .0035, .006)], "book_cream", 40)
        m.lathe([(r - .0006 + .0024 * math.cos(a), h + .0008 + .0024 * math.sin(a)) for a in np.linspace(-2.2, 2.9, 11)], "book_cream", n)
        m.lathe([(r - .0022, h - .001), (lo + (r - lo) * .5 - .0012, h * .5), (lo - .0012, .009), (0, .008)], "kraft", n)
        a = 2.55                                       # 竖缝：外层纸压着的一条边
        m.sheet(lambda u, v: ((lo + (r - lo) * v + .0005) * math.cos(a + .05 * u), (lo + (r - lo) * v + .0005) * math.sin(a + .05 * u), .001 + (h - .004) * v), 2, 2, "bowl_seam", .0003)
        # 剩汤、面条和辣油
        lv = h * .52
        rl = lo + (r - lo) * .52 - .0016
        m.lathe([(rl, lv + .0012), (rl - .003, lv), (0, lv)], "soup", 40)
        rng = np.random.default_rng(3)
        for k in range(46):                            # 剩的面条：细长、带卷，半浮在汤面上，绕成几团
            g = k % 4
            c = np.array(((-.022, .012), (.020, .018), (.006, -.024), (-.004, .004))[g])
            a, q, tw = rng.uniform(0, 6.28), rng.uniform(.008, .030), rng.choice((-1, 1)) * rng.uniform(.8, 1.5)
            P = []
            for i in range(9):
                t = a + tw * i * .42
                x, y = c[0] + q * math.cos(t) * (1 + .12 * math.sin(i * 2.3 + k)) + .0016 * math.sin(i * 2.9 + k), c[1] + q * math.sin(t) * .8 + .0016 * math.cos(i * 3.1 + k)
                e = math.hypot(x, y)
                if e > rl - .004:
                    x, y = x * (rl - .004) / e, y * (rl - .004) / e
                P.append((x, y, lv + .0006 + .0030 * max(0, math.sin(i * .9 + k * 1.7)) * (1 - g * .15) - (.0022 if i in (0, 8) else 0)))
            m.tube(spline(P, 3), .00115, "noodle", 5)
        for k in range(14):                            # 葱花
            a, q = rng.uniform(0, 6.28), rl * rng.uniform(.15, .92)
            with m.under(at(q * math.cos(a), q * math.sin(a), lv + .0008) @ rot("X", rng.uniform(-25, 25)) @ rot("Z", rng.uniform(0, 180))):
                ro = rng.uniform(.0016, .0026)
                m.lathe([(ro, 0), (ro, .0022), (ro * .72, .0022), (ro * .72, 0)], "scallion", 9)
        for k in range(9):
            a, q = rng.uniform(0, 6.28), rl * rng.uniform(.2, .8)
            m.lathe([(0, .0009), (rng.uniform(.002, .005), .0005)], "chili", 10, (q * math.cos(a), q * math.sin(a), lv + .0004))
        # ---- 塑料袋：碗坐在袋子里，袋口在偏左上方打了个结。先摆成松垮的口袋，再用布料模拟让它自己塌下来
        P, F, uv = bowl_bag(r, lo, h)
        m.raw(P, F, "film_clear", True, uv)
        k = P[np.argmax(P[:, 2])]                      # 袋口拧成一小撮
        rng = np.random.default_rng(4)
        for i in range(5):
            a = i * 1.3 + .4
            e = k + (.013 * math.cos(a) - .004, .013 * math.sin(a), .012 + .006 * rng.uniform(-1, 1))
            m.sheet(lambda u, v, a=a, e=e: tuple(k * (1 - v) + e * v + np.array((-math.sin(a), math.cos(a), .25 * math.sin(u * 7 + i))) * (u - .5) * (.004 + .014 * v)), 5, 3, "film_clear", 0)


def bowl_bag(r, lo, h):
    """套在碗外面的薄塑料袋：碗壁处贴紧，碗沿以上松，结吊着往一边歪，中间往下塌出大褶"""
    n, nv = 112, 46
    top = np.array((-.040, .010, h + .128))
    rng = np.random.default_rng(21)
    ph = rng.uniform(0, 6.28, 12)
    G = []
    for j in range(nv + 1):
        v = j / nv
        for i in range(n):
            a = 2 * math.pi * i / n
            if v < .18:                                # 碗底到碗沿
                t = v / .18
                q, z, c = np.interp(t, [0, .10, 1], [lo * .9, lo + .0030, r + .0062]), np.interp(t, [0, .10, 1], [.0006, .0016, h + .002]), (0, 0)
                q += .0030 * t * abs(math.sin(a * 9 + 3 * math.sin(a * 2 + ph[0]) + v * 9)) + .0014 * t * math.sin(a * 23 + ph[1])
            else:
                t = (v - .18) / .82
                q = (r + .0062) * float(np.interp(t, [0, .10, .30, .55, .78, .92, 1], [1, 1.07, 1.13, .99, .64, .27, .05]))
                z = h + .002 + (top[2] - h) * float(np.interp(t, [0, .10, .30, .55, .78, .92, 1], [0, .115, .38, .68, .885, .965, 1]))
                c = top[:2] * t ** 1.4
                e = math.sin(math.pi * min(1, t * 1.15)) if t < .87 else .25
                q *= 1 + e * (.055 * math.sin(a * 7 + ph[2] + 1.4 * math.sin(a * 2 + ph[3])) + .030 * math.sin(a * 13 + ph[4] + 3 * t))
            G.append((q * math.cos(a) + c[0], q * math.sin(a) + c[1], z))
    P = np.array(G)
    F = np.array([t for j in range(nv) for i in range(n) for p, q in [(j * n + i, j * n + (i + 1) % n)] for t in ((p, q, q + n), (p, q + n, p + n))])
    uv = np.array([(i / n * 2 * math.pi * r, j / nv * .26) for j in range(nv + 1) for i in range(n)])
    k = 48                                             # 碗：碰撞用的实心网格
    Q = [(lo, 0), (r + .0015, h), (r + .0025, h + .003), (r - .002, h + .003), (r * .97, h * .55)]
    SV = [(0, 0, 0)] + [(a * math.cos(2 * math.pi * i / k), a * math.sin(2 * math.pi * i / k), z) for a, z in Q for i in range(k)] + [(0, 0, h * .55)]
    SF = [(0, 1 + (i + 1) % k, 1 + i) for i in range(k)] + [f for j in range(len(Q) - 1) for i in range(k) for a, b in [(1 + j * k + i, 1 + j * k + (i + 1) % k)] for f in ((a, b, b + k), (a, b + k, a + k))] + [(len(SV) - 1, 1 + (len(Q) - 1) * k + i, 1 + (len(Q) - 1) * k + (i + 1) % k) for i in range(k)]
    pin = [i for i in range(len(P)) if i < 7 * n or i >= (nv - 2) * n]
    V = cached("bowl_bag", (np.round(P, 4).tobytes(), "b5"), lambda: dict(V=simulate(P * 4, F, [("mesh", np.round(np.array(SV) * 4, 4), SF)], 24, 0, (), pin, 9, .4, .10, self_d=.005, dist=.005, quality=6, gravity=.45) / 4))["V"].astype(float)
    return relax(V, F, 1, .25), F, uv


def water_bottle(m, M, cap="cap_blue", label="label_blue", level=.47, h=.216, r=.0328):
    """550 毫升矿泉水：矮胖瓶身，圆顶肩，腰上几圈凹筋，七瓣瓶底，矮瓶盖。反光和折射都靠形体和材质，不画线。标签条码在局部 -y"""
    z0 = h * .862                                      # 瓶口支撑环
    grooves = [(.172, .060, .0085), (.204, .060, .0085), (.462, .050, .0075), (.492, .055, .0085), (.524, .055, .0085), (.556, .045, .0085)]
    zs = np.unique(np.r_[np.linspace(.0, .034, 18), np.linspace(.034, h * .218, 9), np.linspace(h * .222, h * .44, 4), np.linspace(h * .445, h * .58, 34), np.linspace(h * .59, z0 - .002, 16)])
    n = 84

    def prof(z):
        k = z / h
        if k < .58:
            q = 1 - sum(d * math.exp(-((k - g) / w) ** 2) for g, d, w in grooves)
            if .220 < k < .442:
                q = .985
        else:
            t = (k - .58) / (.862 - .58)
            q = .375 + (1 - .375) * max(0, 1 - t ** 2.2) ** .62
        return q

    def petal(t, z):
        """瓶底花瓣：瓣面外鼓，瓣与瓣之间是一道往上收尖的深沟，脚尖着地、沟底抬高"""
        c = abs(math.cos(3.5 * t))                     # 1 在瓣中间，0 在沟里
        w = max(0, 1 - z / .036)
        g = math.exp(-(c / (.10 + .34 * w)) ** 2)
        foot = max(0, 1 - z / .009) ** 2
        return 1 - .20 * w ** .7 * g - .13 * foot, .0062 * g * max(0, 1 - z / .016)

    def body(shrink, a, b, mat):
        Z = [z for z in zs if a <= z < b - .0004] + [b]
        V = []
        for z in Z:
            for i in range(n):
                t = 2 * math.pi * i / n
                e, up = petal(t, z)
                q = r * prof(z) * e - shrink
                V.append((q * math.cos(t), q * math.sin(t), z + up + shrink * max(0, 1 - z / .02)))
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(Z) - 1) for k in range(n)]
        N = len(V)                                     # 底心往里顶
        for q, zz in ((.62, .0035), (.34, .0085), (.12, .0118)):
            for i in range(n):
                t = 2 * math.pi * i / n
                g = petal(t, 0)[1]
                V.append((r * q * math.cos(t), r * q * math.sin(t), zz + g * q * .8 + shrink))
        V.append((0, 0, .0122 + shrink))
        R = [0, N, N + n, N + 2 * n]
        for u, v in zip(R, R[1:]):
            F += [(v + k, v + (k + 1) % n, u + (k + 1) % n, u + k) for k in range(n)]
        F += [(len(V) - 1, R[-1] + (k + 1) % n, R[-1] + k) for k in range(n)]
        m.add(V, F, mat, True)
        return r * prof(b) - shrink

    with m.under(M):
        body(0, 0, z0 - .002, "pet_clear")
        lv = h * level
        q = body(.0009, 0, lv, "water")
        m.lathe([(q + .0006, lv + .0013), (q - .0004, lv + .0005), (q - .0022, lv), (q * .5, lv), (0, lv)], "water_top", n)      # 水面，贴壁处往上爬一点
        # 瓶口：螺纹段和支撑环
        c = r * .375
        m.lathe([(c, z0 - .003), (c, z0 + .001), (c + .0040, z0 + .0015), (c + .0044, z0 + .0022), (c + .0040, z0 + .0030), (c, z0 + .0036), (c, z0 + .010)], "pet_clear", 48)
        if label:
            V, F, U = [], [], []
            for i in range(61):
                t = 2 * math.pi * i / 60 - math.pi / 2
                for z in (h * .222, h * .437):
                    V.append((r * 1.010 * math.cos(t), r * 1.010 * math.sin(t), z))
            for i in range(60):
                F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
                U.append([(i / 60, 0), ((i + 1) / 60, 0), ((i + 1) / 60, 1), (i / 60, 1)])
            m.add(V, F, label, True, U)
            m.lathe([(r * 1.001, h * .224), (r * 1.001, h * .435)], "label_back", 60)      # 标签背面是发白的，隔着水看得到
        # 瓶盖：矮，侧面细竖纹，下面一圈防盗环
        c, z1 = .0156, z0 + .0036
        m.lathe([(c - .0010, z1), (c + .0005, z1 + .0004), (c + .0005, z1 + .0028), (c - .0008, z1 + .0033)], cap, 48)
        k_ = 120
        rib = lambda i, j: 1 - (.030 if i % 4 in (2, 3) and 0 < j < 3 else 0)
        V = [(q * rib(i, j) * math.cos(2 * math.pi * i / k_), q * rib(i, j) * math.sin(2 * math.pi * i / k_), z1 + z) for j, (q, z) in enumerate(((c - .0006, .0036), (c, .0044), (c, .0128), (c - .0003, .0142), (c - .0018, .0154))) for i in range(k_)]
        m.add(V, [(j * k_ + i, j * k_ + (i + 1) % k_, (j + 1) * k_ + (i + 1) % k_, (j + 1) * k_ + i) for j in range(4) for i in range(k_)], cap, True)
        m.lathe([(c - .0018, z1 + .0154), (c - .0030, z1 + .0156), (0, z1 + .0153)], cap, 48)


def flat_bottle(m, M):
    """踩瘪的深蓝色塑料空瓶，躺在地上：粗的一端有环筋和白标签，中间瘪下去，细的一端歪着翘起，瓶底朝外张开"""
    st = [(-.118, .012, .011, 0, .012), (-.112, .029, .020, 0, .020), (-.105, .033, .022, 0, .022), (-.050, .034, .023, 0, .023), (-.034, .032, .020, .001, .020), (-.012, .026, .013, .002, .014),
          (.020, .023, .0105, .000, .012), (.048, .021, .0105, -.003, .013), (.064, .017, .012, -.004, .018), (.078, .020, .017, -.002, .023), (.094, .027, .018, .004, .027), (.106, .026, .014, .007, .031), (.110, .015, .008, .008, .031)]
    S = np.array(st)
    n, k = 44, 78
    X = np.linspace(S[0, 0], S[-1, 0], k)
    from scipy.interpolate import PchipInterpolator as Pc
    ry, rz, yc, zc = (Pc(S[:, 0], S[:, i])(X) for i in (1, 2, 3, 4))
    V, uv = [], []
    for i, x in enumerate(X):
        rib = .0016 * math.cos((x + .1) / .0105 * 2 * math.pi) if -.104 < x < -.046 else 0
        tip = max(0, (x - .066) / .044)
        for j in range(n):
            a = 2 * math.pi * j / n
            pinch = 1 - (.30 * math.exp(-((x - .015) / .04) ** 2)) * max(0, math.sin(a)) ** 2
            y, z = (ry[i] + rib) * math.cos(a), (rz[i] + rib) * math.sin(a) * pinch
            V.append((x + .010 * tip * math.sin(a), yc[i] + y - .020 * tip ** 1.5, max(.0012, zc[i] + z)))
            uv.append((x, a * .03))
    V, uv = np.array(V), np.array(uv)
    F = np.array([t for i in range(k - 1) for j in range(n) for p, q in [(i * n + j, i * n + (j + 1) % n)] for t in ((p, q + n, q), (p, p + n, q + n))])
    lab = np.array(uv[:, 0])
    V = soft.crease(V, F, uv, .0042, .030, 9, (1.6, 1), .16, .75, np.clip((lab + .056) / .02, 0, 1))
    V = soft.crease(V, F, uv, .0018, .014, 10, (1, 1), .2, .6, np.clip((lab + .056) / .02, 0, 1))
    V[:, 2] = np.maximum(V[:, 2], .0012)
    q = np.arange(len(F)) // 2                         # 第几个小格，标签按格子贴，边才齐
    lbl = (X[q // n] > -.110) & (X[q // n] < -.070) & (q % n > n * .42) & (q % n < n * .90)
    with m.under(M):
        m.raw(V, F[~lbl], "bottle_deep", True, uv)
        m.raw(V, F[lbl], "book_white", True, uv)
        i0 = int(np.argmin(abs(X - .070)))
        m.tube([tuple(V[i0 * n + j] + (0, 0, .0004)) for j in range(n)], .0022, "pet_line", 5, closed=True)
        m.cyl((-.117, 0, .013), (-.131, 0, .012), .0125, "white", 20)


def small_tray(m, M):
    """浅绿小方盒，里面几只燕尾夹"""
    with m.under(M):
        w, d, h = .118, .090, .032
        o, i = rrect(w, d, .008, 4), rrect(w - .006, d - .006, .006, 4)
        n = len(o)
        V = [(p[0], p[1], 0) for p in o] + [(p[0], p[1], h) for p in o] + [(p[0], p[1], h) for p in i] + [(p[0], p[1], .003) for p in i]
        m.add(V, [(r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k) for r in range(3) for k in range(n)] + [tuple(range(n))[::-1], tuple(3 * n + k for k in range(n))], "mint_green", False)
        m.tube([(p[0], p[1], h) for p in o], .0021, "mint_green", 6, closed=True)
        rng = np.random.default_rng(8)
        for k, (x, y, z, rz, rx) in enumerate(((-.034, -.020, .009, 12, 4), (.004, -.024, .009, 74, -6), (.036, -.014, .009, 160, 3), (-.030, .022, .009, 205, -4), (.010, .022, .010, 118, 8), (-.006, -.002, .021, 40, 14), (.030, .016, .018, 285, -12))):
            fold_clip(m, at(x, y, z) @ rot("Z", rz) @ rot("X", rx), .025 if k % 3 else .019, flat=k % 2 == 0)


def fold_clip(m, M, w=.025, flat=False):
    """黑色燕尾夹：一片弯成三角形的钢皮，夹口卷边，两只钢丝手柄，一只可以贴回夹身"""
    s = w / .025
    prof = [(.0150, .0004), (.0146, .0012), (.0100, .0018), (.0040, .0042), (.0006, .0060), (0, .0054), (0, -.0054), (.0006, -.0060), (.0040, -.0042), (.0100, -.0018), (.0146, -.0012), (.0150, -.0004)]
    with m.under(M):
        m.sheet_grid(np.array([[((u - .5) * w, y * s, z * s) for u in (0, .25, .5, .75, 1)] for y, z in prof], float), "black", .0006)
        for sg in (-1, 1):
            m.tube([(-w * .32, .0146 * s, sg * .0012 * s), (w * .32, .0146 * s, sg * .0012 * s)], .0011 * s, "black", 7)
            back = flat and sg > 0                                            # 贴着夹身翻回去，或者朝前张开
            d = np.array((0, -.90, .22 * sg)) if back else np.array((0, .96, .26 * sg))
            o = np.array((0, .0146 * s, sg * .0014 * s))
            p = [(-.30, 0), (-.28, .006), (-.13, .013), (-.15, .019), (-.20, .024), (-.13, .0285), (0, .0295), (.13, .0285), (.20, .024), (.15, .019), (.13, .013), (.28, .006), (.30, 0)]
            m.tube(spline([tuple(o + np.array((q * w, 0, 0)) + d * t * s * (.84 if back else 1)) for q, t in p], 3), .00062 * s, "chrome", 6)


def laptop_stand(m, M, h=.17):
    """铝合金笔记本支架：两条斜腿、托臂、前挡"""
    with m.under(M):
        for s in (-1, 1):
            for a, b, w in (((s * .105, .095, .004), (s * .100, -.070, h - .012), .016), ((s * .092, -.115, .004), (s * .096, .070, h - .012), .016)):
                A, B = np.array(a), np.array(b)
                strap(m, [tuple(A + (B - A) * t) for t in np.linspace(0, 1, 5)], (1, 0, 0), w, .0045, "alu")
            m.box((s * .098 - .012, -.125, h - .012), (s * .098 + .012, .115, h - .006), "alu", .0015)
            m.box((s * .098 - .012, -.125, h - .010), (s * .098 + .012, -.120, h + .012), "alu", .001)
            m.box((s * .098 - .010, -.090, h - .006), (s * .098 + .010, .090, h - .0040), "rubber", .0005)
            m.cyl((s * .080, -.010, h * .53), (s * .112, -.010, h * .53), .0055, "bolt", 12)
        m.cyl((-.1, .088, .010), (.1, .088, .010), .0045, "alu", 10)
        m.cyl((-.1, -.108, .010), (.1, -.108, .010), .0045, "alu", 10)


def desk_mat(m, L, x_in, y0, y1, dz):
    """大桌垫：一半铺在右桌上，一半从桌沿滑下来。桌沿 x=fx，往 -x 方向垂"""
    fx = L.x1 - L.D["loft"]["desk_depth"]
    a, r, hang = x_in - fx, .012, .235

    def fn(u, v):
        y = y0 + (y1 - y0) * v
        s = u * (a + hang + .05 * v)
        lift = .010 * math.sin(v * 5.2 + .6) ** 2
        if s < a:
            return x_in - s, y, dz + .003 + lift * (s / a) + .020 * max(0, 1 - s / .10) * v
        q = s - a
        t = min(q / (r * 1.4), 1) * math.pi / 2 * .93
        far = max(0, q - r * 1.4)
        b = .030 * math.sin(v * 6.5 + .8) * min(1, far / .12)
        return fx - r * math.sin(t) - .006 - b - far * .20, y - .05 * far, dz + .003 + lift - r * (1 - math.cos(t)) - far * .97

    m.sheet(fn, 40, 26, "deskmat", .0042, (a + hang, y0 - y1))
    e = [fn(u, 0) for u in np.linspace(0, 1, 41)] + [fn(1, v) for v in np.linspace(0, 1, 20)[1:]] + [fn(u, 1) for u in np.linspace(1, 0, 41)[1:]] + [fn(0, v) for v in np.linspace(1, 0, 20)[1:-1]]
    m.tube(e, .0024, "webbing", 5, closed=True)


def umbrella(m, M):
    """收起来没扣紧的折叠伞，伞柄朝局部 +z：伞面一层层卷成筒，端口露出层边和几根伞骨尖；浅蓝圆柱手柄，端头有银圈"""
    with m.under(M):
        rng = np.random.default_rng(4)
        turns = 3.3

        def roll(u, v):
            a = 2 * math.pi * turns * u
            k = np.interp(v, [0, .05, .30, .75, 1], [.42, .62, .90, 1.0, 1.06])
            r = (.0165 + .0088 * turns * u ** 1.12) * k
            r += .0060 * max(0, u - .86) / .14 * (.5 + v)                 # 最外一层松开翘着
            r *= 1 + .050 * math.sin(a * 2.0 + v * 2.0) + .022 * math.sin(a * 5 + v * 7 + 1)
            z = .250 * v + (.010 * math.sin(a * .9 + 1) + .006 * math.sin(a * 3.3)) * v ** 3 - .018 * max(0, u - .80) / .2 * v
            return r * math.cos(a), r * math.sin(a), z

        m.sheet(roll, 120, 9, "umbrella", .0009, (.55, .25))
        E = [roll(u, 1) for u in np.linspace(0, 1, 121)]
        m.tube(E, .0011, "umbrella", 4)
        # 外层两道斜褶
        for a0, sgn in ((.4, 1), (3.4, 1)):
            def flap(u, v, a0=a0):
                a = a0 + 1.5 * u
                r = (.0455 + .010 * math.sin(math.pi * u) * v) * np.interp(v, [0, .3, 1], [.80, .96, 1.04])
                return r * math.cos(a), r * math.sin(a), .045 + .190 * v + .010 * u
            m.sheet(flap, 16, 10, "umbrella", .0010, (.08, .2))
        # 露出来的伞骨
        for k in range(5):
            a = .5 + k * 1.22
            r = .026 + .010 * (k % 3) / 2
            z = .232 + .010 * (k % 2)
            m.tube([(r * .92 * math.cos(a), r * .92 * math.sin(a), .12), (r * math.cos(a), r * math.sin(a), z), (r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), z + .024)], .0011, "chrome", 5)
            m.lathe([(0, -.002), (.0021, -.001), (.0023, .003), (0, .006)], "umbrella", 8, (r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), z + .024))
        # 系带：松松绕一圈，扣头垂着
        B = [(.0490 * (1 + .04 * math.sin(a * 3)) * math.cos(a), .0490 * (1 + .04 * math.sin(a * 3)) * math.sin(a), .150 - .012 * math.sin(a + 1)) for a in np.linspace(0, 6.1, 40)]
        strap(m, B, (0, 0, 1), .015, .0014, "umbrella")
        m.cyl((0, 0, .02), (0, 0, .300), .0062, "black", 14)
        m.lathe([(.0125, .262), (.0140, .264), (.0140, .280), (.0120, .284)], "black", 24)
        m.lathe([(0, .283), (.0150, .283), (.0162, .287), (.0172, .340), (.0186, .392)], "umbrella_grip", 40)
        m.lathe([(.0186, .392), (.0198, .394), (.0200, .400), (.0190, .4015)], "chrome", 40)
        m.lathe([(.0192, .4010), (.0168, .4030), (0, .4030)], "umbrella_grip", 40)
        m.cyl((0, -.0168, .330), (0, -.0184, .330), .0034, "gasket", 12)
        strap(m, spline([(-.012, .0150, .388), (-.014, .0190, .360), (-.013, .0195, .310), (-.010, .0230, .268), (-.004, .0300, .250), (.004, .0270, .262), (.006, .0200, .300), (.004, .0190, .350), (.002, .0195, .388)], 5), (1, 0, 0), .008, .0012, "umbrella")


# ---------- 双肩包 ----------
def zipper(m, pts, side, tape=.017, teeth=True, pull=None):
    """拉链：两条布边、一排链牙、金属拉头带绳。side 为布带的宽度方向（逐点或固定）"""
    strap(m, pts, side, tape, .0016, "webbing")
    P = np.array(pts, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if teeth:
        n = int(L[-1] / .0036)
        V, F = [], []
        s0 = np.array(side, float) / np.linalg.norm(side)
        k0 = len(P) // 2                                    # 牙朝外
        out = 1 if np.cross(P[k0 + 1] - P[k0], s0).dot(P[k0] - P[[0, -1]].mean(0)) > 0 else -1
        for i in range(n):
            q = np.array([np.interp(L[-1] * (i + .5) / n, L, P[:, k]) for k in range(3)])
            t = np.array([np.interp(min(L[-1], L[-1] * (i + .5) / n + .003), L, P[:, k]) for k in range(3)]) - q
            t /= np.linalg.norm(t) + 1e-9
            s = s0 - t * s0.dot(t)
            s /= np.linalg.norm(s) + 1e-9
            u = np.cross(t, s)
            b = len(V)
            for sy, sz in ((-1, .0004), (-.7, .0019), (.7, .0019), (1, .0004)):   # 一颗牙：顶面加前后两个斜面
                for sx in (-1, 1):
                    V.append(tuple(q + s * sx * .0021 + t * sy * .0013 + u * sz * out))
            F += [tuple(b + k for k in f) for f in ((0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6))]
        m.add(V, F, "zip_teeth")
    if pull is not None:
        i = int(pull * (len(P) - 1))
        q, t = P[i], P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        t = t / np.linalg.norm(t)
        s = np.array(side, float) / np.linalg.norm(side)
        u = np.cross(t, s)
        c = P.mean(0)
        u = u if u.dot(q - c) > 0 else -u
        m.tube([tuple(q - t * .008 + u * .004), tuple(q + t * .008 + u * .004)], .0052, "zipper", 8)
        d = np.array((0, 0, -1.0))
        a = q + u * .008
        m.tube([tuple(a), tuple(a + u * .003 + d * .012)], .0024, "zipper", 6)
        m.tube(spline([tuple(a + u * .003 + d * .012), tuple(a + u * .006 + d * .024), tuple(a + u * .004 + d * .046)], 3), .0022, "webbing", 6)


def pad_strap(m, pts, side, w, th=.013):
    """加厚肩带：中间鼓、两边薄，边上一圈包边。side 为 None 时取垂直于 y 的宽度方向"""
    C, n = np.array(pts, float), len(pts)
    w = np.broadcast_to(w, (n,))
    G = np.zeros((9, n, 3))
    U = np.zeros((n, 3))
    for i in range(n):
        t = C[min(i + 1, n - 1)] - C[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        q = np.cross(t, (0, 1.0, .001)) if side is None else np.array(side, float) - t * np.dot(t, np.array(side, float))
        q /= np.linalg.norm(q)
        U[i] = np.cross(q, t)
        for j in range(9):
            G[j, i] = C[i] + q * w[i] * (j / 8 - .5)
    k = (1 - np.abs(np.linspace(-1, 1, 9)) ** 3)[:, None, None]
    A, B = G + U * (th * .5 * k + .0015), G - U * (th * .5 * k + .0015)
    L = float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum())
    m.sheet_grid(A, "pack", .0008, (float(w[0]), L))
    m.sheet_grid(B, "net_black", .0008, (float(w[0]), L))
    for j in (0, 8):
        m.tube([tuple(p) for p in G[j]], .0036, "webbing", 8)
    return G


def pack(m, M, h=.45, w=.150, d=.078, accent=None, seed=2, straps=True, teeth=True, slump=False):
    """黑色双肩包：平整的裁片、包边、两道大拉链绕过包顶、前袋弧形拉链、提手、加厚肩带和调节扣。局部背面朝 +y，底在 z=0"""
    n, nz = 60, 34

    def half(z):
        """高度 z 处的半宽、半厚"""
        a = min(1, z / .045)
        b = min(1, (h - z) / .105)
        c = math.sqrt(max(0, 1 - (1 - a) ** 2)) * .10 + .90
        t = max(0, 1 - (1 - b) ** 2.6) ** .5
        return w * c * (.34 + .66 * t), d * (.88 + .12 * math.sqrt(max(0, 1 - (1 - a) ** 2))) * (.50 + .50 * max(0, 1 - (1 - b) ** 2.2) ** .5) * (1 - .10 * z / h)

    def skin(a, z, k=1.0):
        W, D = half(z)
        c, s = math.cos(a), math.sin(a)
        e = 2 / 4.6
        y = D * math.copysign(abs(s) ** e, s)
        if s < 0:                                  # 前面被东西撑得略鼓
            y *= 1 + .10 * math.sin(min(1, z / .30) * math.pi) * abs(s)
        return W * math.copysign(abs(c) ** e, c) * k, y * k, z

    zs = [h * (.5 - .5 * math.cos(math.pi * (i / nz) ** .92)) for i in range(nz + 1)]
    V = np.array([skin(2 * math.pi * i / n, z) for z in zs for i in range(n)])
    F = np.array([t for r in range(nz) for i in range(n) for a, b in [(r * n + i, r * n + (i + 1) % n)] for t in ((a, b, b + n), (a, b + n, a + n))])
    per = 2 * (w + d) * 1.9
    uv = np.array([(i / n * per, z) for z in zs for i in range(n)])
    low = np.clip(1.25 - uv[:, 1] / h * 1.1, .15, 1)
    V = soft.crease(V, F, uv, .0016 if slump else .0036, .115, seed, (1.7, 1), .13, .50, low)
    V = soft.crease(V, F, uv, .0014, .045, seed + 1, (1.3, 1), .16, .35, low)
    i0 = len(m.v)
    with m.under(M):
        m.raw(V, F, "pack", True, uv)
        m.add([tuple(p) for p in V[:n]], [tuple(range(n))[::-1]], "pack")
        m.add([tuple(p) for p in V[-n:]], [tuple(range(n))], "pack")
        # 前后裁片的包边
        for a0 in (.80, -.80):
            R = [np.array(skin(a0, z, 1.006)) for z in np.linspace(.012, h - .010, 40)]
            Q = [np.array(skin(math.copysign(math.pi, a0) - a0, z, 1.006)) for z in np.linspace(h - .010, .012, 40)]
            R += [np.array(skin(a_, h - .008, 1.006)) for a_ in np.linspace(a0, math.copysign(math.pi, a0) - a0, 15)[1:-1]]
            m.tube([tuple(p) for p in R + Q], .0026, "webbing", 6)
        # 两道大拉链：从侧面绕过包顶
        for y0, zb, pl in ((-d * .42, .150, .30), (d * .22, .205, .24)):
            z1 = h - .004
            side = lambda z: half(z)[0]
            up = [(side(z) + .0022, y0, z) for z in np.linspace(zb, h - .012, 18)]
            top = [(x, y0, z1 + .0065) for x in np.linspace(side(h - .004) * .92, -side(h - .004) * .92, 9)]
            zipper(m, spline(up + top + [(-p[0], p[1], p[2]) for p in up[::-1]], 1), (0, 1, 0), .016, teeth, pl)
        # 前袋
        o = [(x, z) for x, z in rrect(.215, .205, .050, 5)]
        G = [((p[0]) * k, -d * (1.02 + .0) - t, .130 + p[1] * k) for k, t in ((1.0, -.014), (1.0, .012), (.965, .022), (.88, .0268), (.72, .0290), (.52, .0300)) for p in o]
        k = len(o)
        FF = np.array([t for r in range(5) for i in range(k) for a, b in [(r * k + i, r * k + (i + 1) % k)] for t in ((a, a + k, b + k), (a, b + k, b))])
        G = np.array(G)
        m.raw(G, FF, "pack", True, np.column_stack([G[:, 0], G[:, 2]]))
        m.add([tuple(p) for p in G[-k:]], [tuple(range(k))[::-1]], "pack")
        m.tube([(p[0] * .985, -d * 1.02 - .0175, .130 + p[1] * .985) for p in o], .0022, "webbing", 6, closed=True)
        arc_ = [(-.088, .118)] + [(-.088 + .0, .165)] + [(.088 * math.cos(t), .176 + .040 * math.sin(t)) for t in np.linspace(math.pi, 0, 15)] + [(.088, .165), (.088, .118)]
        zipper(m, [(x, -d * 1.02 - .0312, z) for x, z in arc_], (.3, 0, 1), .012, teeth, .12)
        if accent:
            m.sheet(lambda u, v: ((u - .5) * .17, -d * .98 - .012 * math.sin(u * math.pi) - .002, .275 + .075 * v), 10, 5, accent, .003)
        # 侧袋和压缩带
        for s in (-1, 1) if not slump else (1,):
            m.sheet(lambda u, v, s=s: (s * (half(.02 + .14 * v)[0] + .006 + .010 * math.sin(u * math.pi) * (.4 + .6 * v)), (u - .5) * d * 1.45, .018 + (.135 + .012 * math.cos(u * 2 * math.pi)) * v), 12, 10, "net_black", .0022, (.12, .15))
            m.tube([(s * (half(.155)[0] + .008 + .010 * math.sin(u * math.pi)), (u - .5) * d * 1.45, .154 + .012 * math.cos(u * 2 * math.pi)) for u in np.linspace(0, 1, 13)], .0036, "webbing", 8)
            strap(m, [(s * (half(.26)[0] + .0035), y, .262 - .02 * (y / d)) for y in np.linspace(-d * .72, d * .72, 4)], (0, 0, 1), .018, .0022)
            m.box((s * (half(.26)[0] + .003), -.014, .250), (s * (half(.26)[0] + .013), .014, .274), "chair_black", .002)
        # 提手：两层织带中间填厚
        hd = spline([(-.052, d * .62, h - .012), (-.047, d * .70, h + .016), (-.022, d * .74, h + .034), (.022, d * .74, h + .034), (.047, d * .70, h + .016), (.052, d * .62, h - .012)], 5)
        strap(m, hd, (0, 1, 0), .026, .0058)
        for s in (-1, 1):
            m.box((s * .052 - .013, d * .62 - .015, h - .022), (s * .052 + .013, d * .62 + .015, h - .010), "webbing", .002)
        # 背板软垫：两条竖垫，中间留气道
        for s in (-1, 1):
            m.sheet(lambda u, v, s=s: (s * (.022 + .088 * u), half(.05 + .31 * v)[1] * .985 + .013 * (max(0, 1 - abs(2 * u - 1) ** 4) * max(0, 1 - abs(2 * v - 1) ** 10)) ** .5, .05 + .31 * v), 14, 22, "net_black", .003, (.09, .31))
        # 肩带：上宽下窄、有厚度，包边一圈，下接织带和日字扣
        for s in (-1, 1) if straps else ():
            Y = half(h * .6)[1]
            c = spline([(s * .045, half(h - .05)[1] + .004, h - .040), (s * .052, Y + .030, h - .060), (s * .066, Y + .048, h - .130), (s * .088, Y + .046, h - .230), (s * .104, Y + .030, h - .310)], 6)
            C, nn = np.array(c), len(c)
            wd = np.interp(np.arange(nn) / (nn - 1), [0, .3, 1], [.070, .066, .044])
            G = pad_strap(m, C, None, wd, .015)
            strap(m, G[4] + np.array((0, .0072, 0)), (1, 0, 0), .020, .0014)            # 中间压的一条带
            e = C[-1]
            strap(m, spline([tuple(e), tuple(e + (s * .006, -.012, -.045)), (s * .122, d * .72, .050), (s * .128, d * .55, .030)], 5), (1, 0, 0), .024, .0022)
            buckle(m, at(*(e + np.array((s * .003, -.002, -.016)))) @ rot("X", 80))
            tail = e + np.array((s * .006, .006, -.022))
            strap(m, spline([tuple(tail), tuple(tail + (s * .004, .012, -.04)), tuple(tail + (s * .012, .010, -.095))], 4), (1, 0, 0), .022, .0018)
        if slump:                                           # 软包：侧面反光拼料、前面一条金色细绳，然后整只塌下去
            def side(u, v, off=.0072):
                z = .105 + .235 * v + .020 * math.sin(u * 3.0 + v * 1.2)
                W_, D_ = half(z)                            # 按前后方向均匀取点，才能跟着包身的褶走，不会一段架空一段被顶穿
                y_ = D_ * (-.78 + 1.42 * u * (1 - .30 * math.sin(v * math.pi)) + .10 * math.sin(v * 5))
                x_ = -W_ * (1 - min(.999, abs(y_ / D_)) ** 4.6) ** (1 / 4.6)
                k_ = off / math.hypot(x_, y_)
                return x_ * (1 + k_), y_ * (1 + k_), z

            m.sheet(side, 26, 26, "reflect", .0016, (.12, .21))
            for v0 in (.10, .42, .74):
                m.sheet(lambda u, v: side(.10 + .72 * u, v0 + .07 * v + .16 * u, .0094), 26, 3, "dark_grey", .0005)
            m.tube([side(u, v, .0076) for u, v in [(k / 24, 0) for k in range(25)] + [(1, k / 24) for k in range(1, 25)] + [(1 - k / 24, 1) for k in range(1, 25)] + [(0, 1 - k / 24) for k in range(1, 24)]], .0020, "webbing", 6, closed=True)
            def fall(P):
                x, y, z = P.T.copy()
                k = np.clip(z / h, 0, 1.2)
                t = np.clip((k - .52) / .48, 0, 1.3)
                x = x * (1 + .11 * np.sin(np.clip(k * 1.5, 0, 1) * math.pi) - .36 * t) + .048 * t ** 2
                y = y * (1 + .20 * np.sin(np.clip(k * 1.7, 0, 1) * math.pi) - .10 * t) - .052 * t ** 2
                # 自然下垂的褶：几道从上往下、越往下越散的软沟，走线本身保持直
                w_ = np.clip(k * 3, 0, 1) * np.clip((1.05 - k) * 4, 0, 1)
                f = np.clip(-y / d, 0, 1)
                for x0, sl, z0, ln, a_, wd in ((-.085, .22, .33, .15, .019, .020), (.070, -.22, .36, .13, .018, .019), (-.015, .10, .40, .09, .017, .022), (.112, .05, .20, .16, .013, .018), (-.118, -.05, .17, .13, .011, .018), (.030, .30, .30, .06, .010, .014)):
                    g = np.exp(-((x - x0 - sl * (z - z0)) / wd) ** 2 - ((z - z0) / ln) ** 2)
                    y = y + w_ * f * a_ * g
                for y0, sl, z0, ln, a_, wd in ((-.020, .10, .32, .13, .014, .017), (.030, -.12, .24, .15, .011, .018)):
                    g = np.exp(-((y - y0 - sl * (z - z0)) / wd) ** 2 - ((z - z0) / ln) ** 2)
                    x = x - w_ * np.sign(x) * np.clip(np.abs(x) / w, 0, 1) ** 2 * a_ * g
                z = z - h * .11 * t ** 1.6 * (1 + .35 * np.sin(x * 19 + 1.9)) - .010 * np.exp(-((k - .62) / .07) ** 2) * np.sin(x * 22)
                return np.column_stack([x, y, z])

            m.warp(i0, fall)
            y_ = -d * 1.13                                  # 抽绳：两股松松地垂着，两头穿进气眼。只让控制点跟着布走，绳子才顺
            cord = lambda P, r_, k_=5: m.tube(spline([tuple(p) for p in fall(np.array(P))], k_), r_, "gold", 6)
            for dz, xb in ((0, .052), (.012, .060)):
                cord([(-.105, y_ + .012, .352 + dz), (-.092, y_ - .008, .330 + dz), (-.050, y_ - .016, .300 + dz), (.004, y_ - .017, .291 + dz), (xb, y_ - .013, .304 + dz), (.094, y_ + .010, .350 + dz)], .0013)
            cord([(.030, y_ - .016, .296), (.034, y_ - .020, .272), (.028, y_ - .019, .246)], .0014)
            cord([(.028, y_ - .019, .247), (.027, y_ - .019, .236)], .0030, 1)


# ---------- 地上和小桌 ----------
def storage_tote(m, M, w=.36, d=.26, h=.20):
    """黑身白盖的收纳箱：收分的箱体、扣手、盖上的黑色提手槽"""
    with m.under(M):
        o = rrect(w, d, .022, 5)
        n = len(o)
        rows = [(0, .90), (.010, .93), (h * .80, .985), (h * .82, 1.02), (h * .90, 1.02)]
        V = [(p[0] * k, p[1] * k, z) for z, k in rows for p in o]
        m.add(V, [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rows) - 1) for i in range(n)] + [tuple(range(n))[::-1]], "black", True)
        with m.under(at(0, 0, h * .90)):
            m.prism(rrect(w * 1.045, d * 1.06, .026, 5), .016, "offwhite", .004, True)
        with m.under(at(0, 0, h * .90 + .0155)):
            m.prism(rrect(w * .86, d * .76, .016, 4), .008, "offwhite", .003, True)
        m.box((-.085, -.014, h * .90 + .0225), (.085, .014, h * .90 + .0245), "gasket", .0008)
        m.tube(spline([(-.080, 0, h * .9 + .024), (-.070, 0, h * .9 + .031), (0, 0, h * .9 + .033), (.070, 0, h * .9 + .031), (.080, 0, h * .9 + .024)], 4), .0052, "black", 8)
        for s in (-1, 1):
            m.box((s * w * .52 - .010, -.034, h * .60), (s * w * .52 + .010, .034, h * .97), "black", .004)
            for k in range(5):
                m.box((-w * .34 + k * w * .17 - .003, s * d * .487 - .002, .03), (-w * .34 + k * w * .17 + .003, s * d * .487 + .002, h * .72), "black", .0012)


def tall_box(m, M, w=.14, d=.30, h=.42):
    """立着的黑色包装盒，正面朝局部 -y"""
    with m.under(M):
        m.box((-w / 2, -d / 2, 0), (w / 2, d / 2, h), "carton_black", .0016)
        y = -d / 2 - .0004
        m.add([(-w / 2 + .003, y, .004), (w / 2 - .003, y, .004), (w / 2 - .003, y, h - .004), (-w / 2 + .003, y, h - .004)], [(0, 1, 2, 3)], "box_black", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        m.sheet(lambda u, v: ((u - .5) * w * .985, -d / 2 + .002 + (d - .006) * v, h + .0016 + .0035 * (1 - v) * math.sin(u * 3.1)), 6, 6, "carton_black", .0022)
        m.box((-w * .30, -.05, h + .0052), (-w * .08, .10, h + .0056), "paper", 0)
        m.box((-w * .02, -.02, h + .0052), (w * .06, .10, h + .0056), "paper", 0)
        m.box((-w / 2 - .0005, -.004, .004), (-w / 2 + .0002, .004, h - .004), "gasket", 0)
        with m.under(at(-.012, -d * .30, h + .0066) @ rot("Z", 24)):
            m.box((-.040, -.021, 0), (.040, .021, .018), "book_white", .0015)
            m.box((-.028, -.0214, .004), (.024, -.0208, .013), "book_blue", 0)


def hard_case(m, M):
    """硬壳小包：EVA 压模壳、一圈拉链、提手"""
    with m.under(M):
        o = rrect(.150, .105, .024, 6)
        with m.under(at(0, 0, 0)):
            m.prism(o, .046, "pack", .010, True)
        with m.under(at(0, 0, .0475)):
            m.prism(o, .044, "pack", .012, True)
        m.tube([(p[0] * 1.004, p[1] * 1.004, .0468) for p in o], .0030, "zipper", 6, closed=True)
        for dz in (-.0055, .0055):
            m.tube([(p[0] * 1.004, p[1] * 1.004, .0468 + dz) for p in o], .0024, "webbing", 5, closed=True)
        with m.under(at(0, 0, .0912)):
            m.tube([(p[0], p[1], 0) for p in rrect(.112, .068, .014, 5)], .0016, "pack", 5, closed=True)
        strap(m, spline([(-.032, -.053, .050), (-.028, -.064, .052), (0, -.068, .053), (.028, -.064, .052), (.032, -.053, .050)], 4), (0, 0, 1), .014, .003)


def wire_heap(m, c, r, n, seed, mats=("white", "red", "black", "gold"), th=.0011, z=0.0):
    """一团散线"""
    rng = np.random.default_rng(seed)
    for k in range(n):
        a0, P = rng.uniform(0, 6.28), []
        q = rng.uniform(.45, 1)
        for i in range(rng.integers(7, 12)):
            a = a0 + i * rng.uniform(.7, 1.3)
            P.append((c[0] + r * q * math.cos(a) * rng.uniform(.5, 1.05), c[1] + r * q * .7 * math.sin(a) * rng.uniform(.5, 1.05), c[2] + th + rng.uniform(0, z + th * 3)))
        m.tube(spline(P, 4), th, mats[k % len(mats)], 5)


def lying_roll(m, M, r=.043, ln=.215):
    """躺着的一卷装饰灯串，外面箍着红白标签。轴沿局部 x"""
    with m.under(M @ rot("Y", 90)):
        rng = np.random.default_rng(6)
        for k in range(26):
            z = -ln / 2 + ln * (k + .5) / 26
            m.tube([(r * math.cos(a) * (1 + .03 * math.sin(a * 5 + k)), r * math.sin(a) * (1 + .03 * math.sin(a * 5 + k)), z + .003 * math.sin(a * 2 + k)) for a in np.linspace(0, 6.283, 21)[:-1]], .0046, "book_cream" if k % 4 else "offwhite", 5, closed=True)
        m.cyl((0, 0, -ln / 2 + .004), (0, 0, ln / 2 - .004), r * .93, "book_cream", 24)
        for z0, z1, mt in ((-.052, .012, "red"), (.012, .052, "paper")):
            m.lathe([(r * 1.11, z0), (r * 1.11, z1)], mt, 32)
        for k in range(3):
            a = 1.9 + k * .32
            m.box((r * 1.112 * math.cos(a) - .004, r * 1.112 * math.sin(a) - .004, -.040), (r * 1.112 * math.cos(a) + .004, r * 1.112 * math.sin(a) + .004, -.004), "paper", 0)


def tissue_ball(m, M, seed=1, s=.075):
    """揉皱的纸巾"""
    r = np.random.default_rng(seed).uniform(0, 6.28, 9)

    def fn(u, v):
        x, y = (u - .5) * 2, (v - .5) * 2
        z = .30 * abs(math.sin(x * 3.1 + 2 * math.sin(y * 2.3 + r[0]) + r[1])) + .22 * abs(math.sin(y * 4.3 + x * 1.7 + r[2])) + .10 * math.sin(x * 9 + y * 7 + r[3])
        return x * s * (.62 + .16 * math.sin(y * 4 + r[4])), y * s * (.46 + .14 * math.sin(x * 5 + r[5])), max(.0012, s * z * (1.15 - .5 * max(abs(x), abs(y))))

    with m.under(M):
        m.sheet(fn, 26, 26, "paper", .0008)


def crumbs(m, spots, seed=5):
    """地上零星的碎屑：小纸屑、线头、干叶渣。spots: [(x, y, 半径, 个数)]"""
    rng = np.random.default_rng(seed)
    mats = ("cardboard", "brown", "paper", "dark_grey", "brown")
    for x, y, r, n in spots:
        for _ in range(n):
            a, q = rng.uniform(0, 6.28), r * math.sqrt(rng.uniform(0, 1))
            s, t = rng.uniform(.0014, .0050), rng.uniform(.35, .9)
            with m.under(at(x + q * math.cos(a), y + q * math.sin(a), .0006) @ rot("Z", rng.uniform(0, 360))):
                m.add([(-s, -s * t, 0), (s, -s * t * .6, .0002), (s * .7, s * t, .0010), (-s * .8, s * t * .7, .0003)], [(0, 1, 2), (0, 2, 3)], mats[rng.integers(5)])
