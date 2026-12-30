"""床架、梯子、桌子、书架、椅子、大门边的柜子。"""
import math
from .geom import Mesh, collide, rot, at, rrect

TEX = None


def bunk_frame(L, side):
    """side=-1 左排，+1 右排。每排：靠窗上下铺 + 里侧上床下桌。"""
    b, lad = L.D["bed"], L.D["ladder"]
    f = L.fw if side < 0 else L.fe            # 前立柱外侧
    k = L.x0 + L.D["room"]["wall_gap"] if side < 0 else L.x1 - L.D["room"]["wall_gap"]
    s = side
    p = b["post"]
    n = "Left" if side < 0 else "Right"
    m = Mesh(f"Bunk_{n}_Frame")
    zt, zb, g = b["upper_rail_top"], b["upper_rail_bottom"], b["guard_top"]

    def post(x, y, z1):
        m.box((x, y, 0), (x + s * p, y - p, z1), "steel", .004)
        m.box((x - s * .003, y + .003, 0), (x + s * (p + .003), y - p - .003, .02), "black", .002)

    for y0, y1, lower in ((L.b0, L.b1, True), (L.b1, L.b2, False)):
        for y in (y0, y1 + p):
            post(f, y, 2.12)
            post(k - s * p, y, 2.12)
        # 上铺边梁、端梁
        for x in (f + s * .008, k - s * (p - .008)):
            m.box((x, y0 - p, zb), (x + s * .04, y1 + p, zt), "steel", .006)
        for y in (y0 - .01, y1 + .05):
            m.box((f + s * p, y, zb), (k - s * p, y - .04, zt), "steel", .006)
        # 床板横撑
        for i in range(1, 5):
            y = y0 + (y1 - y0) * i / 5
            m.box((f + s * .05, y - .015, zb + .005), (k - s * .05, y + .015, zb + .035), "steel")
        # 护栏：靠梯子的一端留口
        ga, gb = (y0 - .03, y1 + .32) if lower else (y0 - .36, y1 + .03)
        x = f + s * p / 2
        r = .10
        pts = [(x, ga, zt)] + [(x, ga - r + r * math.cos(a), g - r + r * math.sin(a)) for a in [i * math.pi / 8 for i in range(5)]]
        pts += [(x, gb + r - r * math.cos(a), g - r + r * math.sin(a)) for a in [(4 - i) * math.pi / 8 for i in range(5)]] + [(x, gb, zt)]
        m.tube(pts, .014, "steel", 10)
        for i in range(1, 5):
            y = ga + (gb - ga) * i / 5
            m.cyl((x, y, zt), (x, y, g), .010, "steel", 8)
        # 后护栏和两端护栏
        for y in (y0 - p / 2, y1 + p / 2):
            m.cyl((f + s * p, y, g), (k - s * p, y, g), .012, "steel", 8)
        m.cyl((k - s * p / 2, y0 - p, g), (k - s * p / 2, y1 + p, g), .012, "steel", 8)
        if lower:
            lt = b["lower_rail_top"]
            for x in (f + s * .008, k - s * (p - .008)):
                m.box((x, y0 - p, lt - .07), (x + s * .04, y1 + p, lt), "steel", .005)
            for y in (y0 - .01, y1 + .05):
                m.box((f + s * p, y, lt - .07), (k - s * p, y - .04, lt), "steel", .005)
                m.box((f + s * p, y - .01, b["end_rail"] - .035), (k - s * p, y - .03, b["end_rail"]), "steel")
        else:
            # 桌架横梁
            for y in (y0 - .02, y1 + .05):
                m.box((f + s * p, y, .30), (k - s * p, y - .03, .335), "steel")
    m.done(TEX)
    collide(f, L.b0, k, L.b1, 0, 1.0)
    for y in (L.b1, L.b2 + p):
        collide(f, y, f + s * p, y - p, 0, 2.0)
    collide(f, L.b1 + p, f + s * p, L.b1, 0, 2.0)

    # 床板
    m = Mesh(f"Bunk_{n}_Boards")
    gap = .012 if side > 0 else .004
    for y0, y1, zz in ((L.b0, L.b1, zb + .04), (L.b1, L.b2, zb + .04), (L.b0, L.b1, b["lower_rail_top"] - .03)):
        cnt = 6
        w = (abs(k - f) - .10) / cnt
        for i in range(cnt):
            x = f + s * (.05 + i * w)
            m.box((x, y0 - .05, zz), (x + s * (w - gap), y1 + .05, zz + .016), "planks", .002)
    m.done(TEX)

    # 梯子：斜靠，顶端弯钩挂在边梁上
    yc = L.b0 - lad["center_from_window"]
    out, hw = lad["foot_out"], lad["width"] / 2
    m = Mesh(f"Ladder_{n}", (f, yc, zt), dict(kind="ladder", label="梯子"))
    fx = lambda z: f - s * (.02 + out * (1 - z / 1.80))
    for dy in (-hw, hw):
        y = yc + dy
        m.tube([(fx(0), y, 0), (fx(1.80), y, 1.80), (fx(1.9), y, 1.90), (f + s * .005, y, 1.955), (f + s * .04, y, 1.965), (f + s * .075, y, 1.94), (f + s * .085, y, 1.88), (f + s * .085, y, zt - .01)], .0175, "steel", 10)
        m.cyl((fx(0), y, 0), (fx(.03), y, .03), .021, "black", 10)
    for z in lad["rungs"]:
        x = fx(z)
        o = [(x + s * .03 * -1 * 0, yc + hw), ]
        pts = []
        for i in range(11):
            u = i / 10
            pts.append((x - s * (.012 + .045 * math.sin(u * math.pi)), yc - hw + 2 * hw * u))
        pts += [(x + s * .02, yc + hw), (x + s * .02, yc - hw)]
        if sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) < 0:
            pts.reverse()
        with m.under(at(0, 0, z - .012)):
            m.prism(pts, .018, "steel_plate")
    m.done(TEX)
    xa = fx(0)
    collide(min(xa, f), yc - hw - .02, max(xa, f), yc + hw + .02, 0, 1.9)


def loft_desk(L, side):
    """上床下桌：两张桌子连成一排，靠墙一组书架。"""
    q, b = L.D["loft"], L.D["bed"]
    s = side
    w = L.x0 if side < 0 else L.x1
    n = "Left" if side < 0 else "Right"
    ya, yb = L.b1 - .03, L.b2 + .06
    dz, dd = q["desk_z"], q["desk_depth"]
    fx = w - s * dd
    m = Mesh(f"Desk_{n}")
    m.box((w - s * .005, ya, dz - .03), (fx, yb, dz), "laminate", .004)
    m.box((fx + s * .02, ya - .02, dz - .13), (fx + s * .038, yb + .02, dz - .03), "laminate")
    ym = (ya + yb) / 2
    for y in (ya, ym + .01, yb + .02):
        m.box((w - s * .005, y, 0), (fx + s * .05, y - .02, dz - .03), "laminate")
    m.box((w - s * .005, ya - .02, .35), (w - s * .02, yb + .02, dz - .03), "laminate")
    m.done(TEX)
    collide(w, ya, fx, yb, 0, 1.6)

    # 书架
    d, zt = q["shelf_depth"], q["shelf_top"]
    m = Mesh(f"Bookshelf_{n}")
    sf = w - s * d
    t = .018
    e = w - s * .004
    m.box((e, ya, dz), (sf, ya - t, zt), "laminate")
    m.box((e, yb + t, dz), (sf, yb, zt), "laminate")
    m.box((e, ya - t, zt - t), (sf, yb + t, zt), "laminate")
    m.box((e, ya - t, dz), (e - s * .008, yb + t, zt - t), "laminate", 0)
    cols = [.0, .27, .5, .73, 1.0]
    ys = [ya + (yb - ya) * c for c in cols]
    for y in ys[1:-1]:
        m.box((e - s * .008, y + t / 2, dz), (sf, y - t / 2, zt - t), "laminate")
    for z in q["shelf_boards"]:
        m.box((e - s * .008, ya - t, z - t), (sf + s * .004, yb + t, z), "laminate")
    m.done(TEX)


def chair(L, name, x, y, deg):
    """蓝色塑料椅：弧形靠背从两侧扶手连到椅面。deg=0 时坐着的人面朝 +y。"""
    m = Mesh(name, (x, y, 0), dict(kind="chair", label="椅子"))
    c = "chair_blue"
    with m.under(at(x, y, 0) @ rot("Z", deg)):
        # 椅面：略凹
        o = rrect(.43, .42, .11, 6)
        N = len(o)
        v, f = [], []
        rings = [1.0, .97, .75, .4, 0.0]
        for q in rings:
            for px, py in o:
                zz = .45 - .016 * (1 - q * q) + (-.008 if q == 1 else 0)
                v.append((px * q, py * q, zz))
        for i in range(len(rings) - 1):
            for k in range(N):
                a, b_ = i * N + k, i * N + (k + 1) % N
                f.append((a, b_, b_ + N, a + N))
        m.add(v, f, c, True)
        m.add([(p[0], p[1], .442) for p in o] + [(p[0] * .98, p[1] * .98, .418) for p in o], [(k, N + k, N + (k + 1) % N, (k + 1) % N) for k in range(N)] + [tuple(range(2 * N - 1, N - 1, -1))], c, False)
        # 腿：上粗下细外撇
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.tube([(sx * .175, sy * .165, .43), (sx * .19, sy * .185, .34), (sx * .215, sy * .22, 0)], .023, c, 10, r2=.013)
        # 后腿向上延伸成扶手柱
        for sx in (-1, 1):
            m.tube([(sx * .18, -.17, .42), (sx * .205, -.205, .52), (sx * .215, -.225, .62), (sx * .215, -.215, .70)], .021, c, 10, r2=.018)

        # 靠背：一条弧形宽带，两端向前收
        def back(u, v):
            a = math.radians(172 + 196 * u)
            R = .245
            e = abs(u - .5) * 2
            h = .135 * (1 - .62 * e ** 2.2)
            z = .765 - .045 * e ** 2
            return (R * math.cos(a) * .98, -.03 + R * math.sin(a) * (.92 + .06 * v), z + (v - .5) * h)

        m.sheet(back, 36, 5, c, .016)
    m.done(TEX)
    collide(x - .22, y - .22, x + .22, y + .22, 0, .8, tag=name)


def cabinets(L):
    """通道左侧：三列上下共六个柜子 + 靠大门一列开放格。"""
    c = L.D["cabinets"]
    x0, x1, y0, y1 = L.pc, L.x1 - .004, L.py0 + .012, L.py1 - .005
    t, top, sp = .018, c["top"], c["split"]
    ys = [y0 + c["open_shelf"] + (y1 - y0 - c["open_shelf"]) * i / 3 for i in range(4)]
    m = Mesh("Cabinet_Body")
    m.box((x0 + .02, y0, 0), (x1, y1, c["shelves"][0]), "laminate")
    m.box((x0 + .02, y0, top - t), (x1, y1, top), "laminate")
    m.box((x1 - .008, y0, .06), (x1, y1, top - t), "laminate", 0)
    for y in [y0] + ys:
        yy = min(y, y1 - t)
        m.box((x0 + (.0 if y in (y0, ys[0]) else .02), yy, c["shelves"][0]), (x1 - .008, yy + t, top - t), "laminate")
    for z in c["shelves"][1:]:
        m.box((x0 + .004, y0 + t, z - t), (x1 - .008, ys[0], z), "laminate")
    m.box((x0 + .02, ys[0], sp - t), (x1 - .008, y1, sp), "laminate")
    if top < L.ph:
        m.box((x0 + .03, y0, top), (x1, y1, L.ph), "wall", 0)
    m.done(TEX)
    collide(x0, y0, x1, y1)
    # 门：中间一对对开，第三扇合页在靠房间一侧（照片 8 的把手位置）
    hinge_far = [True, False, False]  # True=合页在靠大门一侧
    for row, (z0, z1, hz) in enumerate(((c["shelves"][0], sp - .004, .88), (sp + .004, top, 1.49))):
        for i in range(3):
            a, b = ys[i] + .003 + (t if i == 0 else 0), ys[i + 1] - .003
            py = a if hinge_far[i] else b
            nm = f"Cabinet_{'Lower' if row == 0 else 'Upper'}_{i + 1}"
            m = Mesh(nm, (x0, py, z0), dict(kind="cabinet_door", axis="z", open_deg=100 if hinge_far[i] else -100, label="柜门"))
            m.box((x0, a, z0), (x0 + .018, b, z1), "laminate", .002)
            hy = (b - .045) if hinge_far[i] else (a + .045)
            h = .055
            m.tube([(x0, hy, hz + h), (x0 - .022, hy, hz + h - .008), (x0 - .03, hy, hz + h - .03), (x0 - .03, hy, hz - h + .03), (x0 - .022, hy, hz - h + .008), (x0, hy, hz - h)], .0055, "alu", 8)
            m.done(TEX)


def build(L, tex):
    global TEX
    TEX = tex
    for s in (-1, 1):
        bunk_frame(L, s)
        loft_desk(L, s)
    cabinets(L)
    # 位置来自照片 1、2、6、9
    chair(L, "Chair_1", .12, -.74, -100)
    chair(L, "Chair_2", -.12, -3.0, -62)
    chair(L, "Chair_3", .93, -3.95, -80)
    chair(L, "Chair_4", -.80, -3.95, 95)
