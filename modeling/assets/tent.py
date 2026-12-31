"""左上铺的蒙古包式床帐（照片 3、4）：藏青顶边、白包边、纱帘、灰色侧布、鼓起的裙边、支架、拉链。"""
import math
import numpy as np
from lib.geom import Mesh, at, rot, spline


def pleat(u, n, k=2.2):
    """偏尖的褶：比正弦更像布"""
    s = math.sin(u * n * 6.283)
    return math.copysign(abs(s) ** (1 / k), s) * (.55 + .45 * abs(s))


def tent(L):
    zt = L.D["bed"]["upper_rail_top"]
    t = Mesh("Bed_Tent", props=dict(kind="tent", label="床帐"))
    xa, xb = L.fw - .045, L.x0 + .035          # 前（朝过道）、后（靠墙）
    ya, yb = L.b0 - .09, L.b1 + .10            # 靠窗端、里端
    z0, z1, z2 = zt + .07, 2.72, 2.83
    Ln = ya - yb
    rng = np.random.default_rng(4)
    ph = rng.uniform(0, 6.28, 8)
    Y = lambda u: ya - Ln * u
    # 顶：绷在支架上，中间略塌
    t.sheet(lambda u, v: (xa + (xb - xa) * u, Y(v), z2 - .030 * math.sin(u * math.pi) ** .7 * math.sin(v * math.pi) ** .7 * (1 + .15 * math.sin(v * 13 + ph[0]))), 14, 26, "navy", .004)
    # 顶边：一圈藏青宽边，下沿微微起伏
    def band(u, v):
        d = -.004 - .006 * math.sin(v * math.pi) - .004 * math.sin(u * 17 + ph[1]) * v
        return xa - d + .002, Y(u), z2 + .001 - (.118 + .006 * math.sin(u * 7 + ph[2])) * v
    t.sheet(band, 60, 6, "navy", .005)
    for yy, s in ((ya, 1), (yb, -1)):
        t.sheet(lambda u, v, yy=yy, s=s: (xa + (xb - xa) * u, yy + s * (.003 + .005 * math.sin(v * math.pi)), z2 + .001 - .118 * v), 16, 5, "navy", .005)
    t.tube([(band(u, 1)[0] + .003, Y(u), band(u, 1)[2]) for u in np.linspace(0, 1, 46)], .0042, "white", 7)
    # 前面：窄纱、空档（看见里面的灰布）、宽纱
    top, bot = z1 + .005, z0 + .075

    def gauze(a, b, n, amp, seed):
        q = np.random.default_rng(seed).uniform(0, 6.28, 4)
        def fn(u, v):
            w = a + (b - a) * u
            loose = .30 + .70 * math.sin(min(1, v * 1.25) * 1.57)
            sl = u + .05 * (v - .3) * math.sin(u * 4 + q[3]) + .012 * math.sin(v * 3 + q[0])     # 斜着扯的褶
            f = amp * loose * (math.sin(sl * n * 6.283) + .55 * math.sin(sl * n * 14.1 + q[1]) + .30 * math.sin(u * n * 31 + q[2] + v * 3) * (.4 + .6 * v))
            return xa - .014 + f + .010 * math.sin(v * math.pi) * math.sin(u * 5 + q[2]), Y(1 - w), top + (bot - top) * v
        return fn

    t.sheet(gauze(.015, .165, 2.6, .011, 1), 44, 18, "tent_gauze", .0022, (.45, .9))
    t.sheet(gauze(.455, .985, 4.6, .011, 2), 130, 20, "tent_gauze", .0022, (1.5, .9))
    t.sheet(lambda u, v: (xa - .16 + .010 * math.sin(u * 9 + v * 4), Y(1 - (.10 + .42 * u)), top + (bot - top) * v), 14, 10, "grey_cloth", .003)
    # 拉链：空档两侧
    for u in (.168, .452):
        for d, r, mt in ((-.006, .0022, "white"), (.006, .0022, "white"), (0, .0026, "zipper")):
            t.tube([(xa - .004, Y(1 - u) + d, z) for z in np.linspace(top, bot, 8)], r, mt, 5)
    # 裙边：鼓起的藏青软包，搭在护栏里面
    def skirt(u, v):
        puff = math.sin(v * math.pi) ** .7
        seg = abs(math.sin(u * math.pi * 6 + .5 * math.sin(u * 9)))
        return xa - .034 + (.012 + .022 * seg ** .6) * puff + .004 * math.sin(u * 60 + v * 5) * puff, Y(.02 + .96 * u), bot + .012 - .175 * v + .010 * math.sin(u * 12 + ph[3]) * (1 - v)
    t.sheet(skirt, 84, 12, "navy", .005)
    t.tube([tuple(np.array(skirt(u, .02)) + (.004, 0, .004)) for u in np.linspace(0, 1, 60)], .0040, "white", 7)
    # 两端灰色侧布
    for yy, s, q in ((ya, 1, ph[4]), (yb, -1, ph[5])):
        def side(u, v, yy=yy, s=s, q=q):
            f = .010 * pleat(u, 5) * (.3 + .7 * v) + .010 * math.sin(v * 3.1) * math.sin(u * 6 + q)
            return xa + .010 + (xb - xa - .015) * u, yy + s * f, z1 + .01 - (z1 + .01 - z0) * v
        t.sheet(side, 60, 14, "grey_cloth", .0035)
        t.sheet(lambda u, v, yy=yy, s=s: (xa + .010 + (xb - xa - .015) * u, yy + s * (.016 * math.sin(v * math.pi) + .003 * math.sin(u * 30)), z0 + .10 - .13 * v), 24, 7, "navy", .004)
    # 靠墙一侧
    t.sheet(lambda u, v: (xb - .004 * math.sin(u * 40) * v, yb + Ln * u, z1 + .02 - (z1 + .02 - z0) * v), 24, 6, "grey_cloth", .003)
    # 白色包边：两侧竖边、下角圆弧
    e, zc = xa + .002, z0 + .016
    for q in ([(xa + .004, ya, z1), (e + .002, ya + .004, z0 + .36), (e, ya - .010, z0 + .16), (e, ya - .06, zc + .035), (e, ya - .16, zc + .004), (e, ya - .5, zc - .004), (e, (ya + yb) / 2, zc + .002), (e, yb + .5, zc - .004), (e, yb + .16, zc + .004), (e, yb + .06, zc + .035), (e, yb + .010, z0 + .16), (e + .002, yb - .004, z0 + .36), (xa + .004, yb, z1)],
              [(xa + .006, Y(.955), z1), (xa + .002, Y(.960), z0 + .5), (xa + .002, Y(.955), z0 + .15)]):
        t.tube(spline(q, 6), .0045, "white", 7)
    # 支架：弯角立杆藏在布里，能从纱里隐约看到
    for yy in (ya - .03, yb + .03):
        t.tube(spline([(xa - .05, yy, zt), (xa - .045, yy, z1 - .10), (xa - .07, yy, z1 + .06), (xa - .16, yy, z2 - .012), (xb + .14, yy, z2 - .012), (xb + .05, yy, z1 + .06), (xb + .035, yy, z1 - .1), (xb + .04, yy, zt)], 5), .0065, "white", 8)
    # 布标：空白
    u0, u1 = .10, .155
    t.sheet(lambda u, v: (xa + .0155, Y(u1 - (u1 - u0) * u), z2 - .020 - .055 * v), 4, 3, "paper", .0008)
    t.done()
