"""杂物：水瓶、书、纸箱、纸袋、行李箱、背包、折叠小桌、遥控器、鞋架、扫把两件套、小熊、桌面小物。"""
import math
import numpy as np
from lib.geom import Mesh, at, rot, rrect, collide, spline
from lib.sim import organic


def bottle(m, x, y, z, cap="red", label="label_red", h=.315, r=.0445, handle=False, tilt=None, liquid="water", level=.56):
    """1.5 升左右的水瓶：花瓣底、腰部凹筋、肩部弧线、瓶口螺纹、竖纹瓶盖、标签、里面的水"""
    M = at(x, y, z) @ (tilt or at(0, 0, 0))
    with m.under(M):
        n = 40
        prof = [(.55, .004), (.80, .001), (.94, .006), (1.0, .020), (1.0, .030)]
        lv = [q for q in np.linspace(.030, h * .64, 38)]
        V, F = [], []
        rows = []
        for a, zz in prof:
            rows.append((a, zz, .10 if zz < .010 else .03))
        for zz in lv:
            k = zz / h
            groove = 0
            for g in (.13, .165, .52, .555, .59):
                groove += .055 * math.exp(-((k - g) / .009) ** 2)
            waist = .05 * math.exp(-((k - .345) / .10) ** 2) * (0 if label else 1)
            rows.append((1 - groove - waist, zz, 0))
        for t in np.linspace(0, 1, 12)[1:]:
            rows.append((1 - (1 - .33) * (t * t * (3 - 2 * t)) ** .9, h * (.64 + .235 * t), 0))
        rows += [(.33, h * .885, 0), (.42, h * .890, 0), (.42, h * .898, 0), (.33, h * .902, 0), (.32, h * .915, 0)]
        for a, zz, pet in rows:
            for i in range(n):
                t = 2 * math.pi * i / n
                q = r * a * (1 - pet * (.5 + .5 * math.cos(5 * t)))
                V.append((q * math.cos(t), q * math.sin(t), zz + (.004 * (.5 + .5 * math.cos(5 * t)) if pet > .05 else 0)))
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rows) - 1) for k in range(n)]
        m.add(V, F, "water_bottle", True)
        m.add(V[:n], [tuple(range(n))[::-1]], "water_bottle")
        # 水面以下
        lvl = h * level
        m.lathe([(0, .008), (r * .80, .008), (r * .955, .022), (r * .955, lvl), (0, lvl)], liquid, 28)
        if label:
            V, F, U = [], [], []
            for i in range(n + 1):
                t = 2 * math.pi * i / n
                for zz in (h * .20, h * .48):
                    V.append((r * 1.012 * math.cos(t), r * 1.012 * math.sin(t), zz))
            for i in range(n):
                F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
                U.append([(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)])
            m.add(V, F, label, True, U)
        c0, cr = h * .905, r * .40
        m.lathe([(cr * .98, 0), (cr, .002), (cr, .017), (cr * .93, .0195), (0, .020)], cap, 30, (0, 0, c0))
        m.lathe([(cr * 1.03, -.004), (cr * 1.03, -.0005), (cr * .95, 0)], cap, 30, (0, 0, c0))
        for k in range(30):
            t = 2 * math.pi * k / 30
            m.cyl((cr * math.cos(t), cr * math.sin(t), c0 + .002), (cr * math.cos(t), cr * math.sin(t), c0 + .016), .0009, cap, 4)
        if handle:
            m.tube(spline([(cr * 1.1, 0, c0 - .006), (cr * 2.2, 0, c0 + .004), (cr * 2.7, 0, c0 + .030), (cr * 1.6, 0, c0 + .044), (cr * .3, 0, c0 + .036), (-cr * .5, 0, c0 + .020)]), .0042, cap, 10)
            m.lathe([(cr * 1.02, -.003), (cr * 1.25, 0), (cr * 1.02, .003)], cap, 24, (0, 0, c0 - .008))


def book(m, M, w, d, t, cover, rng, open_=0.0):
    """精装/平装书：封面、书脊圆角、内页（微微内缩、有纸边纹）。局部 x 书脊在 -x，y 为高，z 为厚"""
    with m.under(M):
        c = min(.0016, t * .12)
        m.box((-w / 2, -d / 2, 0), (w / 2, d / 2, c), cover, .0006)
        m.box((-w / 2, -d / 2, t - c), (w / 2, d / 2, t), cover, .0006)
        k = 7
        V = []
        for y in (-d / 2, d / 2):
            for i in range(k):
                a = math.pi * i / (k - 1)
                V.append((-w / 2 - .0022 * math.sin(a), y, t / 2 - t / 2 * math.cos(a)))
        m.add(V, [(i, k + i, k + i + 1, i + 1)[::-1] for i in range(k - 1)] + [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))], cover, True)
        e = .0028
        nl = max(3, int(t / .0032))
        for i in range(nl):
            z0, z1 = c + (t - 2 * c) * i / nl, c + (t - 2 * c) * (i + 1) / nl
            j = rng.uniform(-.0007, .0007)
            m.box((-w / 2 + .001, -d / 2 + e + j, z0), (w / 2 - e + j, d / 2 - e - j, z1 - .00015), "page", 0)
        # 封面上的色带代替书名
        x0 = rng.uniform(-.2, .1) * w
        m.box((x0 - w * .16, d * .12, t), (x0 + w * .22, d * .20, t + .0002), "paper", 0)
        m.box((-w / 2 - .0024, d * .02, t * .25), (-w / 2 - .0018, d * .30, t * .75), "paper", 0)


COVERS = ["book_red", "book_blue", "book_yellow", "book_white", "book_teal", "pink", "dark_grey", "book_cream"]


def book_row(m, x, y, z, s, n, rng, depth=.17, step=-1):
    """书架上立着的一排书，偶尔有一本斜靠。x 为书脊面，s 朝墙方向"""
    for i in range(n):
        t, h, d = rng.uniform(.012, .034), rng.uniform(.170, .205), rng.uniform(.125, .150)
        M = at(x + s * d / 2, y + step * t / 2, z + h / 2) @ rot("X", 90) @ (rot("Y", 0) if s > 0 else rot("Y", 180))
        if i == n - 1:
            with m.under(at(0, y, z) @ rot("X", -step * 9) @ at(0, -y, -z)):
                book(m, at(x + s * d / 2, y + step * (t / 2 + .012), z + h / 2 + .002) @ rot("X", 90) @ (at(0, 0, -t / 2) if s > 0 else rot("Y", 180) @ at(0, 0, -t / 2)), d, h, t, COVERS[rng.integers(len(COVERS))], rng)
        else:
            book(m, M @ at(0, 0, -t / 2), d, h, t, COVERS[rng.integers(len(COVERS))], rng)
        y += step * (t + .0008)


def carton(m, M, w, d, h, open_=False, tape=True, seed=0):
    """瓦楞纸箱：四面、上盖四片摇盖（可半开）、胶带、瓦楞断面"""
    rng = np.random.default_rng(seed)
    t = .0035
    with m.under(M):
        def side(a, b, mt="carton_print"):
            m.box(a, b, "cardboard", .001)

        side((-w / 2, -d / 2, 0), (w / 2, -d / 2 + t, h))
        side((-w / 2, d / 2 - t, 0), (w / 2, d / 2, h))
        side((-w / 2, -d / 2 + t, 0), (-w / 2 + t, d / 2 - t, h))
        side((w / 2 - t, -d / 2 + t, 0), (w / 2, d / 2 - t, h))
        side((-w / 2 + t, -d / 2 + t, 0), (w / 2 - t, d / 2 - t, t))
        for y, f in ((-d / 2 - .0004, 1), (d / 2 + .0004, -1)):
            q = [(-w / 2 + .004, y, .004), (w / 2 - .004, y, .004), (w / 2 - .004, y, h - .004), (-w / 2 + .004, y, h - .004)]
            m.add(q if f > 0 else [(-p[0], p[1], p[2]) for p in q], [(0, 1, 2, 3)], "carton_print", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        fl = d / 2
        for s in (-1, 1):
            a = rng.uniform(100, 150) if open_ else rng.uniform(0, 3)
            with m.under(at(0, s * d / 2, h) @ rot("X", -a if s > 0 else a)):
                m.box((-w / 2 + .001, 0 if s < 0 else -fl, 0), (w / 2 - .001, fl if s < 0 else 0, t), "cardboard", .001)
                for k in range(int(w / .012)):       # 瓦楞断面
                    x = -w / 2 + .006 + k * .012
                    e = fl if s < 0 else -fl
                    m.box((x - .002, e - .0004, .0008), (x + .002, e + .0004, t - .0008), "brown", 0)
            if open_:
                a2 = rng.uniform(70, 120)
                with m.under(at(s * w / 2, 0, h) @ rot("Y", a2 if s > 0 else -a2)):
                    m.box((-min(w / 2, d / 2) if s > 0 else 0, -d / 2 + .004, 0), (0 if s > 0 else min(w / 2, d / 2), d / 2 - .004, t), "cardboard", .001)
        if tape and not open_:
            m.box((-w / 2 - .0005, -.024, h + t), (w / 2 + .0005, .024, h + t + .0004), "tape", 0)
            for s in (-1, 1):
                m.box((s * w / 2 - .0006, -.024, h - .06), (s * w / 2 + .0006, .024, h + t), "tape", 0)
        elif tape:
            m.box((-w / 2 - .0006, -.024, h * .35), (-w / 2 + .0006, .024, h), "tape", 0)


def paper_bag(m, M, w, d, h, mat="bag_dark", logo="gold"):
    """纸袋：侧面折线内凹、上口折边、绳提手"""
    with m.under(M):
        a, b = w / 2, d / 2
        rows = [(0, 1.0, 1.0), (.33, 1.0, .72), (.7, 1.01, .42), (1.0, 1.02, .34)]
        V, F = [], []
        for k, fw, fd in rows:
            z, x, y = h * k, a * fw, b * (1.0 if k < .5 else .86)
            V += [(-x, -y, z), (0, -y - .003 * k, z), (x, -y, z), (x * (.55 + .45 * fd), 0, z), (x, y, z), (0, y + .003 * k, z), (-x, y, z), (-x * (.55 + .45 * fd), 0, z)]
        n = 8
        for r in range(3):
            F += [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for i in range(n)]
        m.add(V, F, mat)
        m.add([(p[0] * .985, p[1] * .985, p[2]) for p in V], [f[::-1] for f in F], mat)
        m.add([(-a, -b, .001), (a, -b, .001), (a, b, .001), (-a, b, .001)], [(0, 1, 2, 3), (3, 2, 1, 0)], mat)
        T = V[-n:]
        m.tube([(p[0], p[1], p[2]) for p in T], .0016, mat, 5, closed=True)
        for s in (-1, 1):
            y = s * b * .86
            m.tube(spline([(-.05, y, h * .93), (-.05, y + s * .004, h * 1.02), (-.03, y + s * .012, h * 1.24), (.0, y + s * .016, h * 1.29), (.03, y + s * .012, h * 1.24), (.05, y + s * .004, h * 1.02), (.05, y, h * .93)], 4), .0026, "brown", 8)
        m.box((-w * .16, -b * .97 - .0016, h * .36), (w * .16, -b * .97 + .002, h * .60), logo, 0)


def suitcase(name, x, y, deg, w, d, h, mat="suitcase", ribs=7, frame=False, lay=False):
    """拉杆箱：竖筋壳体、护角、拉链一圈、密码锁、提手、拉杆底座、四个万向轮。
    ribs 竖筋条数；frame 铝框箱，中缝是一圈黑框加卡扣；lay 平放，轮子那头朝局部 -y"""
    m = Mesh(name, (x, y, 0), dict(kind="suitcase", label="行李箱"))
    with m.under(at(x, y, 0) @ rot("Z", deg) @ (at(0, -h / 2, d / 2 + .004) @ rot("X", -90) if lay else at(0, 0, 0))):
        z0 = .058
        H = h - z0
        n = 28
        o = rrect(w, d, .045, 7)
        k = len(o)
        rows = [(0, .82), (.010, .93), (.030, .99), (.055, 1.0), (H - .055, 1.0), (H - .030, .99), (H - .010, .93), (H, .82)]
        V = [(px * (1 - (1 - q) * (.5)), py * q, z0 + zz) for zz, q in rows for px, py in o]
        m.add(V, [(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for r in range(len(rows) - 1) for i in range(k)], mat, True)
        m.add(V[:k], [tuple(range(k))[::-1]], mat)
        m.add(V[-k:], [tuple(range(k))], mat)
        # 前后竖筋：圆角凸条
        for s in (-1, 1):
            for i in range(ribs):
                cx = (i - (ribs - 1) / 2) * w * .75 / (ribs - 1)
                m.tube([(cx, s * d * .47, z0 + .040), (cx, s * (d / 2 + .0020), z0 + .062), (cx, s * (d / 2 + .0028), z0 + H / 2), (cx, s * (d / 2 + .0020), z0 + H - .062), (cx, s * d * .47, z0 + H - .040)], .0085 * min(1, 7.5 / ribs), mat, 10)
        # 拉链
        zz = [(p[0], 0, p[1]) for p in rrect(w + .003, H - .004, .055, 8)]
        with m.under(at(0, 0, z0 + H / 2)):
            if frame:
                m.molding(zz, [(.003, -.021), (-.004, -.019), (-.004, -.003), (-.002, 0), (-.004, .003), (-.004, .019), (.003, .021)], "black", up=(0, 1, 0))
                for k in range(26):                 # 铆钉
                    p = zz[int(k * len(zz) / 26)]
                    for q in (-.012, .012):
                        m.cyl((p[0] * .99, q, p[2] * .99), (p[0] * 1.0 + math.copysign(.0052, p[0]) * (abs(p[0]) > w * .45), q, p[2] + math.copysign(.0052, p[2]) * (abs(p[2]) > H * .45)), .0026, "bolt", 8)
                for z in (-H * .24, H * .24):       # 卡扣
                    m.box((w / 2 - .002, -.017, z - .034), (w / 2 + .012, .017, z + .034), "dark_grey", .004)
                    m.box((w / 2 + .010, -.010, z - .022), (w / 2 + .015, .010, z + .022), "alu", .002)
            else:
                m.tube([(p[0], -.007, p[2]) for p in zz], .0026, "gasket", 6, closed=True)
                m.tube([(p[0], .007, p[2]) for p in zz], .0026, "gasket", 6, closed=True)
                m.tube(zz, .0032, "zipper", 6, closed=True)
        # 侧面密码锁、顶部提手
        m.box((w / 2 - .002, -.020, z0 + H * .62), (w / 2 + .006, .020, z0 + H * .76), "dark_grey", .003)
        for i in range(3):
            m.cyl((w / 2 + .004, -.006, z0 + H * .66 + i * .012), (w / 2 + .004, .006, z0 + H * .66 + i * .012), .0052, "alu", 14)
        for ax in ("top", "side"):
            c = (0, 0, z0 + H) if ax == "top" else (w / 2, 0, z0 + H * .42)
            P = [(-.075, 0, 0), (-.070, 0, .014), (-.050, 0, .021), (.050, 0, .021), (.070, 0, .014), (.075, 0, 0)]
            with m.under(at(*c) @ (rot("Y", 90) if ax == "side" else at(0, 0, 0))):
                m.tube(spline(P), .0085, "rubber", 12)
                for s in (-1, 1):
                    m.box((s * .078 - .014, -.014, -.002), (s * .078 + .014, .014, .006), "dark_grey", .002)
        # 拉杆座和收起的拉杆
        m.box((-.085, d / 2 - .034, z0 + H - .002), (.085, d / 2 - .012, z0 + H + .008), "dark_grey", .003)
        m.box((-.062, d / 2 - .032, z0 + H + .008), (.062, d / 2 - .014, z0 + H + .024), "rubber", .005)
        # 万向轮
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = sx * (w / 2 - .052), sy * (d / 2 - .040)
                m.lathe([(.026, 0), (.028, .006), (.020, .016), (0, .017)], "dark_grey", 20, (cx, cy, z0 - .012))
                a = 25 * sx + 40 * sy
                with m.under(at(cx, cy, .025) @ rot("Z", a)):
                    m.box((-.012, -.016, .004), (.012, -.012, .034), "dark_grey", .002)
                    m.box((-.012, .012, .004), (.012, .016, .034), "dark_grey", .002)
                    for yy in (-.0065, .0065):
                        with m.under(at(.004, yy, 0) @ rot("X", 90)):
                            m.lathe([(0, -.005), (.018, -.005), (.0245, -.0035), (.0250, 0), (.0245, .0035), (.018, .005), (0, .005)], "rubber", 24)
                            m.lathe([(0, -.0058), (.009, -.0058), (.010, .0058), (0, .0058)], "grey_leg", 14)
    m.done()
    if lay:
        d, h = h, d
    a = math.radians(deg)
    ex, ey = abs(w / 2 * math.cos(a)) + abs(d / 2 * math.sin(a)), abs(w / 2 * math.sin(a)) + abs(d / 2 * math.cos(a))
    collide(x - ex, y - ey, x + ex, y + ey, 0, h)


def backpack(m, M):
    """黑色双肩包：主仓、前袋、侧网兜、拉链、肩带、提手、织带扣。局部背面朝 +y"""
    def build(q):
        def lump(c, s, p=3.0, n=18):
            V, F = [], []
            for i in range(n + 1):
                b_ = math.pi * (i / n - .5)
                for k in range(2 * n):
                    a = math.pi * k / n
                    f = lambda t: math.copysign(abs(t) ** (2 / p), t)
                    x, y, z = f(math.cos(b_)) * f(math.cos(a)), f(math.cos(b_)) * f(math.sin(a)), f(math.sin(b_))
                    sag = .05 * math.sin(z * 4 + x * 3) + .03 * math.sin(x * 9 + z * 5)
                    V.append((c[0] + s[0] * x * (1 - .10 * z) * (1 + sag * .4), c[1] + s[1] * y * (1 - .18 * z + sag), c[2] + s[2] * z))
            for i in range(n):
                F += [(i * 2 * n + k, i * 2 * n + (k + 1) % (2 * n), (i + 1) * 2 * n + (k + 1) % (2 * n), (i + 1) * 2 * n + k) for k in range(2 * n)]
            q.add(V, F, "x", True)

        lump((0, 0, .215), (.150, .085, .215), 3.4)
        lump((0, -.080, .140), (.118, .045, .115), 3.6)
        lump((0, -.070, .300), (.100, .028, .060), 3.4)
        for s in (-1, 1):
            lump((s * .148, .0, .110), (.026, .060, .090), 3.2)

    V, F = organic("backpack", build, .0055, 3, 9000)
    with m.under(M):
        m.raw(V, F, "pack", True)
        z_ = "zipper"
        arch = lambda w, zb, zt, y, bow: [(-w, y, zb), (-w, y - bow * .4, zb + (zt - zb) * .6)] + [(-w * math.cos(t), y - bow, zt - w * .55 + w * .55 * math.sin(t)) for t in np.linspace(.25, math.pi - .25, 14)] + [(w, y - bow * .4, zb + (zt - zb) * .6), (w, y, zb)]
        for dy in (-.004, .004):
            m.tube([(p[0] * 1.0, p[1] + dy, p[2]) for p in arch(.146, .16, .415, -.012, .006)], .0028, "rubber", 6)
        m.tube(arch(.146, .16, .415, -.012, .006), .0024, z_, 6)
        m.tube(arch(.108, .10, .262, -.110, .010), .0024, z_, 6)
        m.tube([(-.085, -.096, .315), (0, -.1015, .318), (.085, -.096, .315)], .0024, z_, 6)
        for p in ((.108, -.112, .13), (-.146, -.014, .20), (.086, -.098, .314)):
            m.tube([p, (p[0] + .004, p[1] - .006, p[2] - .012), (p[0] + .004, p[1] - .008, p[2] - .034)], .0026, "rubber", 6)
        # 提手和肩带
        m.tube(spline([(-.035, .050, .415), (-.030, .058, .445), (0, .062, .456), (.030, .058, .445), (.035, .050, .415)]), .0070, "rubber", 10)
        for s in (-1, 1):
            def strap(u, v, s=s):
                t = u * math.pi * .92
                return s * (.055 + .055 * math.sin(t) + .035 * u) + (v - .5) * .060 * (1 - .4 * u), .078 + .075 * math.sin(t), .405 - .36 * u + .012 * math.sin(u * 9)
            m.sheet(strap, 24, 6, "pack", .012)
            m.sheet(lambda u, v, s=s: (s * (.118 + .012 * u) + (v - .5) * .024, .080 - .030 * u, .055 - .040 * u), 6, 2, "rubber", .003)
            m.box((s * .118 - .016, .076, .050), (s * .118 + .016, .086, .068), "rubber", .003)
        # 侧网兜口的松紧边
        for s in (-1, 1):
            m.tube([(s * .160, -.052, .196), (s * .178, -.020, .200), (s * .178, .022, .200), (s * .160, .052, .196)], .0040, "rubber", 8)


def fold_table(m, M, top="light_wood", pad=True):
    """床上小折叠桌：木纹桌面、塑料包边、两组弯管腿、防滑套、折叠铰链。桌面 0.60 x 0.40，高 0.27"""
    with m.under(M):
        o = [(p[0], p[1]) for p in rrect(.60, .40, .045, 7)]
        with m.under(at(0, 0, .254)):
            m.prism(o, .0145, top, 0, True)
        m.tube([(p[0] * 1.001, p[1] * 1.001, .2612) for p in o], .0078, "white", 8, closed=True)
        for s in (-1, 1):
            x = s * .235
            P = [(x, -.150, .252), (x + s * .010, -.158, .20), (x + s * .022, -.168, .05), (x + s * .024, -.160, .018), (x + s * .024, -.140, .009), (x + s * .024, .140, .009), (x + s * .024, .160, .018), (x + s * .022, .168, .05), (x + s * .010, .158, .20), (x, .150, .252)]
            m.tube(spline(P, 3), .0085, "white", 12)
            for y in (-.09, .09):
                m.cyl((x + s * .024, y - .016, .009), (x + s * .024, y + .016, .009), .0105, "rubber", 14)
            for y in (-.150, .150):
                m.box((x - .016, y - .012, .240), (x + .016, y + .012, .2545), "alu", .002)
                m.cyl((x, y - .014, .246), (x, y + .014, .246), .0042, "bolt", 10)
        # 鼠标垫：有厚度、锁边，图案为抽象色块
        if not pad:
            return
        with m.under(at(0, 0, .2690)):
            m.prism(rrect(.565, .335, .012, 4), .0028, "mousepad", 0, True)
            m.tube([(p[0], p[1], .0016) for p in rrect(.565, .335, .012, 4)], .0019, "navy", 6, closed=True)


def remote(m, M):
    with m.under(M):
        with m.under(at(0, 0, .0)):
            m.prism(rrect(.052, .142, .012, 5), .019, "white", .004, True)
        m.box((-.019, .022, .0188), (.019, .056, .0196), "dark_glass", .0004)
        for r in range(4):
            for c in range(3):
                x, y = (c - 1) * .0135, .004 - r * .0165
                m.cyl((x, y, .0186), (x, y, .0206), .0045, "book_blue" if (r, c) == (0, 1) else "offwhite", 14)


def tissue_pack(m, M, mat="pink"):
    """抽纸：软包 + 抽出的一张"""
    with m.under(M):
        with m.under(at(0, 0, 0)):
            m.prism(rrect(.19, .11, .018, 5), .075, mat, .012, True)
        m.sheet(lambda u, v: ((u - .5) * (.07 + .05 * v) + .010 * math.sin(v * 5), .012 * math.sin(u * 7 + v * 2) * (1 - .3 * v), .070 + .075 * v - .020 * (abs(u - .5) * 2) ** 2 * v), 14, 10, "paper", .0008)


def bear(m, M):
    """普通小熊玩偶：绒布身体、单独一件背带衣服、缝线（不还原原来的角色）"""
    def build(q):
        ball = lambda c, r, sx=1, sy=1, sz=1, n=16: q.lathe([(0, -r * sz)] + [(r * math.sin(a), -r * sz * math.cos(a)) for a in np.linspace(.2, math.pi - .2, 12)] + [(0, r * sz)], "x", 22, c)
        ball((0, 0, .075), .052, sz=1.2)
        ball((0, -.004, .185), .066)
        for s in (-1, 1):
            ball((s * .048, .004, .240), .022)
            ball((s * .040, -.050, .030), .027, sz=.9)
            ball((s * .064, -.012, .098), .021, sz=1.5)
        ball((0, -.055, .172), .026, sz=.8)

    V, F = organic("bear", build, .0042, 4, 5200)
    with m.under(M):
        m.raw(V, F, "fluff", True)
        # 衣服：贴着身体外面的一件背心，领口、下摆有罗纹
        P = [(.030, .0145), (.050, .020), (.0585, .038), (.0605, .062), (.0580, .088), (.0520, .108), (.0440, .121), (.0400, .127)]
        m.lathe([(.022, .010)] + P + [(.036, .1275)], "navy", 40)
        for r, z in ((.0412, .1262), (.0420, .1235)):
            m.tube([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 6.283, 33)[:-1]], .0020, "navy", 6, closed=True)
        for s in (-1, 1):       # 背带和扣子
            m.tube(spline([(s * .022, -.0610, .066), (s * .026, -.0585, .092), (s * .030, -.0440, .118), (s * .034, -.026, .126)], 4), .0034, "book_white", 6)
            m.cyl((s * .022, -.0605, .068), (s * .022, -.0645, .068), .0050, "gold", 14)
        for s in (-1, 1):
            m.lathe([(0, -.0068), (.005, -.005), (.0068, 0), (.005, .005), (0, .0068)], "gasket", 14, (s * .025, -.0665, .196))
        m.lathe([(0, -.005), (.006, -.003), (.0075, .001), (.004, .004), (0, .0048)], "gasket", 14, (0, -.0815, .180))
        m.tube(spline([(.008, -.0775, .160), (.004, -.0805, .163), (0, -.0820, .167), (-.004, -.0805, .163), (-.008, -.0775, .160)], 3), .0010, "gasket", 5)
        m.tube([(0, -.0815, .176), (0, -.0820, .167)], .0010, "gasket", 5)


def shoe_rack(L):
    """黑色塑料鞋架：四层圆杆搁板、连接件、端头、拱形把手"""
    from . import shoes
    M_ = __import__("mathutils").Matrix
    x0, y0, w, n = L.pw + .016, L.py0 + .67, .245, .56
    zs = (.065, .245, .425, .590)
    ya, yb = y0, y0 + n
    m = Mesh("Shoe_Rack")
    c = "rack_black"
    for z in zs:
        for i in range(6):
            x = x0 + .014 + i * (w - .028) / 5
            m.cyl((x, ya, z), (x, yb, z), .0058, c, 10)
        for y in (ya, yb):
            m.box((x0 + .002, y - .0095, z - .010), (x0 + w - .002, y + .0095, z + .010), c, .004)
    for y in (ya, yb):
        for x in (x0 + .012, x0 + w - .012):
            m.lathe([(0, 0), (.0135, 0), (.0145, .006), (.0125, .024), (.0098, .028)], c, 16, (x, y, 0))
            m.cyl((x, y, .02), (x, y, zs[-1] + .02), .0098, c, 16)
            for z in zs:
                m.lathe([(.0100, -.020), (.0138, -.017), (.0145, 0), (.0138, .017), (.0100, .020)], c, 16, (x, y, z))
        for a, b in zip(zs[:-1], zs[1:]):       # X 形撑片
            for s in (-1, 1):
                cx, h = x0 + w / 2, (a + b) / 2
                m.tube(spline([(cx + s * .066, y, a + .008), (cx + s * .052, y, a + .034), (cx + s * .016, y, h - .012), (cx + s * .013, y, h), (cx + s * .016, y, h + .012), (cx + s * .052, y, b - .034), (cx + s * .066, y, b - .008)], 3), .0065, c, 8)
        P = [(x0 + .012, y, .610), (x0 + .012, y, .645), (x0 + .022, y, .668), (x0 + .050, y, .678), (x0 + .085, y, .672), (x0 + w / 2, y, .688), (x0 + w - .085, y, .672), (x0 + w - .050, y, .678), (x0 + w - .022, y, .668), (x0 + w - .012, y, .645), (x0 + w - .012, y, .610)]
        m.tube(spline(P, 3), .0098, c, 12)
    m.done()
    collide(x0, ya - .02, x0 + w, yb + .02, 0, .9)
    P = [(3, .15, shoes.COURT), (3, .41, shoes.PLAIN_W), (2, .15, shoes.PANDA), (2, .41, shoes.COURT), (1, .15, shoes.RUN_C), (1, .41, shoes.PLAIN_W), (0, .15, shoes.BLACK), (0, .41, shoes.BLACK)]
    m = Mesh("Shoes_Rack")
    for lv, dy, st in P:
        for k in (-1, 1):
            f = M_.Scale(-1, 4, (1, 0, 0)) if k < 0 else at(0, 0, 0)
            shoes.shoe(m, at(x0 + .150, y0 + dy + k * .054, zs[lv] + .006) @ rot("Z", -90 + (lv * 7 + k * 5) % 5 - 2) @ rot("X", -1) @ f, s=.92, q=.55, **st)
    m.done()


def broom_set(L):
    """扫把两件套：按用户给的尺寸图（杆高 82、扫把头 30、刷毛 8、簸箕 26x25 厘米），杆与扫把头垂直"""
    bx, by = L.pw + .050, L.py0 + .46
    m = Mesh("Broom_Entry", (bx, by, 0), dict(kind="broom", label="扫把"))
    with m.under(at(bx, by, 0) @ rot("Z", 90)):
        rng = np.random.default_rng(5)
        for i in range(34):
            for j in range(6):
                u, v = (i + .5) / 34 - .5, (j + .5) / 6 - .5
                top = (u * .268, v * .038, .086)
                for k in range(2):
                    tip = (u * .305 + rng.uniform(-.005, .005), v * .060 + rng.uniform(-.004, .004), rng.uniform(.0005, .007))
                    mid = ((top[0] + tip[0]) / 2 + rng.uniform(-.002, .002), (top[1] + tip[1]) / 2, .045)
                    m.tube([top, mid, tip], .0016, "bristle_grey", 3, r2=.0011, caps=False)
        with m.under(at(0, 0, .080)):
            m.prism(rrect(.284, .050, .012, 5), .020, "mint", .002, True)
        with m.under(at(0, 0, .099)):
            m.prism(rrect(.268, .042, .012, 5), .014, "mint", .005, True)
        m.lathe([(.0235, 0), (.0200, .010), (.0165, .024), (.0150, .050), (.0100, .052)], "mint", 26, (0, 0, .110))
        _pole(m, 0, 0, .15)
        m.lathe([(.0098, 0), (.0135, .001), (.0148, .010), (.0150, .060), (.0144, .110), (.0152, .128), (.0128, .139), (0, .141)], "mint", 26, (0, 0, .680))
        m.tube([(.004 * math.cos(a), 0, .816 + .006 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .0016, "gasket", 6, closed=True)
    m.done()

    px, py = L.pw + .165, L.py0 + .165
    m = Mesh("Dustpan_Entry", (px, py, 0), dict(kind="dustpan", label="簸箕"))
    with m.under(at(px, py, 0) @ rot("Z", 90)):
        W, D, t = .26, .25, .0032
        fy, ry = -D / 2, D / 2
        sy = [fy, fy + .035, fy + .085, ry - .115, ry - .070, ry - .012, ry]
        sz = [.008, .020, .060, .098, .104, .100, .090]
        top = lambda y: float(np.interp(y, sy, sz))
        hw = lambda y: W / 2 - .011 * (y - fy) / D
        m.sheet(lambda u, v: ((u - .5) * 2 * hw(fy + D * v), fy + D * v, .0045 + .010 * v + .003 * math.sin(v * 3.14)), 12, 12, "mint", t)
        for i in range(9):
            x = -.10 + i * .025
            m.box((x - .0012, fy + .03, .0075), (x + .0012, fy + .13, .0100), "mint", .0008)
        for s in (-1, 1):
            m.sheet(lambda u, v, s=s: (s * (hw(fy + D * u) - .004 * v), fy + D * u, .006 + .010 * u + (top(fy + D * u) - .006 - .010 * u) * v), 26, 5, "mint", t)
            m.tube([(s * (hw(y) - .004), y, top(y)) for y in np.linspace(fy, ry - .012, 26)], .0028, "mint", 7)
        m.sheet(lambda u, v: ((u - .5) * 2 * (hw(ry) - .004), ry - .002 - .010 * (1 - math.cos(v * 1.57)), .016 + .078 * math.sin(v * 1.57)), 12, 8, "mint", t)
        m.sheet(lambda u, v: ((u - .5) * 2 * (hw(ry) - .006), ry - .012 - .098 * v, .0955 + .0075 * math.sin(v * math.pi * .9)), 12, 8, "mint", t)
        for i in range(34):
            x = -.112 + .224 * i / 33
            m.box((x - .0021, ry - .132, .0945), (x + .0021, ry - .104, .0985), "comb_yellow", .0012)
        m.box((-.115, ry - .110, .0935), (.115, ry - .097, .1015), "comb_yellow", .0025)
        qy = ry - .050
        m.lathe([(.0240, 0), (.0190, .008), (.0155, .020), (.0145, .036), (.0100, .038)], "mint", 26, (0, qy, .100))
        _pole(m, 0, qy, .130)
        m.tube([(0, qy, .660), (0, qy, .730), (0, qy + .003, .744), (0, qy + .012, .757), (0, qy + .030, .776), (0, qy + .058, .806)], .0146, "mint", 20)
        # 卡扫把杆的夹子
        for s in (-1, 1):
            m.tube([(s * .004, qy - .012, .692), (s * .014, qy - .020, .692), (s * .0145, qy - .032, .692), (s * .0095, qy - .040, .692)], .0036, "mint", 8)
            m.box((s * .0145 - .0036, qy - .034, .680), (s * .0145 + .0036, qy - .014, .704), "mint", .0015)
    m.done()
    collide(L.pw, L.py0, L.pw + .29, by + .16, 0, .8)


def _pole(m, x, y, z0):
    m.cyl((x, y, z0), (x, y, .700), .0095, "chrome", 24)
    m.lathe([(.0096, 0), (.0122, .001), (.0128, .008), (.0128, .044), (.0122, .051), (.0096, .052)], "mint", 24, (x, y, .400))
