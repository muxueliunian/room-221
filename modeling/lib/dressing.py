"""把 assets/ 里的单件素材摆进房间：床品、衣物、电脑、鞋、箱子、书。只管位置，造型在各素材文件里。"""
import math
import numpy as np
from assets import chair as chair_, shoes, soft, stuff, tech, tent
from .geom import Mesh, at, rot, rrect, spline


def left_row(L):
    b = L.D["bed"]
    zt, lt = b["upper_rail_top"], b["lower_rail_top"]
    x0, x1 = L.x0 + .03, L.fw - .058
    # 上铺：蓝格床单 + 床帐，床单一角从梯子处搭出来（照片 3）
    m = Mesh("Bedding_Left_Upper")
    soft.mattress(m, x0, x1, L.b0 - .06, L.b1 + .07, zt - .04, .10, "plaid_blue", 1)
    box = lambda a, c, z: ("box", (min(a[0], c[0]), min(a[1], c[1]), z - .3), (max(a[0], c[0]), max(a[1], c[1]), z))
    bed = [box((L.x0, L.b2), (L.fw - .065, L.b0), zt + .055), box((L.fw - .06, L.b2), (L.fw, L.b0), zt)]
    soft.blanket(m, "plaid_corner", (L.fw - .22, L.b1 + .14, zt + .07), (1.1, 1.0), (.62, .60), bed, "plaid_blue", 5, h=.020, waves=(1.8, 1.6), th=.008, bend=.35, hold=lambda a, b: a < -.42)
    m.done()
    tent.tent(L)
    # 里侧上铺：深色被子、酒红毛衣
    m = Mesh("Bedding_Left_Loft")
    soft.mattress(m, x0, x1, L.b1 - .06, L.b2 + .07, zt - .04, .06, "grey_cloth", 2)
    bed2 = [box((L.x0, L.b2), (L.fw - .065, L.b1), zt + .018), ("box", (L.fw - .06, L.b2, zt - .1), (L.fw, L.b1, b["guard_top"]))]
    soft.duvet(m, "loft_duvet", at((x0 + x1) / 2, L.b1 - .82, zt + .06), (1.35, 1.7), bed2, "duvet", seed=8, squeeze=(.58, .62))
    soft.blanket(m, "loft_throw", ((x0 + x1) / 2 - .06, L.b2 + .48, zt + .05), (1.15, 1.0), (.62, .56), bed2, "sweater", 12, h=.021, waves=(2.1, 1.7), th=.011, bend=.45, hold=lambda a, b: abs(a) < .05 and abs(b) < .05)
    m.done()
    # 下铺
    m = Mesh("Bedding_Left_Lower")
    soft.mattress(m, x0, x1, L.b0 - .06, L.b1 + .52, lt - .015, .07, "grey_cloth", 3)
    low = [box((L.x0, L.b1), (L.fw - .055, L.b0), lt + .055), box((L.fw - .05, L.b1), (L.fw, L.b0), lt)]
    soft.duvet(m, "lower_duvet", at((x0 + x1) / 2, L.b0 - .92, lt + .09), (1.4, 1.65), low, "duvet", seed=21, squeeze=(.56, .60))
    soft.pillow(m, "", at((x0 + x1) / 2, L.b0 - .25, lt + .115) @ rot("Z", 4) @ rot("X", 9), .50, .33, seed=2)
    m.done()
    # 床下
    stuff.suitcase("Suitcase_Left", L.fw - .24, L.b1 + .42, 90, .62, .25, .46)
    m = Mesh("Boxes_Left")
    stuff.carton(m, at(L.fw - .27, L.b0 - .32, 0) @ rot("Z", 92), .36, .31, .27, seed=1)
    stuff.carton(m, at(L.fw - .31, L.b0 - .75, 0) @ rot("Z", 86), .37, .33, .22, seed=2)
    stuff.carton(m, at(L.fw - .26, L.b0 - .31, .275) @ rot("Z", 78), .22, .16, .09, seed=3)
    m.done()


def lounge(m, M):
    """床上折叠椅：灰色软靠背 + 黑色扶手架"""
    with m.under(M):
        soft.lounge_back(m, at(0, .40, 0))
        for s in (-1, 1):
            x = s * .300
            m.tube(spline([(x, .02, -.035), (x, .30, -.040), (x, .62, -.038), (x, .70, -.030)], 4), .0105, "black", 10)
            m.box((x - .013, .22, -.030), (x + .013, .60, .030), "rubber", .008)
            for y in (.10, .24):
                with m.under(at(x, y, -.030) @ rot("Y", 90)):
                    m.lathe([(0, -.016), (.030, -.016), (.034, -.010), (.034, .010), (.030, .016), (0, .016)], "dark_grey", 28)
                    m.cyl((0, 0, .015), (0, 0, .019), .010, "bolt", 6)


def power_bank(m, M, mat="black"):
    with m.under(M):
        m.prism(rrect(.072, .108, .010, 5), .024, mat, .004, True)
        m.box((-.012, -.0545, .009), (.012, -.0535, .015), "gasket", 0)
        for k in range(4):
            m.cyl((.018 + k * .006, .040, .0236), (.018 + k * .006, .040, .0243), .0013, "led_blue" if k < 2 else "grey_leg", 8)


def right_row(L):
    b = L.D["bed"]
    zt, lt = b["upper_rail_top"], b["lower_rail_top"]
    f, w = L.fe, L.x1
    top = lt - .015 + .08
    m = Mesh("Bedding_Right_Lower")
    soft.mattress(m, f + .055, w - .03, L.b0 - .06, L.b1 + .07, lt - .015, .08, "sheet_teal", 4, 1.3)
    soft.sheet_edge(m, f + .012, -1, L.b0 - .10, L.b1 + .10, top + .001, lambda u: .045 + .13 * u ** 1.4, "sheet_teal", 6)
    m.done()

    m = Mesh("Lounge_Chair")
    lounge(m, at(f + .44, L.b0 - .33, top + .035) @ rot("Z", -40) @ rot("X", 64))
    m.done()
    m = Mesh("Pillow_Pink", (f + .36, L.b0 - .48, top + .25), dict(kind="pillow", label="抱枕"))
    soft.pink_cushion(m, at(f + .34, L.b0 - .455, top + .315) @ rot("Z", -42) @ rot("X", 61))
    m.done()
    m = Mesh("Plush", (w - .16, L.b0 - .42, top), dict(kind="plush", label="玩偶"))
    stuff.bear(m, at(w - .15, L.b0 - .43, top) @ rot("Z", -68))
    m.done()

    bed = [("box", (f + .02, L.b1, top - .3), (w, L.b0, top + .002))]
    m = Mesh("Blanket", props=dict(kind="blanket", label="毯子"))
    soft.blanket(m, "plaid_blanket", (f + .48, L.b0 - .98, top), (1.45, 1.35), (.78, .80), bed, "plaid_blanket", 41, waves=(2.0, 1.7))
    m.done()

    # 床上小桌、笔记本、鼠标
    dy = L.b0 - 1.20
    T = at(f + .42, dy, top + .004) @ rot("Z", -4)
    m = Mesh("Lap_Desk", (f + .42, dy, top), dict(kind="table", label="小桌"))
    stuff.fold_table(m, T)
    m.done()
    m = Mesh("Laptop", (f + .53, dy, top + .27), dict(kind="laptop", label="笔记本电脑"))
    tech.laptop(m, T @ at(.100, -.015, .2722) @ rot("Z", 183), 108)
    m.done()
    m = Mesh("Mouse", (f + .22, dy, top + .27))
    tech.mouse(m, T @ at(-.185, .045, .2720) @ rot("Z", 170))
    power_bank(m, T @ at(-.215, -.105, .2720) @ rot("Z", 78))
    m.done()
    m = Mesh("Cables_Bed")
    tech.cable(m, [(f + .35, dy + .085, top + .281), (f + .33, dy + .16, top + .279), (f + .30, dy + .215, top + .262), (f + .24, dy + .24, top + .12), (f + .02, dy + .30, top + .03), (f - .025, dy + .36, top - .05), (f - .02, dy + .40, .30), (f + .10, dy + .46, .02)], .0024, "black")
    tech.cable(m, [(f + .06, L.b0 - .55, .01), (f - .03, L.b0 - .60, .30), (f - .025, L.b0 - .62, top - .02), (f + .05, L.b0 - .66, top + .012), (f + .14, L.b0 - .72, top + .01), (f + .20, L.b0 - .80, top + .02)], .0026, "black")
    m.done()

    # 床尾的黑色羽绒服，搭到地上（照片 1、9）
    m = Mesh("Black_Jacket")
    edge = [("box", (f - .010, L.b1, top - .3), (w, L.b0, top + .016)),
            ("box", (f - .8, L.b2, -.3), (w, L.b0, 0)), ("box", (f, L.b1 - .3, 0), (f + .062, L.b1 + .062, 1.6)), ("box", (f - .005, L.b1, lt - .08), (f + .05, L.b0, lt + .012))]
    soft.garment(m, "bed_jacket", at(f + .12, L.b1 + .32, top + .23) @ rot("Z", 98) @ rot("Y", 10), edge, "jacket", scale=1.28, fold_fn=soft.flat_throw, frames=64, p=.5, trim="jacket_trim")
    m.done()

    # 条纹浴巾、短裤、口罩：都夹在上铺边梁下
    z = b["upper_rail_bottom"]
    m = Mesh("Towel_Striped", (f + .02, L.b1 + .82, z), dict(kind="towel", label="毛巾"))
    ys, tw, pins = L.b1 + 1.04, .52, (.06, .52, .94)
    soft.towel_hang(m, "towel_stripes", at(f + .004, ys, z - .060) @ rot("Z", -90) @ at(-(.70 - tw) / 2, 0, 0), .70, .74, "stripes", pins, gather=tw / .70, pleats=2.0, bend=.45, th=.0085, frames=34)
    for i, q in enumerate(pins):
        soft.clip(m, at(f + .004, ys - tw * q, z - .055) @ rot("Z", 90), ("towel_blue", "white", "white")[i])
    soft.hanger(m, at(f + .062, ys - tw * .5, z - .055) @ rot("Z", 90), .36, "alu")
    m.done()
    m = Mesh("Shorts_Khaki")
    x = f + .22
    soft.shorts(m, "shorts_khaki", at(x, L.b1 + .30, z - .15) @ rot("Z", 8))
    soft.hanger(m, at(x, L.b1 + .30, z - .055) @ rot("Z", 8), .40, "alu")
    for s in (-1, 1):
        soft.clip(m, at(x + s * .115, L.b1 + .30 + s * .016, z - .147) @ rot("Z", 8), "grey_leg")
    m.done()
    m = Mesh("Mask")
    mx, my = f + .52, L.b1 + .34
    m.sheet(lambda u, v: (mx + (u - .5) * .165, my + .016 * math.sin(v * math.pi) + .010 * math.sin(u * 3.1) + .004 * math.sin(v * 25), z - .10 - .095 * v - .02 * (u - .5) ** 2), 16, 14, "paper", .0016)
    for s in (-1, 1):
        m.tube(spline([(mx + s * .080, my, z - .105), (mx + s * .055, my - .004, z - .060), (mx + s * .010, my - .002, z - .028), (mx + s * .004, my, z - .020)], 4), .0014, "white", 5)
    soft.clip(m, at(mx, my, z - .012) @ rot("Z", 90), "towel_blue")
    m.done()

    # 右侧上床下桌
    dz, wd = L.D["loft"]["desk_z"], L.D["loft"]["desk_depth"]
    fx = w - wd
    m = Mesh("Keyboard_Blue", (fx + .15, L.b1 - .36, dz), dict(kind="keyboard", label="键盘"))
    tech.keyboard(m, at(fx + .145, L.b1 - .37, dz) @ rot("Z", -97), tech.FULL, "white", tech.BLUE_WHITE)
    tech.cable(m, [(fx + .215, L.b1 - .30, dz + .016), (fx + .27, L.b1 - .27, dz + .03), (fx + .34, L.b1 - .33, dz + .05), (fx + .30, L.b1 - .46, dz + .042), (fx + .22, L.b1 - .44, dz + .045), (fx + .21, L.b1 - .34, dz + .044), (fx + .30, L.b1 - .30, dz + .030), (fx + .38, L.b1 - .42, dz + .006), (fx + .36, L.b1 - .60, dz + .004), (fx + .34, L.b1 - .74, dz + .004)], .0030, "offwhite")
    m.done()
    m = Mesh("Desk_Items_Right")
    clock(m, at(fx + .31, L.b2 + .27, dz) @ rot("Z", 176))
    papers(m, at(fx + .20, L.b2 + .58, dz) @ rot("Z", 74), 4, 3)
    papers(m, at(fx + .24, L.b2 + .86, dz) @ rot("Z", 100), 2, 8)
    soft.plastic_bag(m, "desk_bag", at(w - .15, L.b1 - 1.02, dz) @ rot("Z", 80), [("box", (fx, L.b2, dz - .2), (w - .01, L.b1, dz))], w=.22, h=.24)
    m.done()

    # 床与窗墙之间：深灰行李箱，上面杂物
    stuff.suitcase("Suitcase_Dark", f + .02, L.b0 + .235, 84, .44, .27, .64)
    m = Mesh("Suitcase_Clutter")
    sx, sy, sz = f + .02, L.b0 + .235, .64
    soft.plastic_bag(m, "case_bag", at(sx - .02, sy + .05, sz) @ rot("Z", 20) @ rot("X", 60), [("box", (sx - .125, sy - .21, sz - .3), (sx + .125, sy + .21, sz))], w=.26, h=.28)
    with m.under(at(sx - .06, sy - .13, sz + .004) @ rot("Z", 12)):      # 眼镜盒
        m.prism(rrect(.062, .150, .018, 5), .036, "black", .012, True)
        m.molding([(p[0], p[1], .019) for p in rrect(.0625, .1505, .018, 5)], [(0, -.0006), (.0008, 0), (0, .0006)], "gasket")
    m.tube(spline([(sx - .10, sy + .02, sz + .10), (sx - .20, sy + .06, sz + .085), (sx - .24, sy + .16, sz + .080), (sx - .12, sy + .20, sz + .09), (sx + .0, sy + .12, sz + .11)], 5, True), .0018, "bucket_blue", 6)
    m.done()

    # 床下（照片 1）
    m = Mesh("Underbed_Right")
    stuff.carton(m, at(f + .19, L.b0 - .30, 0) @ rot("Z", 96), .36, .30, .24, open_=True, seed=5)
    solid = [("box", (f - .6, L.b2, -.3), (w, L.b0 + .5, 0)), ("box", (f + .04, L.b0 - .47, 0), (f + .34, L.b0 - .13, .24))]
    soft.plastic_bag(m, "print_bag", at(f + .15, L.b0 - .30, .25) @ rot("Z", 70), solid, w=.34, h=.34, print_="red", p=1.4)
    stuff.carton(m, at(f + .25, L.b0 - .68, 0) @ rot("Z", 16), .28, .22, .20, open_=True, seed=8)
    with m.under(at(f + .10, L.b0 - .92, .125) @ rot("Z", 104) @ rot("X", 14)):      # 斜搭着的纸板，画的是抽象线条
        m.box((-.15, -.11, 0), (.15, .11, .004), "cardboard", .001)
        for k, (mt, r) in enumerate((("book_yellow", .05), ("book_red", .036), ("gasket", .044))):
            m.tube(spline([((-.05 + k * .05) + r * math.cos(a) * (1 + .3 * math.sin(a * 3)), -.01 + r * math.sin(a) * 1.2, .0046) for a in np.linspace(0, 5.6, 9)], 4), .0022, mt, 5)
    with m.under(at(f + .17, L.b0 - .90, 0) @ rot("Z", 8)):
        stuff.carton(m, at(0, 0, 0), .20, .15, .11, seed=9)
    soft.plastic_bag(m, "small_bag", at(f + .04, L.b0 - 1.13, .0) @ rot("Z", 120), solid, w=.22, h=.24, print_="book_yellow")
    with m.under(at(f + .19, L.b1 + .50, 0) @ rot("Z", -12)):
        stuff.carton(m, at(0, 0, 0), .36, .30, .30, seed=6)
    m.done()

    m = Mesh("Books", props=dict(kind="books", label="书"))
    rng = np.random.default_rng(12)
    z = 0
    for i, (mt, a, t) in enumerate((("book_white", 4, .028), ("book_red", -3, .020), ("book_white", 7, .032), ("book_red", 0, .016), ("book_yellow", -6, .020), ("dark_grey", 11, .022))):
        stuff.book(m, at(f - .055 + rng.uniform(-.006, .006), L.b0 - .84, z) @ rot("Z", 176 + a), .165, .235, t, mt, rng)
        z += t + .0004
    m.done()

    m = Mesh("Bottles_Bags")
    stuff.bottle(m, f - .31, L.b0 - .52, 0, "red", "label_red", .32, .046)
    stuff.bottle(m, f - .165, L.b0 - .60, 0, "white", "label_white", .33, .047, True)
    stuff.paper_bag(m, at(f - .345, L.b0 - .30, 0) @ rot("Z", 12), .22, .10, .25)
    stuff.remote(m, at(f - .19, L.b0 - .42, .0) @ rot("Z", 38))
    m.done()

    m = Mesh("Shoes_Grey", props=dict(kind="shoes", label="鞋"))
    shoes.pair(m, f - .42, L.b0 - .95, 168, .100, skew=-6, **shoes.RUN_G)
    m.done()
    m = Mesh("Slippers", props=dict(kind="shoes", label="拖鞋"))
    shoes.slide(m, at(f - .05, L.b0 - 1.14, 0) @ rot("Z", 146))
    m.done()


def clock(m, M):
    """桌上的小台钟/收音机：斜面屏、旋钮、网孔"""
    with m.under(M):
        m.prism(rrect(.17, .075, .010, 4), .092, "dark_grey", .004, True)
        m.box((-.070, -.0385, .038), (.070, -.0365, .082), "alu", .001)
        m.box((-.066, -.0390, .042), (.066, -.0382, .078), "dark_glass", 0)
        for i, x in enumerate((-.044, -.020, .012, .036)):       # 数码段，不组成真实时间
            for a, b in (((-.006, .008), (.006, .010)), ((-.006, -.001), (.006, .001)), ((-.006, -.010), (.006, -.008))):
                m.box((x + a[0], -.0394, .060 + a[1]), (x + b[0], -.0390, .060 + b[1]), "led_blue", 0)
        for i in range(12):
            for j in range(3):
                m.cyl((-.060 + i * .0065, -.0376, .012 + j * .0065), (-.060 + i * .0065, -.0384, .012 + j * .0065), .0018, "gasket", 6)
        for x in (.038, .060):
            m.cyl((x, -.037, .021), (x, -.045, .021), .0085, "alu", 20)


def papers(m, M, n, seed):
    rng = np.random.default_rng(seed)
    with m.under(M):
        for k in range(n):
            a, dx, dy, c = rng.uniform(-14, 14), rng.uniform(-.03, .03), rng.uniform(-.03, .03), rng.uniform(.002, .010)
            with m.under(at(dx, dy, .0012 + k * .0016) @ rot("Z", a)):
                m.sheet(lambda u, v: ((u - .5) * .210, (v - .5) * .297, c * max(0, abs(u - .5) * 2 - .6) * 2 * (1 if u > .5 else .3) + .001 * math.sin(v * 8)), 10, 8, "paper", .0005)
        for i in range(9):          # 一段段灰线代替文字
            m.box((-.08 + dx, .10 - i * .022 + dy, .0024 + n * .0016), (.02 + dx + rng.uniform(0, .06), .102 - i * .022 + dy, .0026 + n * .0016), "grey_leg", 0)


CHAIRS = (("Chair_1", .12, -.74, -100), ("Chair_2", -.12, -3.0, -62), ("Chair_3", .93, -3.95, -80), ("Chair_4", -.80, -3.95, 95))


def middle(L):
    S = {}
    for n, x, y, a in CHAIRS:       # 位置来自照片 1、2、6、9
        m = Mesh(n, (x, y, 0), dict(kind="chair", label="椅子"))
        V, F = chair_.chair(m, x, y, a, n)
        m.done()
        S[n] = ("mesh", np.round(soft.apply(at(x, y, 0) @ rot("Z", a), V), 3), F)
    ground = ("box", (-2, -6, -.3), (2, 0, 0))

    # 照片 2：椅子上的黑背包和橙白键盘
    _, cx, cy, a = CHAIRS[1]
    m = Mesh("Backpack", (cx, cy, .45), dict(kind="bag", label="背包"))
    stuff.backpack(m, at(cx, cy, .452) @ rot("Z", a) @ at(0, -.055, 0) @ rot("X", 9) @ at(0, 0, .004) @ rot("Z", 180))
    m.done()
    m = Mesh("Keyboard_Orange", (cx, cy, .45), dict(kind="keyboard", label="键盘"))
    tech.keyboard(m, at(cx, cy, .446) @ rot("Z", a) @ at(0, .150, 0) @ rot("Z", 183), tech.S75, "white", tech.ORANGE)
    m.done()
    m = Mesh("Slippers_Black", props=dict(kind="shoes", label="拖鞋"))
    for k, (x, y, r) in enumerate(((-.49, L.b1 - .17, 74), (-.50, L.b1 - .04, 61))):
        shoes.slide(m, at(x, y, 0) @ rot("Z", r), "shoe_black", "rubber", False)
    m.done()

    # 左侧桌面
    dz = L.D["loft"]["desk_z"]
    m = Mesh("Desk_Items_Left")
    stuff.bottle(m, L.x0 + .40, L.b1 - 1.12, dz, "red", "label_red", .30, .043)
    m.lathe([(0, .004), (.030, .004), (.032, 0), (.036, 0), (.038, .006), (.066, .030), (.083, .062), (.0845, .064), (.083, .066), (.080, .062), (.062, .032), (.036, .011), (0, .010)], "ceramic", 44, (L.x0 + .44, L.b1 - 1.30, dz))
    with m.under(at(L.x0 + .42, L.b1 - .55, dz) @ rot("Z", 102)):          # 红色文件夹
        m.box((-.16, -.12, 0), (.16, .12, .0022), "red", .0008)
        with m.under(at(0, .12, .002) @ rot("X", 4) @ at(0, -.24, 0)):
            m.box((-.16, 0, .010), (.16, .24, .0122), "red", .0008)
        m.box((-.150, -.112, .0024), (.150, .112, .0100), "page", .001)
        m.cyl((-.16, .12, .006), (.16, .12, .006), .0062, "red", 12)
    papers(m, at(L.x0 + .40, L.b1 - 1.62, dz) @ rot("Z", 84), 3, 5)
    m.done()
    m = Mesh("Hoodie_Chair", props=dict(kind="clothes", label="外套"))
    x, y, a = CHAIRS[3][1:]
    soft.garment(m, "chair_hoodie", at(x, y, .468) @ rot("Z", a + 12) @ at(.01, .02, 0), [S["Chair_4"], ground], "hoodie", frames=52, scale=.80, hold=lambda u, v: abs(u) < .07 and -.25 < v < .05, fold_fn=soft.crumple_b)
    m.done()
    m = Mesh("Jacket_Chair", props=dict(kind="clothes", label="外套"))
    x, y, a = CHAIRS[2][1:]
    soft.garment(m, "chair_jacket", at(x, y, .86) @ rot("Z", a + 180) @ at(0, .03, 0) @ rot("X", -58), [S["Chair_3"], ground], "jacket", trim="jacket_trim", frames=58, fold_fn=soft.flat_throw, p=.5)
    m.done()

    # 书架上的书
    rng = np.random.default_rng(7)
    q = L.D["loft"]
    ya, yb = L.b1 - .03, L.b2 + .06
    cols = [ya + (yb - ya) * c for c in (.0, .27, .5, .73, 1.0)]
    off = (0, -.02, .015, 0)
    b0, b1 = q["shelf_boards"]
    m = Mesh("Books_Shelves", props=dict(kind="books", label="书"))
    for s, w in ((-1, L.x0), (1, L.x1)):
        for ci, bz, n in (((3, b0, 6), (2, b1, 4)) if s > 0 else ((3, b0, 7), (1, b1, 5), (3, None, 6))):
            z = (bz + off[ci]) if bz else q["desk_z"]
            stuff.book_row(m, w - s * (q["shelf_depth"] - .045), cols[ci] - .012, z + .0005, s, n, rng)
    m.done()


def entry(L):
    stuff.shoe_rack(L)
    stuff.broom_set(L)
    # 开放格里的东西（照片 8）
    c = L.D["cabinets"]
    sh = c["shelves"]
    x, y0 = L.pc + .02, L.py0 + .012 + .018
    m = Mesh("Shelf_Items")
    # 灰色工具箱：提手、搭扣、压筋
    with m.under(at(x + .13, y0 + .175, sh[1])):
        m.prism(rrect(.20, .27, .016, 4), .150, "dark_grey", .004, True)
        with m.under(at(0, 0, .152)):
            m.prism(rrect(.206, .276, .018, 4), .058, "dark_grey", .008, True)
        for s in (-1, 1):
            m.box((-.112, s * .075 - .016, .128), (-.101, s * .075 + .016, .176), "alu", .002)
        m.tube(spline([(0, -.062, .208), (0, -.060, .232), (0, -.044, .242), (0, .044, .242), (0, .060, .232), (0, .062, .208)], 4), .0080, "rubber", 10)
        for k in range(4):
            m.box((-.1035, -.105 + k * .07 - .012, .02), (-.0995, -.105 + k * .07 + .012, .118), "dark_grey", .0015)
    # 叠着的保鲜盒：半透明盒身 + 橙色盖
    z = sh[2]
    for i in range(3):
        with m.under(at(x + .09, y0 + .13, z + i * .066) @ rot("Z", (3, -4, 2)[i])):
            m.prism(rrect(.13, .17, .020, 5), .052, "frosted", .003, True)
            with m.under(at(0, 0, .050)):
                m.prism(rrect(.140, .180, .024, 5), .013, "keycap_orange" if i != 1 else "offwhite", .003, True)
    # 洗衣液、抽纸
    for dy, mt, h in ((.055, "white", .235), (.150, "book_blue", .200), (.245, "white", .225)):
        detergent(m, at(x + .055, y0 + dy, sh[3]) @ rot("Z", 90), mt, h)
    tissue(m, at(x + .085, y0 + .175, sh[3] + .236) @ rot("Z", 88))
    stuff.carton(m, at(x + .14, y0 + .16, sh[0] + .018) @ rot("Z", 90), .24, .22, .13, tape=False, seed=4)
    m.done()
    # 厕所门口的深灰地垫
    m = Mesh("Door_Mat", props=dict(kind="mat", label="地垫"))
    with m.under(at(L.pw + .27, L.py0 + 1.64, 0) @ rot("Z", 91)):
        m.prism(rrect(.60, .40, .030, 5), .0055, "rubber", .001, True)
        with m.under(at(0, 0, .005)):
            m.prism(rrect(.565, .365, .018, 5), .0045, "mat_pile", .0015, True)
    m.done()


def detergent(m, M, mat, h):
    """扁瓶：收肩、把手凹口、旋盖、标签。局部正面朝 -y"""
    with m.under(M):
        k = [(0, .94), (.006, 1.0), (.55, 1.0), (.66, .96), (.76, .72), (.82, .42), (.86, .34)]
        o = rrect(.088, .056, .022, 5)
        n = len(o)
        V = [(p[0] * s, p[1] * s, h * z) for z, s in k for p in o]
        m.add(V, [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(k) - 1) for i in range(n)], mat, True)
        m.lathe([(.0165, h * .85), (.0175, h * .86), (.0175, h * .98), (.0150, h), (0, h)], "book_blue" if mat != "book_blue" else "white", 28)
        for i in range(22):
            a = i * 2 * math.pi / 22
            m.cyl((.0175 * math.cos(a), .0175 * math.sin(a), h * .87), (.0175 * math.cos(a), .0175 * math.sin(a), h * .97), .0008, "white", 4)
        c = "book_blue" if mat != "book_blue" else "white"
        m.sheet(lambda u, v: ((u - .5) * .066, -.0286, h * (.12 + .40 * v)), 2, 2, c, .0006)
        m.sheet(lambda u, v: ((u - .5) * .040, -.0292, h * (.36 + .06 * v)), 2, 1, "paper", .0005)


def tissue(m, M):
    """塑封抽纸包：两头捏褶"""
    with m.under(M):
        def fn(u, v):
            a, b = 2 * u - 1, v * 2 * math.pi
            k = (1 - abs(a) ** 6) ** .5
            r = .050 * (1 + .03 * math.sin(b * 9 + a * 5) * abs(a) ** 2)
            return a * .118, r * 1.25 * math.copysign(abs(math.cos(b)) ** .6, math.cos(b)) * k, .042 + .042 * math.copysign(abs(math.sin(b)) ** .6, math.sin(b)) * k
        m.sheet(fn, 26, 40, "book_blue", .0008)
        for s in (-1, 1):
            m.sheet(lambda u, v, s=s: (s * (.112 + .022 * u), (v - .5) * .110 * (1 + .1 * u), .042 + .004 * math.sin(v * 40)), 3, 30, "book_blue", .0008)
        m.sheet(lambda u, v: ((u - .5) * .10, (v - .5) * .05, .0850), 3, 3, "paper", .0008)


def build(L):
    left_row(L)
    right_row(L)
    middle(L)
    entry(L)
