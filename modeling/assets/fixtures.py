"""风扇、空调、日光灯、开关插座、门窗五金。"""
import math
import numpy as np
from mathutils import Matrix
from lib.geom import Mesh, at, rot, rrect


def tube_light(m, x, y, H, n):
    """T8 支架灯：铁皮灯架、灯脚、灯管两端金属帽"""
    m.box((x - n, y - .020, H - .032), (x + n, y + .020, H), "white", .004)
    m.box((x - n + .03, y - .0205, H - .018), (x + n - .03, y + .0205, H - .0165), "grey_leg", 0)
    r, z = .0130, H - .054
    m.cyl((x - n + .035, y, z), (x + n - .035, y, z), r, "tube_light", 18)
    for s in (-1, 1):
        a = x + s * (n - .035)
        m.cyl((a, y, z), (a + s * .016, y, z), r + .0004, "alu", 18)
        for dz in (-.006, .006):
            m.cyl((a + s * .015, y, z + dz), (a + s * .024, y, z + dz), .0012, "chrome", 6)
        b = x + s * (n - .012)
        m.box((b - .009, y - .017, z - .018), (b + .009, y + .017, H - .028), "white", .003)
    m.box((x + n - .16, y - .012, H - .046), (x + n - .11, y + .012, H - .030), "offwhite", .003)


def fan(i, x, y, H, tilt, yaw):
    """吸顶摇头扇（照片 4、9）：吊座、弯臂、电机罩、钢丝网罩、三片扇叶。积了灰：钢丝和扇叶边缘发黑，中心盖发黄。"""
    b = Mesh(f"Fan_{i}_Base", (x, y, H))
    b.lathe([(0, -.044), (.052, -.044), (.074, -.034), (.082, -.012), (.082, 0)], "white", 32, (x, y, H))
    b.lathe([(.083, -.006), (.0845, -.003), (.083, 0)], "fan_hub", 32, (x, y, H))
    for k in range(3):
        a = k * 2.094 + .5
        b.cyl((x + .062 * math.cos(a), y + .062 * math.sin(a), H - .041), (x + .062 * math.cos(a), y + .062 * math.sin(a), H - .036), .004, "bolt", 8)
    b.done()
    zc = H - .185
    M = at(x, y, zc) @ rot("Z", yaw) @ rot("X", tilt)
    # 弯臂：从吊座下来，叉住电机
    h = Mesh(f"Fan_{i}_Head", (x, y, H - .044), dict(kind="fan_head", label="风扇"))
    with h.under(at(x, y, 0) @ rot("Z", yaw)):
        h.lathe([(0, H - .070), (.030, H - .070), (.036, H - .060), (.036, H - .044)], "white", 24)
        for s in (-1, 1):
            h.tube([(s * .006, 0, H - .062), (s * .040, 0, H - .068), (s * .070, 0, H - .090), (s * .082, 0, H - .130), (s * .080, 0, zc)], .0085, "fan_dusty", 10)
            h.cyl((s * .066, 0, zc), (s * .092, 0, zc), .014, "white", 16)
            h.cyl((s * .092, 0, zc), (s * .096, 0, zc), .007, "bolt", 6)
    R = .205
    with h.under(M):
        # 电机罩（局部 -z 为出风方向）
        h.lathe([(0, .088), (.030, .086), (.050, .074), (.062, .050), (.066, .015), (.064, -.012), (.050, -.018), (0, -.018)][::-1], "fan_dusty", 32)
        for k in range(14):
            a = k * 2 * math.pi / 14
            with h.under(rot("Z", math.degrees(a))):
                h.box((.050, -.002, .055), (.0605, .002, .076), "gasket", .0006)
        # 电机罩肩部积的一层灰
        h.lathe([(.0645, -.006), (.0668, .016), (.0628, .051), (.0508, .0752), (.030, .0870)], "dust", 32)
        # 网罩：前后各一圈放射钢丝，钢丝先直后弯
        zf, zr, zm = -.118, -.030, -.074
        def wire(k, n, front):
            a = 2 * math.pi * k / n
            tw = .16 if front else -.10
            pts = []
            r0 = .043 if front else .066
            for t in np.linspace(0, 1, 7):
                r = r0 + (R - r0) * t
                z0, z1 = (zf, zm) if front else (zr, zm)
                z = z0 + (z1 - z0) * (max(0, t - .45) / .55) ** 2.4
                b_ = a + tw * t * (1 - t) * 2.2
                pts.append((r * math.cos(b_), r * math.sin(b_), z))
            h.tube(pts, .00125, "fan_wire", 4, caps=False)
        for k in range(84):
            wire(k, 84, True)
        for k in range(60):
            wire(k, 60, False)
        ring = lambda r, z, w, mt="fan_wire", n=56: h.tube([(r * math.cos(k * 2 * math.pi / n), r * math.sin(k * 2 * math.pi / n), z) for k in range(n)], w, mt, 6, closed=True)
        ring(R, zm, .0042)
        ring(R - .003, zm - .006, .0022)
        ring(.120, zf + .0012, .0018)
        ring(.120, zr - .0012, .0018)
        for k in range(4):
            a = k * math.pi / 2 + .4
            with h.under(rot("Z", math.degrees(a))):
                h.box((R - .005, -.010, zm - .012), (R + .007, .010, zm + .009), "fan_hub", .0025)
        # 中心盖：发黄，带一圈凹线，无标志
        h.lathe([(0, zf - .010), (.026, zf - .0095), (.040, zf - .006), (.0445, zf + .002), (.040, zf + .004), (0, zf + .004)], "fan_hub", 36)
        h.lathe([(.027, zf - .0103), (.0285, zf - .0088)], "dust", 36)
    h.done()
    c = M @ at(0, 0, zm + .004)
    ax = c.to_3x3() @ __import__("mathutils").Vector((0, 0, 1))
    f = Mesh(f"Fan_{i}_Blades", tuple(c.translation), dict(kind="fan_blades", label="扇叶", spin=[round(k, 4) for k in ax]))
    with f.under(c):
        f.lathe([(0, -.024), (.020, -.023), (.030, -.016), (.034, .012), (.030, .022), (0, .022)], "fan_hub", 28)
        f.cyl((0, 0, .02), (0, 0, .055), .005, "chrome", 8)
        for k in range(3):
            with f.under(rot("Z", 120 * k)):
                def blade(u, v):
                    r = .030 + .148 * u
                    half = math.radians(20 + 34 * math.sin(min(1, u * 1.15) * math.pi * .62))
                    sw = .32 * u
                    a = sw + (v - .5) * 2 * half * (1 - .25 * max(0, u - .75) / .25)
                    return r * math.cos(a), r * math.sin(a), .034 * (v - .5) * (1 - .35 * u) + .010 * math.sin(v * math.pi)
                f.sheet(blade, 12, 12, "fan_dusty", .0022)
                # 前缘积灰最厚
                f.tube([blade(u, 1.0) for u in np.linspace(.05, .98, 12)], .0021, "dark_grey", 5)
                f.tube([blade(.985, v) for v in np.linspace(0, 1, 10)], .0017, "dark_grey", 5)
    f.done()


def air_conditioner(m, a):
    """挂机：弧面前板、进风格栅、导风板、侧盖接缝、显示点、排水软管"""
    x0, x1, z0, z1 = a["x0"], a["x1"], a["z0"], a["z1"]
    h = z1 - z0
    prof = [(0, z0 + .030), (-.040, z0 + .012), (-.105, z0 + .002)]
    lip = [(-.150, z0 + .020), (-.178, z0 + .052)]
    front = [(-.186, z0 + .062), (-.200, z0 + .100), (-.206, z0 + .150), (-.204, z0 + .200), (-.196, z1 - .030), (-.180, z1 - .008), (-.160, z1)]
    back = [(-.02, z1), (0, z1 - .004)]
    P = prof + lip + front + back
    n = len(P)
    # 主体（去掉两端各 1.2 厘米）+ 侧盖略收
    for xa, xb, k in ((x0 + .0135, x1 - .0135, 1.0),):
        v = [(xa, y, z) for y, z in P] + [(xb, y, z) for y, z in P]
        m.add(v, [(i, n + i, n + i + 1, i + 1)[::-1] for i in range(n - 1)], "white", True)
    for s, xe, xi in ((-1, x0, x0 + .0125), (1, x1, x1 - .0125)):
        c = ((-.1), (z0 + z1) / 2)
        e = [((y - c[0]) * .985 + c[0], (z - c[1]) * .975 + c[1]) for y, z in P]
        e2 = [((y - c[0]) * .95 + c[0], (z - c[1]) * .92 + c[1]) for y, z in P]
        xm = xe - s * .003
        v = [(xi, y, z) for y, z in P] + [(xm, y, z) for y, z in e] + [(xe, y, z) for y, z in e2]
        f = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(2) for i in range(n)]
        f = [q if s < 0 else q[::-1] for q in f]
        f.append(tuple(2 * n + i for i in range(n))[::1 if s < 0 else -1])
        m.add(v, f, "white", True)
        v = [(xi, y, z) for y, z in P] + [(xi - s * .001, y * .994, z) for y, z in P]
        m.add(v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(n + i, n + i + 1, i + 1, i) for i in range(n - 1)], "gasket")
    # 导风板和出风口
    m.box((x0 + .05, -.150, z0 + .0125), (x1 - .09, -.110, z0 + .0145), "gasket", 0)
    with m.under(at((x0 + x1) / 2 - .02, -.138, z0 + .020) @ rot("X", -40)):
        w = (x1 - x0 - .15) / 2
        m.sheet(lambda u, v: (-w + 2 * w * u, -.030 + .060 * v, -.004 * math.sin(v * math.pi)), 4, 8, "white", .0025)
    for k in range(9):
        x = x0 + .09 + k * (x1 - x0 - .22) / 8
        m.box((x - .001, -.140, z0 + .014), (x + .001, -.105, z0 + .030), "grey_leg", 0)
    # 前面板接缝、顶部格栅
    m.box((x0 + .0135, -.2075, z0 + .0985), (x1 - .0135, -.198, z0 + .1000), "gasket", 0)
    for k in range(int((x1 - x0 - .08) / .012)):
        x = x0 + .04 + k * .012
        m.box((x - .0015, -.150, z1 - .0008), (x + .0015, -.040, z1 + .0012), "grey_leg", 0)
    m.cyl((x1 - .10, -.2072, z0 + .142), (x1 - .10, -.2050, z0 + .142), .0030, "red", 12)
    m.box((x1 - .16, -.2068, z0 + .135), (x1 - .115, -.2045, z0 + .150), "frosted", .0008)
    # 顶上一层薄灰
    m.add([(x0 + .02, -.155, z1 + .0016), (x1 - .02, -.155, z1 + .0016), (x1 - .02, -.022, z1 + .0016), (x0 + .02, -.022, z1 + .0016)], [(0, 1, 2, 3)], "dust")
    # 穿墙管
    m.tube([(x0 + .02, -.05, z0 + .05), (x0 - .03, -.045, z0 + .05), (x0 - .07, -.03, z0 + .055), (x0 - .10, .01, z0 + .06)], .024, "offwhite", 12)


def switch(m, M, rocker=1, round_=False, part=""):
    """86 型面板。局部朝 +y，中心在原点。part：plate 只做面板，key 只做能按的键或旋钮，不写就都做"""
    with m.under(M @ rot("X", -90)):
        if part != "key":
            m.prism(rrect(.086, .086, .006, 4), .0085, "white", .0022, True)
            for y in (-.0375, .0375) if round_ else ():
                m.cyl((0, y, .0080), (0, y, .0090), .0022, "alu", 10)
        if part == "plate":
            return
        with m.under(at(0, 0, .0082)):
            if round_:
                m.lathe([(0, .013), (.013, .0125), (.0165, .010), (.018, 0)], "offwhite", 28)
                m.box((-.0012, .004, .0125), (.0012, .0125, .0136), "grey_leg", .0004)
                m.molding([(.0215 * math.cos(a), .0215 * math.sin(a), .0004) for a in [i * math.pi / 14 for i in range(28)]], [(-.0008, 0), (0, .0005), (.0008, 0)], "grey_leg")
            else:
                w = .056 / rocker
                for i in range(rocker):
                    cx = -.028 + w * (i + .5)
                    with m.under(at(cx, 0, 0) @ rot("X", 3.5)):
                        m.prism(rrect(w - .0015, .062, .002, 2), .0042, "white", .0012, True)
                m.molding([(p[0], p[1], .0003) for p in rrect(.0585, .0645, .003, 3)], [(-.0006, 0), (0, .0004), (.0006, 0)], "grey_leg")


def lever(m, M, plate=(.030, .19), L=.125, mat="alu", key=True):
    """执手：面板、转轴座、把手（末端回弯）、锁芯。局部朝 +y 出墙，把手指向 +x，原点为转轴。"""
    with m.under(M):
        w, h = plate
        with m.under(rot("X", -90)):
            with m.under(at(0, h * .10 if key else 0, 0)):
                m.prism(rrect(w, h, w * .22, 4), .0068, mat, .0018, True)
        m.cyl((0, .006, 0), (0, .017, 0), .0112, mat, 22)
        with m.under(rot("X", -90)):        # 转轴座：一圈台阶和压环
            m.lathe([(.0112, .0066), (.0150, .0068), (.0152, .0082), (.0138, .0094), (.0118, .0098), (.0112, .0168), (.0098, .0176), (.0079, .0178)], mat, 26)
        m.cyl((0, .015, 0), (0, .044, 0), .0078, mat, 18)
        m.cyl((0, .030, -.0076), (0, .030, -.0084), .0019, "gasket", 8)      # 顶丝孔
        m.tube([(0, .040, 0), (.004, .0465, 0), (.014, .0500, 0), (L * .55, .0510, 0), (L * .88, .0500, 0), (L, .0450, 0), (L + .004, .0390, 0)], .0080, mat, 12, r2=.0070)
        if key:
            z = -h * .10 - h * .25
            m.cyl((0, .006, z), (0, .0105, z), .0085, "chrome", 20)
            m.box((-.0010, .0102, z - .0045), (.0010, .0112, z + .0045), "gasket", 0)
        for z in (-h * .10 - h * .40, -h * .10 + h * .40) if key else (-h * .42, h * .42):
            m.cyl((0, .0064, z), (0, .0078, z), .0030, "chrome", 10)


def hinge(m, p, h=.09, r=.0065, mat="alu"):
    """合页轴：五节 + 上下帽"""
    x, y, z = p
    for k in range(5):
        m.cyl((x, y, z + h * k / 5 + .0006), (x, y, z + h * (k + 1) / 5 - .0006), r, mat, 14)
    for a, b in ((z - .003, z), (z + h, z + h + .003)):
        m.cyl((x, y, a), (x, y, b), r * .72, mat, 10)


# 铝合金型材截面：外高内低两级台阶
ALU = [(0, 0), (0, .036), (.004, .040), (.030, .040), (.034, .036), (.034, .028), (.044, .028), (.046, .026), (.046, 0)]


def alu_frame(m, x0, x1, z0, z1, y, mat="white_frame", prof=ALU, face=-1, inward=True):
    """沿矩形扫一圈型材。y 是墙内基准面，型材朝 face*y 方向凸出；inward 往洞口内收。"""
    p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    if face > 0:
        p = p[::-1]
    m.molding(p, prof, mat, up=(0, face, 0))


def pane(m, x0, x1, z0, z1, y, mat, bead="gasket", t=.005):
    """玻璃 + 四周黑色胶条"""
    m.box((x0, y - t / 2, z0), (x1, y + t / 2, z1), mat, 0)
    for f in (-1, 1):
        p = [(x0, y + f * t / 2, z0), (x1, y + f * t / 2, z0), (x1, y + f * t / 2, z1), (x0, y + f * t / 2, z1)]
        m.molding(p if f < 0 else p[::-1], [(0, .0045), (.0035, .0040), (.0045, 0)], bead, up=(0, f, 0))
