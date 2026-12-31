"""板式家具：书桌、书架、柜子。封边条、层板托、过线孔、踢脚。"""
import math
import numpy as np
from lib.geom import Mesh, collide, at, rot


def board(m, a, b, mat="laminate", band=None):
    """一块板 + 指定边的封边条。band: 'x-','x+','y-','y+','z+' 中的若干"""
    m.box(a, b, mat, .0012)
    x0, y0, z0 = (min(a[i], b[i]) for i in range(3))
    x1, y1, z1 = (max(a[i], b[i]) for i in range(3))
    t = .0008
    for e in band or ():
        q = dict(zip(("x-", "x+", "y-", "y+"), (((x0 - t, y0, z0), (x0, y1, z1)), ((x1, y0, z0), (x1 + t, y1, z1)), ((x0, y0 - t, z0), (x1, y0, z1)), ((x0, y1, z0), (x1, y1 + t, z1)))))[e]
        m.box(q[0], q[1], "edge_band", .0004)


def pin(m, p, d):
    """层板托：小金属销"""
    m.cyl(p, (p[0], p[1] + d * .010, p[2]), .0030, "chrome", 8)


def desk(L, side):
    q = L.D["loft"]
    s = side
    w = L.x0 if s < 0 else L.x1
    n = "Left" if s < 0 else "Right"
    e = "x+" if s < 0 else "x-"
    ya, yb = L.b1 - .03, L.b2 + .06
    dz, fx = q["desk_z"], w - s * q["desk_depth"]
    ym = (ya + yb) / 2
    m = Mesh(f"Desk_{n}")
    for a, b in ((ya, ym + .001), (ym - .001, yb)):
        board(m, (w - s * .005, a, dz - .025), (fx, b, dz), band=(e, "y+", "y-"))
        board(m, (fx + s * .024, a - .030, dz - .125), (fx + s * .040, b + .030, dz - .027), band=(e,))
        board(m, (fx + s * .045, a - .035, dz - .200), (w - s * .10, b + .035, dz - .185), band=(e,))       # 键盘下的搁板
        for y in (a, b + .018):
            board(m, (w - s * .005, y, .050), (fx + s * .045, y - .018, dz - .026), band=(e,))
            m.box((w - s * .02, y - .001, 0), (fx + s * .075, y - .017, .050), "edge_band", .001)
        m.box((w - s * .012, a - .02, .30), (w - s * .006, b + .02, dz - .027), "laminate", 0)
        # 过线孔
        c = (w - s * .33, (a + b) / 2 + .20)
        m.lathe([(.032, 0), (.032, .0025), (.026, .0032), (.0245, .0005)], "grey_leg", 28, (c[0], c[1], dz))
        m.cyl((c[0], c[1], dz - .001), (c[0], c[1], dz + .0006), .0246, "gasket", 24)
        # 桌底三合一连接件的圆盖
        for y in (a - .10, b + .10):
            m.cyl((fx + s * .030, y, dz - .0265), (fx + s * .030, y, dz - .0255), .007, "white", 12)
    m.done()
    collide(w, ya, fx, yb, 0, 1.6)

    d, zt = q["shelf_depth"], q["shelf_top"]
    m = Mesh(f"Bookshelf_{n}")
    sf, bk, t = w - s * d, w - s * .004, .018
    ys = [ya + (yb - ya) * c for c in (.0, .27, .5, .73, 1.0)]
    board(m, (bk, ya, dz), (sf, ya - t, zt), band=(e, "y+"))
    board(m, (bk, yb + t, dz), (sf, yb, zt), band=(e, "y-"))
    board(m, (bk, ya - .0005, zt), (sf + s * -.004, yb + .0005, zt + t), band=(e, "y+", "y-"))
    m.box((bk, ya - t, dz), (bk - s * .005, yb + t, zt), "laminate", 0)
    for y in ys[1:-1]:
        board(m, (bk - s * .005, y + t / 2, dz), (sf, y - t / 2, zt), band=(e,))
    cell = [ya - t] + [v for y in ys[1:-1] for v in (y + t / 2, y - t / 2)] + [yb + t]
    for i in range(4):
        a, b = cell[2 * i], cell[2 * i + 1]
        for z in q["shelf_boards"]:
            zz = z + (0 if i in (0, 3) else -.02 if i == 1 else .015)
            board(m, (bk - s * .006, a - .0006, zz - t), (sf + s * .006, b + .0006, zz), band=(e,))
            for x in (sf + s * .03, bk - s * .04):
                pin(m, (x, a, zz - t - .003), -1)
                pin(m, (x, b, zz - t - .003), 1)
        # 侧板上的一排调节孔
        for k in range(8):
            for x in (sf + s * .03,):
                m.cyl((x, a, dz + .12 + k * .09), (x, a - .0006, dz + .12 + k * .09), .0025, "gasket", 6)
    m.done()


def cabinets(L):
    c = L.D["cabinets"]
    x0, x1, y0, y1 = L.pc, L.x1 - .004, L.py0 + .012, L.py1 - .005
    t, top, sp = .018, c["top"], c["split"]
    ys = [y0 + c["open_shelf"] + (y1 - y0 - c["open_shelf"]) * i / 3 for i in range(4)]
    m = Mesh("Cabinet_Body")
    m.box((x0 + .025, y0, 0), (x1, y1, c["shelves"][0] - .001), "edge_band", .002)
    board(m, (x0 + .020, y0, c["shelves"][0]), (x1, y1, c["shelves"][0] + t), band=("x-",))
    board(m, (x0 + .020, y0, top - t), (x1, y1, top), band=("x-",))
    m.box((x1 - .006, y0, .06), (x1, y1, top - t), "laminate", 0)
    for y in [y0] + ys:
        yy = min(y, y1 - t)
        board(m, (x0 + (.0 if y in (y0, ys[0]) else .020), yy, c["shelves"][0]), (x1 - .006, yy + t, top - t), band=("x-",))
    for z in c["shelves"][1:]:
        board(m, (x0 + .004, y0 + t, z - t), (x1 - .006, ys[0], z), band=("x-",))
        for yy, d in ((y0 + t, 1), (ys[0], -1)):
            for x in (x0 + .04, x1 - .06):
                pin(m, (x, yy, z - t - .003), d)
    board(m, (x0 + .020, ys[0], sp - t), (x1 - .006, y1, sp), band=("x-",))
    if top < L.ph:
        m.box((x0 + .03, y0, top), (x1, y1, L.ph), "wall", 0)
    m.done()
    collide(x0, y0, x1, y1)
    far = [True, False, False]
    rng = np.random.default_rng(6)
    for row, (z0, z1, hz) in enumerate(((c["shelves"][0], sp - .0025, .88), (sp + .0025, top, 1.49))):
        for i in range(3):
            a, b = ys[i] + .0018 + (t if i == 0 else 0), ys[i + 1] - .0018
            py = a if far[i] else b
            m = Mesh(f"Cabinet_{'Lower' if row == 0 else 'Upper'}_{i + 1}", (x0, py, z0), dict(kind="cabinet_door", axis="z", open_deg=100 if far[i] else -100, label="柜门"))
            dz = rng.uniform(-.0012, .0012)
            board(m, (x0, a, z0 + dz), (x0 + .018, b, z1 + dz), band=("y-", "y+"))
            hy = (b - .042) if far[i] else (a + .042)
            h = .060
            # 弓形拉手：两脚带底座
            arch = [(x0 - .004, hy, hz + h)] + [(x0 - .004 - .027 * math.sin(k) ** .55, hy, hz + h * math.cos(k)) for k in np.linspace(.18, math.pi - .18, 14)] + [(x0 - .004, hy, hz - h)]
            m.tube(arch, .0052, "alu", 12)
            for q in (-h, h):
                m.cyl((x0 + .0005, hy, hz + q), (x0 - .005, hy, hz + q), .0085, "alu", 16)
            if row == 1 and i == 1:      # 挂锁鼻
                for yy in (a + .012,):
                    m.box((x0 - .0015, yy - .008, z0 + .05), (x0, yy + .008, z0 + .085), "chrome", .0006)
                    m.tube([(x0 - .001, yy - .004, z0 + .060), (x0 - .010, yy - .004, z0 + .060), (x0 - .010, yy + .004, z0 + .060), (x0 - .001, yy + .004, z0 + .060)], .0014, "chrome", 6)
            m.done()
