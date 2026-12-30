"""墙、地、顶、门窗、灯、风扇、空调、管线。"""
import math
from mathutils import Matrix
from .geom import Mesh, collide, rot, at, arc, rrect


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


def frame(m, x0, x1, z0, z1, y0, y1, w, mat):
    m.box((x0, y0, z0), (x0 + w, y1, z1), mat)
    m.box((x1 - w, y0, z0), (x1, y1, z1), mat)
    m.box((x0 + w, y0, z0), (x1 - w, y1, z0 + w), mat)
    m.box((x0 + w, y0, z1 - w), (x1 - w, y1, z1), mat)


def shell(L):
    D, W, H = L.D, L.W, L.H
    r = D["room"]
    m = Mesh("Floor_Main")
    m.box((L.x0, L.y0, -.05), (L.x1, 0, 0), "floor", 0)
    m.box((L.pw, L.py1, -.05), (L.pe, L.y0, 0), "floor", 0)
    m.done(TEX)
    m = Mesh("Floor_Passage")
    m.box((L.pw, L.py0, -.05), (L.x1, L.py1, 0), "floor_passage", 0)
    m.done(TEX)
    m = Mesh("Ceiling_Main")
    m.box((L.x0, L.y0, H), (L.x1, 0, H + .05), "ceiling", 0)
    m.done(TEX)
    m = Mesh("Ceiling_Passage")
    m.box((L.pw, L.py0, L.ph), (L.x1, L.py1, L.ph + .05), "ceiling", 0)
    m.done(TEX)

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
    m.done(TEX)
    collide(L.x0 - W, 0, d["x0"], W)
    collide(d["x1"], 0, L.x1 + W, W)

    m = Mesh("Wall_Left")
    m.box((L.x0 - W, L.y0 - W, 0), (L.x0, 0, H), "wall", 0)
    m.done(TEX)
    m = Mesh("Wall_Right")
    m.box((L.x1, L.py0, 0), (L.x1 + W, 0, H), "wall", 0)
    m.done(TEX)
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
    m.done(TEX)
    collide(L.x0, L.py1, L.pw, L.y0)
    collide(L.pe, L.py1, L.x1, L.y0)

    m = Mesh("Skirting")
    s, t = r["skirting"], .01
    m.box((L.x0, -t, 0), (d["x0"] - .05, 0, s), "skirting", .002)
    m.box((d["x1"] + .05, -t, 0), (L.x1, 0, s), "skirting", .002)
    m.box((L.x0, L.y0, 0), (L.x0 + t, -t, s), "skirting", .002)
    m.box((L.x1 - t, L.y0, 0), (L.x1, -t, s), "skirting", .002)
    m.box((L.pe, L.y0, 0), (L.x1 - t, L.y0 + t, s), "skirting", .002)
    e = D["entry_door"]
    m.box((e["x1"] + .04, L.py0, 0), (L.pc, L.py0 + t, s), "skirting", .002)
    m.done(TEX)


def balcony_door(L):
    d = L.D["balcony_door"]
    x0, x1, h, tt = d["x0"], d["x1"], d["height"], d["transom_top"]
    W, f = L.W, .045
    m = Mesh("BalconyDoor_Frame")
    for x in (x0, x1 - f):
        m.box((x, .01, 0), (x + f, .08, tt), "white_frame")
    m.box((x0 + f, .01, tt - f), (x1 - f, .08, tt), "white_frame")
    m.box((x0 + f, .01, h), (x1 - f, .08, h + .05), "white_frame")
    # 墙面上一圈盖板
    for a, b in (((x0 - .045, -.008, 0), (x0 + .01, .004, tt + .045)), ((x1 - .01, -.008, 0), (x1 + .045, .004, tt + .045)), ((x0 + .01, -.008, tt - .01), (x1 - .01, .004, tt + .045))):
        m.box(a, b, "white_frame")
    m.box((x0 + f, .04, h + .05), (x1 - f, .046, tt - f), "glass", 0)
    m.box((x0, 0, -.03), (x1, W, .004), "granite", 0)
    m.done(TEX)
    # 门扇：合页在右侧（从室内看），向阳台外开
    lx0, lx1, z0, z1 = x0 + f + .003, x1 - f - .003, .012, h - .004
    s = .06
    m = Mesh("BalconyDoor_Leaf", (lx1, .075, 0), dict(kind="door", axis="z", open_deg=-155, label="阳台门"))
    y0, y1 = .03, .07
    m.box((lx0, y0, z0), (lx0 + s, y1, z1), "white_frame")
    m.box((lx1 - s, y0, z0), (lx1, y1, z1), "white_frame")
    b0, b1 = d["bars"]
    for z, k in ((z0, .075), (b0 - .03, .06), (b1 - .03, .06), (z1 - s, s)):
        m.box((lx0 + s, y0, z), (lx1 - s, y1, z + k), "white_frame")
    m.box((lx0 + s, .047, b1 + .03), (lx1 - s, .053, z1 - s), "glass", 0)
    m.box((lx0 + s, .047, b0 + .03), (lx1 - s, .053, b1 - .03), "frosted", 0)
    m.box((lx0 + s, .047, z0 + .075), (lx1 - s, .053, b0 - .03), "frosted", 0)
    hz = d["handle_z"]
    for y, sg in ((y0, -1), (y1, 1)):
        m.box((lx0 + .012, y, hz - .11), (lx0 + .042, y + sg * .008, hz + .08), "alu")
        m.tube([(lx0 + .027, y, hz), (lx0 + .027, y + sg * .045, hz), (lx0 + .05, y + sg * .05, hz), (lx0 + .14, y + sg * .05, hz)], .008, "alu")
    for z in (.25, h - .25):
        m.cyl((lx1 + .004, .078, z), (lx1 + .004, .078, z + .09), .008, "black", 10)
    m.done(TEX)


def windows(L):
    w = L.D["windows"]
    for s in ("left", "right"):
        m = Mesh(f"Window_{s.capitalize()}")
        for z in ("lower", "upper"):
            x0, x1, (z0, z1) = w[s]["x0"], w[s]["x1"], w[z]
            frame(m, x0, x1, z0, z1, .035, .085, .035, "cream_frame")
            c = (x0 + x1) / 2
            m.box((c - .02, .04, z0 + .035), (c + .02, .08, z1 - .035), "cream_frame")
            m.box((x0 + .03, .058, z0 + .03), (x1 - .03, .062, z1 - .03), "glass", 0)
            m.box((x0 - .015, -.012, z0 - .02), (x1 + .015, .035, z0), "white", .003)
        m.done(TEX)


def curtains(L):
    """蓝色窗帘，每侧一幅，轨道在上方。"""
    for name, x0, x1, tie in (("Curtain_Left", L.x0 + .05, -1.08, .0), ("Curtain_Right", .56, 1.34, .40)):
        zt, zb, y = 2.68, .47, -.07
        m = Mesh(name, ((x0 + x1) / 2, y, zt), dict(kind="curtain", label="窗帘"))

        def fn(u, v, x0=x0, x1=x1, tie=tie):
            z = zt + (zb - zt) * v
            x = x0 + (x1 - x0) * u + tie * v ** 1.3 * (1 - u) + .3 * tie * v ** 2 * u
            a = .03 + .012 * v
            return (x, y + a * math.sin(u * 2 * math.pi * 7 + .7 * math.sin(v * 3)) + .01 * math.sin(v * 7 + u * 9), z)

        m.sheet(fn, 84, 12, "curtain", .003, (1, 1))
        m.done(TEX)
        m = Mesh(name + "_Rail")
        m.cyl((x0 - .03, y, zt + .015), (x1 + .06, y, zt + .015), .009, "white", 10)
        for x in (x0, x1 + .03):
            m.box((x - .01, y, zt), (x + .01, 0, zt + .03), "white")
        m.done(TEX)


def entry_door(L):
    D = L.D["entry_door"]
    x0, x1, h, tt = D["x0"], D["x1"], D["height"], D["transom_top"]
    y, W, H = L.py0, L.W, L.ph
    m = Mesh("Wall_Entry")
    wall_with_holes(m, "y", y - W, y, L.pw - W, L.x1 + W, 0, H + .05, [(x0 - .04, x1 + .04, 0, tt + .04)], "wall")
    m.done(TEX)
    collide(L.pw - W, y - W, L.x1 + W, y)
    f = .04
    m = Mesh("EntryDoor_Frame")
    m.box((x0 - f, y - .1, 0), (x0, y + .012, tt + f), "door_wood")
    m.box((x1, y - .1, 0), (x1 + f, y + .012, tt + f), "door_wood")
    m.box((x0, y - .1, tt), (x1, y + .012, tt + f), "door_wood")
    m.box((x0, y - .1, h + .006), (x1, y + .012, h + .066), "door_wood")
    n = 13
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        m.box((x - .008, y - .05, h + .066), (x + .008, y - .035, tt), "alu", .001)
    m.box((x0, y - .085, h + .066), (x1, y - .08, tt), "dark_glass", 0)
    m.done(TEX)
    # 门外走廊：没有照片，只放一个暗色背板挡光
    o = Mesh("Corridor_Blocker", atlas="none")
    o.box((x0 - .3, y - 1.2, -.1), (x1 + .3, y - W - .001, -.02), "dark_grey", 0)
    o.box((x0 - .3, y - 1.25, -.1), (x1 + .3, y - 1.2, H), "dark_grey", 0)
    o.box((x0 - .04, y - .11, -.02), (x1 + .04, y - .06, .004), "granite", 0)
    o.box((x0 - .3, y - 1.2, H), (x1 + .3, y - W - .001, H + .05), "dark_grey", 0)
    for x in (x0 - .35, x1 + .3):
        o.box((x, y - 1.2, -.1), (x + .05, y - W - .001, H), "dark_grey", 0)
    o.done(TEX)
    # 门扇：合页在西侧（面向大门时的右手边），向内开
    m = Mesh("EntryDoor_Leaf", (x0 + .004, y - .005, 0), dict(kind="door", axis="z", open_deg=88, label="大门"))
    a, b, yb, yf = x0 + .004, x1 - .004, y - .05, y - .005
    m.box((a, yb, .008), (b, yf, h), "door_wood")
    c, dw = (a + b) / 2, b - a

    def ridge(pts, r=.006):
        pts = [(p[0], yf - .0025, p[2]) for p in pts]
        m.tube(pts, r, "door_wood", 6, closed=True)

    def rect(cx, z0, z1, w):
        for k in (0, .02):
            ridge([(cx - w / 2 + k, yf - .0025, z0 + k), (cx + w / 2 - k, yf - .0025, z0 + k), (cx + w / 2 - k, yf - .0025, z1 - k), (cx - w / 2 + k, yf - .0025, z1 - k)], .006)

    # 压花：下部大框、四个小框、上部拱形
    rect(c, .16, 1.13, dw * .60)
    for sx in (-1, 1):
        rect(c + sx * .095, .25, .60, .13)
        rect(c + sx * .095, .68, 1.0, .13)
    for k in (0, .025):
        w = dw * .32 - k
        ridge([(c - w, yf, 1.24 + k), (c + w, yf, 1.24 + k), (c + w, yf, 1.60), (c + w - .05, yf, 1.655 - k), *[(p[0], yf, p[2]) for p in arc((c, 0, 1.60 - k), w - .06, 20, 160, 10)], (c - w + .05, yf, 1.655 - k), (c - w, yf, 1.60)])
    # 黑色门锁（把手在东侧）
    hz, lx = D["handle_z"], x1 - .065
    m.box((lx - .028, yf, hz - .17), (lx + .028, yf + .018, hz + .13), "black", .004)
    m.tube([(lx, yf + .015, hz), (lx, yf + .055, hz), (lx - .03, yf + .06, hz), (lx - .12, yf + .06, hz)], .010, "black")
    m.cyl((lx, yf + .017, hz - .065), (lx, yf + .021, hz - .065), .008, "gold", 12)
    for z in (.25, 1.0, 1.70):
        m.cyl((x0 - .002, yf + .008, z), (x0 - .002, yf + .008, z + .12), .008, "alu", 10)
    # 告示：不可读的替代图案
    px0, px1, pz0, pz1 = c - .135, c + .155, 1.185, 1.595
    m.add([(px1, yf + .011, pz0), (px0, yf + .011, pz0), (px0, yf + .011, pz1), (px1, yf + .011, pz1)], [(0, 1, 2, 3)], "notice", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)


def fixtures(L):
    D, H = L.D, L.H
    li = D["lights"]
    for i, y in enumerate(li["tube_y"]):
        x, n = D["room"]["aisle_center_x"], li["tube_length"] / 2
        m = Mesh(f"Light_Tube_{i + 1}", (x, y, H), dict(kind="light", label="日光灯"))
        m.box((x - n, y - .022, H - .035), (x + n, y + .022, H), "white")
        m.cyl((x - n + .02, y, H - .05), (x + n - .02, y, H - .05), .014, "tube_light", 12)
        for s in (-1, 1):
            m.box((x + s * n - .012, y - .018, H - .068), (x + s * n + .012, y + .018, H - .03), "white")
        m.done(TEX)
    m = Mesh("Light_Passage", ((L.pw + L.pc) / 2, L.py0 + 1.1, L.ph), dict(kind="light", label="通道灯"))
    m.lathe([(0, -.05), (.10, -.045), (.13, -.02), (.135, 0)], "tube_light", 28, ((L.pw + L.pc) / 2, L.py0 + 1.1, L.ph))
    m.done(TEX)

    # 吸顶摇头扇
    f = D["fans"]
    for i, y in enumerate(f["y"]):
        x = f["x"]
        z = H - .24
        b = Mesh(f"Fan_{i + 1}_Base", (x, y, H))
        b.cyl((x, y, H - .03), (x, y, H), .075, "white", 24, r2=.085)
        b.cyl((x, y, H - .10), (x, y, H - .03), .028, "white", 14)
        b.done(TEX)
        tilt = at(x, y, z + .06) @ rot("X", -38 if i == 0 else 40) @ rot("Y", 8)
        h = Mesh(f"Fan_{i + 1}_Head", (x, y, z + .06), dict(kind="fan_head", label="风扇"))
        with h.under(tilt):
            h.lathe([(0, -.04), (.055, -.04), (.07, .01), (.062, .08), (0, .09)], "white", 24)
            # 圆形网罩：两片带透明的弧面
            for sgn in (-1, 1):
                v, fc, uv, seg, R = [], [], [], 32, .2
                rr = [0.03, .10, .17, .2]
                zz = [-.105 if sgn < 0 else -.01, -.10 if sgn < 0 else -.02, -.085 if sgn < 0 else -.035, -.06]
                for q, zq in zip(rr, zz):
                    for k in range(seg):
                        a = 2 * math.pi * k / seg
                        v.append((q * math.cos(a), q * math.sin(a), zq))
                for a_ in range(3):
                    for k in range(seg):
                        q = (a_ * seg + k, a_ * seg + (k + 1) % seg, (a_ + 1) * seg + (k + 1) % seg, (a_ + 1) * seg + k)
                        q = q if sgn < 0 else q[::-1]
                        fc.append(q)
                        uv.append([(v[t][0] / R / 2 + .5, v[t][1] / R / 2 + .5) for t in q])
                h.add(v, fc, "fan_grille", True, uv)
            h.tube([(.2 * math.cos(a * math.pi / 16), .2 * math.sin(a * math.pi / 16), -.06) for a in range(32)], .005, "white", 6, closed=True)
            h.cyl((0, 0, -.112), (0, 0, -.10), .035, "white", 20)
        h.done(TEX)
        c = tilt @ at(0, 0, -.06)
        bl = Mesh(f"Fan_{i + 1}_Blades", tuple(c.translation), dict(kind="fan_blades", label="扇叶", spin=[round(k, 4) for k in (c.to_3x3() @ __import__("mathutils").Vector((0, 0, 1)))]))
        with bl.under(c):
            bl.cyl((0, 0, -.02), (0, 0, .02), .03, "white", 16)
            for k in range(3):
                with bl.under(rot("Z", 120 * k)):
                    bl.sheet(lambda u, v: (.02 + .15 * u, (v - .5) * (.05 + .10 * math.sin(u * 2.2)), .022 * (v - .5)), 6, 4, "offwhite", .003)
        bl.done(TEX)

    a = D["ac"]
    m = Mesh("AirConditioner", ((a["x0"] + a["x1"]) / 2, 0, a["z0"]), dict(kind="ac", label="空调"))
    prof = [(0, a["z0"] + .02), (-.13, a["z0"]), (-.19, a["z0"] + .05), (-.205, a["z0"] + .10), (-.20, a["z1"] - .02), (-.18, a["z1"]), (0, a["z1"])]
    n = len(prof)
    v = [(a["x0"], y, z) for y, z in prof] + [(a["x1"], y, z) for y, z in prof]
    m.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i)[::-1] for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))], "white")
    m.box((a["x0"] + .04, -.165, a["z0"] + .012), (a["x1"] - .04, -.12, a["z0"] + .016), "dark_grey")
    m.box((a["x0"] + .02, -.2075, a["z0"] + .10), (a["x1"] - .02, -.2, a["z0"] + .104), "dark_grey", 0)
    m.box((a["x1"] - .1, -.2085, a["z0"] + .13), (a["x1"] - .085, -.2, a["z0"] + .136), "red", 0)
    m.done(TEX)

    m = Mesh("Switches_Pipes", props=dict(kind="switch", label="开关"))
    # 照片 9：通道口墙上的两个开关
    for x in (-.37, -.46):
        m.box((x - .041, L.y0, 1.37 - .043), (x + .041, L.y0 + .014, 1.37 + .043), "white", .004)
        m.cyl((x, L.y0 + .012, 1.37), (x, L.y0 + .019, 1.37), .02, "white", 18)
    # 照片 1：阳台门右侧开关；照片 8：鞋架上方开关
    m.box((.53, -.02, 1.38), (.62, 0, 1.465), "white", .005)
    m.box((L.pw, L.py0 + .60, 1.33), (L.pw + .012, L.py0 + .64, 1.42), "white", .003)
    # 通道口上方的白色水管
    y, z = L.y0 + .02, 2.26
    m.tube([(L.x0, y, z), (L.pw - .03, y, z), (L.pw + .02, y, z)], .012, "white", 8)
    px = L.pw + .05
    m.tube([(px, L.y0 + .05, L.ph - .22), (px, L.y0 + .05, L.ph + .02), (px - .03, L.y0 + .06, L.ph + .06), (px - .2, L.y0 + .11, L.ph + .07)], .025, "white", 12)
    # 黑色电线
    m.tube([(L.fe, L.y0 + .09, 2.42), (.3, L.y0 + .09, 2.50), (0, L.y0 + .09, 2.62), (-.5, L.y0 + .09, 2.64), (-.62, L.y0 + .085, 2.55), (-.66, L.y0 + .015, 2.30), (-.69, L.y0 + .015, 2.05), (-.70, L.y0 + .015, 1.6), (-.95, L.y0 + .015, 1.1), (-1.2, L.y0 + .015, .85)], .0045, "black", 6)
    # 照片 9：右排尽头墙上的配电箱
    m.box((1.18, L.y0, 1.32), (1.45, L.y0 + .012, 1.60), "grey_leg", .003)
    m.box((1.25, L.y0 + .012, 1.40), (1.43, L.y0 + .016, 1.50), "dark_grey", .002)
    m.tube([(1.12, L.y0 + .02, 1.68), (1.17, L.y0 + .02, 1.4), (1.30, L.y0 + .02, 1.15), (1.42, L.y0 + .03, .9)], .004, "black", 6)
    m.done(TEX)


TEX = None


def build(L, tex):
    global TEX
    TEX = tex
    for f in (shell, balcony_door, windows, curtains, entry_door, fixtures):
        f(L)
