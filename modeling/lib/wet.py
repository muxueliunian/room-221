"""阳台和厕所。"""
import math
from .geom import Mesh, collide, rot, at, rrect
from .room import wall_with_holes, frame

TEX = None


def balcony(L):
    D, W = L.D["balcony"], L.W
    x0, x1, y1, z = L.x0, L.x1, L.bal, L.bz
    H, p, dz, sx = D["height"], D["parapet"], D["dado"], D["solid_from_x"]
    m = Mesh("Floor_Balcony", atlas="wet")
    m.box((x0 - W, W, z - .05), (x1 + W, y1 + W, z), "terrazzo", 0)
    m.done(TEX)
    m = Mesh("Balcony_Walls", atlas="wet")
    for a, b in ((x0 - W, x0), (x1, x1 + W)):
        m.box((a, W, dz), (b, y1 + W, H), "wall", 0)
        m.box((a, W, z), (b, y1 + W, dz), "white_tile", 0)
    m.box((sx, y1, z), (x1, y1 + W, p), "white_tile", 0)
    m.box((sx - .02, y1 - .02, p), (x1, y1 + W + .02, p + .03), "white", .004)
    m.box((x0, y1, z), (sx, y1 + W, z + .16), "white", .004)
    m.box((sx - .05, y1 - .005, z), (sx, y1 + W, p), "white", .003)
    m.box((x0 - W, W * .6, H), (x1 + W, y1 + W, H + .06), "ceiling", 0)
    m.box((x0 - W, y1, H - .25), (x1 + W, y1 + W, H), "wall", 0)
    m.done(TEX)
    collide(x0 - W, y1, x1 + W, y1 + W)
    collide(x0 - W, W, x0, y1)
    collide(x1, W, x1 + W, y1)
    # 左段：冲孔金属板 + 扶手
    m = Mesh("Balcony_Railing", atlas="wet")
    m.box((x0, y1 + .04, p - .03), (sx - .05, y1 + .08, p + .01), "dark_grey")
    n = 3
    for i in range(n + 1):
        x = x0 + (sx - .05 - x0) * i / n
        m.box((max(x - .02, x0), y1 + .04, z + .16), (min(x + .02, sx - .05), y1 + .08, p), "dark_grey")
    m.box((x0, y1 + .055, z + .2), (sx - .05, y1 + .058, p - .05), "perforated", 0)
    m.done(TEX)

    # 洗衣机（右端），机身 0.52 x 0.52 x 0.88
    cx, cy = x1 - .34, W + .06 + D["depth"] * .5
    ww, h = .52, .86
    m = Mesh("Washer", (cx, cy, z), dict(kind="washer", label="洗衣机"), atlas="wet")
    with m.under(at(cx, cy, z) @ rot("Z", -90)):   # 正面朝 -x
        o = rrect(ww, ww, .04, 5)
        with m.under(at(0, 0, .02)):
            m.prism(rrect(ww - .02, ww - .02, .04, 5), .05, "dark_grey")
        with m.under(at(0, 0, .07)):
            m.prism(o, h - .15, "white", 0, True)
        with m.under(at(0, 0, h - .08)):
            m.prism(rrect(ww + .012, ww + .012, .045, 5), .05, "gold", .006, True)
        # 斜面操作板 + 翻盖
        v = [(-.24, .235, h + .055), (.24, .235, h + .055), (.24, -.26, h - .03), (-.24, -.26, h - .03)]
        v2 = [(a, b, h - .06) for a, b, c in v]
        m.add(v + v2, [(3, 2, 1, 0), (3, 7, 6, 2), (2, 6, 5, 1), (1, 5, 4, 0), (0, 4, 7, 3)], "gold")
        nrm = lambda u, w_, e: (-.24 + .48 * u, .235 - .495 * w_, h + .055 - .085 * w_ + e)
        m.add([nrm(.05, .05, .004), nrm(.95, .05, .004), nrm(.95, .62, .004), nrm(.05, .62, .004)], [(3, 2, 1, 0)], "dark_grey")
        m.add([nrm(.05, .64, .004), nrm(.95, .64, .004), nrm(.95, .95, .004), nrm(.05, .95, .004)], [(3, 2, 1, 0)], "black")
        q = nrm(.55, .84, .005)
        m.cyl(q, (q[0], q[1], q[2] + .004), .013, "towel_blue", 16)
        for u in (.2, .3, .4, .7):
            q = nrm(u, .76, .005)
            m.box((q[0] - .02, q[1] - .004, q[2]), (q[0] + .02, q[1] + .004, q[2] + .0015), "grey_leg", 0)
    m.done(TEX)
    collide(cx - ww / 2, cy - ww / 2, x1, cy + ww / 2)

    m = Mesh("Balcony_Pipes", atlas="wet")
    ex = x1 - .01
    m.cyl((x1, cy + .02, 1.28), (x1 - .06, cy + .02, 1.28), .012, "chrome", 12)
    m.cyl((x1 - .05, cy + .02, 1.33), (x1 - .05, cy + .02, 1.2), .016, "white", 12)
    m.tube([(x1 - .05, cy + .02, 1.2), (x1 - .05, cy + .01, 1.0), (x1 - .04, cy - .06, .85), (x1 - .035, cy - .1, .78)], .011, "white", 10)
    # 插座 + 电源线 + 灰色排水管（靠房间一侧的墙）
    m.box((x1 - .20, W, .92), (x1 - .11, W + .035, 1.01), "white", .005)
    m.box((x1 - .175, W + .035, .945), (x1 - .135, W + .06, .985), "white", .005)
    m.tube([(x1 - .155, W + .05, .945), (x1 - .16, W + .05, .7), (x1 - .2, W + .06, .3), (x1 - .22, W + .1, .1)], .006, "grey_leg", 6)
    m.tube([(x1 - .17, W + .04, .82), (x1 - .21, W + .04, .35), (x1 - .24, W + .05, .08), (x1 - .30, W + .12, z + .03)], .015, "dark_grey", 10)
    m.done(TEX)

    # 拖把、扫把、水桶、盆
    m = Mesh("Mop", atlas="wet")
    bx = x1 - .78
    m.cyl((bx + .06, y1 - .16, .12), (bx + .16, y1 - .02, 1.12), .011, "alu", 10)
    m.cyl((bx + .16, y1 - .02, 1.02), (bx + .175, y1 - .008, 1.16), .015, "dark_grey", 10)
    m.lathe([(0, .0), (.085, .0), (.105, .03), (.09, .09), (.04, .14), (.012, .16), (0, .16)], "mop", 18, (bx + .06, y1 - .16, z))
    m.done(TEX)
    m = Mesh("Broom", atlas="wet")
    m.cyl((bx + .20, y1 - .13, .22), (bx + .26, y1 - .015, 1.22), .012, "red", 10)
    m.cyl((bx + .26, y1 - .015, 1.12), (bx + .266, y1 - .004, 1.25), .015, "black", 10)
    with m.under(at(bx + .19, y1 - .145, z) @ rot("Z", 25)):
        m.add([(-.15, -.03, 0), (.15, -.03, 0), (.15, .03, 0), (-.15, .03, 0), (-.05, -.018, .22), (.05, -.018, .22), (.05, .018, .22), (-.05, .018, .22)],
              [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], "bristle")
    m.done(TEX)
    kx, ky = bx - .13, y1 - .19
    m = Mesh("Bucket", (kx, ky, z), atlas="wet")
    prof = [(0, 0), (.115, 0), (.145, .24), (.155, .245), (.155, .262), (.138, .262), (.108, .012), (0, .012)]
    m.lathe(prof, "bucket_blue", 32, (kx, ky, z))
    m.tube([(kx + .15 * math.cos(a), ky + .15 * math.sin(a) * .55 - .07, z + .235 - .10 * math.sin(a)) for a in [i * math.pi / 12 for i in range(13)]], .003, "alu", 6)
    m.done(TEX)
    m = Mesh("Basin_Green", (kx, ky, z + .24), atlas="wet")
    with m.under(at(kx, ky, z + .235) @ rot("X", 14) @ rot("Y", 6)):
        m.lathe([(0, 0), (.115, 0), (.165, .11), (.18, .115), (.18, .125), (.16, .122), (.108, .01), (0, .01)], "green", 36)
    m.done(TEX)
    collide(kx - .15, ky - .15, bx + .3, y1, 0, .5)


def bathroom(L):
    D, W, T = L.D["bathroom"], L.W, .004
    x0, x1, y0, y1, H = L.bx0, L.bx1, L.py0, L.py1, L.ph
    yc = L.cub
    d0, d1, dh = L.bdoor0, L.bdoor1, D["door_height"]
    m = Mesh("Floor_Bathroom", atlas="wet")
    # 地面在蹲便器处留洞
    hx, hy = x0 + D["west_step"] + .39, y0 + .47
    m.box((x0 - W, y0, -.05), (hx - .24, y1, 0), "terrazzo", 0)
    m.box((hx + .24, y0, -.05), (x1, y1, 0), "terrazzo", 0)
    m.box((hx - .24, y0, -.05), (hx + .24, hy - .10, 0), "terrazzo", 0)
    m.box((hx - .24, hy + .10, -.05), (hx + .24, y1, 0), "terrazzo", 0)
    m.done(TEX)
    m = Mesh("Bathroom_Walls", atlas="wet")
    m.box((x0 - W, y0 - W, 0), (x1 + W, y0, H), "tile_blue", 0)               # 南墙：蓝，挂花洒
    m.box((x0 - W, y0, 0), (x0, y1, H), "tile_blue", 0)                       # 洗手区西墙
    m.box((x0, y0, 0), (x0 + D["west_step"], yc, H), "tile_yellow", 0)       # 厕位西墙：黄，外凸
    m.box((x0, yc, 0), (x0 + D["west_step"] - .012, yc + .004, H), "tile_blue", 0)
    m.box((x0, y1 - T, 0), (x1, y1, H), "tile_blue", 0)                      # 北墙
    m.box((x0 - W, y0 - W, H), (x1 + W, y1, H + .05), "ceiling", 0)
    m.done(TEX)
    m = Mesh("Bathroom_Trim", atlas="wet")
    xs = x0 + D["west_step"]
    m.box((xs - .012, yc - .02, 0), (xs + .008, yc + .012, H), "white", .004)
    m.box((xs - .01, yc - .012, 0), (x1, yc + .012, .022), "white", .004)
    m.done(TEX)
    # 东墙：厕所侧黄砖，通道侧上白下浅灰砖
    dado = L.D["room"]["dado"]
    holes = [(d0, d1, 0, dh)]
    m = Mesh("Wall_Bath_Passage")
    wall_with_holes(m, "x", x1, x1 + W * .5, y0, y1, 0, H, holes, "tile_yellow")
    wall_with_holes(m, "x", x1 + W * .5, x1 + W, y0, y1, dado, H, holes, "wall")
    wall_with_holes(m, "x", x1 + W * .5, x1 + W + .006, y0, y1, 0, dado, [(d0, d1, 0, dado)], "dado")
    m.done(TEX)
    collide(x1, y0, x1 + W, d0)
    collide(x1, d1, x1 + W, y1)
    collide(x0 - W, y0, x0, y1)
    collide(x0, y0, xs, yc)
    collide(x0 - W, y0 - W, x1 + W, y0)

    # 门框、门扇（白色铝框磨砂玻璃；开向为估计）
    f = .04
    m = Mesh("BathroomDoor_Frame", atlas="wet")
    for y in (d0, d1 - f):
        m.box((x1 - .012, y, 0), (x1 + W + .014, y + f, dh), "white_frame")
    m.box((x1 - .012, d0 + f, dh - f), (x1 + W + .014, d1 - f, dh), "white_frame")
    m.box((x1, d0, -.02), (x1 + W, d1, .006), "granite", 0)
    m.done(TEX)
    a, b = d0 + f + .003, d1 - f - .003
    px = x1 + .03
    m = Mesh("BathroomDoor_Leaf", (px - .02, b, 0), dict(kind="door", axis="z", open_deg=-88, label="厕所门"), atlas="wet")
    s = .055
    q0, q1, z0, z1 = px - .018, px + .018, .015, dh - f - .004
    m.box((q0, a, z0), (q1, a + s, z1), "white_frame")
    m.box((q0, b - s, z0), (q1, b, z1), "white_frame")
    for z in (z0, .95, z1 - s):
        m.box((q0, a + s, z), (q1, b - s, z + s), "white_frame")
    m.box((px - .003, a + s, z0 + s), (px + .003, b - s, .95), "frosted", 0)
    m.box((px - .003, a + s, .95 + s), (px + .003, b - s, z1 - s), "frosted", 0)
    for x, sg in ((q0, -1), (q1, 1)):
        m.box((x, a + .012, .93), (x + sg * .008, a + .042, 1.10), "alu")
        m.tube([(x, a + .027, 1.02), (x + sg * .04, a + .027, 1.02), (x + sg * .045, a + .05, 1.02), (x + sg * .045, a + .13, 1.02)], .008, "alu")
    m.done(TEX)

    # 蹲便器：蹲坑口朝向西墙冲水管
    sx, sy = xs + .39, y0 + .47
    m = Mesh("Squat_Toilet", (sx, sy, 0), atlas="wet")
    with m.under(at(sx, sy, 0) @ rot("Z", 90)):   # 局部 +y 指向西墙
        o = rrect(.40, .56, .02, 3)
        n = 28
        hole = []
        for i in range(n):
            a_ = 2 * math.pi * i / n
            hx, hy = math.cos(a_), math.sin(a_)
            hole.append((.085 * (abs(hx) ** .8) * (1 if hx >= 0 else -1), .01 + .205 * (abs(hy) ** .8) * (1 if hy >= 0 else -1)))
        # 外圈按角度重采样，与洞口一一对应
        out = []
        for hx, hy in hole:
            k = min(.20 / max(abs(hx) * 1.0, 1e-6), .28 / max(abs(hy - .0), 1e-6)) if (abs(hx) + abs(hy)) else 1
            out.append((max(-.20, min(.20, hx * k)), max(-.28, min(.28, hy * k))))
        top = .018
        v = [(a_[0], a_[1], 0) for a_ in out] + [(a_[0] * .985, a_[1] * .985, top) for a_ in out] + [(h[0] * 1.12, h[1] * 1.06, top) for h in hole] + [(h[0], h[1], top - .008) for h in hole] + [(h[0] * .85, h[1] * .9, -.03) for h in hole] + [(h[0] * .55, h[1] * .7, -.046) for h in hole]
        fs = []
        for r in range(5):
            for i in range(n):
                fs.append((r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i))
        m.add(v, fs, "white", False)
        m.add([(h[0] * .55, h[1] * .7, -.046) for h in hole], [tuple(range(n))], "white")
        m.cyl((0, .135, -.047), (0, .135, -.040), .035, "dark_grey", 18)
        for sgn in (-1, 1):
            for i in range(11):
                y = -.17 + i * .03
                m.box((sgn * .115, y, top - .001), (sgn * .175, y + .014, top + .004), "white", .0015)
    m.done(TEX)

    m = Mesh("Flush_Pipe", atlas="wet")
    px, py = xs + .06, y0 + .42
    m.cyl((px, py, 0), (px, py, .74), .016, "chrome", 16)
    m.cyl((px, py, .70), (px, py, .82), .021, "chrome", 16)
    m.tube([(px, py, .80), (px, py, .88), (px - .015, py, .91), (px - .06, py, .915)], .016, "chrome", 14)
    m.cyl((xs, py, .915), (xs + .012, py, .915), .036, "chrome", 20)
    m.cyl((px, py, .77), (px + .03, py - .05, .77), .017, "chrome", 14)
    m.tube([(px, py + .02, .83), (px + .01, py + .05, .83), (px + .01, py + .055, .79)], .009, "chrome", 10)
    m.done(TEX)
    m = Mesh("Plunger", atlas="wet")
    qx, qy = xs + .17, y0 + .12
    m.lathe([(0, .075), (.02, .075)][::-1] and [(.07, 0), (.075, .02), (.055, .05), (.02, .07), (0, .072)], "red", 24, (qx, qy, 0))
    m.cyl((qx, qy, .06), (qx + .01, qy - .09, .52), .011, "red", 10)
    m.cyl((qx + .01, qy - .088, .50), (qx + .011, qy - .095, .55), .014, "black", 10)
    m.done(TEX)
    m = Mesh("Toilet_Brush", atlas="wet")
    qx, qy = xs + .07, y0 + .17
    m.lathe([(0, 0), (.035, .005), (.042, .03), (.03, .055)], "magenta", 16, (qx, qy, 0))
    m.lathe([(.042, .03), (.044, .045), (.03, .075), (0, .08)], "yellow", 16, (qx, qy, 0))
    m.cyl((qx, qy, .07), (qx - .035, qy - .08, .34), .006, "alu", 8)
    m.cyl((qx - .035, qy - .08, .33), (qx - .045, qy - .10, .44), .010, "pink", 10)
    m.done(TEX)

    # 花洒：宽大的圆盘，装在左侧（蓝色）墙上
    z = D["shower_z"]
    ux, uy = xs + .52, y0
    m = Mesh("Shower", (ux, uy, z), dict(kind="shower", label="花洒"), atlas="wet")
    m.cyl((ux, uy, z), (ux, uy + .012, z), .03, "chrome", 20)
    m.tube([(ux, uy, z), (ux, uy + .18, z + .015), (ux, uy + .27, z + .005), (ux, uy + .29, z - .04)], .011, "chrome", 12)
    m.lathe([(0, 0), (.115, 0), (.118, .006), (.112, .014), (.03, .022), (.018, .04), (0, .04)], "chrome", 40, (ux, uy + .29, z - .08))
    m.lathe([(0, -.0012), (.104, -.0012), (.104, .002)], "dark_grey", 40, (ux, uy + .29, z - .08))
    m.cyl((ux, uy + .022, 1.05), (ux, uy + .022, z), .010, "chrome", 12)
    m.cyl((ux - .075, uy + .035, 1.05), (ux + .075, uy + .035, 1.05), .022, "chrome", 16)
    m.cyl((ux, uy + .055, 1.05), (ux, uy + .10, 1.05), .017, "chrome", 16)
    m.done(TEX)
    m = Mesh("Towel_Blue", atlas="wet")
    tx = xs + .86
    m.cyl((tx - .10, y0 + .05, 1.52), (tx + .16, y0 + .05, 1.52), .006, "chrome", 8)
    for k in (-.10, .16):
        m.cyl((tx + k, y0, 1.52), (tx + k, y0 + .05, 1.52), .006, "chrome", 8)
    m.sheet(lambda u, v: (tx - .06 + .18 * u, y0 + .05 + .012 * math.cos(v * math.pi * 2) * 0 + (.012 if v < .5 else -.012) + .006 * math.sin(u * 12), 1.525 - .36 * abs(v - .5) * 2), 10, 14, "towel_blue", .008)
    m.done(TEX)

    # 洗手盆（照片 7 右侧露出一角）
    wx, wy = x0, yc + .50
    m = Mesh("Washbasin", (wx, wy, .8), atlas="wet")
    with m.under(at(wx + .20, wy, .66)):
        o = rrect(.40, .50, .06, 6)
        n = len(o)
        rr = [(1, 0), (1, .14), (.98, .15), (.84, .15), (.78, .12), (.55, .045), (0, .04)]
        v = [(p[0] * k, p[1] * k, z_) for k, z_ in rr for p in o]
        m.add(v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(6) for k in range(n)], "white", False)
        m.add([(p[0], p[1], 0) for p in o], [tuple(range(n))[::-1]], "white")
        m.cyl((-.15, 0, .15), (-.15, 0, .25), .014, "chrome", 14)
        m.tube([(-.15, 0, .24), (-.12, 0, .27), (-.06, 0, .265), (-.04, 0, .24)], .010, "chrome", 10)
    m.box((wx, wy - .20, .36), (wx + .34, wy + .20, .66), "cream_frame", .006)
    m.box((wx + .003, wy - .20, 1.15), (wx + .012, wy + .20, 1.70), "alu", .002)
    m.done(TEX)
    collide(wx, wy - .25, wx + .40, wy + .25, 0, 1)


def backdrop(L):
    """阳台外的树影：远处一块自发光背景。"""
    m = Mesh("Backdrop_Trees", props=dict(kind="backdrop"), atlas="none")
    y, r = L.bal + 2.6, 7
    n = 24
    v, f, uv = [], [], []
    for i in range(n + 1):
        a = math.radians(-20 + 220 * i / n)
        for z in (-2.2, 5.0):
            v.append((r * math.cos(a), L.bal + .3 + r * .62 * math.sin(a), z))
    for i in range(n):
        q = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
        f.append(q)
        uv.append([(i / n * 2, 0), (i / n * 2, 1), ((i + 1) / n * 2, 1), ((i + 1) / n * 2, 0)])
    m.add(v, f, "foliage", False, uv)
    m.done(TEX)


def build(L, tex):
    global TEX
    TEX = tex
    balcony(L)
    bathroom(L)
    backdrop(L)
