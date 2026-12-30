"""右侧上铺：星空床帘 + 床上 L 形电脑桌（电竞显示器、键盘、游戏本）。
位置由用户确认：右排靠阳台的上铺。尺寸在 dimensions.json 的 bunk_setup。"""
import math
from .clutter import mattress
from .geom import Mesh, rot, at, rrect

TEX = None


def curtains(L, q, y0, y1, ladder_y):
    b = L.D["bed"]
    f, w = L.fe, L.x1
    zt, zc, zb = b["upper_rail_top"], q["canopy_top"], q["curtain_bottom"]
    xf, ya, yb = f - .035, y0 + .012, y1 + .012     # 帘子挂在护栏外侧
    xw = w - .02
    # 支架：四角立杆 + 顶框
    m = Mesh("BunkCurtain_Frame")
    zf = zc - .035
    cs = [(f + .03, y0 - .03), (w - .04, y0 - .03), (w - .04, y1 + .05), (f + .03, y1 + .05)]
    for x, y in cs:
        m.cyl((x, y, zt), (x, y, zf), .009, "alu", 10)
    m.tube([(x, y, zf) for x, y in cs], .009, "alu", 10, closed=True)
    m.done(TEX)
    # 顶布和垂边
    m = Mesh("BunkCurtain_Top", props=dict(kind="bunk_curtain", label="床帘顶"))
    X0, X1, Y0, Y1 = xf - .045, xw, ya + .04, yb - .03
    m.sheet(lambda u, v: (X0 + (X1 - X0) * v, Y0 + (Y1 - Y0) * u, zc - .025 * math.sin(u * math.pi) * math.sin(v * math.pi)), 20, 10, "canopy", .005)
    path = [(X1, Y0), (X0, Y0), (X0, Y1), (X1, Y1)]
    seg = [math.dist(path[i], path[i + 1]) for i in range(3)]
    tot = sum(seg)

    def along(p, segs, total, u):
        d = u * total
        for i, s in enumerate(segs):
            if d <= s or i == len(segs) - 1:
                k = min(1, d / s)
                a, c = p[i], p[i + 1]
                n = ((c[1] - a[1]) / s, -(c[0] - a[0]) / s)
                return a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k, n
            d -= s

    def valance(u, v):
        x, y, n = along(path, seg, tot, u)
        o = -.028 * v - .006 * math.sin(u * 60) * v
        return x + n[0] * o, y + n[1] * o, zc + .002 - q["valance"] * v - .006 * math.sin(u * 31) * v

    m.sheet(valance, 110, 3, "canopy", .005)
    m.done(TEX)
    # 两片帘子：各自包住一端并盖住前面一段，中间留空
    side = q["front_cover"]
    za = zc - .03
    for name, p in (("BunkCurtain_Window", [(xw, ya), (xf, ya), (xf, ya - side)]), ("BunkCurtain_Room", [(xf, yb + side), (xf, yb), (xw, yb)])):
        s = [math.dist(p[0], p[1]), math.dist(p[1], p[2])]
        t = sum(s)
        folds = 15
        m = Mesh(name, (p[1][0], p[1][1], za), dict(kind="bunk_curtain", label="床帘"))

        def fn(u, v, p=p, s=s, t=t):
            x, y, n = along(p, s, t, u)
            z = za + (zb - za) * v
            a = (.012 + .010 * v) * math.sin(u * folds * 6.283 + .5 * math.sin(v * 4)) + .006 * math.sin(u * 41 + v * 3)
            x, y = x + n[0] * a, y + n[1] * a
            if x < f + .02:     # 梯子处鼓出去一点，不穿模
                g = math.exp(-((y - ladder_y) / .26) ** 4) * min(1, max(0, (2.12 - z) / .16))
                x -= .055 * g
            return x, y, z + .008 * math.sin(u * 23) * v

        # 贴图铺满整片：u 向 1.6 米一幅，v 向上下正好一幅
        m.sheet(lambda u, v: fn(1 - u, 1 - v), 150, 14, "night", .004, (t, 1.0))
        m.done(TEX)


def desk(L, q, y0, y1, top):
    """L 形桌：横边靠窗那头，竖边贴墙；腿踩在床垫上。"""
    f, w = L.fe + .085, L.x1 - .05
    e = y0 - .10                      # 桌子靠窗的外沿
    d1, d2, ln, h, t = q["desk_depth"], q["desk_arm_depth"], q["desk_length"], q["desk_height"], .028
    z = top + h
    m = Mesh("BunkDesk", (w, e, top), dict(kind="bunk_desk", label="床上电脑桌"))
    # 轮廓（逆时针）：内角做成圆弧
    r = .11
    ix, iy = w - d2, e - d1
    pts = [(w, e), (f + .02, e), (f, e - .02), (f, iy + .04), (f + .04, iy)]
    pts += [(ix - r + r * math.sin(a), iy - r + r * math.cos(a)) for a in [i * math.pi / 16 for i in range(9)]]
    pts += [(ix, e - ln + .04), (ix + .04, e - ln), (w, e - ln)]
    # 凹多边形：拆成两块凸的加一段圆角过渡
    with m.under(at(0, 0, z - t)):
        m.prism([(w, e), (f + .02, e), (f, e - .02), (f, iy + .04), (f + .04, iy), (w, iy)], t, "carbon", .003)
        m.prism([(w, iy + .0005), (ix, iy + .0005), (ix, e - ln + .04), (ix + .04, e - ln), (w, e - ln)], t, "carbon", .003)
        n = 8
        arc_ = [(ix - r + r * math.sin(a), iy - r + r * math.cos(a)) for a in [i * math.pi / 2 / n for i in range(n + 1)]]
        cor = (ix, iy)
        for i in range(n):
            a, b = arc_[i], arc_[i + 1]
            v = [(cor[0], cor[1], 0), (a[0], a[1], 0), (b[0], b[1], 0), (cor[0], cor[1], t), (a[0], a[1], t), (b[0], b[1], t)]
            m.add(v, [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2)], "carbon")
    # 后沿挡板
    k = q["desk_lip"]
    m.box((f, e, z), (w, e - .016, z + k), "carbon", .003)
    m.box((w - .016, e - .016, z), (w, e - ln, z + k), "carbon", .003)
    # 短粗腿
    for x, y in ((f + .05, e - .06), (f + .05, iy + .06), (w - .06, e - .06), (w - .06, e - ln + .07), (ix + .06, e - ln + .07)):
        m.box((x - .025, y - .025, top - .004), (x + .025, y + .025, z - t), "black", .004)
    m.done(TEX)

    # 电竞显示器：24 寸左右，放在横边中间
    cx, cy = (f + ix) / 2 + .02, e - .15
    mw, mh = .54, .318
    m = Mesh("Monitor", (cx, cy, z), dict(kind="monitor", label="电竞显示器"))
    with m.under(at(cx, cy, z)):
        for s in (-1, 1):
            m.tube([(0, 0, .010), (s * .10, -.075, .010), (s * .125, -.09, .006)], .010, "black", 8, r2=.006)
        m.tube([(0, 0, .010), (0, .06, .010)], .010, "black", 8)
        m.cyl((0, .012, .008), (0, .022, .20), .015, "black", 12)
        m.cyl((0, 0, 0), (0, 0, .016), .035, "black", 20)
        with m.under(at(0, 0, .115 + mh / 2) @ rot("X", -4)):
            m.box((-mw / 2, -.012, -mh / 2), (mw / 2, .006, mh / 2), "black", .003)
            m.box((-.15, .004, -.10), (.15, .034, .10), "black", .012)
            m.tube([(.05 * math.cos(i * math.pi / 12), .0355, .05 * math.sin(i * math.pi / 12)) for i in range(24)], .0028, "led_blue", 6, closed=True)
            x0, x1, z0, z1 = -mw / 2 + .005, mw / 2 - .005, -mh / 2 + .014, mh / 2 - .005
            m.add([(x0, -.0128, z0), (x1, -.0128, z0), (x1, -.0128, z1), (x0, -.0128, z1)], [(0, 1, 2, 3)], "screen_game", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)

    # 键盘
    kx, ky = cx, e - d1 + .085
    m = Mesh("Keyboard_Bunk", (kx, ky, z), dict(kind="keyboard", label="键盘"))
    with m.under(at(kx, ky, z)):
        m.box((-.18, -.064, 0), (.18, .064, .022), "black", .004)
        m.add([(-.175, -.059, .0232), (.175, -.059, .0232), (.175, .059, .0232), (-.175, .059, .0232)], [(0, 1, 2, 3)], "kb_game", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)

    # 游戏本：放在贴墙的竖边，屏幕朝过道
    lx, ly = w - .155, e - ln + .215
    m = Mesh("GamingLaptop", (lx + .12, ly, z + .022), dict(kind="laptop", label="游戏本"))
    with m.under(at(lx, ly, z) @ rot("Z", -90 + 12)):       # 局部 -y 朝使用者
        m.box((-.18, -.13, .003), (.18, .13, .024), "black", .004)
        m.box((-.17, .118, .008), (.17, .142, .021), "dark_grey", .003)
        m.add([(-.16, -.02, .0248), (.16, -.02, .0248), (.16, .10, .0248), (-.16, .10, .0248)], [(0, 1, 2, 3)], "kb_game", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        m.box((-.055, -.115, .0242), (.055, -.04, .0250), "dark_grey", 0)
        m.box((-.15, -.1315, .012), (.15, -.1295, .0145), "led_blue", 0)
        with m.under(at(0, .115, .024) @ rot("X", -17)):
            m.box((-.18, 0, 0), (.18, .008, .235), "black", .003)
            m.add([(-.172, -.0008, .014), (.172, -.0008, .014), (.172, -.0008, .228), (-.172, -.0008, .228)], [(0, 1, 2, 3)], "screen_laptop", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)
    m = Mesh("BunkDesk_Cables")
    m.tube([(lx + .06, ly + .19, z + .012), (lx + .10, ly + .28, z + .005), (w - .05, e - .22, z + .005), (w - .06, e - .06, z + .005), (cx + .10, e - .04, z + .005), (cx + .02, cy + .04, z + .02), (cx, cy + .03, z + .12)], .003, "black", 6)
    m.tube([(kx + .08, ky + .064, z + .012), (kx + .12, ky + .16, z + .004), (kx + .26, ky + .22, z + .004), (w - .12, e - .30, z + .004)], .0026, "black", 6)
    m.done(TEX)


def build(L, tex):
    global TEX
    TEX = tex
    from . import clutter
    clutter.TEX = tex
    q, b = L.D["bunk_setup"], L.D["bed"]
    y0, y1 = L.b0, L.b1
    zt = b["upper_rail_top"]
    m = Mesh("BunkSetup_Bedding")
    mattress(m, L, 1, y0, y1, zt - .04, "plaid_blue", .10)
    top = zt + .06
    with m.under(at(L.x1 - .30, y1 + .30, top + .05) @ rot("Z", 82) @ rot("X", 4)):
        m.pillow((.42, .30, .13), "cream_cloth", 14, 5, .05, 3)
    m.done(TEX)
    curtains(L, q, y0, y1, y0 - L.D["ladder"]["center_from_window"])
    desk(L, q, y0, y1, top)
    L.seat = (L.fe + .36, y1 + .34, top + .66)
