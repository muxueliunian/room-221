"""阳台和厕所。"""
import math
import numpy as np
from assets import fixtures as fx, openings, sanitary as san, soft
from . import parts
from .geom import Mesh, collide, rot, at, rrect, spline
from .room import wall_with_holes


def balcony(L):
    D, W = L.D["balcony"], L.W
    x0, x1, y1, z = L.x0, L.x1, L.bal, L.bz
    H, p, dz, sx = D["height"], D["parapet"], D["dado"], D["solid_from_x"]
    m = Mesh("Floor_Balcony", atlas="wet")
    m.box((x0 - W, W, z - .05), (x1 + W, y1 + W, z), "terrazzo", 0)
    m.done()
    m = Mesh("Balcony_Walls", atlas="wet")
    for a, b in ((x0 - W, x0), (x1, x1 + W)):
        m.box((a, W, dz), (b, y1 + W, H), "wall", 0)
        m.box((a, W, z), (b, y1 + W, dz), "white_tile", 0)
    m.box((sx, y1, z), (x1, y1 + W, p), "white_tile", 0)
    m.box((sx - .02, y1 - .02, p), (x1, y1 + W + .02, p + .03), "white", .004)
    m.box((x0, y1, z), (sx, y1 + W, z + .16), "white", .004)
    m.box((sx - .05, y1 - .005, z), (sx, y1 + W, p), "white", .003)
    m.box((x0 - W, W * .6, H), (x1 + W, y1 + W, H + .06), "ceiling", 0)
    m.box((x0, y1, H - .25), (x1, y1 + W, H), "wall", 0)
    m.done()
    collide(x0 - W, y1, x1 + W, y1 + W)
    collide(x0 - W, W, x0, y1)
    collide(x1, W, x1 + W, y1)
    # 左段：冲孔金属板 + 扶手
    m = Mesh("Balcony_Railing", atlas="wet")
    m.box((x0, y1 + .030, p - .035), (sx - .05, y1 + .090, p + .010), "dark_grey", .008)
    m.box((x0, y1 + .040, z + .160), (sx - .05, y1 + .080, z + .195), "dark_grey", .004)
    n = 3
    for i in range(n + 1):
        x = x0 + (sx - .05 - x0) * i / n
        a, b = max(x - .02, x0), min(x + .02, sx - .05)
        m.box((a, y1 + .040, z + .150), (b, y1 + .080, p - .030), "dark_grey", .004)
        m.box((a - .012, y1 + .030, z + .158), (b + .012, y1 + .090, z + .166), "dark_grey", .002)
        for q in (-1, 1):
            m.cyl(((a + b) / 2 + q * .024, y1 + .060, z + .165), ((a + b) / 2 + q * .024, y1 + .060, z + .174), .005, "bolt", 6)
        if i:
            xa, xb = x0 + (sx - .05 - x0) * (i - 1) / n + .022, x - .022
            m.box((xa, y1 + .0585, z + .198), (xb, y1 + .0600, p - .038), "perforated", 0)
            q = [(xa, y1 + .0575, z + .197), (xb, y1 + .0575, z + .197), (xb, y1 + .0575, p - .037), (xa, y1 + .0575, p - .037)]
            m.molding(q, [(0, .006), (.010, .006), (.012, 0)], "dark_grey", up=(0, -1, 0))
    m.done()

    # 洗衣机（右端）
    cx, cy, ww = x1 - .34, W + .06 + D["depth"] * .5, .52
    m = Mesh("Washer", (cx, cy, z), dict(kind="washer", label="洗衣机"), atlas="wet")
    san.washer(m, at(cx, cy, z) @ rot("Z", -90))        # 正面朝 -x
    m.done()
    collide(cx - ww / 2, cy - ww / 2, x1, cy + ww / 2)

    m = Mesh("Balcony_Pipes", atlas="wet")
    ty = cy + .02
    with m.under(at(x1, ty, 1.30) @ rot("Y", -90)):
        m.lathe([(0, 0), (.027, 0), (.027, .003), (.019, .009), (.0115, .010), (.0115, .048), (.015, .050), (.015, .074), (0, .075)], "chrome", 26)
        with m.under(at(0, 0, .062) @ rot("Y", 90)):
            m.cyl((0, 0, 0), (0, 0, .034), .0075, "chrome", 14)
            m.box((-.006, -.026, .034), (.006, .026, .042), "chrome", .003)
    m.lathe([(.0175, 0), (.0175, .022), (.0125, .026), (.0125, .040)], "white", 22, (x1 - .062, ty, 1.250))
    m.tube(spline([(x1 - .062, ty, 1.255), (x1 - .062, ty, 1.18), (x1 - .058, ty - .015, 1.05), (x1 - .045, ty - .055, .92), (x1 - .040, ty - .085, .84), (x1 - .060, ty - .100, .79)], 6), .0110, "white", 14)
    # 三孔插座、插头、电源线、灰色排水管（靠房间一侧的墙）
    fx.switch(m, at(x1 - .155, W, .965), 1)
    m.box((x1 - .178, W + .012, .940), (x1 - .132, W + .040, .982), "white", .006)
    m.tube(spline([(x1 - .155, W + .034, .945), (x1 - .157, W + .040, .88), (x1 - .165, W + .036, .62), (x1 - .20, W + .050, .32), (x1 - .22, W + .095, .16), (x1 - .24, W + .13, .14)], 6), .0040, "grey_leg", 8)
    H_ = spline([(x1 - .19, W + .030, .84), (x1 - .20, W + .028, .60), (x1 - .215, W + .032, .32), (x1 - .235, W + .045, .12), (x1 - .270, W + .075, z + .040), (x1 - .33, W + .13, z + .020)], 9)
    m.tube(H_, .0125, "dark_grey", 14)
    for k in range(0, len(H_), 1):                       # 波纹
        a, b = np.array(H_[max(k - 1, 0)]), np.array(H_[min(k + 1, len(H_) - 1)])
        d = (b - a) / np.linalg.norm(b - a) * .0022
        m.cyl(tuple(np.array(H_[k]) - d), tuple(np.array(H_[k]) + d), .0148, "dark_grey", 14)
    # 地漏
    gx, gy = x1 - .72, W + .14
    m.box((gx - .055, gy - .055, z), (gx + .055, gy + .055, z + .003), "chrome", .0012)
    for k in range(5):
        for q in range(5):
            m.cyl((gx - .030 + k * .015, gy - .030 + q * .015, z + .0025), (gx - .030 + k * .015, gy - .030 + q * .015, z + .0034), .0045, "gasket", 10)
    m.done()

    # 拖把、扫把、水桶、盆
    bx = x1 - .78
    m = Mesh("Mop", (bx + .06, y1 - .16, z), dict(kind="broom", label="拖把"), atlas="wet")
    san.mop(m, (bx + .05, y1 - .165, z), (bx + .15, y1 - .025, z + 1.10))
    m.done()
    m = Mesh("Broom", (bx + .2, y1 - .1, z), dict(kind="broom", label="扫把"), atlas="wet")
    san.broom_old(m, (bx + .235, y1 - .085, z), (bx + .275, y1 - .020, z + 1.05))
    m.done()
    kx, ky = bx - .16, y1 - .19
    m = Mesh("Bucket", (kx, ky, z), dict(kind="bucket", label="水桶"), atlas="wet")
    san.bucket(m, at(kx, ky, z) @ rot("Z", 200))
    m.done()
    m = Mesh("Basin_Green", (kx, ky, z + .24), dict(kind="basin", label="盆"), atlas="wet")
    san.basin(m, at(kx, ky, z + .247) @ rot("X", 9) @ rot("Y", 5))
    m.done()
    collide(kx - .15, ky - .15, bx + .3, y1, 0, .5, tag="Bucket")


def bathroom(L):
    D, W, T = L.D["bathroom"], L.W, .004
    x0, x1, y0, y1, H = L.bx0, L.bx1, L.py0, L.py1, L.ph
    yc = L.cub
    d0, d1, dh = L.bdoor0, L.bdoor1, D["door_height"]
    m = Mesh("Floor_Bathroom", atlas="wet")
    # 地面在蹲便器处留洞
    hx, hy = x0 + D["west_step"] + .39, y0 + .47
    m.box((x0 - W, y0, -.05), (hx - .25, y1, 0), "terrazzo", 0)
    m.box((hx + .25, y0, -.05), (x1, y1, 0), "terrazzo", 0)
    m.box((hx - .25, y0, -.05), (hx + .25, hy - .15, 0), "terrazzo", 0)
    m.box((hx - .25, hy + .15, -.05), (hx + .25, y1, 0), "terrazzo", 0)
    m.done()
    m = Mesh("Bathroom_Walls", atlas="wet")
    m.box((x0 - W, y0 - W, 0), (x1 + W, y0, H), "tile_blue", 0)               # 南墙：蓝，挂花洒
    m.box((x0 - W, y0, 0), (x0, y1, H), "tile_blue", 0)                       # 洗手区西墙
    m.box((x0, y0, 0), (x0 + D["west_step"], yc, H), "tile_yellow", 0)       # 厕位西墙：黄，外凸
    m.box((x0, yc, 0), (x0 + D["west_step"] - .012, yc + .004, H), "tile_blue", 0)
    m.box((x0, y1 - T, 0), (x1, y1, H), "tile_blue", 0)                      # 北墙
    m.box((x0 - W, y0 - W, H), (x1 + W, y1, H + .05), "ceiling", 0)
    m.done()
    m = Mesh("Bathroom_Trim", atlas="wet")
    xs = x0 + D["west_step"]
    m.box((xs - .012, yc - .02, 0), (xs + .008, yc + .012, H), "white", .004)
    m.box((xs - .01, yc - .012, 0), (x1, yc + .012, .022), "white", .004)
    m.done()
    # 东墙：厕所侧黄砖，通道侧上白下浅灰砖
    dado = L.D["room"]["dado"]
    holes = [(d0, d1, 0, dh)]
    m = Mesh("Wall_Bath_Passage")
    wall_with_holes(m, "x", x1, x1 + W * .5, y0, y1, 0, H, holes, "tile_yellow")
    wall_with_holes(m, "x", x1 + W * .5, x1 + W, y0, y1, dado, H, holes, "wall")
    wall_with_holes(m, "x", x1 + W * .5, x1 + W + .006, y0, y1, 0, dado, [(d0, d1, 0, dado)], "dado")
    m.done()
    collide(x1, y0, x1 + W, d0)
    collide(x1, d1, x1 + W, y1)
    collide(x0 - W, y0, x0, y1)
    collide(x0, y0, xs, yc)
    collide(x0 - W, y0 - W, x1 + W, y0)

    openings.bathroom_door(L)

    # 蹲便器：下水口一头朝西墙的冲水管
    m = Mesh("Squat_Toilet", (hx, hy, 0), dict(kind="toilet", label="蹲便器"), atlas="wet")
    san.squat_pan(m, at(hx, hy, 0) @ rot("Z", 90))
    m.done()
    m = Mesh("Flush_Pipe", (xs, y0 + .42, 0), dict(kind="flush", label="冲水阀"), atlas="wet")
    san.flush_valve(m, xs, xs + .06, y0 + .42)
    m.done()
    m = Mesh("Plunger", atlas="wet")
    san.plunger(m, xs + .17, y0 + .12)
    m.done()
    m = Mesh("Toilet_Brush", atlas="wet")
    san.toilet_brush(m, xs + .075, y0 + .175)
    m.done()

    # 花洒：宽大的圆盘，装在左侧（蓝色）墙上
    ux = xs + .52
    m = Mesh("Shower", (ux, y0, D["shower_z"]), dict(kind="shower", label="花洒"), atlas="wet")
    san.shower(m, ux, y0, D["shower_z"])
    m.done()
    # 毛巾杆和蓝毛巾
    tx = xs + .86
    m = Mesh("Towel_Blue", (tx, y0 + .05, 1.52), dict(kind="towel", label="毛巾"), atlas="wet")
    m.cyl((tx - .14, y0 + .055, 1.52), (tx + .18, y0 + .055, 1.52), .0075, "chrome", 16)
    for k in (-.14, .18):
        m.cyl((tx + k, y0, 1.52), (tx + k, y0 + .055, 1.52), .0085, "chrome", 16)
        m.cyl((tx + k, y0, 1.52), (tx + k, y0 + .005, 1.52), .021, "chrome", 24)
        m.lathe([(0, -.010), (.0095, -.008), (.0115, 0), (.0095, .008), (0, .010)], "chrome", 16, (tx + k, y0 + .055, 1.52))

    def fold(u, v):
        a = (v - .46) * .80                     # 沿布长，0 为杆顶
        r = .0125
        q = max(-1.5708, min(1.5708, a / r))
        dn = max(0, abs(a) - r * 1.5708)
        sg = 1 if a > 0 else -1
        w = .10 * (1 - .06 * min(1, dn * 5))
        return tx + .01 + (u - .5) * 2 * w, y0 + .055 + sg * r * abs(math.sin(q)) + (.007 * math.sin(u * 19 + sg) + .005 * math.sin(u * 8 + dn * 9)) * min(1, dn * 8), 1.52 + r * math.cos(q) - dn + .004 * math.sin(u * 7) * min(1, dn * 5)

    m.sheet(fold, 30, 60, "towel_blue", .0065, (.20, .80))
    nu, nv = 10, 34
    parts.store("Towel_Blue", np.array([fold(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]), [q for j in range(nv) for i in range(nu) for a in (j * (nu + 1) + i,) for q in ((a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1))],
                [j * (nu + 1) + i for j in range(nv + 1) if abs((j / nv - .46) * .80) < .022 for i in range(nu + 1)], [], mass=.25, tear=1, rod=[round(v, 4) for v in (tx - .14, 1.52, -(y0 + .055), tx + .18, 1.52, -(y0 + .055), .0085)])
    m.done()
    # 顶灯（吸顶圆灯）：照片里没拍到，按通道灯的样子补
    lx, ly = (L.bx0 + L.bx1) / 2 + .05, (L.py0 + L.py1) / 2
    m = Mesh("Light_Bath", (lx, ly, L.ph), dict(kind="light", label="厕所灯"), atlas="wet")
    m.lathe([(0, -.062), (.050, -.060), (.092, -.050), (.118, -.032), (.126, -.012)], "tube_light", 40, (lx, ly, L.ph))
    m.lathe([(.126, -.014), (.134, -.014), (.138, -.010), (.138, 0)], "white", 40, (lx, ly, L.ph))
    m.done()
    # 洗手区
    m = Mesh("Washbasin", (x0, (yc + y1) / 2, .8), dict(kind="basin", label="洗手台"), atlas="wet")
    san.washbasin(m, x0, (yc + y1) / 2)
    m.done()
    by = (yc + y1) / 2
    collide(x0, by - .25, x0 + .40, by + .25, 0, .9)
    # 地漏
    m = Mesh("Bathroom_Drain", atlas="wet")
    gx, gy = xs + .85, y0 + .16
    m.box((gx - .05, gy - .05, 0), (gx + .05, gy + .05, .003), "chrome", .0012)
    for k in range(5):
        for q in range(5):
            m.cyl((gx - .028 + k * .014, gy - .028 + q * .014, .0025), (gx - .028 + k * .014, gy - .028 + q * .014, .0034), .0042, "gasket", 10)
    m.done()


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
    m.done()
    m = Mesh("Backdrop_Leaves", props=dict(kind="backdrop"), atlas="none")      # 近处的枝叶
    x0, x1, y = L.x0 - 1.6, L.x1 + 1.6, L.bal + 1.7
    m.add([(x0, y, -1.0), (x1, y + .5, -1.0), (x1, y + .5, 3.4), (x0, y, 3.4)], [(0, 1, 2, 3)], "leaves", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done()


def build(L):
    balcony(L)
    bathroom(L)
    backdrop(L)
