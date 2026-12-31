"""右侧上铺：星空床帘 + 床上 L 形电脑桌（电竞显示器、键盘、游戏本）。
位置由用户确认：右排靠阳台的上铺。尺寸在 dimensions.json 的 bunk_setup。"""
import math
import numpy as np
from assets import soft, tech
from assets.tent import pleat
from .geom import Mesh, rot, at, spline


def curtains(L, q, y0, y1, ladder_y):
    b = L.D["bed"]
    f, w = L.fe, L.x1
    zt, zc, zb = b["upper_rail_top"], q["canopy_top"], q["curtain_bottom"]
    xf, ya, yb = f - .035, y0 + .012, y1 + .012     # 帘子挂在护栏外侧
    xw = w - .02
    # 支架：四角立杆、三通接头、顶框、中间横撑
    m = Mesh("BunkCurtain_Frame")
    zf = zc - .035
    cs = [(f + .03, y0 - .03), (w - .04, y0 - .03), (w - .04, y1 + .05), (f + .03, y1 + .05)]
    for x, y in cs:
        m.cyl((x, y, zt), (x, y, zf), .0090, "alu", 16)
        m.box((x - .015, y - .015, zf - .020), (x + .015, y + .015, zf + .014), "black", .005)
        m.box((x - .017, y - .017, zt - .002), (x + .017, y + .017, zt + .035), "black", .005)
    for i in range(4):
        m.cyl((*cs[i], zf), (*cs[(i + 1) % 4], zf), .0090, "alu", 14)
    ym = (y0 + y1) / 2
    m.cyl((f + .03, ym, zf), (w - .04, ym, zf), .0080, "alu", 14)
    m.done()
    # 顶布：两跨之间略塌
    m = Mesh("BunkCurtain_Top", props=dict(kind="bunk_curtain", label="床帘顶"))
    X0, X1, Y0, Y1 = xf - .045, xw, ya + .04, yb - .03

    def top(u, v):
        s = abs(math.sin(u * 2 * math.pi)) ** .8 * math.sin(v * math.pi) ** .7
        return X0 + (X1 - X0) * v, Y0 + (Y1 - Y0) * u, zc - .024 * s + .003 * math.sin(u * 25 + v * 9) * s

    m.sheet(top, 44, 20, "canopy", .004)
    path = [(X1, Y0), (X0, Y0), (X0, Y1), (X1, Y1)]
    r = .05

    def corner(p, seg, u):
        """沿折线走，拐角倒圆，返回位置和朝外法线"""
        tot = sum(seg)
        d = u * tot
        for i, s in enumerate(seg):
            if d <= s or i == len(seg) - 1:
                a, c = np.array(p[i]), np.array(p[i + 1])
                t = (c - a) / s
                k = min(d, s)
                P, n = a + t * k, np.array((t[1], -t[0]))
                for e, j in ((s - k, i + 2), (k, i - 1)):
                    if e < r and 0 <= j < len(p):
                        o = (np.array(p[j]) - (c if j > i else a))
                        o = o / np.linalg.norm(o)
                        h = (1 - e / r) / 2
                        n2 = np.array((o[1], -o[0])) if j > i else np.array((-o[1], o[0]))
                        n = n * (1 - h) + n2 * h
                        n /= np.linalg.norm(n)
                        P = P + (o - (t if j > i else -t)) * r * .30 * (1 - e / r) ** 2
                return P, n
            d -= s

    seg = [math.dist(path[i], path[i + 1]) for i in range(3)]

    def valance(u, v):
        P, n = corner(path, seg, u)
        o = -.022 * v - (.007 * pleat(u, 34) + .003 * math.sin(u * 41)) * v
        return P[0] + n[0] * o, P[1] + n[1] * o, zc + .002 - q["valance"] * v - .006 * math.sin(u * 31) * v

    m.sheet(valance, 300, 7, "canopy", .0035)
    U = np.linspace(0, 1, 260)
    m.tube([valance(u, 1) for u in U], .0030, "canopy", 5)
    m.tube([tuple(np.array(valance(u, .86)) + (0, 0, 0)) for u in U], .0011, "grey_leg", 4)
    m.done()
    # 两片帘子：各自包住一端并盖住前面一段，中间留空
    side, za = q["front_cover"], zc - .03
    for name, p in (("BunkCurtain_Window", [(xw, ya), (xf, ya), (xf, ya - side)]), ("BunkCurtain_Room", [(xf, yb + side), (xf, yb), (xw, yb)])):
        s = [math.dist(p[0], p[1]), math.dist(p[1], p[2])]
        ph = np.random.default_rng(len(name)).uniform(0, 6.28, 6)
        m = Mesh(name, (p[1][0], p[1][1], za), dict(kind="bunk_curtain", label="床帘"))

        def fn(u, v, p=p, s=s, ph=ph):
            P, n = corner(p, s, u)
            z = za + (zb - za) * v
            uu = u + .010 * math.sin(v * 2.4 + ph[0]) + .006 * math.sin(u * 9 + v * 3 + ph[1])
            a = (.009 + .008 * v ** .8) * math.sin(uu * 11 * 6.283) + (.003 + .004 * v) * math.sin(uu * 41 + ph[2] + v)
            a *= 1 - .72 * abs(n[1])          # 床头床尾那一面拉得比较平，图案不变形
            x, y = P[0] + n[0] * a, P[1] + n[1] * a
            if x < f + .03:     # 梯子处鼓出去一点，不穿模
                g = math.exp(-((y - ladder_y) / .27) ** 4) * min(1, max(0, (2.13 - z) / .18))
                x -= .058 * g * g * (3 - 2 * g)
            return x, y, z + (.007 * math.sin(u * 23 + ph[3]) + .004 * math.sin(u * 61)) * v

        m.sheet(lambda u, v: fn(1 - u, 1 - v), 330, 30, "night", .0032, (sum(s), 1.0))
        for v, r_, mt in ((1, .0026, "canopy"), (.955, .0010, "canopy")):
            m.tube([fn(u, v) for u in np.linspace(0, 1, 280)], r_, mt, 4)
        e = 1 if name.endswith("Window") else 0        # 前沿的卷边和绑带
        m.tube([fn(e, v) for v in np.linspace(0, 1, 30)], .0030, "canopy", 6)
        c = np.array(fn(e, .52))
        m.tube(spline([tuple(c), tuple(c + (-.012, 0, -.05)), tuple(c + (-.006, .01, -.14)), tuple(c + (-.014, .004, -.20))], 4), .0032, "canopy", 6)
        m.done()


def desk(L, q, y0, y1, top):
    """L 形桌：横边靠窗那头，竖边贴墙；腿踩在床垫上。碳纤维纹面板、包边、后挡板、过线孔、杯槽。"""
    f, w = L.fe + .085, L.x1 - .05
    e = y0 - .10                      # 桌子靠窗的外沿
    d1, d2, ln, h, t = q["desk_depth"], q["desk_arm_depth"], q["desk_length"], q["desk_height"], .024
    z = top + h
    m = Mesh("BunkDesk", (w, e, top), dict(kind="bunk_desk", label="床上电脑桌"))
    ix, iy, r = w - d2, e - d1, .13
    c = lambda x, y, a0, a1, R, n=8: [(x + R * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + R * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    # 逆时针：右上、左上、左下、内凹圆角、下端
    out = c(w - .02, e - .02, 0, 90, .02, 4) + c(f + .03, e - .03, 90, 180, .03, 5) + c(f + .045, iy + .045, 180, 270, .045, 6)
    out += c(ix - r, iy - r, 90, 0, r, 12) + c(ix + .045, e - ln + .045, 180, 270, .045, 6) + c(w - .02, e - ln + .02, 270, 360, .02, 4)
    with m.under(at(0, 0, z - t)):
        n = len(out)
        for zz, fl in ((0, True), (t, False)):
            o = [(x, y, zz) for x, y in out]
            m.add(o, [tuple(range(n))[::-1] if fl else tuple(range(n))], "carbon")
        m.tube([(x, y, t / 2) for x, y in out], t / 2, "rubber", 12, closed=True)
    k = q["desk_lip"]
    for a, b in (((f + .03, e - .002, z - .004), (w, e - .016, z + k)), ((w - .014, e - .016, z - .004), (w, e - ln + .03, z + k))):
        m.box(a, b, "carbon", .005)
    # 桌腿：短粗方管 + 横档 + 软脚垫
    for x, y in ((f + .06, e - .06), (f + .06, iy + .06), (w - .06, e - .06), (w - .06, e - ln + .07), (ix + .06, e - ln + .07)):
        m.box((x - .020, y - .020, top + .008), (x + .020, y + .020, z - t + .002), "black", .005)
        m.box((x - .027, y - .027, top - .006), (x + .027, y + .027, top + .014), "rubber", .006)
        m.box((x - .034, y - .034, z - t - .006), (x + .034, y + .034, z - t + .001), "dark_grey", .002)
        for sx in (-1, 1):
            m.cyl((x + sx * .027, y, z - t - .008), (x + sx * .027, y, z - t - .005), .004, "bolt", 6)
    m.box((f + .055, iy + .075, z - .13), (f + .065, e - .075, z - .105), "black", .003)
    # 过线孔、嵌进桌面的杯槽
    gx, gy = w - .075, e - .075
    m.lathe([(.028, 0), (.028, .0025), (.022, .0030), (.0205, .0004)], "dark_grey", 28, (gx, gy, z))
    m.cyl((gx, gy, z - .001), (gx, gy, z + .0005), .0206, "gasket", 24)
    m.lathe([(.047, .0002), (.047, .0040), (.043, .0045), (.041, .0008), (0, .0008)], "rubber", 36, (f + .075, iy + .070, z))
    m.done()

    cx, cy = (f + ix) / 2 + .02, e - .145
    m = Mesh("Monitor", (cx, cy, z), dict(kind="monitor", label="电竞显示器"))
    tech.monitor(m, at(cx, cy, z))
    m.done()
    kx, ky = cx - .01, e - d1 + .085
    m = Mesh("Keyboard_Bunk", (kx, ky, z), dict(kind="keyboard", label="键盘"))
    tech.keyboard(m, at(kx, ky, z), tech.S75, "black", tech.DARK, led="led_blue")
    m.done()
    lx, ly = w - .160, e - ln + .215
    m = Mesh("GamingLaptop", (lx + .12, ly, z + .022), dict(kind="laptop", label="游戏本"))
    tech.laptop(m, at(lx, ly, z) @ rot("Z", -78), 108, "screen_laptop", "black", True)      # 局部 -y 朝使用者
    m.done()
    m = Mesh("BunkDesk_Cables")
    tech.cable(m, [(lx + .05, ly + .195, z + .012), (lx + .075, ly + .26, z + .006), (w - .045, e - .36, z + .004), (w - .040, e - .16, z + .004), (gx, gy, z + .010), (gx, gy, z - .06), (gx - .01, gy, top + .03), (w - .13, e - .05, top + .01), (w - .02, e + .02, top - .02)], .0028, "black")
    tech.cable(m, [(kx + .06, ky + .060, z + .012), (kx + .085, ky + .12, z + .004), (kx + .20, ky + .175, z + .0035), (w - .13, e - .17, z + .0035), (gx + .006, gy - .004, z + .008), (gx, gy, z - .04)], .0024, "black")
    tech.cable(m, [(cx + .06, cy + .035, z + .22), (cx + .07, cy + .050, z + .12), (cx + .10, cy + .060, z + .012), (cx + .17, e - .055, z + .004), (gx - .006, gy + .004, z + .008), (gx, gy, z - .05)], .0030, "black")
    m.done()


def build(L):
    q, b = L.D["bunk_setup"], L.D["bed"]
    y0, y1 = L.b0, L.b1
    zt = b["upper_rail_top"]
    m = Mesh("BunkSetup_Bedding")
    soft.mattress(m, L.fe + .058, L.x1 - .03, y0 - .06, y1 + .07, zt - .04, .10, "plaid_blue", 7)
    top = zt + .06
    soft.pillow(m, "", at(L.x1 - .30, y1 + .32, top + .050) @ rot("Z", 80) @ rot("X", 5), .50, .32, seed=5)
    m.done()
    m = Mesh("BunkSetup_Quilt")
    soft.blanket(m, "bunk_quilt", (L.x1 - .42, y1 + .36, top + .002), (1.1, .95), (.52, .50), [("box", (L.fe + .064, y1, top - .3), (L.x1, y0, top)), ("box", (L.x1 - .55, y1 + .08, top), (L.x1 - .06, y1 + .58, top + .07))], "duvet", 17, h=.026, waves=(1.6, 1.4), th=.014, bend=1.2, hold=lambda a, b: a > .40)
    m.done()
    curtains(L, q, y0, y1, y0 - L.D["ladder"]["center_from_window"])
    desk(L, q, y0, y1, top)
    L.seat = (L.fe + .36, y1 + .34, top + .66)
