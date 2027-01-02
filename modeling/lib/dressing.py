"""把 assets/ 里的单件素材摆进房间：床品、衣物、电脑、鞋、箱子、书。只管位置，造型在各素材文件里。"""
import math
import numpy as np
from assets import chair as chair_, daily, shoes, soft, stuff, tech, tent
from .geom import Mesh, at, collide, rot, rrect, spline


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
    lower_left(L, x0, x1, box)


def lower_left(L, x0, x1, box):
    """左下铺（2026-12-31 照片）：蓝格床单上铺竹凉席，近端堆着衣服；床边斜压着棉被收纳袋和行李箱"""
    lt = L.D["bed"]["lower_rail_top"]
    m = Mesh("Bedding_Left_Lower")
    soft.mattress(m, x0, x1, L.b0 - .06, L.b1 + .07, lt - .015, .055, "plaid_blue", 3, .8)
    top = lt + .040
    soft.sheet_edge(m, L.fw - .010, 1, L.b0 - .12, L.b1 + .09, top + .002, lambda u: .035 + .045 * math.sin(u * 7 + 1) ** 2 + .05 * u ** 3, "plaid_blue", 9, .10)
    low = [box((L.x0, L.b1), (L.fw - .055, L.b0), top + .002), box((L.fw - .05, L.b1), (L.fw, L.b0), lt), ("box", (L.x0, L.b1, lt), (L.fw, L.b1 + .045, .80))]
    # 近端床单被扯出来，堆在床沿
    soft.blanket(m, "sheet_bunch", ((x0 + x1) / 2 + .16, L.b1 + .125, top + .02), (.98, .44), (.56, .13), low, "plaid_blue", 15, h=.020, waves=(3.2, 1.4), th=.006, bend=.25)
    m.done()

    m = Mesh("Bamboo_Mat", ((x0 + x1) / 2, L.b1 + .85, top), dict(kind="mat", label="竹凉席"))
    ma, mb = L.b0 - .40, L.b1 + .20
    daily.bamboo_mat(m, L.fw - .885, L.fw - .035, ma, mb, top + .009)
    m.done()
    flat = [box((L.x0, mb), (L.fw - .02, ma), top + .018), box((L.x0, L.b1), (L.fw, L.b0), lt)]
    m = Mesh("Clothes_Left_Lower", props=dict(kind="clothes", label="衣服"))
    soft.garment(m, "mat_coat", at(L.fw - .37, L.b1 + .60, top + .022) @ rot("Z", 62), flat, "charcoal", scale=.80, fold_fn=daily.dropped, p=0, bend=.08, frames=36, h=.0125, gap=.005, sd=.003, friction=80, self_fr=60, wrinkle=daily.LIGHT)
    daily.folded_cloth(m, at(L.fw - .275, L.b1 + .272, top + .018) @ rot("Z", 84))
    P = [(L.fw - .36, L.b1 + .345, top + .042), (L.fw - .33, L.b1 + .30, top + .046), (L.fw - .305, L.b1 + .265, top + .047), (L.fw - .32, L.b1 + .225, top + .044), (L.fw - .29, L.b1 + .20, top + .026)]
    m.tube(spline(P, 5), .0022, "webbing", 5)
    m.done()
    # 远端：红塑料袋、深色包
    m = Mesh("Bags_Left_Lower")
    far = [box((L.x0, ma), (L.fw, L.b0), top + .003)]
    soft.plastic_bag(m, "red_bag", at(L.fw - .43, L.b0 - .22, top + .005) @ rot("Z", 12), far, "bag_red", .40, .32, .5, film=True)
    with m.under(at(L.fw - .17, L.b0 - .30, top + .100) @ rot("Z", 20) @ rot("X", -84)):
        daily.pack(m, at(0, 0, -.20), straps=False, teeth=False)
    m.done()

    # 床边：平放的深灰行李箱，轮子朝外；上面一只扁提箱；斜压着收纳袋
    cx, cy = L.fw + .235, L.b1 + .82
    stuff.suitcase("Suitcase_Left", cx, cy, 0, .45, .285, .66, lay=True, ribs=9)
    m = Mesh("Case_Flat")
    with m.under(at(cx + .045, cy - .145, .294) @ rot("Z", 2)):
        m.prism(rrect(.33, .33, .022, 5), .026, "suitcase", .006, True)
        for i in range(11):
            m.tube([(-.125 + i * .025, -.140, .0262), (-.125 + i * .025, .140, .0262)], .0036, "suitcase", 6)
        m.tube([(p[0], p[1], .013) for p in rrect(.332, .332, .022, 5)], .0024, "zipper", 5, closed=True)
        m.box((.128, -.150, .024), (.146, -.118, .028), "dark_grey", .001)
    wire = [(.02, -.06, 0), (.09, -.03, .004), (.13, -.08, .002), (.08, -.12, .004), (.02, -.10, .002), (.06, -.05, .006), (.12, -.06, .003), (.10, -.13, .002)]
    m.tube(spline([(cx + .045 + p[0], cy - .16 + p[1], .326 + p[2]) for p in wire], 6, True), .0021, "mint", 5)
    m.done()
    m = Mesh("Quilt_Bag", (cx, cy, .45), dict(kind="bag", label="棉被收纳袋"))
    # 两只叠着：远的一只平躺，近的一只压在它上面，朝过道歪下来
    daily.quilt_bag(m, at(L.fw + .175, L.b1 + 1.10, .452) @ rot("Y", 7) @ rot("Z", 86), .52, .46, .24, 6, False)
    daily.quilt_bag(m, at(L.fw + .215, L.b1 + .735, .500) @ rot("Y", 17) @ rot("X", 10) @ rot("Z", 97), .54, .47, .25, 11)
    m.done()
    # 床下、梯脚
    m = Mesh("Storage_Tote", (L.fw - .33, L.b1 + .27, 0), dict(kind="box", label="收纳箱"))
    daily.storage_tote(m, at(L.fw - .34, L.b1 + .27, 0) @ rot("Z", 4))
    m.done()
    m = Mesh("Boxes_Left")
    stuff.carton(m, at(L.fw - .37, L.b0 - .32, 0) @ rot("Z", 92), .36, .31, .27, seed=1)
    stuff.carton(m, at(L.fw - .41, L.b0 - .75, 0) @ rot("Z", 86), .37, .33, .22, seed=2)
    m.done()
    m = Mesh("Bottle_Flat", (L.fw + .09, L.b1 + .135, 0), dict(kind="bottle", label="空瓶子"))      # 踩瘪的蓝色空瓶
    daily.flat_bottle(m, at(L.fw + .085, L.b1 + .135, 0) @ rot("Z", -8))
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
    # 枕头、花被、格子毯子（2026-12-31 照片）
    bed = [("box", (f + .02, L.b1, top - .3), (w, L.b0, top + .002)), ("box", (w - .004, L.b1, top - .3), (w + .3, L.b0, top + 1.0))]
    m = Mesh("Pillow_Pink", (f + .29, L.b0 - .44, top + .150), dict(kind="pillow", label="粉格枕头"))
    soft.pillow(m, "", at(f + .29, L.b0 - .44, top + .150) @ rot("Z", -74) @ rot("X", 58), .50, .40, "check_pink", 4, 5)
    m.done()
    m = Mesh("Pillow_Yellow", (f + .20, L.b0 - .58, top + .135), dict(kind="pillow", label="黄格小枕头"))
    soft.pillow(m, "", at(f + .20, L.b0 - .58, top + .135) @ rot("Z", -68) @ rot("X", 50), .38, .32, "check_yellow", 3, 9)
    m.done()
    m = Mesh("Quilt_Floral", props=dict(kind="blanket", label="花被"))
    soft.duvet(m, "floral_quilt", at(f + .33, L.b0 - 1.20, top + .02), (1.10, 1.40), bed, "floral_peach", (2.3, 2.5), 44, (.60, .74), 3.0, 60)
    m.done()
    m = Mesh("Blanket", props=dict(kind="blanket", label="毯子"))
    soft.blanket(m, "plaid_blanket", (f + .60, L.b0 - 1.24, top + .16), (1.45, 1.55), (.40, .74), bed, "plaid_blanket", 41, waves=(1.7, 2.1), th=.016, bend=.7, h=.024)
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
    right_desk(L, fx, dz)
    window_side(L, f, w)


def right_desk(L, fx, dz):
    """右桌（2026-12-31 照片）：支架上的笔记本背对过道、成团的线、滑下桌沿的桌垫、几只水瓶、侧放的显示器"""
    y0 = L.b1 - .27
    m = Mesh("Laptop_Stand", (fx + .34, y0, dz), dict(kind="laptop", label="笔记本电脑"))
    T = at(fx + .34, y0, dz) @ rot("Z", 176)
    daily.laptop_stand(m, T)
    tech.laptop(m, T @ at(0, 0, .167) @ rot("X", 3), 104, "screen", "dark_grey")
    m.done()
    m = Mesh("Cables_Right")
    z = dz + .004
    tech.cable(m, [(fx + .17, y0 - .06, dz + .172), (fx + .10, y0 - .02, dz + .12), (fx + .09, y0 - .06, z + .02), (fx + .16, y0 - .16, z), (fx + .30, y0 - .20, z), (fx + .42, y0 - .13, z), (fx + .55, y0 - .20, z), (fx + .58, y0 - .40, z)], .0026, "black")
    for k, (cx, cy, r) in enumerate(((.28, -.17, .070), (.43, -.15, .060))):          # 盘着的线，中间扎一道
        P = [(fx + cx + r * (1 + .10 * math.sin(i * .9 + k)) * math.cos(i * .52), y0 + cy + r * .62 * (1 + .12 * math.sin(i * 1.3)) * math.sin(i * .52), z + .0022 * (i / 6) + .004 * math.sin(i * .7) ** 2) for i in range(48)]
        m.tube(spline(P, 2), .0027, "black", 6)
        m.box((fx + cx + r - .010, y0 + cy - .012, dz), (fx + cx + r + .008, y0 + cy + .012, dz + .024), "webbing", .003)
    with m.under(at(fx + .47, y0 - .10, dz) @ rot("Z", 14)):                          # 电源适配器
        m.prism(rrect(.148, .068, .010, 4), .026, "black", .004, True)
        m.box((-.030, -.020, .0258), (.034, .018, .0262), "paper", 0)
    tech.cable(m, [(fx + .10, y0 - .12, z), (fx + .05, y0 - .06, z + .01), (fx + .02, y0 - .02, z + .004), (fx - .012, y0 - .01, dz - .06), (fx - .010, y0 + .02, dz - .26), (fx + .03, y0 + .06, dz - .42), (fx + .10, y0 + .03, .02)], .0026, "black")
    m.done()
    m = Mesh("Desk_Mat", (fx, y0 - .34, dz), dict(kind="mat", label="桌垫"))
    daily.desk_mat(m, L, fx + .30, y0 - .12, y0 - .52, dz)
    m.done()
    m = Mesh("Water_White", (fx + .075, L.b1 - .09, dz), dict(kind="bottle", label="空水瓶"))
    daily.water_bottle(m, at(fx + .075, L.b1 - .09, dz), "white", None, .20)
    m.done()
    m = Mesh("Jar_Clear", (fx + .155, L.b1 - .085, dz), dict(kind="bottle", label="塑料罐"))
    # 直筒塑料罐，罐身一道深红箍
    m.lathe([(0, .002), (.036, .002), (.039, .006), (.039, .150), (.0365, .156)], "water_bottle", 32, (fx + .155, L.b1 - .085, dz))
    m.lathe([(.0400, .110), (.0400, .124)], "sweater", 32, (fx + .155, L.b1 - .085, dz))
    m.lathe([(.0385, .150), (.0395, .152), (.0395, .163), (.037, .165), (0, .165)], "alu", 32, (fx + .155, L.b1 - .085, dz))
    m.done()
    m = Mesh("Water_Blue", (fx + .165, y0 - .72, dz), dict(kind="bottle", label="矿泉水"))
    daily.water_bottle(m, at(fx + .165, y0 - .72, dz) @ rot("Z", -30))
    m.done()
    m = Mesh("Desk_Items_Right")
    papers(m, at(fx + .10, L.b1 - .13, dz) @ rot("Z", 74), 2, 3)
    soft.plastic_bag(m, "desk_bag", at(fx + .27, L.b1 - .10, dz) @ rot("Z", 80), [("box", (fx, L.b2, dz - .2), (L.x1 - .01, L.b1, dz))], w=.20, h=.20)
    papers(m, at(fx + .24, L.b2 + .42, dz) @ rot("Z", 100), 3, 8)
    m.done()
    m = Mesh("Desk_Clock", (fx + .50, L.b2 + .40, dz), dict(kind="clock", label="小台钟"))
    clock(m, at(fx + .50, L.b2 + .40, dz) @ rot("Z", 200))
    m.done()
    m = Mesh("Monitor_Right", (fx + .33, y0 - .70, dz), dict(kind="monitor", label="显示器"))
    tech.monitor(m, at(fx + .335, y0 - .74, dz) @ rot("Z", -84), "screen")
    m.done()


def window_side(L, f, w):
    """阳台门右前（2026-12-31 照片）：靠窗墙两只行李箱，前面纸箱、黑盒、白腿小桌、运动鞋"""
    sx = f - .345
    stuff.suitcase("Suitcase_Silver", sx, L.b0 + .315, 90, .42, .265, .615, "suitcase_silver", 15, True, side=5)
    stuff.suitcase("Suitcase_Dark", sx + .315, L.b0 + .315, 88, .43, .27, .635, "suitcase_plum", 8)
    m = Mesh("Suitcase_Clutter")
    px, py, pz = sx + .315, L.b0 + .30, .660
    soft.plastic_bag(m, "case_bag", at(px + .02, py + .02, pz) @ rot("Z", 20) @ rot("X", 60), [("box", (px - .135, py - .21, pz - .3), (px + .135, py + .21, pz))], w=.26, h=.28)
    soft.hanger(m, at(px - .06, py - .13, pz + .030) @ rot("Z", 8) @ rot("X", 74), .38, "alu")
    m.done()

    m = Mesh("Box_Black", (f - .54, L.b0 - .69, 0), dict(kind="box", label="包装盒"))
    daily.tall_box(m, at(f - .54, L.b0 - .69, 0) @ rot("Z", -2))
    m.done()
    collide(f - .612, L.b0 - .845, f - .468, L.b0 - .535, 0, .42, tag="Box_Black")
    tx, ty = f - .10, L.b0 - .625
    m = Mesh("Table_White", (tx, ty, 0), dict(kind="table", label="小桌"))
    stuff.fold_table(m, at(tx, ty, 0) @ rot("Z", 1), "offwhite", False)
    m.done()
    collide(tx - .30, ty - .20, tx + .30, ty + .20, 0, .4)
    m = Mesh("Table_Items")
    z = .2685
    daily.hard_case(m, at(tx - .215, ty - .125, z) @ rot("Z", 5))
    daily.lying_roll(m, at(tx + .035, ty - .075, z + .049) @ rot("Z", -6))
    daily.wire_heap(m, (tx - .03, ty + .05, z), .115, 9, 12, z=.035)
    m.lathe([(0, .001), (.033, .001), (.035, .004), (.035, .085), (.0355, .088), (.0355, .104), (.033, .106), (0, .106)], "book_yellow", 28, (tx + .215, ty + .07, z))
    m.sheet(lambda u, v: (tx + .10 + (u - .5) * .30, ty - .06 + (v - .5) * .26, z + .0014 + .0016 * math.sin(u * 9 + v * 4)), 12, 10, "bag_film", .0008)
    m.done()
    m = Mesh("Carton_Open", (f - .29, L.b0 - .245, 0), dict(kind="box", label="纸箱"))
    stuff.carton(m, at(f - .29, L.b0 - .245, 0) @ rot("Z", 3), .33, .25, .315, open_=True, seed=5)
    m.done()
    collide(f - .46, L.b0 - .38, f - .12, L.b0 - .115, 0, .33, tag="Carton_Open")
    # 床下
    m = Mesh("Underbed_Right")
    stuff.carton(m, at(f + .42, L.b0 - .34, 0) @ rot("Z", 96), .36, .30, .24, open_=True, seed=8)
    solid = [("box", (f - .6, L.b2, -.3), (w, L.b0 + .5, 0)), ("box", (f + .27, L.b0 - .52, 0), (f + .57, L.b0 - .16, .24))]
    soft.plastic_bag(m, "print_bag", at(f + .40, L.b0 - .34, .25) @ rot("Z", 70), solid, w=.30, h=.30, print_="red", p=1.4)
    stuff.carton(m, at(f + .22, L.b1 + .50, 0) @ rot("Z", -12), .36, .30, .30, seed=6)
    m.done()
    for sd, n in ((-1, "L"), (1, "R")):
        M = shoes.one(f - .20, L.b0 - .93, 118, sd, .108, skew=9)
        m = Mesh("Shoe_White_" + n, tuple(M.translation), dict(kind="shoes", label="运动鞋"))
        shoes.shoe(m, M, **shoes.CHUNKY)
        m.done()


def soft_bag(m, M):
    """黑色软布包：瘪着挂在扶手下面，两条提带"""
    P, F, uv, nt = soft.inflate(soft.rrect_pts(.31, .35, .014), .0135, .125, .09, (), wrinkle=.0020, freq=11, seed=33, lump=.8)
    k = .5 - uv[:, 1] / .35
    P[:, 2] = P[:, 2] * (.22 + 1.0 * k) + .007 * np.sin(uv[:, 0] * 19 + 1.6 * np.sin(uv[:, 1] * 8))
    P = soft.crease(P, F, uv, .0055, .105, 21, (1, 2.4), .12, .65)
    P = soft.crease(P, F, uv, .0022, .042, 22, (1.3, 1), .16, .45)
    P = soft.apply(M @ rot("X", 90), P)
    soft.put(m, P, F, uv, nt, "cloth_black")
    m.tube([tuple(p) for p in P[:soft.edge_count(F, nt)]], .0020, "webbing", 5, closed=True)
    for y in (.150, .145):                               # 袋口折边的明线
        for sl in (slice(0, nt), slice(nt, None)):
            soft.seam(m, soft.trace(soft.line((-.148, y), (.148, y), 24), uv, P, F, sl, .001), .0010, "cloth_black", 4)
    for s in (-1, 1):
        Q = [tuple(M @ __import__("mathutils").Vector(q)) for q in spline([(-.075, s * .012, .150), (-.085, s * .016, .205), (-.095, .05 + s * .010, .330), (-.040, .055 + s * .010, .350), (.000, .05 + s * .010, .330), (.060, s * .016, .205), (.075, s * .012, .150)], 5)]
        daily.strap(m, Q, M.to_3x3().col[1], .022, .0035)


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
    """散放的几张 A4：打印资料和手写笔记，角微微翘起，中间有一道对折过的痕"""
    rng = np.random.default_rng(seed)
    with m.under(M):
        for k in range(n):
            a, dx, dy = rng.uniform(-14, 14), rng.uniform(-.03, .03), rng.uniform(-.03, .03)
            sx, sy, c, f = rng.choice((-1, 1)), rng.choice((-1, 1)), rng.uniform(.006, .016), rng.uniform(.0008, .0022)

            def at_(u, v):
                x, y = (u - .5) * 2, (v - .5) * 2
                corner = max(0, (x * sx + y * sy) / 2 - .42) / .58                      # 翘起的一角
                side = max(0, abs(x) - .7) / .3
                return ((u - .5) * .210, (v - .5) * .297, c * corner ** 2 + .0012 * side ** 2 + f * math.exp(-abs(y) / .16) + .0003 * math.sin(x * 5 + y * 3))
            with m.under(at(dx, dy, .0008 + k * .0021) @ rot("Z", a)):
                m.sheet(at_, 14, 20, "print_a" if (k + seed) % 2 else "print_b", .00025)


# 名字、位置、朝向（局部 +y 是坐着时的前方），来自 2026-12-31 照片
CHAIRS = (("Chair_1", -.47, -.42, -4), ("Chair_2", -.60, -3.24, 60), ("Chair_3", .87, -2.87, -37), ("Chair_4", .92, -4.02, -80))
OFFICE = (("Office_Chair_1", -.70, -3.86, 24, 30), ("Office_Chair_2", .93, -3.40, -127, 8))


def middle(L):
    S = {}
    for n, x, y, a in CHAIRS:
        m = Mesh(n, (x, y, 0), dict(kind="chair", label="椅子"))
        V, F = chair_.chair(m, x, y, a, n)
        m.done()
        S[n] = ("mesh", np.round(soft.apply(at(x, y, 0) @ rot("Z", a), V), 3), F)
    for n, x, y, a, t in OFFICE:
        m = Mesh(n, (x, y, 0), dict(kind="chair", label="办公椅"))
        S[n] = daily.office_chair(m, x, y, a, True, t, n)
        m.done()
    ground = ("box", (-2, -6, -.3), (2, 0, 0))
    dz = L.D["loft"]["desk_z"]
    desk_l = ("box", (L.x0, L.b2, dz - .12), (L.x0 + L.D["loft"]["desk_depth"], L.b1 - .03, dz))
    desk_r = ("box", (L.x1 - L.D["loft"]["desk_depth"], L.b2, dz - .12), (L.x1, L.b1 - .03, dz))

    # 阳台门左前：椅背朝房间，搭着一条黑长裤，裤腰朝下垂在外面；椅子腿后面是橄榄绿的布袋
    x, y, a = CHAIRS[0][1:]
    m = Mesh("Pants_Chair", props=dict(kind="clothes", label="长裤"))

    def over(W):
        """从椅背外面往上，翻过上沿，再垂到座面上；跟着椅背的弧度弯"""
        q, x_, t = np.clip(-W[:, 1], -.02, 2), -W[:, 0], W[:, 2]
        x_ = x_ - np.sign(x_) * .062 * np.clip((q - .24) / .10, 0, 1)        # 两条裤腿并拢
        x_ = x_ + .022
        st, turn, at_ = .001, np.zeros(1400), .405
        for deg, r_, run in ((180, .036, .245), (-84, .045, 1)):
            n = max(1, int(abs(math.radians(deg)) * r_ / st))
            turn[int(at_ / st):int(at_ / st) + n] = math.radians(deg) / n
            at_ += n * st + run
        h = np.cumsum(turn)
        s0 = np.arange(1400) * st
        py, pz = np.cumsum(np.sin(h)) * st, np.cumsum(np.cos(h)) * st
        g = np.interp(q, s0, h)
        bow = .190 * (1 - np.sqrt(np.clip(1 - (np.clip(np.abs(x_), 0, .215) / .223) ** 2, 0, 1)))
        t = t + .006 * np.sin(x_ * 29 + q * 6) * np.clip(q * 3, 0, 1)
        out = np.column_stack([x_ * .96, -.292 + np.interp(q, s0, py) - np.cos(g) * t + bow, .328 + np.interp(q, s0, pz) + np.sin(g) * t])
        return out

    daily.pants(m, "chair_pants", at(x, y, 0) @ rot("Z", a), [S["Chair_1"], ground], "cloth_black", over, 1.20, 54, hold=lambda u, v: -.48 < v < -.42 and abs(u) < .14, gap=.006, wrinkle=((.0075, .12, (1, 5.5), .34, .75),), calm=5)
    m.done()
    m = Mesh("Tote_Olive", (x, y, .3), dict(kind="bag", label="布袋"))
    daily.tote(m, at(x + .03, y - .150, .235) @ rot("Z", 4) @ rot("X", 90) @ rot("X", -3))
    m.done()

    # 左排：蓝椅上可乐瓶和扁盒，办公椅背搭外套，雨伞挂在扶手上
    x, y, a = CHAIRS[1][1:]
    T = at(x, y, .452) @ rot("Z", a)
    m = Mesh("Cola", tuple((T @ at(.135, .045, -.004)).translation), dict(kind="bottle", label="可乐瓶"))
    with m.under(T):
        stuff.bottle(m, .135, .045, -.004, "red", "label_red", .235, .0335, liquid="cola", level=.20)
    m.done()
    m = Mesh("Flat_Box", tuple((T @ at(-.055, .02, 0)).translation), dict(kind="box", label="扁盒子"))
    with m.under(T):
        with m.under(at(-.055, .02, .000) @ rot("Z", 8)):
            m.prism(rrect(.235, .170, .012, 4), .026, "black", .003, True)
            with m.under(at(.012, -.006, .0262) @ rot("Z", 5)):
                m.prism(rrect(.225, .160, .010, 4), .014, "carton_black", .002, True)
    m.done()
    x, y, a = OFFICE[0][1:4]
    def hung(W):                                       # 两袖往背后收，帽子耷拉下来
        W = soft.bend_over(W, (.25, 0), (-.05, -1), 172, .030)
        W = soft.bend_over(W, (-.25, 0), (-.05, 1), 168, .034)
        W = soft.bend_over(W, (0, .40), (1, 0), -150, .035)
        W[:, 0] *= .86
        W[:, 2] += .016 * np.sin(W[:, 0] * 24 + W[:, 1] * 5)
        return W

    # 靠背是镂空的，布料会穿进去，碰撞时用一块平板代替
    c = [(sx * .27, yy, z) for z in (.35, 1.02) for yy in (-.375, -.20) for sx in (-1, 1)]
    plate = ("mesh", np.round(soft.apply(at(x, y, 0) @ rot("Z", a), np.array(c)), 3), [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)])
    m = Mesh("Coat_Office", props=dict(kind="clothes", label="外套"))
    soft.garment(m, "office_coat", at(x, y, 0) @ rot("Z", a) @ at(.02, -.425, .520) @ rot("X", 90), [plate, ground], "jacket", trim="jacket_trim", frames=48, p=.10, scale=.96, h=.0155, gap=.012, sd=.004, wrinkle=daily.COTTON, fold_fn=hung, hold=lambda u, v: .30 < v < .37 and abs(u) < .16)
    m.done()
    m = Mesh("Tote_Black", (x, y, .5), dict(kind="bag", label="布袋"))
    with m.under(at(x, y, 0) @ rot("Z", a)):
        T = at(.355, -.030, .360) @ rot("Z", 82)
        soft_bag(m, T)
    m.done()
    m = Mesh("Umbrella", (x + .30, y + .12, .55), dict(kind="umbrella", label="雨伞"))
    V3 = __import__("mathutils").Vector                # 插在黑布袋边上，伞柄朝右上方翘着
    d = V3((.52, -.26, .82)).normalized()
    daily.umbrella(m, at(*(V3((-.140, -3.758, .590)) - d * .402)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ rot("Z", 40))
    m.done()

    # 右排：办公椅背上挂双肩包，后面蓝椅放塑料袋和纸袋，近处蓝椅放另一只包
    x, y, a = OFFICE[1][1:4]
    m = Mesh("Backpack_Hung", (x, y, .8), dict(kind="bag", label="双肩包"))
    B = at(x, y, 0) @ rot("Z", a)
    K = at(.475, -3.17, .300) @ rot("Z", 12) @ rot("Y", 3)          # 前袋朝过道和镜头
    daily.pack(m, K, .60, .162, .090, straps=False, teeth=False, slump=True)
    collide(.28, -3.32, .66, -3.02, 0, 1.0, tag="Office_Chair_2")
    V3 = __import__("mathutils").Vector
    for s_ in (-1, 1):                                   # 肩带挂到靠背上沿
        a0, a1 = K @ V3((s_ * .050 + .045, .03, .50)), K @ V3((s_ * .048 + .045, .05, .61))
        P = spline([tuple(a0), tuple(a1)] + [tuple(B @ V3(q)) for q in ((-.050 + s_ * .040, -.345, 1.000), (-.030 + s_ * .040, -.315, 1.058), (-.022 + s_ * .042, -.262, 1.064), (-.015 + s_ * .045, -.245, 1.000), (-.010 + s_ * .050, -.250, .900))], 5)
        G = daily.pad_strap(m, P, B.to_3x3().col[0], .056, .012)
        if s_ > 0:                                       # 其中一条镶白边
            daily.strap(m, G[1] + (G[1] - G[4]) * .06, B.to_3x3().col[0], .010, .0140, "white")
    m.done()
    x, y, a = CHAIRS[2][1:]
    seat = ("box", (x - .19, y - .19, .20), (x + .19, y + .19, .450))
    m = Mesh("Seat_Bags_Right", props=dict(label="袋子"))
    soft.plastic_bag(m, "green_bag", at(x - .03, y - .02, .455) @ rot("Z", a + 30), [seat], "bag_green", .38, .48, 4.0, film=True)
    with m.under(at(x + .105, y + .06, .452) @ rot("Z", a - 18) @ rot("X", 6)):
        stuff.paper_bag(m, at(0, 0, 0), .20, .11, .25, "cardboard", "brown")
    m.done()
    x, y, a = CHAIRS[3][1:]
    m = Mesh("Backpack", (x, y, .45), dict(kind="bag", label="双肩包"))
    daily.pack(m, at(x - .02, y + .01, .458) @ rot("Z", 222) @ rot("X", 9), .47, .165, .088, seed=7)       # 立在椅面上，肩带朝外
    m.done()
    # 灰绿长裤：搭在右桌沿上
    m = Mesh("Pants_Desk", props=dict(kind="clothes", label="长裤"))
    fx = L.x1 - L.D["loft"]["desk_depth"]

    def fold(W):
        """左右对折，裤腰留在桌面，过桌沿垂下，裤脚往里折回来压在裤腰底下"""
        W = soft.bend_over(W, (0, 0), (0, -1), 176, .012)
        s0, step = np.linspace(0, 1.0, 1001), .001
        turn = np.zeros(1001)
        at_ = .100
        for deg, r, run in ((-84, .050, .250), (-172, .014, .245), (76, .020, 1)):
            n = max(1, int(abs(math.radians(deg)) * r / step))
            i = int(at_ / step)
            turn[i:i + n] = math.radians(deg) / n
            at_ += n * step + run
        h = np.cumsum(turn)
        py, pz = np.cumsum(-np.cos(h)) * step, np.cumsum(np.sin(h)) * step
        x, q, t = W[:, 0].copy(), np.clip(-W[:, 1], 0, 1), W[:, 2].copy()
        a = np.interp(q, s0, h)
        k = np.clip((q - .10) / .10, 0, 1)
        t = t + (.013 * np.sin(x * 27 + q * 11) + .008 * np.sin(q * 27 + x * 7)) * k * (q < .47)
        W[:, 0] = x * (1 - .16 * k) + .020 * np.sin(q * 7) * k
        W[:, 1] = np.interp(q, s0, py) + np.sin(a) * t + np.maximum(W[:, 1], 0)
        W[:, 2] = np.interp(q, s0, pz) + np.cos(a) * t
        return W

    daily.pants(m, "desk_pants", at(fx + .112, L.b1 - .91, dz + .046) @ rot("Z", -84), [desk_r, ground], "pants_grey", fold, .92, hold=lambda u, v: (v > -.06 and abs(u) < .13) or v < -.82)
    m.done()

    # 过道：米白拖鞋、纸巾、碎屑
    for n, x_, y_, a_ in (("Slipper_1", .255, -2.215, -68), ("Slipper_2", .155, -2.455, -97)):
        m = Mesh(n, (x_, y_, 0), dict(kind="shoes", label="拖鞋"))
        shoes.slide(m, at(x_, y_, 0) @ rot("Z", a_), "eva_crackle", "eva_crackle", False)
        m.done()
    m = Mesh("Tissue_Ball", (.445, -2.045, 0), dict(kind="paper", label="纸团"))
    daily.tissue_ball(m, at(.445, -2.045, 0) @ rot("Z", 38), 3, .070)
    m.done()
    m = Mesh("Floor_Bits")
    m.tube(spline([(-.262, -2.42, .004), (-.240, -2.405, .010), (-.226, -2.420, .006), (-.208, -2.412, .004)], 4), .0030, "brown", 5)
    daily.crumbs(m, [(-.42, -2.42, .22, 16), (.05, -1.9, .55, 14), (.1, -3.1, .55, 16), (-.05, -3.9, .45, 12), (.15, -1.0, .35, 8), (-.45, -1.2, .25, 6)])
    m.done()

    # 左桌：皮包、套着塑料袋的红碗、小方盒、桌垫一角
    lx = L.x0
    m = Mesh("Sling_Bag", (lx + .36, L.b1 - .22, dz), dict(kind="bag", label="斜挎包"))
    fx = lx + L.D["loft"]["desk_depth"]
    tail = [(fx - .150, L.b1 - .125, dz + .070), (fx - .085, L.b1 - .085, dz + .046), (fx - .040, L.b1 - .045, dz + .016), (fx - .022, L.b1 - .012, dz - .030), (fx - .018, L.b1 - .004, dz - .110), (fx - .030, L.b1 + .000, dz - .200), (fx - .062, L.b1 + .002, dz - .232), (fx - .092, L.b1 + .000, dz - .190), (fx - .100, L.b1 - .004, dz - .090), (fx - .106, L.b1 - .014, dz - .010), (fx - .150, L.b1 - .060, dz + .022)]
    daily.sling_bag(m, at(lx + .395, L.b1 - .200, dz + .072) @ rot("Z", 19), tail)
    daily.buckle(m, at(fx - .030, L.b1 + .000, dz - .195) @ rot("X", 90))
    m.lathe([(0, -.030), (.007, -.022), (.009, -.008), (.004, 0), (0, .002)], "bolt", 12, (fx - .062, L.b1 + .002, dz - .262))
    m.tube([(fx - .062, L.b1 + .002, dz - .236), (fx - .062, L.b1 + .002, dz - .262)], .0012, "chrome", 5)
    m.done()
    m = Mesh("Bowl", (lx + .475, L.b1 - .52, dz), dict(kind="food", label="外卖碗"))
    daily.bagged_bowl(m, at(lx + .475, L.b1 - .52, dz) @ rot("Z", 20))
    m.done()
    m = Mesh("Tray_Mint", (lx + .505, L.b1 - .70, dz), dict(kind="box", label="小方盒"))
    daily.small_tray(m, at(lx + .505, L.b1 - .70, dz) @ rot("Z", 8))
    m.done()
    m = Mesh("Bottle_Big", (lx + .30, L.b1 - 1.42, dz), dict(kind="bottle", label="大水瓶"))
    stuff.bottle(m, lx + .30, L.b1 - 1.42, dz, "white", "label_white", .30, .043)
    m.done()
    m = Mesh("Desk_Items_Left")
    with m.under(at(lx + .46, L.b1 - 1.09, dz) @ rot("Z", 88)):
        m.prism(rrect(.42, .27, .055, 6), .0032, "deskmat", 0, True)
        m.tube([(p[0], p[1], .0018) for p in rrect(.42, .27, .055, 6)], .0018, "webbing", 5, closed=True)
    m.cyl((fx - .22, L.b1 - .325, dz + .0045), (fx - .10, L.b1 - .300, dz + .0045), .0045, "black", 10)
    papers(m, at(lx + .36, L.b1 - 1.70, dz) @ rot("Z", 84), 3, 5)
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
