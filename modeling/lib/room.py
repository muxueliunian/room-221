"""墙、地、顶、窗帘、灯具和管线的摆放。"""
import math
import numpy as np
from assets import fixtures as fx, openings, soft, tech
from .geom import Mesh, collide, rot, at, rrect, spline


def wall_with_holes(m, axis, a, b, u0, u1, z0, z1, holes, mat):
    """axis='y'：沿 x 展开、厚度 a..b 在 y 上；axis='x' 反之。holes: (u0,u1,z0,z1)"""
    us = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes]})
    us = [u for u in us if u0 <= u <= u1]
    for i in range(len(us) - 1):
        p, q = us[i], us[i + 1]
        cuts = sorted((h[2], h[3]) for h in holes if h[0] <= p + 1e-6 and h[1] >= q - 1e-6)
        z = z0
        for c0, c1 in cuts + [(z1, z1)]:
            if c0 > z + 1e-4:
                if axis == "y":
                    m.box((p, a, z), (q, b, c0), mat, 0)
                else:
                    m.box((a, p, z), (b, q, c0), mat, 0)
            z = max(z, c1)


def shell(L):
    D, W, H = L.D, L.W, L.H
    r = D["room"]
    m = Mesh("Floor_Main")
    m.box((L.x0, L.y0, -.05), (L.x1, 0, 0), "floor", 0)
    m.box((L.pw, L.py1, -.05), (L.pe, L.y0, 0), "floor", 0)
    m.done()
    m = Mesh("Floor_Passage")
    m.box((L.pw, L.py0, -.05), (L.x1, L.py1, 0), "floor_passage", 0)
    m.done()
    m = Mesh("Ceiling_Main")
    m.box((L.x0, L.y0, H), (L.x1, 0, H + .05), "ceiling", 0)
    m.done()
    m = Mesh("Ceiling_Passage")
    m.box((L.pw, L.py0, L.ph), (L.x1, L.py1, L.ph + .05), "ceiling", 0)
    m.done()

    # 阳台侧墙（门、门楣窗、左右各上下两扇小窗）
    d, w = D["balcony_door"], D["windows"]
    holes = [(d["x0"], d["x1"], 0, d["transom_top"])]
    for s in ("left", "right"):
        for z in ("lower", "upper"):
            holes.append((w[s]["x0"], w[s]["x1"], *w[z]))
    m = Mesh("Wall_Balcony")
    wall_with_holes(m, "y", 0, W * .5, L.x0 - W, L.x1 + W, 0, H, holes, "wall")
    # 外侧下半截贴小白砖
    dz = D["balcony"]["dado"]
    wall_with_holes(m, "y", W * .5, W, L.x0 - W, L.x1 + W, dz, H, holes, "wall")
    wall_with_holes(m, "y", W * .5, W, L.x0 - W, L.x1 + W, L.bz, dz, [(h[0], h[1], L.bz if h[2] == 0 else h[2], h[3]) for h in holes], "white_tile")
    m.done()
    collide(L.x0 - W, 0, d["x0"], W)
    collide(d["x1"], 0, L.x1 + W, W)

    m = Mesh("Wall_Left")
    m.box((L.x0 - W, L.y0 - W, 0), (L.x0, 0, H), "wall", 0)
    m.done()
    m = Mesh("Wall_Right")
    m.box((L.x1, L.py0, 0), (L.x1 + W, 0, H), "wall", 0)
    m.done()
    collide(L.x0 - W, L.y0, L.x0, 0)
    collide(L.x1, L.py0, L.x1 + W, 0)
    # 通道口两侧的墙 + 梁；下半截浅灰瓷砖
    dado = r["dado"]
    m = Mesh("Wall_Passage_Mouth")
    m.box((L.x0, L.py1, dado), (L.pw, L.y0, H), "wall", 0)
    m.box((L.x0, L.py1, 0), (L.pw, L.y0 + .006, dado), "dado", 0)
    m.box((L.pe, L.py1, 0), (L.x1, L.y0, H), "wall", 0)
    m.box((L.pw, L.py1, L.ph), (L.pe, L.y0, H), "wall", 0)
    m.box((L.x0, L.y0, r["beam_bottom"]), (L.x1, L.y0 + r["beam_depth"], H), "wall", 0)
    m.done()
    collide(L.x0, L.py1, L.pw, L.y0)
    collide(L.pe, L.py1, L.x1, L.y0)

    m = Mesh("Skirting")
    s, t = r["skirting"], .0095
    e = D["entry_door"]

    def run(axis, a, b, wall, side):
        """0.6 米一块的踢脚砖，留 1.5 毫米缝，上沿小圆角。side：砖朝墙的哪一侧凸出"""
        a, b = min(a, b), max(a, b)
        p = a
        while p < b - .002:
            q = min(p + .6, b)
            lo, hi = sorted((wall, wall + side * t))
            if axis == "x":
                m.box((p + .0008, lo, 0), (q - .0008, hi, s), "skirting", .0022)
            else:
                m.box((lo, p + .0008, 0), (hi, q - .0008, s), "skirting", .0022)
            p = q

    run("x", L.x0, d["x0"] - .05, 0, -1)
    run("x", d["x1"] + .05, L.x1, 0, -1)
    run("y", L.y0, -t, L.x0, 1)
    run("y", L.y0, -t, L.x1, -1)
    run("x", L.pe, L.x1 - t, L.y0, 1)
    run("x", e["x1"] + .05, L.pc, L.py0, 1)
    m.done()


def curtains(L):
    """蓝色窗帘，每侧一幅，挂在墙上的罗马杆上。"""
    zt, y = 2.68, -.075
    bunk = L.D["bed"]
    for name, x0, x1, sweep in (("Curtain_Left", L.x0 + .05, -1.08, 0), ("Curtain_Right", .56, 1.32, .36)):
        m = Mesh(name, ((x0 + x1) / 2, y, zt), dict(kind="curtain", label="窗帘"))
        f = L.fw if x0 < 0 else L.fe
        wall = [("box", (L.x0 - .1, -.012, -.1), (L.x1 + .1, .1, 3)), ("box", (min(f, L.x0 if x0 < 0 else L.x1), L.b0 - .3, 0), (max(f, L.x0 if x0 < 0 else L.x1), L.b0 + .02, 2.12))]
        soft.curtain(m, name.lower(), (y, zt), x0, x1, .47, sweep, solids=wall, hooks=11)
        m.done()
        m = Mesh(name + "_Rail")
        a, b = x0 - .04, min(x1 + .10, L.x1 - .02) if x1 > 0 else x1 + .06
        m.cyl((a, y, zt + .024), (b, y, zt + .024), .0105, "white", 18)
        for x in (a, b):
            m.lathe([(0, -.016), (.012, -.012), (.0165, 0), (.012, .012), (0, .016)], "white", 18, (x, y, zt + .024))
        for x in (a + .06, b - .06):
            m.box((x - .016, -.005, zt - .010), (x + .016, 0, zt + .058), "white", .002)
            m.tube(spline([(x, -.003, zt + .030), (x, -.040, zt + .018), (x, y, zt + .009), (x, y - .016, zt + .022)], 4), .0050, "white", 8)
        m.done()


def fixtures(L):
    D, H = L.D, L.H
    li = D["lights"]
    x = D["room"]["aisle_center_x"]
    for i, y in enumerate(li["tube_y"]):
        m = Mesh(f"Light_Tube_{i + 1}", (x, y, H), dict(kind="light", label="日光灯"))
        fx.tube_light(m, x, y, H, li["tube_length"] / 2)
        m.done()
    px, py = (L.pw + L.pc) / 2, L.py0 + 1.1
    m = Mesh("Light_Passage", (px, py, L.ph), dict(kind="light", label="通道灯"))
    m.lathe([(0, -.062), (.050, -.060), (.092, -.050), (.118, -.032), (.126, -.012)], "tube_light", 40, (px, py, L.ph))
    m.lathe([(.126, -.014), (.134, -.014), (.138, -.010), (.138, 0)], "white", 40, (px, py, L.ph))
    m.done()
    f = D["fans"]
    for i, (y, tilt, yaw) in enumerate(zip(f["y"], (-40, 38), (10, -14))):
        fx.fan(i + 1, f["x"], y, H, tilt, yaw)
    a = D["ac"]
    m = Mesh("AirConditioner", ((a["x0"] + a["x1"]) / 2, 0, a["z0"]), dict(kind="ac", label="空调"))
    fx.air_conditioner(m, a)
    m.done()

    m = Mesh("Switches", props=dict(kind="switch", label="开关"))
    # 照片 9：通道口墙上的两个旋钮（风扇调速）；照片 1：阳台门右侧；照片 8：鞋架上方；厕所门边那个照片里没拍到，是补的
    keys = [("Knob_1", at(-.37, L.y0, 1.37), True, "风扇旋钮"), ("Knob_2", at(-.46, L.y0, 1.37), True, "风扇旋钮"), ("Rocker_Room", at(.575, 0, 1.42) @ rot("Z", 180), False, "日光灯开关"),
            ("Rocker_Passage", at(L.pw, L.py0 + .62, 1.375) @ rot("Z", -90), False, "通道灯开关"), ("Rocker_Bath", at(L.pw, L.bdoor1 + .085, 1.33) @ rot("Z", -90), False, "厕所灯开关")]
    for n, M, round_, label in keys:
        fx.switch(m, M, 1, round_, "plate")
    m.done()
    for n, M, round_, label in keys:
        ax = M.to_3x3() @ __import__("mathutils").Vector((0, 1, 0) if round_ else (1, 0, 0))
        k = Mesh(n, tuple((M @ at(0, .0085, 0)).translation), dict(kind="knob" if round_ else "switch", label=label, spin=[round(v, 4) for v in ax]))
        fx.switch(k, M, 1, round_, "key")
        k.done()

    m = Mesh("Pipes_Wires")
    # 通道口上方的白色水管，带管卡
    y, z = L.y0 + .022, 2.26
    m.cyl((L.x0, y, z), (L.pw - .035, y, z), .0125, "white", 16)
    m.tube(spline([(L.pw - .040, y, z), (L.pw - .015, y, z), (L.pw + .002, y, z + .014), (L.pw + .006, y, z + .035)], 4), .0150, "white", 14)
    m.cyl((L.pw + .006, y, z + .03), (L.pw + .006, y, L.ph + .02), .0125, "white", 16)
    for cx in np.arange(L.x0 + .20, L.pw - .1, .42):
        m.tube([(cx, L.y0 + .002, z - .016), (cx, y, z - .0165), (cx, y + .0165, z), (cx, y, z + .0165), (cx, L.y0 + .002, z + .016)], .0035, "white", 6)
    px = L.pw + .05
    m.tube(spline([(px, L.y0 + .05, L.ph - .22), (px, L.y0 + .05, L.ph - .02), (px - .015, L.y0 + .055, L.ph + .045), (px - .07, L.y0 + .07, L.ph + .07), (px - .2, L.y0 + .11, L.ph + .072)], 5), .025, "white", 20)
    for zz in (L.ph - .20, L.ph - .06):
        m.lathe([(.0250, -.016), (.0290, -.014), (.0290, .014), (.0250, .016)], "white", 22, (px, L.y0 + .05, zz))
    # 黑色电线：松松地挂在卡子上
    W = spline([(L.fe, L.y0 + .092, 2.42), (.50, L.y0 + .095, 2.47), (.12, L.y0 + .093, 2.58), (-.22, L.y0 + .092, 2.625), (-.50, L.y0 + .092, 2.635), (-.62, L.y0 + .086, 2.55), (-.655, L.y0 + .012, 2.36), (-.672, L.y0 + .010, 2.12), (-.70, L.y0 + .010, 1.72), (-.76, L.y0 + .010, 1.38), (-.95, L.y0 + .011, 1.06), (-1.2, L.y0 + .014, .85)], 7)
    m.tube(W, .0042, "black", 8)
    for q in (8, 22, 33, 47, 57):
        p = W[min(q, len(W) - 1)]
        m.box((p[0] - .006, p[1] - .006, p[2] - .005), (p[0] + .006, p[1] + .005, p[2] + .005), "white", .0015)
    # 照片 9：右排尽头墙上的配电箱：外框、门、锁、合页
    bx0, bx1, bz0, bz1, yy = 1.18, 1.46, 1.32, 1.60, L.y0
    m.molding([(bx0, yy, bz0), (bx0, yy, bz1), (bx1, yy, bz1), (bx1, yy, bz0)], [(0, 0), (0, .010), (.004, .012), (.020, .012), (.024, .008)][::1], "grey_leg", up=(0, 1, 0))
    m.box((bx0 + .004, yy, bz0 + .004), (bx1 - .004, yy + .006, bz1 - .004), "grey_leg", 0)
    m.box((bx0 + .026, yy + .004, bz0 + .026), (bx1 - .026, yy + .011, bz1 - .026), "dark_grey", .002)
    m.box((bx0 + .050, yy + .0105, bz0 + .085), (bx1 - .050, yy + .0120, bz1 - .060), "dark_glass", .0006)
    m.cyl((bx1 - .045, yy + .010, bz0 + .055), (bx1 - .045, yy + .015, bz0 + .055), .008, "chrome", 18)
    m.tube(spline([(1.12, L.y0 + .012, 1.72), (1.15, L.y0 + .012, 1.52), (1.17, L.y0 + .012, 1.36), (1.24, L.y0 + .013, 1.20), (1.36, L.y0 + .016, 1.03), (1.42, L.y0 + .02, .85)], 6), .0036, "black", 7)
    # 空调穿墙孔的堵泥和插座
    fx.switch(m, at(D["ac"]["x0"] - .20, 0, 2.52) @ rot("Z", 180), 1)
    tech.cable(m, [(D["ac"]["x0"] - .20, -.022, 2.51), (D["ac"]["x0"] - .17, -.030, 2.46), (D["ac"]["x0"] - .06, -.016, 2.50), (D["ac"]["x0"] + .03, -.030, 2.66)], .0035, "white")
    m.done()


def build(L):
    shell(L)
    openings.balcony_door(L)
    openings.windows(L)
    curtains(L)
    openings.entry_door(L)
    fixtures(L)
