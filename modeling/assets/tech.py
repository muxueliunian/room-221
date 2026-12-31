"""键盘、鼠标、笔记本、显示器。键帽是一颗一颗的，留空字符。"""
import math
from lib.geom import Mesh, at, rot, rrect

# 各排键宽（以一个字母键为 1）；负数是空隙
FULL = [
    [1, -1, 1, 1, 1, 1, -.5, 1, 1, 1, 1, -.5, 1, 1, 1, 1, -.25, 1, 1, 1],
    [1] * 13 + [2, -.25, 1, 1, 1, -.25, 1, 1, 1, 1],
    [1.5] + [1] * 12 + [1.5, -.25, 1, 1, 1, -.25, 1, 1, 1],
    [1.75] + [1] * 11 + [2.25, -3.5, 1, 1, 1],
    [2.25] + [1] * 10 + [2.75, -1.25, 1, -1.25, 1, 1, 1],
    [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25, -.25, 1, 1, 1, -.25, 2, 1],
]
S75 = [[1] * 15, [1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.75] + [1] * 11 + [2.25], [2.25] + [1] * 10 + [1.75, 1], [1.25, 1.25, 1.25, 6.25, 1, 1, 1, 1, 1]]
LAP = [[1] * 15, [1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.75] + [1] * 11 + [2.25], [2.25] + [1] * 10 + [2.75], [1.25, 1, 1, 1.25, 5.5, 1, 1, 1, 1, 1]]


def key(m, cx, cy, w, d, z, h, mat, taper=.0022, tilt=0.0):
    """一颗键帽：四面收分，顶面微凹，圆角用法线表现"""
    t = taper
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    b = .0009
    V = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    N = [(-.7, -.7, 0), (.7, -.7, 0), (.7, .7, 0), (-.7, .7, 0)]
    a = [(x0 + t, y0 + t, -1, -1), (x1 - t, y0 + t, 1, -1), (x1 - t, y1 - t, 1, 1), (x0 + t, y1 - t, -1, 1)]
    top = lambda x, y: z + h + (y - cy) * tilt
    V += [(x, y, top(x, y) - b) for x, y, *_ in a]
    N += [(sx * .65, sy * .65, .35) for *_, sx, sy in a]
    V += [(x - sx * b, y - sy * b, top(x, y)) for x, y, sx, sy in a] + [(cx, cy, top(cx, cy) - .0006)]
    N += [(-sx * .12, -sy * .12, 1) for *_, sx, sy in a] + [(0, 0, 1)]
    F = []
    for r in (0, 4):
        F += [(r + i, r + (i + 1) % 4, r + 4 + (i + 1) % 4, r + 4 + i) for i in range(4)]
    F += [(8 + i, 8 + (i + 1) % 4, 12) for i in range(4)]
    m.add(V, F, mat, True, nrm=N)


def keys(m, rows, u, z, h, colors, x0, y0, gap=.0014, taper=.0022, rowgap=0.0, tilt=0.0, sculpt=True):
    """从左上角 (x0,y0) 往右、往下排"""
    y = y0
    for r, row in enumerate(rows):
        x = x0
        n = 0
        for w in row:
            if w < 0:
                x -= w * u
                continue
            hh = h + ((.0016, .0010, .0004, 0, .0002, .0004)[r] if sculpt else 0)
            key(m, x + w * u / 2, y - u / 2, w * u - gap, u - gap, z, hh, colors(r, n, w, (x - x0) / u), taper, tilt)
            x += w * u
            n += 1
        y -= u + (rowgap if r == 0 else 0)


def keyboard(m, M, rows=FULL, case="white", colors=None, u=.0190, feet=True, led=None):
    """机械键盘：上下壳、定位板、键帽、脚垫、指示灯"""
    wu = max(sum(abs(w) for w in r) for r in rows)
    W, D = wu * u + .016, len(rows) * u + .020
    with m.under(M @ rot("X", 4)):
        with m.under(at(0, 0, .002)):
            m.prism(rrect(W, D, .008, 4), .009, case, .0015, True)
        with m.under(at(0, 0, .0116)):
            m.prism(rrect(W + .001, D + .001, .0085, 4), .0075, case, .0018, True)
        m.box((-W / 2 + .006, -D / 2 + .006, .0185), (W / 2 - .006, D / 2 - .006, .0194), "dark_grey", 0)
        if led:
            m.box((-W / 2 + .008, -D / 2 + .008, .0194), (W / 2 - .008, D / 2 - .008, .0199), led, 0)
        keys(m, rows, u, .0205, .0072, colors, -wu * u / 2, D / 2 - .008 - .001, rowgap=.002 if rows is FULL else 0)
        if rows is FULL:
            for i in range(3):
                m.cyl((W / 2 - .02 - i * .014, D / 2 - .017, .0194), (W / 2 - .02 - i * .014, D / 2 - .017, .0202), .0014, "led_blue" if i == 0 else "grey_leg", 8)
        if feet:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    m.box((sx * (W / 2 - .03) - .012, sy * (D / 2 - .012) - .004, 0), (sx * (W / 2 - .03) + .012, sy * (D / 2 - .012) + .004, .0022), "rubber", .0008)


BLUE_WHITE = lambda r, n, w, x: "keycap_blue" if (x > 15 or w > 1 and w < 6 or (r == 0 and n in (5, 6, 7, 8))) else "keycap_white"
ORANGE = lambda r, n, w, x: "keycap_orange" if ((r, n) in ((0, 0), (5, 3)) or (r == 3 and w > 2) or (r == 0 and 5 <= n <= 8)) else "keycap_white"
DARK = lambda r, n, w, x: "keycap_dark"


def cable(m, pts, r=.0022, mat="offwhite"):
    """用样条把控制点变成顺滑的线"""
    out = []
    n = len(pts)
    for i in range(n - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(7):
            t = k / 7
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)))
    m.tube(out + [pts[-1]], r, mat, 7)


def laptop(m, M, open_deg=108, screen="screen", body="black", gaming=False):
    """笔记本：底壳、转轴、键盘、触控板、散热口、接口、屏幕边框。使用者在局部 -y 侧。"""
    W, D, H = .358, .250, .0175 if not gaming else .0215
    with m.under(M):
        with m.under(at(0, 0, .0022)):
            m.prism(rrect(W, D, .010, 5), H - .0052, body, .0022, True)
        with m.under(at(0, 0, H - .0034)):
            m.prism(rrect(W - .0008, D - .0008, .010, 5), .0034, "dark_grey" if gaming else body, .0009, True)
        for sx in (-1, 1):
            for y in (-.10, .10):
                m.box((sx * .13 - .018, y - .004, 0), (sx * .13 + .018, y + .004, .0026), "rubber", .001)
        # 键盘凹槽 + 键帽
        u = .0176
        kw = 15 * u
        x0 = -kw / 2 - (.0 if not gaming else 0)
        m.box((x0 - .003, -.019, H + .0001), (x0 + kw + .003, .091, H + .0003), "black", 0)
        keys(m, LAP, u, H + .0002, .0016, DARK, x0, .0885, gap=.0026, taper=.0006, sculpt=False)
        if gaming:
            m.box((x0 - .002, -.018, H + .00025), (x0 + kw + .002, .090, H + .0005), "led_blue", 0)
        # 触控板
        with m.under(at(-.012, -.073, H - .0002)):
            m.prism(rrect(.112, .070, .004, 3), .0006, "dark_grey" if not gaming else body, .0003)
        m.molding([(x, y - .073, H + .0004) for x, y in [(p[0] - .012, p[1]) for p in rrect(.113, .071, .004, 3)]], [(-.0004, 0), (0, .0002), (.0004, 0)], "gasket")
        # 掌托贴纸：无字的小色块
        m.box((.118, -.108, H), (.138, -.088, H + .0003), "alu", 0)
        # 后部散热口和侧面接口
        for i in range(22):
            x = -.150 + i * .0056
            for s in (1, -1):
                m.box((s * x - .0018, D / 2 - .0004, .006), (s * x + .0018, D / 2 + .0004, H - .004), "gasket", 0)
        for sx in (-1, 1):
            for y, w, h in ((.045, .013, .0055), (.020, .009, .003), (-.005, .013, .0055)):
                m.box((sx * W / 2 - .0004, y - w / 2, .0065), (sx * W / 2 + .0004, y + w / 2, .0065 + h), "gasket", 0)
        if gaming:
            m.box((-.150, -D / 2 - .0006, .008), (.150, -D / 2 + .0008, .0100), "led_blue", 0)
        # 转轴
        for sx in (-1, 1):
            m.cyl((sx * .085 - .026, D / 2 - .010, H + .001), (sx * .085 + .026, D / 2 - .010, H + .001), .0052, "dark_grey", 14)
        with m.under(at(0, D / 2 - .010, H + .002) @ rot("X", -(open_deg - 90))):
            with m.under(at(0, .0035, .118) @ rot("X", 90)):
                m.prism(rrect(W, .234, .009, 5), .0058, body, .0018, True)
            f = -.0024
            a, b, z0, z1 = -W / 2 + .0055, W / 2 - .0055, .016, .2275
            m.add([(a, f, z0), (b, f, z0), (b, f, z1), (a, f, z1)], [(0, 1, 2, 3)], screen, False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
            m.molding([(a, f, z0), (b, f, z0), (b, f, z1), (a, f, z1)], [(0, 0), (.0012, .0010), (.0052, .0010)], "gasket", up=(0, -1, 0))
            m.cyl((0, f - .0012, .2310), (0, f - .0004, .2310), .0016, "dark_glass", 10)
            m.box((-W / 2 + .02, .0036, .10), (-W / 2 + .06, .0042, .128), "dark_grey", 0)


def mouse(m, M, mat="white"):
    """无线鼠标：连续曲面外壳、左右键分缝、滚轮、侧键、底部脚贴"""
    from math import pi, sin, cos, exp
    from lib.geom import spline
    ny, na, Ln = 40, 30, .0615

    def S(t, a, off=0.0):
        """t：-1 尾 … 1 头；a：0 右侧底边 … pi 左侧底边"""
        e = max(0, 1 - abs(t) ** 3.4)
        w = (.0318 - .0040 * exp(-((t - .12) / .34) ** 2)) * e ** .42
        h = .0385 * (1 - .20 * (t + .22) ** 2) * (e ** (.60 if t > 0 else .52))
        c, q = cos(a), sin(a)
        x = w * math.copysign(abs(c) ** .80, c)
        z = .0035 + h * max(0, q) ** .72
        k = 1 + off / .034
        return x * k, Ln * t * (1 + .3 * off / Ln), .0035 + (z - .0035) * k + off * .4

    T = [math.sin(pi / 2 * (2 * i / ny - 1)) * .9995 for i in range(ny + 1)]
    with m.under(M):
        V = [S(t, pi * k / na) for t in T for k in range(na + 1)]
        W = na + 1
        m.add(V, [(i * W + k, i * W + k + 1, (i + 1) * W + k + 1, (i + 1) * W + k)[::-1] for i in range(ny) for k in range(na)], mat, True)
        # 底壳：内收一圈阴影缝，再落到底板
        ring = [S(t, 0) for t in T] + [S(t, pi) for t in T[::-1]]
        lo = [(x * .965, y * .985, .0008) for x, y, z in ring]
        n = len(ring)
        m.add([(x, y, .0035) for x, y, z in ring] + lo, [(i, (i + 1) % n, n + (i + 1) % n, n + i)[::-1] for i in range(n)] + [tuple(range(n, 2 * n))], "offwhite", True)
        for y in (-.044, .044):
            m.box((-.014, y - .004, 0), (.014, y + .004, .001), "dark_grey", .0004)
        # 分缝
        m.tube([S(t, pi / 2, .00005) for t in [.10 + .86 * k / 24 for k in range(25)]], .00055, "gasket", 5)
        for s in (-1, 1):
            m.tube([S(t, pi / 2 - s * (pi / 2 - .62 + .22 * (1 - (t + .1) / 1.05)), .00005) for t in [-.10 + 1.04 * k / 30 for k in range(31)]], .00050, "gasket", 5)
        m.tube([S(-.10, a, .00005) for a in [.84 + (pi - 1.68) * k / 20 for k in range(21)]], .00050, "gasket", 5)
        # 滚轮槽和滚轮
        c = S(.46, pi / 2)
        m.sheet(lambda u, v: (lambda p: ((u - .5) * .0082, p[1], p[2] + .0002))(S(.27 + .38 * v, pi / 2)), 2, 8, "gasket", .0004)
        with m.under(at(0, c[1], c[2] - .0048) @ rot("Y", 90)):
            m.lathe([(0, -.0030), (.0070, -.0030), (.0080, -.0018), (.0080, .0018), (.0070, .0030), (0, .0030)], "dark_grey", 28)
            for k in range(28):
                a = k * 2 * pi / 28
                m.cyl((.0080 * cos(a), .0080 * sin(a), -.0017), (.0080 * cos(a), .0080 * sin(a), .0017), .00035, "rubber", 4)
        # 侧键
        for a0, a1 in ((-.18, .10), (.13, .41)):
            m.sheet(lambda u, v: S(a0 + (a1 - a0) * u, pi - .42 - .20 * v, .0007), 6, 3, "grey_leg", .0010)


def monitor(m, M, screen="screen_game"):
    """24 寸左右电竞显示器：窄边框、折线背壳、散热孔、V 形脚座。屏幕朝局部 -y。"""
    W, Hh = .541, .322
    with m.under(M):
        # 脚座
        for s in (-1, 1):
            o = [(0, .012), (s * .012, .030), (s * .150, -.088), (s * .140, -.100), (s * .118, -.092), (0, -.010)]
            if s < 0:
                o = o[::-1]
            m.prism(o, .0085, "black", .002)
            m.box((s * .118 - .012, -.092, -.0015), (s * .118 + .016, -.076, .001), "rubber", .0008)
        m.prism([(-.030, .005), (.030, .005), (.018, .075), (-.018, .075)], .0085, "black", .002)
        m.prism([(-.026, .000), (.026, .000), (.022, .034), (-.022, .034)], .030, "dark_grey", .003)
        # 立柱：前后收分，留走线孔
        m.tube([(0, .018, .02), (0, .022, .12), (0, .026, .22)], .017, "black", 8, r2=.014)
        m.tube([(.012 * math.cos(a), .009 + .0 * a, .085 + .016 * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]], .002, "led_blue", 6, closed=True)
        with m.under(at(0, 0, .118 + Hh / 2) @ rot("X", -4)):
            with m.under(rot("X", 90)):
                with m.under(at(0, 0, -.004)):
                    m.prism(rrect(W, Hh, .005, 4), .011, "black", .0014, True)
            # 折线背壳
            z = .0045
            A = [(-W / 2 + .004, z, -Hh / 2 + .004), (W / 2 - .004, z, -Hh / 2 + .004), (W / 2 - .004, z, Hh / 2 - .004), (-W / 2 + .004, z, Hh / 2 - .004)]
            B = [(-.165, .036, -.105), (.165, .036, -.105), (.150, .036, .095), (-.150, .036, .095)]
            m.add(A + B, [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)] + [(7, 6, 5, 4)], "black")
            m.molding(B, [(0, 0), (.003, .0018), (.006, 0)], "dark_grey", up=(0, 1, 0))
            for i in range(24):
                x = -.115 + i * .010
                m.box((x - .0032, .0352, .070), (x + .0032, .0366, .084), "gasket", 0)
            m.tube([(.052 * math.cos(a), .0375, .052 * math.sin(a)) for a in [i * math.pi / 20 for i in range(40)]], .0026, "led_blue", 6, closed=True)
            m.box((-.05, .030, -.05), (.05, .040, .05), "dark_grey", .004)
            f = -.0074
            a, b, c, d = -W / 2 + .006, W / 2 - .006, -Hh / 2 + .015, Hh / 2 - .006
            m.add([(a, f, c), (b, f, c), (b, f, d), (a, f, d)], [(0, 1, 2, 3)], screen, False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
            m.molding([(a, f, c), (b, f, c), (b, f, d), (a, f, d)], [(0, 0), (.001, .0012), (.0052, .0012)], "gasket", up=(0, -1, 0))
            m.box((-.018, -.0090, -Hh / 2 + .004), (.018, -.0072, -Hh / 2 + .010), "grey_leg", .0006)
            m.cyl((W / 2 - .03, -.0085, -Hh / 2 + .0072), (W / 2 - .03, -.0072, -Hh / 2 + .0072), .0014, "led_blue", 8)
