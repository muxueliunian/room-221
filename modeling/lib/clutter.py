"""生活痕迹：被褥、床帐、毛巾、电脑、鞋、箱子等。图案一律用中性替代。"""
import math
import numpy as np
from .geom import Mesh, collide, rot, at, rrect

TEX = None


def shoe(m, x, y, deg, body="white", sole="offwhite", low=False, z=0.0, s=1.0):
    """单只鞋，长约 0.28，鞋头朝局部 +y。"""
    with m.under(at(x, y, z) @ rot("Z", deg)):
        nu, nv = 14, 10
        prof = [(-.135, .030, .075), (-.12, .036, .088), (-.08, .038, .080), (-.03, .038, .072), (.02, .042, .060), (.07, .046, .046), (.11, .042, .038), (.135, .026, .028), (.145, .006, .020)]
        v, f = [], []
        N = 12
        for yy, w, h in prof:
            h *= (.75 if low else 1)
            for k in range(N):
                a = 2 * math.pi * k / N
                cx, cz = math.cos(a), math.sin(a)
                v.append((s * w * (abs(cx) ** .7) * (1 if cx >= 0 else -1), s * yy, s * (.022 + h / 2 + h / 2 * (abs(cz) ** .7) * (1 if cz >= 0 else -1))))
        R = len(prof)
        for i in range(R - 1):
            for k in range(N):
                a, b = i * N + k, i * N + (k + 1) % N
                f.append((a, a + N, b + N, b))
        f.append(tuple(range(N)))
        f.append(tuple(range((R - 1) * N, R * N))[::-1])
        m.add(v, f, body, True)
        # 鞋底与鞋口
        o = [(s * (w + .005), s * yy) for yy, w, h in prof] + [(-s * (w + .005), s * yy) for yy, w, h in reversed(prof)]
        m.prism(o, .024 * s, sole, .003)
        with m.under(at(0, -s * .075, s * (.022 + (.060 if low else .080)))):
            e = [(s * .027 * math.cos(a), s * .048 * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
            m.prism(e, .006, "dark_grey")
        if not low:
            for i in range(4):
                yy = s * (.005 + i * .02)
                m.box((-s * .022, yy, s * (.083 - i * .007)), (s * .022, yy + s * .007, s * (.090 - i * .007)), "white", .001)


def suitcase(name, x, y, deg, w, d, h, mat="suitcase"):
    m = Mesh(name, (x, y, 0), dict(kind="suitcase", label="行李箱"))
    with m.under(at(x, y, .045) @ rot("Z", deg)):
        o = rrect(w, d, .05, 5)
        m.prism(o, h - .045, mat, .02, True)
        for i in range(-3, 4):
            for s in (-1, 1):
                m.box((i * w / 9 - .012, s * d / 2 - .003, .05), (i * w / 9 + .012, s * d / 2 + .005, h - .10), mat, .002)
        m.box((-w / 2 - .003, -.004, .02), (w / 2 + .003, .004, h - .06), "black", 0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.cyl((sx * (w / 2 - .05), sy * (d / 2 - .04) - .01, -.022), (sx * (w / 2 - .05), sy * (d / 2 - .04) + .01, -.022), .022, "black", 12)
        m.tube([(-.08, 0, h - .046), (-.075, 0, h - .012), (.075, 0, h - .012), (.08, 0, h - .046)], .008, "black", 8)
    m.done(TEX)
    r = max(w, d) / 2
    a = math.radians(deg)
    ex, ey = abs(w / 2 * math.cos(a)) + abs(d / 2 * math.sin(a)), abs(w / 2 * math.sin(a)) + abs(d / 2 * math.cos(a))
    collide(x - ex, y - ey, x + ex, y + ey, 0, h)


def bottle(m, x, y, z, cap, h=.31, r=.043, label=None):
    m.lathe([(0, 0), (r, .004), (r, h * .62), (r * .45, h * .84), (r * .33, h * .9), (r * .33, h * .93), (0, h * .93)], "water_bottle", 18, (x, y, z))
    m.cyl((x, y, z + h * .91), (x, y, z + h), r * .42, cap, 14)
    if label:
        m.lathe([(r * 1.02, h * .22), (r * 1.02, h * .46)], label, 18, (x, y, z))


def cloth_heap(m, c, size, mat, seed, n=26, lean=(0, 0)):
    """一团堆着的衣物或被子。"""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 10)
    sx, sy, sz = size

    def fn(u, v):
        a, b = (u - .5) * 2, (v - .5) * 2
        e = max(0, 1 - (a * a) ** 1.3) * max(0, 1 - (b * b) ** 1.3)
        k = e ** .42
        w = .13 * math.sin(9 * a + ph[0] + 2.2 * math.sin(3 * b + ph[1])) + .11 * math.sin(8 * b + ph[2] + 2 * math.sin(4 * a + ph[3])) + .06 * math.sin(17 * a + 9 * b + ph[4])
        wob = 1 + .10 * math.sin(5 * b + ph[5])
        wob2 = 1 + .10 * math.sin(5 * a + ph[6])
        return (c[0] + a * sx / 2 * wob + lean[0] * k, c[1] + b * sy / 2 * wob2 + lean[1] * k, c[2] + sz * k * (1 + w) * (.82 + .18 * math.sin(2.6 * a + ph[7]) * math.cos(2.1 * b + ph[8])))

    m.sheet(fn, n, n, mat, .008, (sx * 1.3, sy * 1.3))


def drape(m, x0, x1, ytop, z0, z1, mat, normal, seed=0, wave=.02, tw=1.0, size=None):
    """挂着的布：沿 y 展开（x0,x1 为 y 范围），normal=±x 方向。"""
    ph = np.random.default_rng(seed).uniform(0, 6.28, 4)
    m.sheet(lambda u, v: (ytop + normal * (wave * math.sin(u * 9 + ph[0]) * (.3 + v) + .5 * wave * math.sin(u * 17 + ph[1])), x0 + (x1 - x0) * (.5 + (u - .5) * (1 + (tw - 1) * v)), z1 + (z0 - z1) * v + .02 * math.sin(u * 5 + ph[2]) * v), 24, 20, mat, .007, size or (abs(x1 - x0), z1 - z0))


def mattress(m, L, side, y0, y1, z, mat, th=.08):
    b, p = L.D["bed"], L.D["bed"]["post"]
    f, k = (L.fw, L.x0) if side < 0 else (L.fe, L.x1)
    a, c = f + side * .06, k - side * .03
    w, d = abs(c - a), abs(y1 - y0) - .13
    with m.under(at((a + c) / 2, (y0 + y1) / 2, z + th / 2)):
        nx, ny = 24, 44
        rng = np.random.default_rng(int(abs(z * 100) + (side + 1) * 7 + abs(y0 * 10)))
        ph = rng.uniform(0, 6.28, 6)

        def fn(u, v):
            e = (max(0, 1 - abs(2 * u - 1) ** 18) * max(0, 1 - abs(2 * v - 1) ** 26)) ** .5
            wr = .006 * math.sin(u * 11 + 4 * math.sin(v * 5 + ph[0]) + ph[1]) + .005 * math.sin(v * 23 + 3 * math.sin(u * 4 + ph[2]))
            return ((u - .5) * w, (v - .5) * d, -th / 2 + (th + wr) * e)

        m.sheet(fn, nx, ny, mat, .004, (w, d))


def left_row(L):
    b = L.D["bed"]
    zt, lt = b["upper_rail_top"], b["lower_rail_top"]
    s = -1
    # 上铺：蓝格子床单 + 床帐（照片 3、4）
    m = Mesh("Bedding_Left_Upper")
    mattress(m, L, s, L.b0, L.b1, zt - .04, "plaid_blue", .10)
    cloth_heap(m, (L.fw - .22, L.b1 + .02, zt + .02), (.55, .55, .13), "plaid_blue", 5)
    m.done(TEX)
    t = Mesh("Bed_Tent", props=dict(kind="tent", label="床帐"))
    xa, xb = L.fw - .045, L.x0 + .035
    ya, yb = L.b0 - .09, L.b1 + .10
    z0, z1, z2 = zt + .07, 2.72, 2.83
    t.box((xa + .01, ya + .01, z1 + .02), (xb - .01, yb - .01, z2), "navy", .012)
    t.sheet(lambda u, v: (xa + .012 + .006 * math.sin(u * 20) * v, ya + (yb - ya) * u, z2 - .015 - (.12 + .012 * math.sin(u * 7)) * v), 30, 3, "navy", .006)
    # 前面纱帘
    ph = 1.3
    t.sheet(lambda u, v: (xa + .010 * math.sin(u * 70 + 2 * math.sin(v * 3)) * (.35 + .65 * v) * (1 if not .28 < u < .52 else .15) - .03 * math.sin(v * math.pi) * .4, ya + (yb - ya) * (1 - u) * 1.0, z1 - (z1 - z0 - .10) * v), 120, 10, "tent_gauze", .004, (1.9, .9))
    t.sheet(lambda u, v: (xa - s * .018 - s * .004 * v, ya + (yb - ya) * (1 - u), z0 + .17 + .012 * math.sin(u * 11) - .23 * v), 40, 5, "navy", .006)
    for y in (ya, yb):
        t.sheet(lambda u, v, y=y: (xa + (xb - xa) * u, y + .012 * math.sin(u * 30) * v, z1 + .03 - (z1 + .03 - z0) * v), 40, 6, "grey_cloth", .005)
    # 白色包边
    e, zc = xa + .026, z0 + .02
    for q in ([(xa + .016, ya, z1 - .015), (xa + .016, yb, z1 - .015)],
              [(xa + .014, ya, z1), (e, ya - .005, z0 + .22), (e, ya - .02, z0 + .10), (e, ya - .07, zc + .02), (e, ya - .16, zc), (e, yb + .16, zc), (e, yb + .07, zc + .02), (e, yb + .02, z0 + .10), (e, yb + .005, z0 + .22), (xa + .014, yb, z1)],
              [(xa + .014, yb + .07, z1), (xa + .024, yb + .075, z0 + .24)]):
        t.tube(q, .005, "white", 6)
    t.box((xa + .012, ya - .30, z2 - .075), (xa + .017, ya - .20, z2 - .02), "paper", 0)
    t.done(TEX)
    # 里侧上铺：深色被子
    m = Mesh("Bedding_Left_Loft")
    mattress(m, L, s, L.b1, L.b2, zt - .04, "bucket_blue", .06)
    cloth_heap(m, ((L.fw + L.x0) / 2, L.b1 - .75, zt + .02), (.75, 1.1, .17), "navy", 8)
    cloth_heap(m, ((L.fw + L.x0) / 2 - .05, L.b2 + .42, zt + .02), (.6, .5, .16), "book_red", 12)
    m.done(TEX)
    # 下铺：木板 + 被褥（照片 2 右侧较暗处）
    m = Mesh("Bedding_Left_Lower")
    mattress(m, L, s, L.b0, L.b1 + .55, lt - .015, "grey_cloth", .07)
    cloth_heap(m, ((L.fw + L.x0) / 2 - .02, L.b0 - .55, lt + .05), (.75, .85, .22), "navy", 21)
    with m.under(at(L.x0 + .32, L.b0 - .20, lt + .17) @ rot("X", 28)):
        m.pillow((.52, .34, .13), "cream_cloth", noise=.05, seed=2)
    m.done(TEX)
    # 床下
    suitcase("Suitcase_Left", L.fw - .24, L.b1 + .42, 90, .62, .25, .40)
    m = Mesh("Boxes_Left")
    m.box((L.fw - .10, L.b0 - .14, 0), (L.fw - .42, L.b0 - .50, .28), "cardboard", .004)
    m.box((L.fw - .14, L.b0 - .55, 0), (L.fw - .48, L.b0 - .92, .22), "cardboard", .004)
    m.box((L.fw - .16, L.b0 - .20, .28), (L.fw - .36, L.b0 - .42, .36), "dark_grey", .01)
    m.done(TEX)


def right_row(L):
    b = L.D["bed"]
    zt, lt = b["upper_rail_top"], b["lower_rail_top"]
    s, f, w = 1, L.fe, L.x1
    m = Mesh("Bedding_Right_Upper")
    mattress(m, L, s, L.b0, L.b1, zt - .04, "plaid_blue", .10)
    cloth_heap(m, ((f + w) / 2, L.b0 - .75, zt + .04), (.7, .9, .2), "cream_cloth", 31)
    m.box((w - .32, L.b0 - .12, zt + .05), (w - .08, L.b0 - .45, zt + .30), "offwhite", .01)
    m.done(TEX)

    top = lt - .015 + .08
    m = Mesh("Bedding_Right_Lower")
    mattress(m, L, s, L.b0, L.b1, lt - .015, "sheet_teal", .08)
    m.done(TEX)

    # 折叠躺椅 + 粉色长枕
    m = Mesh("Lounge_Chair")
    cx = f + .42
    with m.under(at(cx, L.b0 - .36, top + .02) @ rot("Z", -24) @ rot("X", 66)):
        for i in range(4):
            with m.under(at(0, .10 + i * .165, 0)):
                m.pillow((.54, .19, .11), "grey_cloth", 10, 5, .05, i)
        for sx in (-1, 1):
            m.box((sx * .285 - .012, .20, -.03), (sx * .285 + .012, .62, .02), "black", .006)
    m.done(TEX)
    m = Mesh("Pillow_Pink", (cx - .06, L.b0 - .48, top + .25))
    with m.under(at(cx - .09, L.b0 - .46, top + .27) @ rot("Z", -26) @ rot("X", 64)):
        m.pillow((.34, .58, .11), "pink", 14, 7, .07, 4)
        with m.under(at(0, -.17, .046) @ rot("X", 4)):
            m.pillow((.24, .13, .03), "cream_cloth", 10, 3, .02, 6)
    m.done(TEX)

    # 毛绒玩偶：普通小熊，不还原原来的角色
    m = Mesh("Plush", (w - .16, L.b0 - .36, top))
    x, y = w - .16, L.b0 - .40
    ball = lambda c, r, mat, n=16, sz=1: m.lathe([(r * math.sin(a), -r * sz * math.cos(a)) for a in [i * math.pi / 10 for i in range(11)]], mat, n, c)
    ball((x, y, top + .075), .058, "navy", 16, 1.15)
    ball((x, y, top + .19), .075, "offwhite", 20)
    for sx in (-1, 1):
        ball((x, y + sx * .052, top + .25), .024, "offwhite", 12)
        ball((x - .05, y + sx * .045, top + .03), .026, "navy", 12)
        ball((x - .035, y + sx * .062, top + .10), .020, "offwhite", 12)
        ball((x - .069, y + sx * .026, top + .20), .007, "black", 8)
    m.done(TEX)

    # 格子毯
    m = Mesh("Blanket")
    cloth_heap(m, (f + .46, L.b0 - .98, top - .01), (.62, .62, .20), "plaid_blanket", 41, 34)
    m.done(TEX)

    # 床上小桌、笔记本、鼠标
    dy = L.b0 - 1.20
    m = Mesh("Lap_Desk", (f + .42, dy, top), dict(kind="table", label="小桌"))
    with m.under(at(f + .42, dy, top + .23) @ rot("Z", -4)):
        m.prism([(p[1], p[0]) for p in rrect(.40, .64, .05, 5)][::-1], .016, "light_wood", .003)
        m.box((-.30, -.17, .016), (.30, .17, .019), "mousepad", 0)
        for sx in (-1, 1):
            m.tube([(sx * .27, -.16, 0), (sx * .28, -.17, -.20), (sx * .28, -.15, -.225), (sx * .28, .15, -.225), (sx * .28, .17, -.20), (sx * .27, .16, 0)], .008, "white", 8)
    m.done(TEX)
    base = at(f + .42, dy, top + .23) @ rot("Z", -4)
    m = Mesh("Laptop", (f + .53, dy, top + .25), dict(kind="laptop", label="笔记本电脑"))
    with m.under(base @ at(.12, .0, .020) @ rot("Z", 0)):
        # 使用者坐在窗侧，屏幕朝窗
        m.box((-.18, -.13, 0), (.18, .13, .018), "black", .004)
        m.add([(.155, .035, .0186), (-.155, .035, .0186), (-.155, -.10, .0186), (.155, -.10, .0186)], [(0, 1, 2, 3)], "kb_dark", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        with m.under(at(0, -.13, .018) @ rot("X", 18)):
            m.box((-.18, -.007, 0), (.18, 0, .235), "black", .003)
            m.add([(.17, .0012, .012), (-.17, .0012, .012), (-.17, .0012, .226), (.17, .0012, .226)], [(0, 1, 2, 3)], "screen", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)
    m = Mesh("Mouse", (f + .22, dy, top + .25))
    with m.under(base @ at(-.17, .02, .020)):
        with m.under(at(0, 0, .010)):
            m.pillow((.062, .118, .042), "white", 12, 3, 0, 0)
        m.box((-.12, -.12, 0), (-.03, -.05, .016), "black", .003)
    m.done(TEX)

    # 床尾的黑色羽绒服/被子，搭到地上
    m = Mesh("Black_Quilt")
    cloth_heap(m, (f + .40, L.b1 + .30, top - .01), (.80, .62, .30), "black_cloth", 51, 34)
    m.sheet(lambda u, v: (f + .06 - .09 * math.sin(v * 1.6) - .02 * math.sin(u * 14 + v * 4), L.b1 + .08 + .50 * u + .03 * math.sin(v * 6), top + .10 - .62 * v + .02 * math.sin(u * 9)), 26, 22, "black_cloth", .02)
    m.done(TEX)

    # 条纹浴巾、挂着的短裤和口罩
    z = L.D["bed"]["upper_rail_bottom"]
    m = Mesh("Towel_Striped", (f + .02, L.b1 + .82, z), dict(kind="towel", label="毛巾"))
    y0 = L.b1 + .62
    drape(m, y0 - .02, y0 + .44, f + .012, .92, z - .03, "stripes", -1, 3, .012, 1.02, (.42, .75))
    drape(m, y0 - .08, y0 + .05, f + .035, .72, z - .05, "stripes", -1, 9, .03, .8, (.2, .9))
    m.tube([(f + .02, y0 + .02, z - .035), (f + .02, y0 + .21, z + .02), (f + .02, y0 + .40, z - .035)], .003, "white", 6)
    for yy in (y0 + .02, y0 + .38):
        m.box((f - .008, yy - .012, z - .075), (f + .03, yy + .012, z - .005), "towel_blue", .003)
    m.done(TEX)
    m = Mesh("Shorts_Khaki")
    x = f + .20
    m.sheet(lambda u, v: (x - .09 + .18 * u, L.b1 + .30 + .03 * math.sin(u * 10 + v * 2), z - .10 - .52 * v), 16, 10, "khaki", .02)
    m.tube([(x - .08, L.b1 + .30, z - .10), (x, L.b1 + .30, z - .03), (x + .08, L.b1 + .30, z - .10)], .003, "white", 6)
    m.done(TEX)

    # 右侧上床下桌：键盘、线、小物
    dz, wd = L.D["loft"]["desk_z"], L.D["loft"]["desk_depth"]
    fx = w - wd
    m = Mesh("Keyboard_Blue", (fx + .18, L.b1 - .36, dz))
    with m.under(at(fx + .17, L.b1 - .36, dz) @ rot("Z", 82)):
        m.box((-.21, -.065, .004), (.21, .065, .028), "white", .004)
        m.add([(-.205, -.06, .0295), (.205, -.06, .0295), (.205, .06, .0295), (-.205, .06, .0295)], [(0, 1, 2, 3)], "kb_blue", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.tube([(fx + .22, L.b1 - .30, dz + .03), (fx + .28, L.b1 - .22, dz + .06), (fx + .34, L.b1 - .32, dz + .05), (fx + .25, L.b1 - .48, dz + .04), (fx + .33, L.b1 - .62, dz + .012), (fx + .42, L.b1 - .7, dz + .006)], .004, "offwhite", 6)
    m.done(TEX)
    m = Mesh("Desk_Items_Right")
    m.box((fx + .22, L.b2 + .22, dz), (fx + .40, L.b2 + .32, dz + .10), "dark_grey", .008)
    m.box((fx + .24, L.b2 + .325, dz + .02), (fx + .38, L.b2 + .33, dz + .08), "white", .001)
    m.box((fx + .24, L.b2 + .52, dz), (fx + .31, L.b2 + .58, dz + .03), "white", .004)
    cloth_heap(m, (w - .13, L.b1 - .95, dz + .001), (.16, .2, .15), "paper", 3, 14)
    m.box((fx + .06, L.b2 + .35, dz), (fx + .30, L.b2 + .75, dz + .004), "paper", 0)
    m.done(TEX)

    # 床与窗墙之间：深灰行李箱，上面杂物
    suitcase("Suitcase_Dark", f - .02, L.b0 + .24, 82, .44, .27, .62, "suitcase")
    m = Mesh("Suitcase_Clutter")
    cloth_heap(m, (f - .04, L.b0 + .26, .615), (.30, .22, .10), "paper", 61, 16)
    m.box((f + .02, L.b0 + .12, .63), (f + .16, L.b0 + .17, .66), "black", .005)
    m.box((f - .06, L.b0 + .30, .68), (f + .04, L.b0 + .36, .72), "gold", .01)
    m.tube([(f - .24, L.b0 + .30, .66), (f - .10, L.b0 + .22, .70), (f + .02, L.b0 + .28, .665), (f - .24, L.b0 + .30, .66)], .003, "bucket_blue", 6)
    m.done(TEX)

    # 床下杂物
    m = Mesh("Underbed_Right")
    m.box((f + .02, L.b0 - .14, 0), (f + .34, L.b0 - .46, .24), "cardboard", .004)
    cloth_heap(m, (f + .10, L.b0 - .28, .22), (.32, .30, .16), "paper", 71, 18)
    with m.under(at(f + .22, L.b0 - .66, 0) @ rot("Z", 18)):
        m.box((-.14, -.11, 0), (.14, .11, .20), "cardboard", .004)
    m.box((f + .05, L.b0 - .62, .245), (f + .02, L.b0 - .30, .25), "paper", 0)
    with m.under(at(f + .02, L.b1 + .42, 0) @ rot("Z", -12)):
        m.box((0, -.15, 0), (.36, .15, .30), "cardboard", .004)
    m.done(TEX)
    m = Mesh("Books")
    z = 0
    for i, (mt, a) in enumerate((("white", 4), ("book_red", -3), ("paper", 7), ("book_red", 0), ("book_yellow", -6), ("dark_grey", 10))):
        with m.under(at(f - .04, L.b0 - .82, z) @ rot("Z", 80 + a)):
            h = (.028, .02, .034, .016, .02, .022)[i]
            m.box((-.12, -.085, 0), (.12, .085, h), mt, .002)
        z += h
    m.done(TEX)

    m = Mesh("Bottles_Bags")
    bottle(m, f - .31, L.b0 - .52, 0, "red", .32, .046, "book_red")
    bottle(m, f - .17, L.b0 - .58, 0, "white", .33, .047, "paper")
    # 棕黑色纸袋
    px, py = f - .36, L.b0 - .33
    m.add([(px - .10, py - .05, 0), (px + .10, py - .05, 0), (px + .10, py + .05, 0), (px - .10, py + .05, 0), (px - .115, py - .045, .24), (px + .115, py - .045, .24), (px + .115, py + .045, .24), (px - .115, py + .045, .24)],
          [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], "brown")
    with m.under(at(f - .13, L.b0 - .40, .01) @ rot("Z", 30)):
        m.box((-.028, -.07, 0), (.028, .07, .02), "white", .004)
    m.done(TEX)

    m = Mesh("Shoes_Grey")
    shoe(m, f - .47, L.b0 - .90, 24, "shoe_grey", "offwhite")
    shoe(m, f - .37, L.b0 - .96, 18, "shoe_grey", "offwhite")
    m.done(TEX)
    m = Mesh("Slippers")
    for x, y, a in ((f - .02, L.b0 - 1.13, 160),):
        with m.under(at(x, y, 0) @ rot("Z", a)):
            o = [(.045 * math.cos(t) * (1.12 if math.sin(t) > 0 else .9), .135 * math.sin(t)) for t in [i * math.pi / 12 for i in range(24)]]
            m.prism(o, .028, "cream_cloth", .004)
            m.sheet(lambda u, v: (.052 * math.cos(math.pi * (1 - u)), -.01 + .10 * v, .02 + .055 * math.sin(math.pi * u) * (1 - .3 * v)), 12, 5, "cream_cloth", .008)
    m.done(TEX)


def middle(L):
    # 照片 2：椅子上的黑色背包和橙白键盘
    from .furniture import chair  # 位置与 furniture.build 中 Chair_2 对应
    cx, cy, a = -.12, -3.0, -62
    m = Mesh("Backpack")
    with m.under(at(cx, cy, .45) @ rot("Z", a)):
        cloth_heap(m, (0, -.07, 0), (.38, .30, .36), "black_cloth", 81, 24)
        m.tube([(-.1, .08, .2), (-.16, .1, .1), (-.14, .06, .02)], .012, "black", 6)
    m.done(TEX)
    m = Mesh("Keyboard_Orange")
    with m.under(at(cx, cy, .452) @ rot("Z", a)):
        m.box((-.17, .10, 0), (.17, .21, .022), "white", .004)
        m.add([(.165, .205, .0235), (-.165, .205, .0235), (-.165, .105, .0235), (.165, .105, .0235)], [(0, 1, 2, 3)], "kb_orange", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)
    m = Mesh("Slippers_Black")
    shoe(m, -.48, L.b1 - .16, 75, "black", "black", True)
    shoe(m, -.50, L.b1 - .04, 62, "black", "black", True)
    m.done(TEX)

    # 左侧桌面
    dz, fx = L.D["loft"]["desk_z"], L.x0 + L.D["loft"]["desk_depth"]
    m = Mesh("Desk_Items_Left")
    bottle(m, L.x0 + .40, L.b1 - 1.12, dz, "red", .30, .042, "book_red")
    m.lathe([(0, 0), (.05, 0), (.085, .06), (.08, .06), (.045, .008), (0, .008)], "white", 24, (L.x0 + .44, L.b1 - 1.30, dz))
    with m.under(at(L.x0 + .42, L.b1 - .55, dz) @ rot("Z", 12)):
        m.box((-.13, -.17, 0), (.13, .17, .035), "red", .008)
    m.done(TEX)
    m = Mesh("Coat_Chair_Left")
    cloth_heap(m, (-.86, -3.95, .46), (.36, .36, .34), "khaki", 91, 20)
    m.done(TEX)
    m = Mesh("Coat_Chair_Right")
    cloth_heap(m, (.95, -3.95, .46), (.34, .34, .32), "black_cloth", 92, 20)
    m.done(TEX)

    # 书架上的书和杂物
    rng = np.random.default_rng(7)
    m = Mesh("Books_Shelves")
    mats = ["book_red", "book_blue", "book_yellow", "paper", "offwhite", "pink", "dark_grey", "green"]
    q = L.D["loft"]
    ya, yb = L.b1 - .03, L.b2 + .06
    cols = [ya + (yb - ya) * c for c in (.0, .27, .5, .73, 1.0)]
    for s, w in ((-1, L.x0), (1, L.x1)):
        for ci, z, n in (((3, q["shelf_boards"][0], 6), (2, q["shelf_boards"][1], 4)) if s > 0 else ((3, q["shelf_boards"][0], 7), (1, q["shelf_boards"][1], 5), (3, q["desk_z"], 6))):
            y = cols[ci] - .03
            for _ in range(n):
                t, h, d = rng.uniform(.014, .034), rng.uniform(.14, .19), rng.uniform(.12, .17)
                m.box((w - s * .03, y, z), (w - s * (.03 + d), y - t, z + h), mats[rng.integers(len(mats))], .002)
                y -= t + .002
    m.done(TEX)


def entry(L):
    # 鞋架（照片 8）
    x0, y0 = L.pw + .015, L.py0 + .03
    m = Mesh("Shoe_Rack")
    c = "black"
    # 靠里一段较高，靠外一段较低
    for ya, yb, zs, w in ((y0, y0 + .62, (.06, .26, .46, .66, .84), .24), (y0 + .64, y0 + 1.20, (.06, .24, .42, .58), .23)):
        for z in zs:
            for i in range(5):
                x = x0 + .012 + i * (w - .024) / 4
                m.cyl((x, ya, z), (x, yb, z), .006, c, 6)
            for y in (ya, yb):
                m.box((x0, y - .008, z - .008), (x0 + w, y + .008, z + .008), c, .002)
        for y in (ya, yb):
            for x in (x0 + .01, x0 + w - .01):
                m.cyl((x, y, 0), (x, y, zs[-1] + .02), .010, c, 8)
        if zs[-1] > .7:
            m.box((x0 - .003, ya - .012, zs[-1] + .008), (x0 + w + .01, yb + .012, zs[-1] + .028), c, .008)
        for y in (ya, yb):
            for z, z2 in zip(zs[:-1], zs[1:]):
                mid = (x0 + w / 2, y, (z + z2) / 2)
                for sx in (-1, 1):
                    m.tube([(x0 + w / 2 + sx * .06, y, z), (mid[0] + sx * .025, y, mid[2]), (x0 + w / 2 + sx * .06, y, z2)], .007, c, 6)
    ye = y0 + 1.20
    m.tube([(x0 + .01, ye, .58), (x0 + .015, ye, .66), (x0 + .06, ye, .68), (x0 + .17, ye, .68), (x0 + .215, ye, .66), (x0 + .22, ye, .58)], .010, c, 8)
    m.done(TEX)
    collide(x0, y0 - .02, x0 + .24, ye + .02, 0, .9)
    m = Mesh("Shoes_Rack")
    row = [(.66, .15, "white"), (.66, .40, "white"), (.46, .16, "white"), (.46, .42, "white"), (.26, .15, "black"), (.26, .42, "white"), (.06, .3, "dark_grey")]
    for z, dy, mt in row:
        for k in (0, 1):
            shoe(m, x0 + .115, y0 + dy + k * .095 - .02, -90, mt, "offwhite", z=z + .008, s=.86)
    row = [(.42, .82, "white"), (.42, 1.02, "white"), (.24, .84, "offwhite"), (.24, 1.05, "offwhite"), (.06, .85, "black"), (.06, 1.05, "black")]
    for z, dy, mt in row:
        for k in (0, 1):
            shoe(m, x0 + .11, y0 + dy + k * .09 - .03, -90, mt, "offwhite" if mt != "black" else "black", z=z + .008, s=.86)
    m.done(TEX)

    # 厕所门口的黑色地垫
    m = Mesh("Door_Mat")
    with m.under(at(L.pw + .24, L.bdoor0 + .24, 0)):
        m.prism(rrect(.42, .60, .04, 5), .012, "black", .003)
    m.done(TEX)

    # 大门边开放格里的日用品
    c, y0, y1 = L.D["cabinets"], L.py0 + .03, L.py0 + .012 + L.D["cabinets"]["open_shelf"]
    x = L.pc + .06
    sh = c["shelves"]
    m = Mesh("Shelf_Items")
    m.box((x + .02, y0 + .04, sh[1]), (x + .22, y1 - .05, sh[1] + .36), "dark_grey", .03)
    m.box((x + .012, y0 + .08, sh[1] + .06), (x + .02, y1 - .09, sh[1] + .22), "black", .01)
    for i in range(3):
        m.box((x + .01, y0 + .05, sh[2] + i * .068), (x + .2, y0 + .25, sh[2] + .064 + i * .068), ("bucket_blue", "bristle", "white")[i], .006)
        m.box((x + .006, y0 + .06, sh[2] + .006 + i * .068), (x + .01, y0 + .24, sh[2] + .054 + i * .068), "offwhite", .002)
    for i, (dy, mt, h) in enumerate(((.06, "white", .24), (.15, "book_blue", .20), (.24, "white", .22))):
        m.lathe([(0, 0), (.036, 0), (.038, .02), (.036, h * .75), (.015, h * .85), (.015, h), (0, h)], mt, 16, (x + .05, y0 + dy, sh[3]))
    m.box((x + .02, y0 + .10, sh[3] + .205), (x + .2, y0 + .32, sh[3] + .31), "book_blue", .02)
    m.box((x + .03, y0 + .03, sh[0]), (x + .3, y0 + .28, sh[0] + .16), "offwhite", .01)
    m.done(TEX)


def build(L, tex):
    global TEX
    TEX = tex
    left_row(L)
    right_row(L)
    middle(L)
    entry(L)
