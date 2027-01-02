"""鞋：一套鞋楦截面生成鞋面、内里、鞋舌、鞋带、鞋眼、中底和外底，换颜色和部件得到不同的鞋。"""
import math
import numpy as np
from lib.geom import at, rot
from lib.sdf import chaikin, shape2, smin, solid
from .soft import seam

# 站位 y（脚跟到脚尖）、半宽、鞋面顶高、底部翘起
LAST = [(-.1425, .0, .056, .007), (-.1412, .0097, .060, .006), (-.1375, .0185, .066, .004), (-.128, .0292, .073, .002), (-.110, .0365, .076, 0), (-.085, .0385, .074, 0), (-.055, .0385, .073, 0), (-.025, .0395, .079, 0),
        (.000, .042, .077, 0), (.025, .0455, .068, 0), (.050, .048, .058, 0), (.075, .0472, .050, .001), (.095, .0440, .0450, .003), (.110, .0416, .0405, .005), (.120, .0374, .0370, .007), (.130, .0302, .0325, .009), (.137, .0214, .0280, .011), (.1412, .0118, .0245, .012), (.1430, .0, .0215, .0125)]


def weld_verts(V, F):
    """合并重合的点，左右两半在中线处的明暗才连续"""
    key, idx, out = {}, [], []
    for p in V:
        k = tuple(round(c, 5) for c in p)
        if k not in key:
            key[k] = len(out)
            out.append(p)
        idx.append(key[k])
    G = []
    for f in F:
        g = [idx[i] for i in f]
        g = [a for n, a in enumerate(g) if a != g[n - 1]]
        if len(g) > 2:
            G.append(tuple(g))
    return out, G


def _dense(k):
    y = np.array([q[0] for q in LAST])
    t = np.linspace(0, 1, k)
    s = np.interp(t, np.linspace(0, 1, len(y)), y)
    from scipy.interpolate import PchipInterpolator as Pc
    return s, *(Pc(y, [q[i] for q in LAST])(s) for i in (1, 2, 3))


def outline(e=0.0, n=0):
    """鞋底外轮廓，内侧略直、外侧略鼓；按法线外扩 e"""
    n = n or QN[0]
    y, w, _, _ = _dense(n)
    P = np.array([(w_ + .003 * math.sin((y_ + .14) * 11) * min(1, w_ / .02), y_) for y_, w_ in zip(y, w)] + [(-w_ * (.97 if y_ < .02 else 1.0), y_) for y_, w_ in zip(y[1:-1], w[1:-1])][::-1])
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    Q = P + np.column_stack([t[:, 1], -t[:, 0]]) * e
    q = [tuple(p) for p in Q]
    return q[:n] + [q[n - 1]] + q[n:] + [q[0]]        # 两端各重复一次，左右点数相同


QN = [52]     # 当前鞋的轮廓分段数，精简版更少


def rise(y):
    return float(np.interp(y, [q[0] for q in LAST], [q[3] for q in LAST]))


def slab(m, e0, e1, z0, z1, mat, n=0):
    """跟着前后翘起的一层鞋底，上下外扩不同"""
    n = n or QN[0]
    a, b = outline(e0, n), outline(e1, n)
    k = len(a)
    mid = outline((e0 + e1) / 2 + .0012, n)
    V = [(x, y, z0 + rise(y)) for x, y in a] + [(x, y, (z0 + z1) / 2 + rise(y)) for x, y in mid] + [(x, y, z1 + rise(y)) for x, y in b]
    F = [(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for r in range(2) for i in range(k)]
    m.add(*weld_verts(V, F), mat, True)
    for z, o, fl in ((z0, a, True), (z1, b, False)):
        c = [((o[i][0] + o[k - 1 - i][0]) / 2, (o[i][1] + o[k - 1 - i][1]) / 2, z + rise(o[i][1])) for i in range(n)]
        VV = [(x, y, z + rise(y)) for x, y in o[:n]] + c + [(x, y, z + rise(y)) for x, y in o[n:][::-1]]
        ff = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in range(2) for i in range(n - 1)]
        m.add(VV, ff if fl else [q[::-1] for q in ff], mat, False)


def shoe(m, M, upper="shoe_white", sole="sole", out="rubber", accent=None, toe=None, heel=None, lace="lace", lining="lining", kind="court", s=1.0, q=1.0, bulk=1.0):
    """kind: court 平底板鞋 / runner 跑鞋 / slip 无鞋带。鞋头朝局部 +y，长约 0.29。"""
    QN[0] = max(18, int(52 * q))
    ls = 6 if q > .8 else 4
    i0 = len(m.v)
    with m.under(M @ at(0, 0, 0)):
        with m.under(rot("Z", 0) @ __import__("mathutils").Matrix.Scale(s, 4)):
            base = .030 if kind == "court" else .034 if kind != "chunky" else .043
            # 外底、中底
            slab(m, .003, .0045, 0, .006, out)
            if kind == "chunky":                                     # 厚中底：下层外扩，中间一道凹线，后跟露出气垫
                slab(m, .0070, .0085, .0062, .0200, sole)
                slab(m, .0060, .0060, .0200, .0225, lining)
                slab(m, .0085, .0040, .0225, base - .003, sole)
                o = [p for p in outline(.0096) if p[1] < -.058]
                o = sorted(o, key=lambda p: math.atan2(p[0], -(p[1] + .058)))
                m.tube([(x, y, .0135 + rise(y)) for x, y in o], .0050, "shoe_air", 8)
                for x, y in o[4:-4:5]:
                    m.tube([(x * 1.03, y * 1.012, .0085 + rise(y)), (x * 1.03, y * 1.012, .0185 + rise(y))], .0016, sole, 5)
            else:
                slab(m, .0045, .0035, .0062, base - .004, sole)
            if kind == "court":
                seam(m, [(x, y, base - .009 + rise(y)) for x, y in outline(.0048)], .0006, lining, 4, True)
            elif kind != "chunky":
                slab(m, .0052, .0040, .012, .018, accent or sole)
            nst, na = max(24, int(46 * q)), max(8, int(13 * q))
            Y, Wd, H, Rz = _dense(nst)
            H = base + (H - base) * bulk
            Wd = Wd * (1 + (bulk - 1) * .25)
            t0, t1 = -.010, .058                                     # 鞋舌口的范围

            def gap(y):
                """鞋口半开宽：脚踝处宽，鞋舌处收窄，鞋头闭合"""
                if y > t1:
                    return 0.0
                if y > t0:
                    return .0075 + .009 * (t1 - y) / (t1 - t0)
                back = (y + .131) / .121
                return .0235 * math.sqrt(max(0, 1 - (1 - min(1, max(0, back) * 2.2)) ** 2)) + .0165 * max(0, (y + .06) / .05) * 0

            def sec(i, side, off):
                y, w, h, r = Y[i], Wd[i] - off, H[i] - off, Rz[i]
                g = max(0, gap(y) - 0)
                pts = []
                for k in range(65):
                    t = k / 64
                    a = t * math.pi / 2
                    # 超椭圆截面：下部较直，上部收圆
                    x = w * math.cos(a) ** .62
                    z = base - .007 + r + (h - base + .007) * math.sin(a) ** .9
                    x = max(x, g + (off if g else 0)) if t < 1 else g + (off if g else 0)
                    pts.append((side * x, y, z))
                A = np.array(pts)
                L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
                t = np.linspace(0, L_[-1], na)
                return [(float(np.interp(q, L_, A[:, 0])), y, float(np.interp(q, L_, A[:, 2]))) for q in t]

            mats = {}
            for side in (-1, 1):
                for off, inner in ((0, False), (.0035, True)):
                    G = [sec(i, side, off) for i in range(nst)]
                    V = [p for g in G for p in g]
                    for i in range(nst - 1):
                        ym = (Y[i] + Y[i + 1]) / 2
                        for k in range(na - 1):
                            if inner and ym > .07:
                                continue
                            qd = (i * na + k, (i + 1) * na + k, (i + 1) * na + k + 1, i * na + k + 1)
                            if (side > 0) != inner:
                                qd = qd[::-1]
                            mt = lining if inner else upper
                            if not inner:
                                if toe and ym > .092:
                                    mt = toe
                                if heel and ym < -.112:
                                    mt = heel
                            mats.setdefault(mt, ([], {}))
                            L_, D_ = mats[mt]
                            L_.append(tuple(D_.setdefault((side, inner, j), len(D_)) for j in qd))
                            for j in qd:
                                mats[mt] = (L_, D_)
                                mats.setdefault("_v", {})[(side, inner, j)] = V[j]
            vs = mats.pop("_v")
            for mt, (fs, dd) in mats.items():
                m.add(*weld_verts([vs[k] for k in dd], fs), mt, True)
            # 鞋口包边：厚海绵领口
            col = []
            for i in range(nst):
                if gap(Y[i]) > 0:
                    col.append(sec(i, 1, .0015)[-1])
            ring = col + [(-x, y, z) for x, y, z in col[::-1]]
            m.tube(ring[: len(col) + len(col)], .0036 if kind != "slip" else .003, heel or upper, 7, closed=True)
            # 鞋垫
            o = [(x * .84, y * (.93 if kind != "chunky" else .70) - (.002 if kind != "chunky" else .034)) for x, y in outline(0)]
            with m.under(at(0, 0, base - .004)):
                m.prism(o, .004, "dark_grey" if upper != "shoe_black" else "black", 0)
            # 鞋舌
            yy = np.linspace(t1 + .008, t0 - .022, 12)
            hh = np.interp(yy, Y, H)

            def tongue(u, v):
                y = float(np.interp(v, np.linspace(0, 1, 12), yy))
                z = float(np.interp(v, np.linspace(0, 1, 12), hh)) - .0035 + .017 * max(0, v - .55) ** 1.5 * 2
                x = (u - .5) * (.028 + .014 * v)
                return x, y, z - 9 * x * x

            m.sheet(tongue, int(3 + 5 * q), int(5 + 9 * q), upper if kind == "court" else lining, .004)
            # 鞋眼和鞋带
            if kind != "slip":
                rows = np.linspace(t1 - .008, t0 + .001, 5)
                pt = []
                for y in rows:
                    i = int(np.argmin(abs(Y - y)))
                    g = sec(i, 1, 0)
                    x, z = g[-2][0] + .0035, float(np.interp(g[-2][0] + .0035, [q[0] for q in g[::-1]], [q[2] for q in g[::-1]]))
                    pt.append((x, y, z + .0012))
                for x, y, z in pt:
                    for sd in (-1, 1):
                        m.tube([(sd * x + .0022 * math.cos(a), y + .0022 * math.sin(a), z) for a in np.linspace(0, 6.283, 9)[:-1]], .0007, "alu" if kind == "runner" else "shoe_white" if kind == "chunky" else upper, 4, closed=True)
                L_ = .0021 if kind == "court" else .0017
                for a, b in zip(pt[:-1], pt[1:]):
                    for sd in (-1, 1):
                        top = max(a[2], b[2]) + .004
                        m.tube([(sd * a[0], a[1], a[2]), (sd * a[0] * .45, a[1] * .7 + b[1] * .3, top + sd * .0006), (-sd * b[0] * .45, a[1] * .3 + b[1] * .7, top - sd * .0006 + .001), (-sd * b[0], b[1], b[2])], L_, lace, ls)
                a = pt[0]
                m.tube([(-a[0], a[1], a[2]), (0, a[1], a[2] + .004), (a[0], a[1], a[2])], L_, lace, ls)
                # 蝴蝶结
                c = (0, pt[-1][1] - .004, pt[-1][2] + .0095)
                for sd in (-1, 1):
                    m.tube([(c[0] + sd * r_ * math.cos(t), c[1] + .013 * math.sin(t) + sd * .002, c[2] + z_) for r_, t, z_ in ((.0, 0, 0), (.016, .55, .003), (.032, .45, 0), (.038, .0, -.006), (.030, -.5, -.005), (.014, -.55, .001), (0, 0, 0))], L_ * .92, lace, ls)
                    m.tube([c, (sd * .010, c[1] + .012, c[2] + .001), (sd * .024, c[1] + .030, c[2] - .012), (sd * .030, c[1] + .046, c[2] - .024)], L_ * .92, lace, ls)
                m.tube([(c[0] - .004, c[1], c[2] + .001), (c[0] + .004, c[1], c[2] + .0015)], .0032, lace, 7)
            # 车缝线
            for sd in (-1, 1):
                for frac in (.36,):
                    ln = [sec(i, sd, -.0006)[int(frac * (na - 1))] for i in range(2, nst - max(2, int(5 * q)))]
                    seam(m, ln, .0006, lining if kind == "court" else (accent or lining), 4)
                if kind == "chunky":                                 # 侧面热压的包边片
                    for f0, f1, w_ in ((.10, .30, .0016), (.16, .52, .0013), (.30, .66, .0013)):
                        i0, i1 = int(nst * (.16 + f0 * .5)), int(nst * (.42 + f1 * .5))
                        ln = []
                        for i in range(i0, i1):
                            g, t_ = np.array(sec(i, sd, -.0005)), np.interp(i, [i0, i1], [f0, f1]) * (na - 1)
                            ln.append(tuple(g[int(t_)] * (1 - t_ % 1) + g[int(t_) + 1] * (t_ % 1)))
                        seam(m, ln, w_, "shoe_white", 5)
                ln = [(sd * (x + .0085), y, z - .0015) for x, y, z in pt] if kind != "slip" else []
                seam(m, ln, .0006, lining, 4)
            i = int(np.argmin(abs(Y - .088)))
            for dy in ((0, 3) if q > .8 else (0,)):
                a, b = sec(i - dy, 1, -.0006), sec(i - dy, -1, -.0006)
                m.tube(a[3:] + b[3:-1][::-1], .0006, lining if kind == "court" else upper, 4)
            if kind == "chunky":                                    # 中底前掌薄、后跟厚
                def slope(P):
                    y, z = P[:, 1], P[:, 2]
                    k = np.clip((y + .04) / .12, 0, 1)
                    P[:, 2] = z - .013 * k * k * (3 - 2 * k) * np.clip((z - .006) / .034, 0, 1)
                    return P

                m.warp(i0, slope)


def one(x, y, deg, sd, gap=.105, z=0.0, skew=4):
    """一双里的一只放在哪：sd 为 -1 左脚、1 右脚"""
    M = at(x, y, z) @ rot("Z", deg) @ at(sd * gap / 2, sd * .006, 0) @ rot("Z", -sd * skew)
    return M @ (__import__("mathutils").Matrix.Scale(-1, 4, (1, 0, 0)) if sd < 0 else at(0, 0, 0))


def pair(m, x, y, deg, gap=.105, z=0.0, skew=4, **kw):
    for sd in (-1, 1):
        shoe(m, one(x, y, deg, sd, gap, z, skew), **kw)


def _slide_field(X, Y, Z):
    """一体发泡拖鞋的距离场：厚底、四周高起的边、从后侧斜着升起来的宽鞋面、鞋头一个椭圆开口"""
    from scipy.interpolate import PchipInterpolator as Pc
    y0 = [q[0] for q in LAST]
    y = Y[0, :, 0]
    yy = np.clip(y, -.1412, .1412)
    w = Pc(y0, [q[1] for q in LAST])(yy) + .0085
    E = np.array(outline(.0085, 80))[:-1]
    q = np.stack([X[:, :, 0], Y[:, :, 0]], -1).reshape(-1, 2)
    d2 = shape2(chaikin(E, 1), q).reshape(X.shape[:2])[..., None]
    z = Z - (.010 * np.clip((Y - .085) / .06, 0, 1.2) ** 2 + .005 * np.clip((-.10 - Y) / .045, 0, 1.2) ** 2)
    # 底：侧面略鼓，脚床凹进去，边沿高起
    bulge = .0035 * np.sin(np.clip(z / .040, 0, 1) * math.pi) - .004 * np.exp(-z / .006)
    sole = np.maximum(d2 - bulge, z - .046)
    sole = np.maximum(sole, -z)
    bed = np.maximum(d2 + .010 - .006 * np.clip((z - .026) / .02, 0, 1), .0255 + .0035 * np.exp(-((Y - .0) / .05) ** 2) - z)
    sole = -smin(-sole, bed, .006)
    # 鞋面：半椭圆拱壳
    H = np.interp(y, [-.15, -.06, -.01, .03, .08, .115, .145], [.082, .082, .080, .073, .059, .049, .040])[None, :, None]
    W = (w + .0055)[None, :, None]
    r = ((np.abs(X) / W) ** 2.5 + (np.maximum(z, 0) / H) ** 2.5) ** (1 / 2.5)
    shell = np.abs((r - 1) * np.minimum(W, H) * .95 + .0045) - .0045
    back = (-.066 + 1.25 * np.maximum(z - .030, 0) ** 1.0 + 9 * np.maximum(z - .055, 0) ** 1.6) - Y      # 后口斜线
    front = .72 * (Y - (.084 - .30 * np.maximum(z - .045, 0) + .55 * np.abs(X) ** 1.15))
    band = -smin(-shell, smin(-back, -front, .006), .006)
    band = np.maximum(band, .012 - z)
    f = smin(sole, band, .012)
    return f.astype("f4")


def slide(m, M, mat="eva_crackle", tread="eva_crackle", bumps=True):
    """一体发泡厚底拖鞋，整面细碎的凹凸纹"""
    V, F = solid("slide_v2", _slide_field, (-.068, -.160, -.004), (.068, .160, .096), .0025, 4200, "6")
    c, a = V[F].mean(1), np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    bed = (a[:, 2] > .55 * np.linalg.norm(a, axis=1)) & (c[:, 2] < .036) & (c[:, 2] > .012)
    with m.under(M):
        m.raw(V, F[~bed] if tread != mat else F, mat, True)
        if tread != mat:
            m.raw(V, F[bed], tread, True)


COURT = dict(bulk=1.34, upper="shoe_white", sole="shoe_white", out="sole", accent="dark_grey", lining="lining")
PLAIN_W = dict(bulk=1.34, upper="shoe_white", sole="sole", out="bristle", heel="shoe_knit")
RUN_G = dict(upper="shoe_knit", sole="sole", out="dark_grey", accent="lining", kind="runner", lace="lace")
RUN_C = dict(bulk=1.25, upper="shoe_white", sole="book_blue", out="mint", accent="mint", toe="shoe_knit", kind="runner")
CHUNKY = dict(bulk=1.22, upper="shoe_mesh", sole="shoe_white", out="sole", accent="shoe_white", toe="shoe_white", heel="shoe_white", kind="chunky", lace="lace")      # 厚底跑鞋
PANDA = dict(bulk=1.34, upper="shoe_white", sole="shoe_white", out="shoe_white", toe="shoe_black", heel="shoe_black", accent="shoe_black", lace="shoe_black")
BLACK = dict(upper="shoe_black", sole="shoe_black", out="rubber", kind="runner", lace="shoe_black", lining="dark_grey", accent="dark_grey")
