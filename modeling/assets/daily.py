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
def quilt_bag(m, M, w=.86, d=.48, h=.30):
    """鼓鼓的无纺布收纳袋：上下两片，中间一圈黑拉链，四角捏尖，黑织带提手"""
    P, F, uv, nt = soft.inflate(soft.rrect_pts(w, d, .035), .017, h, .085, (), wrinkle=.0075, freq=11, seed=6, lump=1.5)
    r = np.linalg.norm(uv / np.array((w / 2, d / 2)), axis=1)
    P[:, 2] += .010 * np.sin(uv[:, 0] * 31 + 3 * np.sin(uv[:, 1] * 9)) * np.clip(1.2 - r, 0, 1) + .012 * np.sin(uv[:, 1] * 19 + uv[:, 0] * 8)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "quilt_bag")
    nb = soft.edge_count(F, nt)
    edge = [tuple(p) for p in P[:nb]]
    m.tube(edge, .0058, "webbing", 6, closed=True)
    A = np.array(M)[:3, :3]
    for s in (-1, 1):
        m.tube([tuple(np.array(p) + A @ np.array((0, 0, s * .009))) for p in edge], .0016, "zipper" if s > 0 else "webbing", 4, closed=True)
    # 缝在上片的压线
    b = soft.rrect_pts(w - .15, d - .13, .05)
    for k in range(len(b)):
        soft.seam(m, trace(line(b[k], b[(k + 1) % len(b)], 14 if math.dist(b[k], b[(k + 1) % len(b)]) > .1 else 3), uv, P, F, slice(0, nt), .001), .0013, "quilt_bag", 4)
    # 提手：两条压在面上的织带，中间拱起
    for s in (-1, 1):
        q = trace([(s * .055 + x, y) for x, y in line((0, -d * .36), (0, d * .36), 30)], uv, P, F, slice(0, nt), .004)
        strap(m, q, A[:, 0], .030, .0026)
    arch = trace([(x, d * .30) for x in np.linspace(-.085, .085, 13)], uv, P, F, slice(0, nt), .004)
    up = A[:, 2]
    strap(m, [tuple(np.array(p) + up * .085 * math.sin(i / 12 * math.pi) ** .8) for i, p in enumerate(arch)], A[:, 1], .034, .0040)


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
                m.prism(rrect(.086, .255, .034, 6), .026, "rubber", .008, True)
            m.box((s * .280 - .030, -.045, .646), (s * .280 + .030, .075, .657), c, .003)
    if name:
        collide(x - .25, y - .25, x + .25, y + .25, 0, 1.0, tag=name)
    return "mesh", np.round(np.array([tuple(p) for p in m.v[n0:]]), 3), [(f[0] - n0, f[k] - n0, f[k + 1] - n0) for f in m.f[f0:] for k in range(1, len(f) - 1)]


# ---------- 包、衣物 ----------
def sling_bag(m, M, tail):
    """黑色皮面斜挎包：鼓身、斜拉链、压线、皮褶；tail 为肩带走过的折线（世界坐标）"""
    o = curve([(-.225, -.060), (-.215, .070), (-.150, .125), (.02, .118), (.16, .085), (.235, .035), (.232, -.030), (.15, -.085), (-.02, -.118), (-.165, -.112)], 6)
    P, F, uv, nt = soft.inflate([tuple(p) for p in o], .0115, .215, .060, (), wrinkle=.0050, freq=17, seed=14, lump=1.6)
    P[:, 2] = np.where(P[:, 2] < 0, P[:, 2] * .66, P[:, 2])
    P[:, 2] += .006 * np.sin(uv[:, 0] * 44 + 4 * np.sin(uv[:, 1] * 22)) * np.exp(-((uv[:, 0] - .12) / .09) ** 2)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "leather_black")
    T = lambda pts, up=.0015: trace(pts, uv, P, F, slice(0, nt), up)
    nb = soft.edge_count(F, nt)
    m.tube([tuple(p) for p in P[:nb]], .0028, "leather_black", 6, closed=True)
    z = [(-.185 + .36 * t, .045 - .055 * t + .020 * math.sin(t * 3)) for t in np.linspace(0, 1, 36)]
    for dy, r, mt in ((-.008, .0022, "leather_black"), (.008, .0022, "leather_black"), (0, .0026, "zipper")):
        soft.seam(m, T([(a, b + dy) for a, b in z]), r, mt, 6)
    for dy in (-.013, .013):
        soft.seam(m, T([(a, b + dy) for a, b in z], .0006), .0006, "dark_grey", 4)
    q = T([z[-1], (z[-1][0] + .030, z[-1][1] - .016)], .006)
    if len(q) == 2:
        m.tube(q, .0034, "zipper", 6)
    soft.seam(m, T([(.150, y) for y in np.linspace(-.075, .080, 16)]), .0016, "leather_black", 5)
    strap(m, spline(tail, 6), (0, 1, 0), .036, .0030)


def buckle(m, M, mat="chair_black"):
    """日字扣"""
    with m.under(M):
        m.tube([(p[0], p[1], 0) for p in rrect(.052, .034, .006, 3)], .0032, mat, 6, closed=True)
        m.cyl((-.024, 0, 0), (.024, 0, 0), .0028, mat, 8)


PANTS = [(-.20, 0), (.20, 0), (.215, -.22), (.235, -.55), (.215, -.99), (.075, -.99), (.050, -.62), (.012, -.27), (-.012, -.27), (-.050, -.62), (-.075, -.99), (-.215, -.99), (-.235, -.55), (-.215, -.22)]


def pants(m, key, M, solids, mat, fold, scale=.92, frames=60, hold=None):
    """长裤：裤腰、裤袢、门襟、斜插袋、侧缝。fold 把平铺的裤子先叠起来，再落到 solids 上"""
    o = [(a * scale, b * scale) for a, b in PANTS][::-1]
    V, F, uv, sew, nt = two_layer(o, .0175, .022)
    W = soft.apply(M, fold(V.copy()))
    pin = [i for i in range(len(V)) if hold and hold(uv[i, 0], uv[i, 1])]
    P = cached(key, (np.round(W, 4).tobytes(), repr([(s[0], len(s[1]), np.round(np.array(s[1], float), 3).tobytes()) for s in solids]), tuple(pin), frames), lambda: dict(V=simulate(W, F, solids, frames, .35, (), pin, 10, .10, .32, self_d=.007, dist=.007, quality=4)))["V"].astype(float)
    nb = soft.edge_count(F, nt)
    P = smooth_loop(relax(P, F, 1), nb)
    soft.put(m, P, F, uv, nt, mat)
    S = lambda x, y: (x * scale, y * scale)
    for sl in (slice(0, nt), slice(nt, None)):
        T = lambda pts, up=.0015, sl=sl: trace(pts, uv, P, F, sl, up)
        soft.seam(m, T(line(S(-.196, -.040), S(.196, -.040), 34)), .0016, mat, 5)
        soft.seam(m, T(line(S(-.196, -.006), S(.196, -.006), 34)), .0014, mat, 5)
        for q in (-.15, -.07, .07, .15):
            soft.seam(m, T(line(S(q, -.002), S(q, -.046), 6), .0034), .0040, mat, 6)
        for s in (-1, 1):
            soft.seam(m, T(line(S(s * .12, -.044), S(s * .206, -.170), 16)), .0018, mat, 5)
            soft.seam(m, T(line(S(s * .080, -.972), S(s * .210, -.972), 14)), .0011, mat, 4)
            soft.seam(m, T([S(s * x, y) for x, y in ((.045, -.62), (.035, -.50), (.022, -.38), (.004, -.275))]), .0013, mat, 4)
            soft.seam(m, T([S(s * (.218 + .010 * math.sin(k * math.pi)), -.20 - .76 * k) for k in np.linspace(0, 1, 40)], .0008), .0011, mat, 4)
        soft.seam(m, T(line(S(0, -.040), S(0, -.262), 22)), .0015, mat, 5)


def tote(m, M, w=.40, h=.42):
    """橄榄绿帆布袋：垂挂着，底部微微撑开"""
    P, F, uv, nt = soft.inflate(soft.rrect_pts(w, h, .012), .016, .060, .07, (), wrinkle=.0050, freq=9, seed=17, lump=1.2)
    k = .5 - uv[:, 1] / h
    P[:, 2] = P[:, 2] * (.25 + .9 * k) + .011 * np.sin(uv[:, 0] * 26 + 2.2 * np.sin(uv[:, 1] * 9)) * (1 - .4 * k) + .010 * np.sin(uv[:, 0] * 11 + 1)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "olive")
    nb = soft.edge_count(F, nt)
    m.tube([tuple(p) for p in P[:nb]], .0022, "olive", 5, closed=True)
    for y in (h * .5 - .028, h * .5 - .034):
        for sl in (slice(0, nt), slice(nt, None)):
            soft.seam(m, trace(line((-w * .48, y), (w * .48, y), 30), uv, P, F, sl, .001), .0010, "olive", 4)


# ---------- 桌面小物 ----------
def bagged_bowl(m, M, r=.090):
    """红碗，外面套一只透明塑料袋，袋口拧着"""
    with m.under(M):
        m.lathe([(0, .004), (r * .42, .004), (r * .44, 0), (r * .50, 0), (r * .53, .007), (r * .84, .034), (r * .98, .066)], "red", 44)
        m.lathe([(r * .98, .066), (r * 1.015, .070), (r * 1.015, .076), (r * .97, .077), (r * .955, .070)], "book_cream", 44)
        m.lathe([(r * .955, .070), (r * .82, .038), (r * .50, .013), (0, .011)], "book_cream", 44)
        m.lathe([(r * .90, .056), (0, .058)], "brown", 36)
        rng = np.random.default_rng(3)
        for _ in range(16):                 # 剩下的面条汤料
            a, q = rng.uniform(0, 6.28), rng.uniform(0, r * .66)
            m.tube(spline([(q * math.cos(a) + rng.uniform(-.02, .02), q * math.sin(a) + rng.uniform(-.02, .02), .058 + rng.uniform(.0, .004)) for _ in range(4)], 3), .0017, "book_cream" if _ % 3 else "brown", 5)

        def film(u, v):
            a = 2 * math.pi * u
            z = -.0 + .232 * v
            q = np.interp(v, [0, .04, .16, .34, .55, .74, .86, .93, 1], [.45, .72, 1.05, 1.10, .93, .55, .20, .12, .30]) * r
            f = 1 + (.018 + .10 * max(0, v - .30)) * math.sin(a * 11 + 2.4 * math.sin(a * 2 + v * 5)) + .03 * math.sin(a * 5 + v * 9)
            return q * f * math.cos(a) + .018 * v, q * f * math.sin(a) - .010 * v, .0015 + z + .010 * math.sin(a * 3) * v

        m.sheet(film, 88, 26, "film_clear", .0012)
        for k in range(9):                  # 褶上的反光线
            a = k / 9 + .03
            m.tube([film(a + .01 * math.sin(v * 7), v) for v in np.linspace(.42, .97, 14)], .0007, "bag_film", 4)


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
        for k in range(6):
            with m.under(at(rng.uniform(-.036, .036), rng.uniform(-.024, .024), .010 + .003 * k) @ rot("Z", rng.uniform(0, 180)) @ rot("X", rng.uniform(-25, 25))):
                m.prism([(-.010, -.006), (.010, -.006), (.010, 0), (.0, .0065), (-.010, 0)], .0065, "black", .0008)
                m.tube([(-.006, -.006, .003), (-.007, -.020, .004), (0, -.025, .004), (.007, -.020, .004), (.006, -.006, .003)], .0008, "chrome", 5)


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
    """收起来的折叠伞，伞柄朝局部 +z。伞面一折一折卷着，系带没扣紧"""
    with m.under(M):
        def fn(u, v):
            a = 2 * math.pi * u
            r = np.interp(v, [0, .06, .35, .80, .95, 1], [.012, .026, .036, .044, .040, .022])
            f = 1 + .20 * abs(math.sin(a * 4 + v * 1.4)) + .05 * math.sin(a * 13 + v * 8)
            return r * f * math.cos(a + .5 * v), r * f * math.sin(a + .5 * v), .245 * v + .008 * math.sin(a * 4) * (v > .9)

        m.sheet(fn, 80, 18, "umbrella", .0016)
        for k in range(8):                          # 散开的伞角
            a = k * math.pi / 4 + .2
            p = np.array((.043 * math.cos(a), .043 * math.sin(a), .205))
            q = p + np.array((.022 * math.cos(a + .5), .022 * math.sin(a + .5), .050 + .008 * (k % 3)))
            s = np.array((-math.sin(a), math.cos(a), 0)) * .017
            m.sheet(lambda u, v, p=p, q=q, s=s: tuple(p + (q - p) * v + s * (2 * u - 1) * (1 - v)), 4, 5, "umbrella", .0014)
            m.tube([tuple(q), tuple(q + (0, 0, .007))], .0018, "alu", 6)
        m.tube([(.050 * math.cos(a), .050 * math.sin(a), .120 + .006 * math.sin(a * 2)) for a in np.linspace(0, 6.283, 25)[:-1]], .0040, "umbrella", 6, closed=True)
        m.cyl((0, 0, .24), (0, 0, .285), .0065, "chrome", 14)
        m.lathe([(0, .280), (.0150, .280), (.0165, .286), (.0185, .380), (.0215, .392), (.0215, .398), (.0190, .402), (0, .402)], "umbrella", 30)
        m.box((-.006, -.0195, .325), (.006, -.0165, .345), "alu", .002)
        m.tube(spline([(0, .0190, .392), (.010, .034, .360), (.004, .050, .300), (-.010, .042, .250), (-.004, .024, .300), (0, .0195, .385)], 5), .0016, "webbing", 5)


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


def wrapper(m, M):
    """蓝色塑料包装袋：揉瘪了，两头是热封边"""
    P, F, uv, nt = soft.inflate(soft.rrect_pts(.21, .115, .008), .0075, .048, .030, (), wrinkle=.0050, freq=30, seed=22, lump=2.4)
    P[:, 1] *= 1 - .45 * np.exp(-((uv[:, 0] - .065) / .035) ** 2)
    P[:, 2] += .008 * np.sin(uv[:, 0] * 60 + uv[:, 1] * 40)
    P = soft.apply(M, P)
    soft.put(m, P, F, uv, nt, "wrap_blue")
    for a, b, c in ((-.050, -.030, .044), (-.030, .024, .030)):
        soft.seam(m, trace(line((a, b), (a + c, b + .004), 10), uv, P, F, slice(0, nt), .001), .0040, "paper", 5)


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
