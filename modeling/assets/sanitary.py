"""卫浴与阳台：蹲便器、冲水阀、洗手盆、花洒、洗衣机、拖把、水桶、盆、皮搋子、马桶刷、扫把两件套。"""
import math
import numpy as np
from lib.geom import Mesh, at, rot, rrect


def heightfield(m, x0, x1, y0, y1, nx, ny, fn, mat, smooth=True):
    V = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, fn(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)) for j in range(ny + 1) for i in range(nx + 1)]
    w = nx + 1
    uv = [(p[0], p[1]) for p in V]
    m.raw(V, [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(ny) for i in range(nx)], mat, smooth, uv)


def squat_pan(m, M):
    """蹲便器：0.42 x 0.56。局部 +y 指向冲水管。盆体一体成型：圆角面板、防滑条、椭圆盆腔、前端挡水沿、下水口"""
    W, D = .21, .28
    sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))

    def cav(x, y):
        """盆腔的符号距离（负在腔内），前宽后窄的圆角长条"""
        r = .088 + .012 * sm(-.16, .14, y)
        cy = min(max(y, -.165 + r * .9), .200 - r)
        return math.hypot(x, y - cy) - r

    def z(x, y):
        e = min(W - abs(x), D - abs(y))
        top = .020 * min(1, math.sqrt(max(0, 1 - (1 - min(1, e / .012)) ** 2)))
        s = cav(x, y)
        lip = .0045 * math.exp(-((s - .010) / .007) ** 2)
        h = top + lip
        if s < 0:
            t = min(1, -s / .060)
            dep = .030 + .030 * sm(-.12, .16, y)
            h = top - .004 - dep * (1 - (1 - t) ** 2.4)
            dr = math.hypot(x, y - .125)
            h -= .035 * sm(.044, .026, dr)
        # 脚踏防滑条
        if abs(x) > .122 and abs(x) < .188 and -.205 < y < .115:
            k = ((y + .205) % .0246) / .0246
            f = min(1, (abs(x) - .122) / .006, (.188 - abs(x)) / .006)
            h += .0036 * f * max(0, math.sin(k * math.pi * 2)) ** .6
        return h

    with m.under(M):
        heightfield(m, -W, W, -D, D, 84, 128, z, "ceramic")
        m.molding([(p[0], p[1], .0005) for p in rrect(W * 2, D * 2, .004, 2)][::-1], [(-.0005, .0015), (.003, .0008), (.0045, 0)], "offwhite")     # 四周玻璃胶
        m.lathe([(0, -.0755), (.024, -.0755), (.030, -.072)], "gasket", 24, (0, .125, .0))
        # 挡水沿
        m.sheet(lambda u, v: (.070 * math.cos(math.pi * (1 - u)) * (1 - .15 * v), .172 - .030 * v + .022 * math.sin(math.pi * u), .012 + .012 * v * math.sin(math.pi * u)), 18, 5, "ceramic", .006)


def flush_valve(m, xs, px, py):
    """延时冲洗阀：入墙弯头、阀体、按钮、下水管、护口"""
    c = "chrome"
    m.cyl((px, py, .004), (px, py, .76), .0160, c, 24)
    m.lathe([(.030, 0), (.030, .004), (.020, .012), (.0165, .014)], c, 28, (px, py, 0))
    for z in (.690, .735):
        m.lathe([(.0165, 0), (.0225, .002), (.0225, .020), (.0165, .022)], c, 6, (px, py, z), smooth=False)
    m.lathe([(.0170, 0), (.0195, .010), (.0235, .030), (.0235, .080), (.0195, .098), (.0165, .104)], c, 28, (px, py, .745))
    m.tube([(px, py, .84), (px, py, .875), (px - .006, py, .898), (px - .022, py, .912), (px - .046, py, .915), (xs, py, .915)], .0160, c, 18)
    with m.under(at(xs, py, .915) @ rot("Y", 90)):
        m.lathe([(.037, 0), (.037, .003), (.029, .010), (.0165, .012)], c, 32)
        m.lathe([(.0165, .020), (.0225, .022), (.0225, .036), (.0165, .038)], c, 6, smooth=False)
    # 按钮头
    with m.under(at(px, py, .790) @ rot("Z", -35) @ rot("Y", 90)):
        m.lathe([(.0150, .015), (.0165, .022), (.0165, .046), (.0190, .048), (.0190, .054), (.0150, .057), (.0150, .062), (.0135, .066), (0, .067)], c, 28)
    # 防污器小弯管
    m.tube([(px, py + .018, .830), (px + .003, py + .034, .834), (px + .006, py + .050, .826), (px + .006, py + .054, .800), (px + .006, py + .050, .784)], .0062, c, 12)


def shower(m, x, y, z):
    """大圆盘花洒：顶喷面盘、出水粒、弯管、升降杆、混水阀两个手轮"""
    c = "chrome"
    with m.under(at(x, y, z) @ rot("X", -90)):
        m.lathe([(.032, 0), (.032, .003), (.024, .010), (.0115, .012)], c, 32)
    m.tube([(x, y, z), (x, y + .06, z + .012), (x, y + .16, z + .024), (x, y + .24, z + .018), (x, y + .278, z - .004), (x, y + .290, z - .034)], .0108, c, 18)
    cy, cz = y + .290, z - .050
    m.lathe([(.012, .030), (.0155, .022), (.0155, .012), (.012, .008)][::-1], c, 20, (x, cy, cz - .006))
    m.lathe([(0, -.0180), (.108, -.0180), (.118, -.0165), (.1205, -.0120), (.118, -.0075), (.060, .0010), (.022, .0045), (.012, .010), (0, .010)], c, 56, (x, cy, cz))
    m.lathe([(0, -.0186), (.104, -.0186), (.104, -.0178)], "grey_leg", 48, (x, cy, cz))
    for r, n in ((.018, 6), (.038, 12), (.058, 18), (.078, 24), (.096, 30)):
        for k in range(n):
            a = 2 * math.pi * k / n
            m.cyl((x + r * math.cos(a), cy + r * math.sin(a), cz - .0204), (x + r * math.cos(a), cy + r * math.sin(a), cz - .0184), .0020, "rubber", 6, r2=.0028)
    # 立管与墙卡
    m.cyl((x, y + .034, 1.06), (x, y + .034, z - .02), .0100, c, 18)
    m.tube([(x, y + .034, z - .03), (x, y + .032, z - .008), (x, y + .018, z)], .0100, c, 14)
    for zz in (1.45, 1.85):
        with m.under(at(x, y, zz) @ rot("X", -90)):
            m.lathe([(.020, 0), (.020, .003), (.009, .008), (.009, .026)], c, 24)
        m.lathe([(.0102, -.010), (.0140, -.008), (.0140, .008), (.0102, .010)], c, 20, (x, y + .034, zz))
    # 混水阀
    q = 1.05
    with m.under(at(x, y + .048, q) @ rot("Y", 90)):
        m.lathe([(0, -.090), (.016, -.090), (.0215, -.084), (.0215, .084), (.016, .090), (0, .090)], c, 30)
    for s in (-1, 1):
        with m.under(at(x + s * .075, y, q) @ rot("X", -90)):
            m.lathe([(.030, 0), (.030, .004), (.018, .014), (.0125, .016), (.0125, .040)], c, 28)
        with m.under(at(x + s * .090, y + .048, q) @ rot("Y", s * 90)):
            m.lathe([(.0125, 0), (.0125, .008), (.0225, .012), (.0240, .020), (.0225, .036), (.016, .040), (0, .0405)], c, 24)
            for k in range(8):
                a = k * math.pi / 4
                m.cyl((.0232 * math.cos(a), .0232 * math.sin(a), .015), (.0225 * math.cos(a), .0225 * math.sin(a), .034), .0034, c, 8)
    m.lathe([(.0125, 0), (.0160, .003), (.0160, .016), (.0125, .018)], c, 20, (x, y + .048, q - .040))
    # 软管 + 手持小喷头挂在阀体下
    m.tube([(x, y + .048, q - .040)] + [(x + .035 * math.sin(t * 3.14) + .02 * t, y + .050 + .02 * math.sin(t * 3.14), q - .04 - .42 * math.sin(t * 3.14159 * .5) if t < 1 else 0) for t in np.linspace(.05, .98, 14)] + [(x + .10, y + .05, q - .30), (x + .105, y + .045, q - .10), (x + .105, y + .04, q + .06)], .0062, "alu", 10)
    m.tube([(x + .105, y + .040, q + .02), (x + .105, y + .046, q + .12), (x + .105, y + .062, q + .17)], .0115, c, 14, r2=.014)
    with m.under(at(x + .105, y + .070, q + .182) @ rot("X", 62)):
        m.lathe([(0, -.012), (.030, -.012), (.034, -.006), (.030, .010), (.012, .016), (0, .016)], c, 28)
    m.box((x + .092, y, q + .03), (x + .118, y + .034, q + .06), c, .005)


def washbasin(m, x, y):
    """挂墙柜盆：陶瓷台盆（宽沿、圆角盆腔、溢水孔）、龙头、柜体、镜子"""
    sm = lambda t: t * t * (3 - 2 * t)
    W, D, zt = .50, .40, .815

    def z(u, v):          # u 离墙，v 沿墙
        e = min(u, D - u, W / 2 - abs(v))
        h = zt - .010 * (1 - min(1, math.sqrt(max(0, 1 - (1 - min(1, e / .014)) ** 2))))
        du, dv = (u - .225) / .135, v / .205
        s = (abs(du) ** 3 + abs(dv) ** 3) ** (1 / 3)
        h -= .003 * math.exp(-((s - 1.12) / .05) ** 2)
        if s < 1.06:
            t = min(1, max(0, (1.06 - s) / .55))
            h -= .128 * sm(min(1, t * 1.15)) + .012 * max(0, 1 - s)
        return h + (.012 * sm(min(1, max(0, (.045 - u) / .03))))

    n = 64
    V = [(x + D * i / 52, y - W / 2 + W * j / n, z(D * i / 52, -W / 2 + W * j / n)) for j in range(n + 1) for i in range(53)]
    m.raw(V, [(j * 53 + i, j * 53 + i + 1, (j + 1) * 53 + i + 1, (j + 1) * 53 + i) for j in range(n) for i in range(52)], "ceramic", True, [(p[0], p[1]) for p in V])
    with m.under(at(x + D / 2, y, zt - .062)):
        m.prism(rrect(D, W, .012, 3), .053, "ceramic", 0, True)
    m.lathe([(0, 0), (.020, 0), (.0225, .003), (.018, .004), (0, .0015)], "chrome", 28, (x + .225, y, zt - .1415))
    m.cyl((x + .100, y, zt - .034), (x + .106, y, zt - .036), .010, "gasket", 16)
    c = "chrome"
    fx = x + .055
    m.lathe([(.026, 0), (.026, .004), (.0205, .010), (.0195, .085), (.022, .092), (.022, .118), (.018, .126), (0, .128)], c, 32, (fx, y, zt + .010))
    m.tube([(fx, y, zt + .075), (fx + .035, y, zt + .094), (fx + .085, y, zt + .098), (fx + .112, y, zt + .088), (fx + .118, y, zt + .070)], .0112, c, 18)
    m.tube([(fx, y, zt + .134), (fx + .020, y, zt + .146), (fx + .070, y, zt + .156)], .0062, c, 12, r2=.0048)
    # 柜体和双开门
    m.box((x + .001, y - W / 2 + .025, .33), (x + D - .055, y + W / 2 - .025, zt - .062), "cream_frame", .003)
    for s in (-1, 1):
        a, b = sorted((y + s * .0015, y + s * (W / 2 - .027)))
        m.box((x + D - .055, a, .333), (x + D - .037, b, zt - .066), "cream_frame", .002)
        m.molding([(x + D - .037, a + .025, .36), (x + D - .037, b - .025, .36), (x + D - .037, b - .025, zt - .092), (x + D - .037, a + .025, zt - .092)], [(0, 0), (.003, -.003), (.007, -.003), (.010, 0)], "cream_frame", up=(1, 0, 0))
        m.tube([(x + D - .037, y + s * .030, .56), (x + D - .017, y + s * .030, .566), (x + D - .017, y + s * .030, .644), (x + D - .037, y + s * .030, .65)], .0045, "alu", 10)
    # 镜子：倒边 + 镜夹
    m.box((x + .002, y - .20, 1.15), (x + .007, y + .20, 1.70), "mirror", .0015)
    m.molding([(x + .0072, y - .20, 1.15), (x + .0072, y + .20, 1.15), (x + .0072, y + .20, 1.70), (x + .0072, y - .20, 1.70)], [(0, -.002), (.014, 0)], "mirror", up=(1, 0, 0))
    for yy in (-.12, .12):
        for zz in (1.15, 1.70):
            m.box((x, y + yy - .012, zz - .010), (x + .011, y + yy + .012, zz + .010), "chrome", .002)


def washer(m, M):
    """波轮洗衣机：圆角箱体、竖向压筋、金色上框、斜翻盖、操作面板、调平脚、铭牌（空白）。局部 -y 为正面"""
    w, h = .52, .80
    with m.under(M):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.lathe([(0, 0), (.022, 0), (.024, .008), (.014, .012), (.012, .032)], "rubber", 18, (sx * .20, sy * .20, 0))
        with m.under(at(0, 0, .024)):
            m.prism(rrect(w - .012, w - .012, .034, 6), .055, "dark_grey", .003, True)
        with m.under(at(0, 0, .076)):
            m.prism(rrect(w, w, .038, 7), h - .076 - .060, "white", .002, True)
        for x in (-.17, .17):          # 侧面压筋
            for f in (-1, 1):
                m.box((f * w / 2 - .0008, x - .05, .16), (f * w / 2 + .0016, x + .05, h - .16), "white", .0012)
        m.box((-w / 2 + .02, -w / 2 - .0006, .0745), (w / 2 - .02, -w / 2 + .002, .0762), "gasket", 0)
        with m.under(at(0, 0, h - .061)):
            m.prism(rrect(w + .014, w + .014, .044, 7), .034, "gold", .005, True)
        # 斜面上框
        z0, zf, zb = h - .028, h + .004, h + .066
        W2 = (w + .010) / 2
        o = rrect(w + .010, w + .010, .042, 7)
        n = len(o)
        zt = lambda y, o_=0: zf + (zb - zf) * min(1, max(0, (y + W2) / (2 * W2 * .92))) - .010 * max(0, (y / W2 - .84) / .16) ** 2 + o_
        V = [(px, py, z0) for px, py in o] + [(px, py, zt(py) - .006) for px, py in o] + [(px * .975, py * .975, zt(py)) for px, py in o]
        m.add(V, [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(2) for i in range(n)], "gold", True)
        m.add(V[-n:], [tuple(range(n))], "gold")
        # 翻盖：黑色半透玻璃板 + 前沿把手 + 铰链
        def plate(xa, xb, ya, yb, t, mat, r=.012, lift=0):
            pr = [(px + (xa + xb) / 2, py + (ya + yb) / 2) for px, py in rrect(xb - xa, yb - ya, r, 5)]
            k = len(pr)
            A = [(p[0], p[1], zt(p[1], lift)) for p in pr]
            B = [(p[0], p[1], zt(p[1], lift + t * .7)) for p in pr]
            C = [((p[0] - (xa + xb) / 2) * .985 + (xa + xb) / 2, (p[1] - (ya + yb) / 2) * .985 + (ya + yb) / 2, zt(p[1], lift + t)) for p in pr]
            m.add(A + B + C, [(r_ * k + i, r_ * k + (i + 1) % k, (r_ + 1) * k + (i + 1) % k, (r_ + 1) * k + i) for r_ in range(2) for i in range(k)], mat, True)
            m.add(C, [tuple(range(k))], mat)
        plate(-.225, .225, -.075, .205, .008, "lid_glass", .016)
        plate(-.225, .225, -.225, -.082, .006, "black", .014)
        m.box((-.055, -.080, zt(-.078, .004)), (.055, -.071, zt(-.075, .011)), "dark_grey", .002)
        for x in (-.16, .16):
            m.cyl((x - .02, .212, zt(.212, .004)), (x + .02, .212, zt(.212, .004)), .006, "dark_grey", 14)
        # 面板：显示窗、按键、启动键
        q = lambda x, y, e=.0064: (x, y, zt(y, e))
        def btn(x, y, r, mat):
            p = q(x, y)
            m.cyl(p, (p[0], p[1], p[2] + .0012), r, mat, 22)
        a, b = q(-.055, -.150), q(.015, -.150)
        m.box((a[0], a[1] - .014, a[2] - .001), (b[0], a[1] + .014, a[2] + .0016), "dark_glass", .0006)
        btn(.065, -.150, .0135, "book_blue")
        for i in range(4):
            btn(-.180 + i * .030, -.150, .0065, "grey_leg")
        for i in range(3):
            btn(.115 + i * .030, -.150, .0065, "grey_leg")
        for i in range(9):
            p = q(-.16 + i * .04, -.196)
            m.box((p[0] - .010, p[1] - .0012, p[2]), (p[0] + .010, p[1] + .0012, p[2] + .0005), "grey_leg", 0)
        m.box((w / 2 - .001, -.05, h - .20), (w / 2 + .0008, .06, h - .13), "alu", 0)


def basin(m, M, mat="green"):
    """塑料盆：卷边、加强筋、底圈"""
    with m.under(M):
        m.lathe([(0, .004), (.108, .004), (.112, 0), (.118, .002), (.122, .012), (.165, .104), (.169, .112), (.182, .114), (.185, .110), (.184, .104), (.186, .103), (.1875, .112), (.183, .118), (.166, .117), (.161, .108), (.114, .014), (.100, .008), (0, .008)], mat, 48)
        for r in (.040, .072):
            m.lathe([(r, .0082), (r + .002, .0094), (r + .004, .0082)], mat, 40)
        for k in range(24):
            a = k * math.pi / 12
            m.cyl((.1245 * math.cos(a), .1245 * math.sin(a), .016), (.162 * math.cos(a), .162 * math.sin(a), .096), .0014, mat, 5)


def bucket(m, M, mat="bucket_blue"):
    with m.under(M):
        m.lathe([(0, .008), (.104, .008), (.106, 0), (.112, 0), (.114, .010), (.1335, .175), (.1375, .178), (.1385, .186), (.1365, .190), (.1445, .252), (.1545, .254), (.1565, .259), (.1545, .264), (.1405, .264), (.1385, .256), (.110, .014), (0, .013)], mat, 48)
        for k in range(28):
            a = 2 * math.pi * k / 28
            m.cyl((.1385 * math.cos(a), .1385 * math.sin(a), .1905), (.1450 * math.cos(a), .1450 * math.sin(a), .250), .0016, mat, 5)
        for s in (-1, 1):
            m.box((s * .150 - .008, -.014, .218), (s * .150 + .008, .014, .252), mat, .004)
            m.cyl((s * .150, 0, .234), (s * .163, 0, .234), .0045, "chrome", 12)
        H = [(.160 * math.cos(t), -.105 * math.sin(t), .234 - .075 * math.sin(t)) for t in np.linspace(0, math.pi, 26)]
        m.tube(H, .0022, "chrome", 8)
        m.tube(H[10:16], .0085, "red", 14)


def mop(m, base, top):
    """棉线拖把：上百根棉线、压头、铝杆、挂环"""
    b, t = np.array(base, float), np.array(top, float)
    d = (t - b) / np.linalg.norm(t - b)
    rng = np.random.default_rng(4)
    hub = b + d * .15
    for k in range(120):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(.045, .115)
        e = np.array((b[0] + r * math.cos(a), b[1] + min(r * math.sin(a), .10), rng.uniform(.004, .030) + b[2] - .0))
        s = hub + np.array((.012 * math.cos(a), .012 * math.sin(a), rng.uniform(-.01, .01)))
        mid = (s + e) / 2 + np.array((.030 * math.cos(a), .030 * math.sin(a), .030 + rng.uniform(-.012, .012)))
        P = [(1 - q) ** 2 * s + 2 * q * (1 - q) * mid + q * q * e for q in np.linspace(0, 1, 6)]
        m.tube([tuple(p) for p in P], rng.uniform(.0030, .0046), "mop_navy" if rng.random() > .3 else "mop_white", 5, caps=False)
    q = lambda s: tuple(b + d * s)
    m.cyl(q(.125), q(.185), .020, "alu", 20, r2=.014)
    m.cyl(q(.17), q(.95), .0110, "alu", 20)
    for s in (.40, .66):
        m.cyl(q(s), q(s + .045), .0132, "dark_grey", 18)
    m.cyl(q(.93), q(1.05), .0145, "dark_grey", 18)
    c = b + d * 1.062
    m.tube([(c[0] + .010 * math.cos(a), c[1], c[2] + .012 * math.sin(a)) for a in np.linspace(0, 6.283, 14)[:-1]], .003, "dark_grey", 7, closed=True)


def broom_old(m, base, top):
    """阳台的旧扫把：红杆、黄褐色扇形刷毛"""
    b, t = np.array(base, float), np.array(top, float)
    d = (t - b) / np.linalg.norm(t - b)
    rng = np.random.default_rng(9)
    hub = b + d * .20
    for k in range(260):
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        s = hub + np.array((u * .055, v * .012, rng.uniform(-.004, .004)))
        e = np.array((b[0] + u * .155 + rng.uniform(-.008, .008), b[1] + v * .034 + rng.uniform(-.006, .006), b[2] + rng.uniform(0, .014)))
        mid = (s + e) / 2 + np.array((u * .012, v * .006, 0))
        m.tube([tuple(s), tuple(mid), tuple(e)], .0017, "bristle", 4, caps=False, r2=.0011)
    m.box(tuple(hub + (-.060, -.016, -.012)), tuple(hub + (.060, .016, .028)), "red", .006)
    q = lambda s: tuple(b + d * s)
    m.cyl(q(.215), q(1.02), .0115, "red", 20)
    m.cyl(q(1.00), q(1.12), .0145, "black", 18)


def plunger(m, x, y):
    m.lathe([(.055, 0), (.0725, 0), (.0755, .004), (.0765, .012), (.074, .030), (.062, .050), (.040, .064), (.021, .070), (.0195, .090), (.0145, .094), (0, .094)], "red", 40, (x, y, 0))
    for z in (.016, .024):
        m.lathe([(.0762, z), (.0780, z + .002), (.0755, z + .004)], "red", 40, (x, y, 0))
    m.cyl((x, y, .085), (x + .010, y - .088, .52), .0105, "red", 18)
    m.cyl((x + .0098, y - .0865, .505), (x + .0112, y - .0985, .575), .0140, "black", 18)


def toilet_brush(m, x, y):
    rng = np.random.default_rng(3)
    for k in range(230):
        a, z = rng.uniform(0, 6.283), rng.uniform(.012, .082)
        r = .040 * math.sqrt(max(.05, 1 - ((z - .046) / .046) ** 2)) + .004
        t = rng.uniform(-.35, .35)
        m.tube([(x + .004 * math.cos(a), y + .004 * math.sin(a), z), (x + r * math.cos(a + t * .3), y + r * math.sin(a + t * .3), z + t * .012)], .0013, "magenta" if (z < .046) else "yellow", 4, caps=False)
    m.cyl((x, y, .01), (x, y, .09), .0045, "alu", 10)
    m.cyl((x, y, .088), (x - .033, y - .078, .335), .0052, "chrome", 14)
    m.tube([(x - .0325, y - .077, .330), (x - .036, y - .085, .355), (x - .041, y - .097, .392), (x - .046, y - .108, .428), (x - .047, y - .111, .440)], .0098, "pink", 16)
