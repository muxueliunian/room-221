"""床架和梯子：方管立柱、挂钩连接片、螺栓、焊缝、端盖、床板、带花纹的踏板。"""
import math
import numpy as np
from lib.geom import Mesh, collide, at, rot


def weld(m, pts, r=.0035):
    """一小段鱼鳞焊缝"""
    P = [np.array(p, float) for p in pts]
    out, rad = [], []
    for a, b in zip(P[:-1], P[1:]):
        n = max(2, int(np.linalg.norm(b - a) / .004))
        out += [a + (b - a) * k / n for k in range(n)]
    out.append(P[-1])
    m.tube([tuple(p) for p in out[:: max(1, len(out) // 14)]], r, "weld", 5)


def bolt(m, p, axis, r=.0075, mat="bolt"):
    """圆头内六角螺栓 + 垫片。axis 为朝外的方向（x/y/z，带符号）"""
    ax = {"x": rot("Y", 90), "-x": rot("Y", -90), "y": rot("X", -90), "-y": rot("X", 90), "z": rot("X", 0)}[axis]
    with m.under(at(*p) @ ax):
        m.lathe([(r * 1.45, 0), (r * 1.45, .0014), (r, .0016), (r * .96, .0042), (r * .55, .0062), (r * .45, .0062), (r * .45, .0040), (0, .0040)], mat, 14)


def tube_box(m, a, b, mat="steel", r=.0055):
    m.box(a, b, mat, r)


def frame(L, side):
    b = L.D["bed"]
    f = L.fw if side < 0 else L.fe
    k = L.x0 + L.D["room"]["wall_gap"] if side < 0 else L.x1 - L.D["room"]["wall_gap"]
    s, p = side, b["post"]
    n = "Left" if side < 0 else "Right"
    m = Mesh(f"Bunk_{n}_Frame")
    zt, zb, g = b["upper_rail_top"], b["upper_rail_bottom"], b["guard_top"]
    top = 2.12

    def post(x, y):
        tube_box(m, (x, y, .012), (x + s * p, y - p, top))
        cx, cy = x + s * p / 2, y - p / 2
        m.box((cx - p / 2 - .0015, cy - p / 2 - .0015, 0), (cx + p / 2 + .0015, cy + p / 2 + .0015, .028), "rubber", .004)       # 橡胶脚套
        m.box((cx - p / 2 + .001, cy - p / 2 + .001, top - .001), (cx + p / 2 - .001, cy + p / 2 - .001, top + .006), "black", .003)  # 顶端堵头

    def bracket(x, y, z, into):
        """边梁两端的挂钩片：贴在立柱上，两颗螺栓。into 为边梁延伸方向（±1，沿 y）"""
        h = zt - zb
        y0, y1 = y, y - p
        m.box((x - s * .0035, max(y0, y1) - .006, z - .012), (x + s * .001, min(y0, y1) + .006, z + h + .040), "steel", .002)
        for dz in (.018, h + .018):
            bolt(m, (x - s * .0035, (y0 + y1) / 2, z + dz), "-x" if s > 0 else "x")
        # 冲压的挂钩孔
        for dz in (.045,):
            m.box((x - s * .0040, (y0 + y1) / 2 - .009, z + dz - .010), (x - s * .0030, (y0 + y1) / 2 + .009, z + dz + .008), "gasket", 0)

    for y0, y1, lower in ((L.b0, L.b1, True), (L.b1, L.b2, False)):
        for y in (y0, y1 + p):
            post(f, y)
            post(k - s * p, y)
        # 上铺边梁：扁方管，外侧压一道筋
        for x, outer in ((f + s * .006, True), (k - s * .046, False)):
            tube_box(m, (x, y0 - p + .002, zb), (x + s * .040, y1 + p - .002, zt))
            if outer:
                m.molding([(x - s * .0002, y0 - p - .03, (zb + zt) / 2 - .014), (x - s * .0002, y1 + p + .03, (zb + zt) / 2 - .014), (x - s * .0002, y1 + p + .03, (zb + zt) / 2 + .014), (x - s * .0002, y0 - p - .03, (zb + zt) / 2 + .014)][::s],
                          [(0, 0), (.0025, -.0016), (.005, 0)], "steel", up=(-s, 0, 0))
                bracket(f, y0, zb, -1)
                bracket(f, y1 + p, zb, 1)
        for y in (y0 - .008, y1 + .048):
            tube_box(m, (f + s * p, y, zb), (k - s * p, y - .040, zt))
            for x in (f + s * p, k - s * p):
                q = s if x == f + s * p else -s
                weld(m, [(x + q * .001, y + .0005, zb + .004), (x + q * .001, y + .0005, zt - .004)])
                weld(m, [(x + q * .001, y - .0405, zb + .004), (x + q * .001, y - .0405, zt - .004)])
        # 床板横撑：角钢
        for i in range(1, 6):
            y = y0 + (y1 - y0) * i / 6
            m.box((f + s * .046, y - .014, zb + .034), (k - s * .046, y + .014, zb + .0375), "steel", .001)
            m.box((f + s * .046, y - .014, zb + .008), (k - s * .046, y - .0105, zb + .036), "steel", .001)
        # 前护栏：圆角弯管 + 竖杆
        ga, gb = (y0 - .03, y1 + .32) if lower else (y0 - .36, y1 + .03)
        x, r = f + s * p / 2, .10
        rad = .0135
        pts = [(x, ga, zt - .004)] + [(x, ga - r + r * math.cos(a), g - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)]
        pts += [(x, gb + r - r * math.cos(a), g - r + r * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 9)] + [(x, gb, zt - .004)]
        m.tube(pts, rad, "steel", 14)
        for yy in (ga, gb):
            weld(m, [(x + .0155 * math.cos(a), yy + .0155 * math.sin(a), zt + .0015) for a in np.linspace(0, 6.283, 12)], .0028)
        for i in range(1, 5):
            y = ga + (gb - ga) * i / 5
            m.box((x - .007, y - .010, zt - .002), (x + .007, y + .010, g - .006), "steel", .002)
            weld(m, [(x - .009, y - .012, zt + .001), (x - .009, y + .012, zt + .001)], .0024)
        # 端部、靠墙侧护栏
        for y in (y0 - p / 2, y1 + p / 2):
            m.cyl((f + s * p, y, g), (k - s * p, y, g), .0125, "steel", 12)
            for x_, q in ((f + s * p, s), (k - s * p, -s)):
                weld(m, [(x_ + q * .001, y + .014 * math.cos(a), g + .014 * math.sin(a)) for a in np.linspace(0, 6.283, 11)], .0024)
        m.cyl((k - s * p / 2, y0 - p, g), (k - s * p / 2, y1 + p, g), .0125, "steel", 12)
        if lower:
            lt = b["lower_rail_top"]
            for x, outer in ((f + s * .006, True), (k - s * .046, False)):
                tube_box(m, (x, y0 - p + .002, lt - .07), (x + s * .040, y1 + p - .002, lt))
                if outer:
                    for yy in (y0 - p / 2, y1 + p / 2):
                        m.box((f - s * .0035, yy - p / 2 + .006, lt - .080), (f + s * .001, yy + p / 2 - .006, lt + .020), "steel", .002)
                        for dz in (-.060, .004):
                            bolt(m, (f - s * .0035, yy, lt + dz), "-x" if s > 0 else "x")
            for i in range(1, 6):
                y = y0 + (y1 - y0) * i / 6
                m.box((f + s * .046, y - .014, lt - .035), (k - s * .046, y + .014, lt - .0315), "steel", .001)
            for y in (y0 - .008, y1 + .048):
                tube_box(m, (f + s * p, y, lt - .07), (k - s * p, y - .040, lt))
                tube_box(m, (f + s * p, y - .010, b["end_rail"] - .032), (k - s * p, y - .032, b["end_rail"]), r=.004)
                for x_, q in ((f + s * p, s), (k - s * p, -s)):
                    weld(m, [(x_ + q * .001, y - .009, b["end_rail"] - .030), (x_ + q * .001, y - .009, b["end_rail"] - .002)])
        else:
            for y in (y0 - .02, y1 + .05):
                tube_box(m, (f + s * p, y, .30), (k - s * p, y - .03, .335), r=.004)
    # 边梁顶面落的薄灰
    for y0, y1 in ((L.b1, L.b2),):
        m.add([(f + s * .010, y0 - .07, zt + .0006), (f + s * .042, y0 - .07, zt + .0006), (f + s * .042, y1 + .07, zt + .0006), (f + s * .010, y1 + .07, zt + .0006)][::-s], [(0, 1, 2, 3)], "dust")
    m.done()
    collide(f, L.b0, k, L.b1, 0, 1.0)
    for y in (L.b1, L.b2 + p):
        collide(f, y, f + s * p, y - p, 0, 2.0)
    collide(f, L.b1 + p, f + s * p, L.b1, 0, 2.0)

    # 床板：每块略有宽窄和高低，带钉子
    rng = np.random.default_rng(11 + side)
    m = Mesh(f"Bunk_{n}_Boards")
    for y0, y1, zz, gap in ((L.b0, L.b1, zb + .040, .004), (L.b1, L.b2, zb + .040, .013 if side > 0 else .004), (L.b0, L.b1, b["lower_rail_top"] - .030, .005)):
        cnt, x = 7, f + s * .049
        w = (abs(k - f) - .098) / cnt
        for i in range(cnt):
            a, dz = rng.uniform(-.002, .002), rng.uniform(0, .0015)
            xx = x + s * i * w
            with m.under(at(0, rng.uniform(-.004, .004), dz)):
                m.box((xx + s * (gap / 2 + a), y0 - .046, zz), (xx + s * (w - gap / 2 + a), y1 + .046, zz + .015), "planks", .0018)
            for j in (1, 5):
                y = y0 + (y1 - y0) * j / 6
                for q in (.3, .7):
                    m.cyl((xx + s * w * q, y, zz - .0012), (xx + s * w * q, y, zz + .0002), .0022, "bolt", 6)
    m.done()

    # 梯子
    lad = L.D["ladder"]
    yc = L.b0 - lad["center_from_window"]
    out, hw = lad["foot_out"], lad["width"] / 2
    m = Mesh(f"Ladder_{n}", (f, yc, zt), dict(kind="ladder", label="梯子"))
    fx = lambda z: f - s * (.020 + out * (1 - z / 1.80))
    R = .0175
    for dy in (-hw, hw):
        y = yc + dy
        hook = [(f + s * (.0325 - .0525 * math.cos(a)), y, 1.905 + .0525 * math.sin(a)) for a in np.linspace(0, math.pi, 12)]
        m.tube([(fx(.012), y, .012), (fx(.9), y, .9), (fx(1.72), y, 1.72), (fx(1.83), y, 1.83)] + hook + [(f + s * .085, y, zt + .012)], R, "steel", 16)
        m.lathe([(0, 0), (R + .003, 0), (R + .0038, .006), (R + .0030, .040), (R + .0004, .044)], "rubber", 18, (fx(.02), y, 0))
        m.cyl((f + s * .085, y, zt + .002), (f + s * .085, y, zt + .014), R + .0012, "rubber", 16)
    for z in lad["rungs"]:
        x = fx(z)
        nn = 16
        front = [(x - s * (.010 + .050 * math.sin(i / nn * math.pi) ** .85), yc - hw + .012 + (2 * hw - .024) * i / nn) for i in range(nn + 1)]
        back = [(x + s * .022, yc + hw - .012), (x + s * .022, yc - hw + .012)]
        o = front + back
        if sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o))) < 0:
            o.reverse()
        with m.under(at(0, 0, z - .003)):
            m.prism(o, .003, "steel_tread", 0)
        # 前缘下翻的裙边
        V = [(a, b, z) for a, b in front] + [(a, b, z - .022) for a, b in front] + [(a + s * .0025, b, z - .003) for a, b in front] + [(a + s * .0025, b, z - .022) for a, b in front]
        q = nn + 1
        F = [(i, q + i, q + i + 1, i + 1) for i in range(nn)] + [(2 * q + i, 2 * q + i + 1, 3 * q + i + 1, 3 * q + i) for i in range(nn)] + [(q + i, 3 * q + i, 3 * q + i + 1, q + i + 1) for i in range(nn)]
        m.add(V, [t[::-1] for t in F] if s < 0 else F, "steel", True)
        m.box((x + s * .022, yc - hw + .012, z - .018), (x + s * .0195, yc + hw - .012, z - .002), "steel", .0008)
        for dy in (-1, 1):
            y = yc + dy * (hw - .0165)
            weld(m, [(x - s * .014, y, z + .001), (x, y + dy * .003, z + .0015), (x + s * .014, y, z + .001)], .0036)
            weld(m, [(x - s * .012, y, z - .021), (x + s * .012, y, z - .019)], .0030)
    m.done()
    xa = fx(0)
    collide(min(xa, f), yc - hw - .02, max(xa, f), yc + hw + .02, 0, 1.9)
