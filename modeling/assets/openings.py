"""门窗：铝合金阳台门、推拉小窗、压花大门、厕所门。"""
import math
import numpy as np
from lib.geom import Mesh, at, rot, rrect, arc, collide
from .fixtures import alu_frame, hinge, lever, pane


def bar(m, a, b, mat="white_frame", groove=True):
    """铝型材横/竖料：两面各有一道浅槽"""
    m.box(a, b, mat, .0025)
    if not groove:
        return
    d = [abs(b[i] - a[i]) for i in range(3)]
    ln = max((0, 2), key=lambda i: d[i])
    w = 2 if ln == 0 else 0
    for y in (min(a[1], b[1]), max(a[1], b[1])):
        for q in (.22, .78):
            p0, p1 = [0, 0, 0], [0, 0, 0]
            c = min(a[w], b[w]) + d[w] * q
            p0[ln], p1[ln] = min(a[ln], b[ln]) + .003, max(a[ln], b[ln]) - .003
            p0[w], p1[w] = c - .0007, c + .0007
            p0[1], p1[1] = y - .0004, y + .0004
            m.box(p0, p1, "grey_leg", 0)


def balcony_door(L):
    d = L.D["balcony_door"]
    x0, x1, h, tt = d["x0"], d["x1"], d["height"], d["transom_top"]
    W, f = L.W, .045
    m = Mesh("BalconyDoor_Frame")
    for x in (x0, x1 - f):
        bar(m, (x, .010, 0), (x + f, .085, tt))
    bar(m, (x0 + f, .010, tt - f), (x1 - f, .085, tt))
    bar(m, (x0 + f, .010, h), (x1 - f, .085, h + .055))
    # 止口：门扇关上时压住的一圈凸边 + 毛条
    for a, b in (((x0 + f, .014, 0), (x0 + f + .010, .026, h)), ((x1 - f - .010, .014, 0), (x1 - f, .026, h)), ((x0 + f, .014, h - .010), (x1 - f, .026, h))):
        m.box(a, b, "white_frame", .001)
        m.box((a[0], .026, a[2]), (b[0], .029, b[2]), "gasket", 0)
    # 墙上盖口线：两级台阶
    p = [(x0, 0, 0), (x0, 0, tt), (x1, 0, tt), (x1, 0, 0)]
    m.molding([(q[0], .001, q[2]) for q in p], [(-.006, .0), (-.006, .010), (.018, .010), (.022, .006), (.044, .006), (.048, .0)], "white_frame", closed=False, up=(0, -1, 0))
    pane(m, x0 + f, x1 - f, h + .055, tt - f, .047, "glass")
    m.box((x0, 0, -.03), (x1, W, .004), "granite", .002)
    m.done()

    lx0, lx1, z0, z1 = x0 + f + .003, x1 - f - .003, .012, h - .004
    s, y0, y1 = .062, .031, .071
    m = Mesh("BalconyDoor_Leaf", (lx1, .080, 0), dict(kind="door", axis="z", open_deg=-155, label="阳台门"))
    bar(m, (lx0, y0, z0), (lx0 + s, y1, z1))
    bar(m, (lx1 - s, y0, z0), (lx1, y1, z1))
    b0, b1 = d["bars"]
    rows = [(z0, z0 + .080), (b0 - .031, b0 + .031), (b1 - .031, b1 + .031), (z1 - s, z1)]
    for a, b in rows:
        bar(m, (lx0 + s, y0, a), (lx1 - s, y1, b))
    for (a, b), mt in zip(((rows[0][1], rows[1][0]), (rows[1][1], rows[2][0]), (rows[2][1], rows[3][0])), ("frosted", "frosted", "glass")):
        pane(m, lx0 + s, lx1 - s, a, b, (y0 + y1) / 2, mt)
        for fy in (y0 + .010, y1 - .010):      # 玻璃压条，45 度斜面
            q = [(lx0 + s, fy, a), (lx1 - s, fy, a), (lx1 - s, fy, b), (lx0 + s, fy, b)]
            up = (0, -1 if fy < .05 else 1, 0)
            m.molding(q if fy < .05 else q[::-1], [(0, .007), (.004, .006), (.012, -.004)], "white_frame", up=up)
    lever(m, at(lx0 + .030, y0, d["handle_z"]) @ rot("Z", 180) @ __import__("mathutils").Matrix.Scale(-1, 4, (1, 0, 0)), (.032, .205), .118)
    lever(m, at(lx0 + .030, y1, d["handle_z"]), (.032, .205), .118)
    m.box((lx0 - .001, y0 + .012, d["handle_z"] - .10), (lx0 + .001, y1 - .012, d["handle_z"] + .08), "alu", 0)
    for z in (.22, 1.0, h - .32):
        hinge(m, (lx1 + .003, .080, z), .095, .0075, "black")
        m.box((lx1 - .040, y1, z + .006), (lx1 + .003, y1 + .0028, z + .089), "black", .0008)
    m.done()


def windows(L):
    w = L.D["windows"]
    for s in ("left", "right"):
        m = Mesh(f"Window_{s.capitalize()}")
        for k in ("lower", "upper"):
            x0, x1, (z0, z1) = w[s]["x0"], w[s]["x1"], w[k]
            f, c = .032, (x0 + x1) / 2
            for a, b in (((x0, .030, z0), (x0 + f, .100, z1)), ((x1 - f, .030, z0), (x1, .100, z1)), ((x0 + f, .030, z0), (x1 - f, .100, z0 + f)), ((x0 + f, .030, z1 - f), (x1 - f, .100, z1))):
                bar(m, a, b, "cream_frame")
            for y in (.050, .080):       # 下滑轨
                m.box((x0 + f, y - .0012, z0 + f), (x1 - f, y + .0012, z0 + f + .009), "cream_frame", .0004)
            # 两扇错开的推拉扇
            for i, (a, b, y) in enumerate(((x0 + f - .004, c + .018, .050), (c - .018, x1 - f + .004, .080))):
                t, g0, g1 = .030, z0 + f + .004, z1 - f + .006
                for p, q in (((a, y - .011, g0), (a + t, y + .011, g1)), ((b - t, y - .011, g0), (b, y + .011, g1)), ((a + t, y - .011, g0), (b - t, y + .011, g0 + t * 1.15)), ((a + t, y - .011, g1 - t), (b - t, y + .011, g1))):
                    bar(m, p, q, "cream_frame", False)
                pane(m, a + t, b - t, g0 + t * 1.15, g1 - t, y, "glass")
                hx = a + t / 2 if i == 0 else b - t / 2
                m.box((hx - .006, y - .0125, (g0 + g1) / 2 - .045), (hx + .006, y - .0105, (g0 + g1) / 2 + .045), "gasket", .0008)
            m.box((c - .010, .036, (z0 + z1) / 2 - .018), (c + .010, .044, (z0 + z1) / 2 + .018), "grey_leg", .002)     # 月牙锁
            m.tube([(c, .037, (z0 + z1) / 2 + .012), (c + .012, .031, (z0 + z1) / 2 + .016), (c + .018, .030, (z0 + z1) / 2 + .002)], .0035, "grey_leg", 8)
            m.box((x0 - .018, -.014, z0 - .024), (x1 + .018, .031, z0 + .001), "white", .005)
        m.done()


OGEE = [(0, 0), (.0025, .0040), (.006, .0058), (.0095, .0050), (.012, .0028), (.0145, .0034), (.017, .0022), (.019, 0)]


def entry_door(L):
    from lib.room import wall_with_holes
    D = L.D["entry_door"]
    x0, x1, h, tt = D["x0"], D["x1"], D["height"], D["transom_top"]
    y, W, H = L.py0, L.W, L.ph
    m = Mesh("Wall_Entry")
    wall_with_holes(m, "y", y - W, y, L.pw - W, L.x1 + W, 0, H + .05, [(x0 - .04, x1 + .04, 0, tt + .04)], "wall")
    m.done()
    collide(L.pw - W, y - W, L.x1 + W, y)
    f = .042
    m = Mesh("EntryDoor_Frame")
    for a, b in (((x0 - f, y - .105, 0), (x0, y - .002, tt + f)), ((x1, y - .105, 0), (x1 + f, y - .002, tt + f)), ((x0, y - .105, tt), (x1, y - .002, tt + f)), ((x0, y - .105, h + .006), (x1, y - .002, h + .062))):
        m.box(a, b, "door_wood", .003)
    # 门套线
    p = [(x0, y - .002, 0), (x0, y - .002, tt), (x1, y - .002, tt), (x1, y - .002, 0)]
    m.molding(p[::-1], [(-.0, 0), (0, .012), (.004, .016), (.012, .016), (.018, .011), (.034, .013), (.044, .010), (.048, 0)][::1], "door_wood", closed=False, up=(0, 1, 0))
    m.box((x0, y - .004, h + .004), (x1, y + .008, h + .064), "door_wood", .003)
    for a in ((x0, x0 + .012), (x1 - .012, x1)):
        m.box((a[0], y - .070, 0), (a[1], y - .056, h), "door_wood", .001)
    n = 13
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        m.cyl((x, y - .044, h + .060), (x, y - .044, tt + .002), .0075, "alu", 14)
    for z in (h + .11, tt - .05):
        m.box((x0, y - .047, z - .009), (x1, y - .041, z + .009), "alu", .001)
    pane(m, x0, x1, h + .062, tt, y - .083, "dark_glass")
    m.done()
    o = Mesh("Corridor_Blocker", atlas="none")
    o.box((x0 - .3, y - 1.2, -.1), (x1 + .3, y - W - .001, -.02), "dark_grey", 0)
    o.box((x0 - .3, y - 1.25, -.1), (x1 + .3, y - 1.2, H), "dark_grey", 0)
    o.box((x0 - .04, y - .11, -.02), (x1 + .04, y - .06, .004), "granite", 0)
    o.box((x0 - .3, y - 1.2, H), (x1 + .3, y - W - .001, H + .05), "dark_grey", 0)
    for x in (x0 - .35, x1 + .3):
        o.box((x, y - 1.2, -.1), (x + .05, y - W - .001, H), "dark_grey", 0)
    o.done()

    m = Mesh("EntryDoor_Leaf", (x0 + .004, y - .005, 0), dict(kind="door", axis="z", open_deg=88, label="大门"))
    a, b, yb, yf = x0 + .004, x1 - .004, y - .050, y - .005
    m.box((a, yb, .008), (b, yf, h), "door_wood", .003)
    c, dw = (a + b) / 2, b - a

    def emb(pts, prof=OGEE, k=1.0):
        """压花线条：朝室内（+y）凸出的 S 形截面"""
        m.molding([(p[0], yf - .0004, p[1]) for p in pts][::-1], [(o_ * k, u * k) for o_, u in prof], "door_wood", up=(0, 1, 0))

    def panel(cx, z0, z1, w, k=1.0):
        q = [(cx - w / 2, z0), (cx + w / 2, z0), (cx + w / 2, z1), (cx - w / 2, z1)]
        emb(q, k=k)
        t = .030 * k          # 中央鼓起的芯板，四边斜坡
        A = [(cx - w / 2 + t, yf - .0002, z0 + t), (cx + w / 2 - t, yf - .0002, z0 + t), (cx + w / 2 - t, yf - .0002, z1 - t), (cx - w / 2 + t, yf - .0002, z1 - t)]
        s_ = .012
        B = [(p[0] + s_ * (1 if p[0] < cx else -1), yf + .0035, p[2] + s_ * (1 if p[2] < (z0 + z1) / 2 else -1)) for p in A]
        m.add(A + B, [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)] + [(7, 6, 5, 4)], "door_wood")

    # 下部外框 + 四块芯板
    q = [(c - dw * .31, .14), (c + dw * .31, .14), (c + dw * .31, 1.125), (c - dw * .31, 1.125)]
    emb(q)
    for sx in (-1, 1):
        panel(c + sx * .108, .235, .600, .150, .85)
        panel(c + sx * .108, .665, 1.030, .150, .85)
    # 上部拱形：肩部内凹再起拱，内外两圈
    for k in (0, .036):
        w = dw * .335 - k
        s1 = [(c - w, 1.215 + k), (c + w, 1.215 + k), (c + w, 1.585 - k * .4)]
        sh = [(c + w - .055 + .055 * math.cos(t), 1.585 - k * .4 + .050 - .050 * math.sin(t) + .0) for t in np.linspace(0, 0, 1)]
        ar = [(p[0], p[2]) for p in arc((c, 0, 1.560 - k), w - .062, 14, 166, 20)]
        emb(s1 + sh + [(c + w - .030, 1.622 - k)] + ar + [(c - w + .030, 1.622 - k)] + [(c - w, 1.585 - k * .4)], k=.9)
    # 黑色执手锁
    hz, lx = D["handle_z"], x1 - .068
    lever(m, at(lx, yf, hz) @ __import__("mathutils").Matrix.Scale(-1, 4, (1, 0, 0)), (.058, .300), .118, "black", False)
    m.cyl((lx, yf + .006, hz - .072), (lx, yf + .013, hz - .072), .0105, "gold", 24)
    m.box((lx - .0011, yf + .0125, hz - .078), (lx + .0011, yf + .0136, hz - .066), "gasket", 0)
    for dz in (.125, -.125):
        m.cyl((lx, yf + .006, hz + dz), (lx, yf + .0078, hz + dz), .0042, "dark_grey", 12)
    for z in (.22, 1.0, 1.66):
        hinge(m, (x0 - .001, yf + .0075, z), .115, .0080, "alu")
    # 告示：塑封纸，略翘角；图案不可读
    X0, X1, Z0, Z1 = c - .135, c + .155, 1.185, 1.595
    m.sheet(lambda u, v: (X1 + (X0 - X1) * u, yf + .0105 + .0022 * math.sin(u * 5) * v + .006 * max(0, u - .9) * 10 * max(0, .1 - v) * 10, Z0 + (Z1 - Z0) * v), 10, 12, "notice", .0006, (1, 1), "paper")
    for x in (X0 + .02, X1 - .02):
        for z in (Z0 + .012, Z1 - .012):
            m.box((x - .016, yf + .0128, z - .008), (x + .016, yf + .0136, z + .008), "tape", 0)
    m.done()


def bathroom_door(L):
    D, W = L.D["bathroom"], L.W
    x1, d0, d1, dh = L.bx1, L.bdoor0, L.bdoor1, D["door_height"]
    f = .042
    m = Mesh("BathroomDoor_Frame", atlas="wet")
    for y in (d0, d1 - f):
        m.box((x1 - .012, y, 0), (x1 + W + .014, y + f, dh), "white_frame", .003)
        m.box((x1 + W + .012, y + (.012 if y == d0 else .010), 0), (x1 + W + .017, y + f - (.010 if y == d0 else .012), dh), "white_frame", .0015)
    m.box((x1 - .012, d0 + f, dh - f), (x1 + W + .014, d1 - f, dh), "white_frame", .003)
    m.box((x1, d0, -.02), (x1 + W, d1, .008), "granite", .003)
    m.done()
    a, b = d0 + f + .003, d1 - f - .003
    px = x1 + .03
    m = Mesh("BathroomDoor_Leaf", (px - .02, b, 0), dict(kind="door", axis="z", open_deg=-88, label="厕所门"), atlas="wet")
    s, q0, q1, z0, z1 = .058, px - .019, px + .019, .015, dh - f - .004
    for p, q in (((q0, a, z0), (q1, a + s, z1)), ((q0, b - s, z0), (q1, b, z1))):
        m.box(p, q, "white_frame", .0025)
    rows = [(z0, z0 + .075), (.93, .99), (z1 - s, z1)]
    for u, v in rows:
        m.box((q0, a + s, u), (q1, b - s, v), "white_frame", .0025)
    for (u, v) in ((rows[0][1], rows[1][0]), (rows[1][1], rows[2][0])):
        m.box((px - .0025, a + s, u), (px + .0025, b - s, v), "frosted", 0)
        for sg in (-1, 1):
            p = [(px + sg * .012, a + s, u), (px + sg * .012, b - s, u), (px + sg * .012, b - s, v), (px + sg * .012, a + s, v)]
            m.molding(p if sg > 0 else p[::-1], [(0, .006), (.004, .005), (.011, -.008)], "white_frame", up=(sg, 0, 0))
            p = [(px + sg * .0026, *q[1:]) for q in p]
            m.molding(p if sg > 0 else p[::-1], [(.009, .002), (.013, .0015), (.014, 0)], "gasket", up=(sg, 0, 0))
    M = __import__("mathutils").Matrix
    lever(m, at(q1, a + .029, 1.02) @ rot("Z", -90) @ M.Scale(-1, 4, (1, 0, 0)), (.030, .180), .110)
    lever(m, at(q0, a + .029, 1.02) @ rot("Z", 90), (.030, .180), .110)
    for z in (.22, 1.55):
        hinge(m, (px - .024, b + .002, z), .085, .0065, "alu")
    m.done()
