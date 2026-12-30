"""生活痕迹：被褥、床帐、毛巾、电脑、鞋、箱子等。图案一律用中性替代。"""
import hashlib
import math
import os
import numpy as np
from .geom import Mesh, collide, rot, at, rrect

TEX = None


def shoe(m, x, y, deg, body="white", sole="offwhite", low=False, z=0.0, s=1.0):
    """单只鞋，长约 0.28，鞋头朝局部 +y。"""
    with m.under(at(x, y, z) @ rot("Z", deg)):
        nu, nv = 14, 10
        prof = [(-.138, .022, .060), (-.13, .032, .070), (-.10, .037, .070), (-.05, .037, .072), (-.02, .038, .080), (.02, .041, .068), (.06, .045, .052), (.10, .043, .040), (.13, .030, .030), (.145, .008, .018)]
        v, f = [], []
        N = 12
        for yy, w, h in prof:
            h *= (.75 if low else 1)
            for k in range(N):
                a = 2 * math.pi * k / N
                cx, cz = math.cos(a), math.sin(a)
                v.append((s * w * (abs(cx) ** .7) * (1 if cx >= 0 else -1), s * yy, s * (.022 + h / 2 + h / 2 * (abs(cz) ** .7) * (1 if cz >= 0 else -1))))
        R = len(prof)
        for i in range(R - 1):
            for k in range(N):
                a, b = i * N + k, i * N + (k + 1) % N
                f.append((a, a + N, b + N, b))
        f.append(tuple(range(N)))
        f.append(tuple(range((R - 1) * N, R * N))[::-1])
        m.add(v, f, body, True)
        # 鞋底与鞋口
        o = [(s * (w + .005), s * yy) for yy, w, h in prof] + [(-s * (w + .005), s * yy) for yy, w, h in reversed(prof)]
        m.prism(o, .024 * s, sole, .003)
        hz = .022 + (.052 if low else .071)
        with m.under(at(0, -s * .078, s * hz) @ rot("X", 5)):
            e = [(s * .024 * math.cos(a), s * .046 * math.sin(a)) for a in [i * math.pi / 9 for i in range(18)]]
            m.prism(e, s * .003, "dark_grey" if body in ("black", "dark_grey") else "grey_leg")
            m.tube([(p[0] * 1.12, p[1] * 1.08, s * .002) for p in e], s * .0065, body, 8, closed=True)
        if not low:
            for i in range(4):
                yy = s * (.005 + i * .02)
                m.box((-s * .018, yy, s * (.096 - i * .0088)), (s * .018, yy + s * .006, s * (.1015 - i * .0088)), "offwhite", .001)


def suitcase(name, x, y, deg, w, d, h, mat="suitcase"):
    m = Mesh(name, (x, y, 0), dict(kind="suitcase", label="行李箱"))
    with m.under(at(x, y, .045) @ rot("Z", deg)):
        o = rrect(w, d, .05, 5)
        m.prism(o, h - .045, mat, .02, True)
        for i in range(-3, 4):
            for s in (-1, 1):
                m.box((i * w / 9 - .012, s * d / 2 - .003, .05), (i * w / 9 + .012, s * d / 2 + .005, h - .10), mat, .002)
        m.box((-w / 2 - .003, -.004, .02), (w / 2 + .003, .004, h - .06), "black", 0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.cyl((sx * (w / 2 - .05), sy * (d / 2 - .04) - .01, -.022), (sx * (w / 2 - .05), sy * (d / 2 - .04) + .01, -.022), .022, "black", 12)
        m.tube([(-.08, 0, h - .046), (-.075, 0, h - .012), (.075, 0, h - .012), (.08, 0, h - .046)], .008, "black", 8)
    m.done(TEX)
    r = max(w, d) / 2
    a = math.radians(deg)
    ex, ey = abs(w / 2 * math.cos(a)) + abs(d / 2 * math.sin(a)), abs(w / 2 * math.sin(a)) + abs(d / 2 * math.cos(a))
    collide(x - ex, y - ey, x + ex, y + ey, 0, h)


def bottle(m, x, y, z, cap, h=.31, r=.043, label=None):
    m.lathe([(0, 0), (r, .004), (r, h * .62), (r * .45, h * .84), (r * .33, h * .9), (r * .33, h * .93), (0, h * .93)], "water_bottle", 18, (x, y, z))
    m.cyl((x, y, z + h * .91), (x, y, z + h), r * .42, cap, 14)
    if label:
        m.lathe([(r * 1.02, h * .22), (r * 1.02, h * .46)], label, 18, (x, y, z))


def cloth_heap(m, c, size, mat, seed, n=26, lean=(0, 0)):
    """一团堆着的衣物或被子。"""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 10)
    sx, sy, sz = size

    def fn(u, v):
        a, b = (u - .5) * 2, (v - .5) * 2
        e = max(0, 1 - (a * a) ** 1.3) * max(0, 1 - (b * b) ** 1.3)
        k = e ** .42
        w = .13 * math.sin(9 * a + ph[0] + 2.2 * math.sin(3 * b + ph[1])) + .11 * math.sin(8 * b + ph[2] + 2 * math.sin(4 * a + ph[3])) + .06 * math.sin(17 * a + 9 * b + ph[4])
        wob = 1 + .10 * math.sin(5 * b + ph[5])
        wob2 = 1 + .10 * math.sin(5 * a + ph[6])
        return (c[0] + a * sx / 2 * wob + lean[0] * k, c[1] + b * sy / 2 * wob2 + lean[1] * k, c[2] + sz * k * (1 + w) * (.82 + .18 * math.sin(2.6 * a + ph[7]) * math.cos(2.1 * b + ph[8])))

    m.sheet(fn, n, n, mat, .008, (sx * 1.3, sy * 1.3))


def crumple(center, real, squeeze, boxes, seed=0, yaw=0.0, n=46, frames=44, height=.10, waves=(3.2, 2.4), bend=.05, recenter=True):
    """用 Blender 布料模拟让一块布落到 boxes 上，返回点阵。real 为展开尺寸，squeeze 为起始挤压后的尺寸。"""
    import bpy
    sc = bpy.data.scenes.new("cloth")
    old = bpy.context.window.scene if bpy.context.window else None
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 6)
    k = max(2, int(n * real[1] / real[0]))
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ax = math.sqrt(max((real[0] / squeeze[0]) ** 2 - 1, 0)) * squeeze[0] / (waves[0] * 2 * math.pi) * 1.25
    ay = math.sqrt(max((real[1] / squeeze[1]) ** 2 - 1, 0)) * squeeze[1] / (waves[1] * 2 * math.pi) * 1.25
    v = []
    for j in range(k + 1):
        for i in range(n + 1):
            a, b = i / n - .5, j / k - .5
            x = a * squeeze[0] + .03 * math.sin(b * 7 + ph[0])
            y = b * squeeze[1] + .03 * math.sin(a * 6 + ph[1])
            z = height + ax * math.sin(a * waves[0] * 6.283 + ph[2] + 1.6 * math.sin(b * 3 + ph[3])) + ay * math.sin(b * waves[1] * 6.283 + ph[4] + 1.3 * math.sin(a * 4 + ph[5]))
            v.append((center[0] + x * ca - y * sa, center[1] + x * sa + y * ca, center[2] + z))
    w = n + 1
    me = bpy.data.meshes.new("c")
    me.from_pydata(v, [], [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(k) for i in range(n)])
    ob = bpy.data.objects.new("c", me)
    sc.collection.objects.link(ob)
    cols = []
    for a, b in boxes:
        q = Mesh("col")
        q.box(a, b, "x", .012)
        cm = bpy.data.meshes.new("col")
        cm.from_pydata(q.v, [], q.f)
        co = bpy.data.objects.new("col", cm)
        sc.collection.objects.link(co)
        co.modifiers.new("Collision", "COLLISION")
        co.collision.thickness_outer = .008
        co.collision.cloth_friction = 30
        cols.append(co)
    md = ob.modifiers.new("Cloth", "CLOTH")
    st, cs = md.settings, md.collision_settings
    st.quality, st.mass, st.air_damping = 4, .3, 2
    st.tension_stiffness = st.compression_stiffness = 14
    st.shear_stiffness, st.bending_stiffness = 3, bend
    cs.use_self_collision, cs.self_distance_min, cs.distance_min, cs.collision_quality = True, .010, .008, 3
    md.point_cache.frame_start, md.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    vl = sc.view_layers[0]
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = vl.depsgraph
    ev = ob.evaluated_get(dg)
    co = np.empty(len(ev.data.vertices) * 3)
    ev.data.vertices.foreach_get("co", co)
    P = co.reshape(k + 1, w, 3)
    P[..., :2] += np.array(center[:2]) - P[..., :2].mean((0, 1)) if recenter else 0
    for o in [ob] + cols:
        bpy.data.objects.remove(o)
    bpy.data.scenes.remove(sc)
    return P


CLOTH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cloth")


def fold(m, key, center, real, squeeze, boxes, mat, th=.008, seed=0, smooth=2, **kw):
    """布料模拟的结果按参数缓存在 modeling/cloth/，参数不变就直接用。"""
    boxes = [tuple(tuple(round(c, 3) for c in p) for p in b) for b in boxes]
    tag = hashlib.md5(repr((center, real, squeeze, boxes, seed, sorted(kw.items()))).encode()).hexdigest()
    path = os.path.join(CLOTH, key + ".npz")
    P = None
    if os.path.exists(path):
        z = np.load(path)
        if str(z["tag"]) == tag:
            P = z["P"].astype(float)
    if P is None:
        print("  布料模拟", key, flush=True)
        P = crumple(center, real, squeeze, boxes, seed, **kw)
        os.makedirs(CLOTH, exist_ok=True)
        np.savez_compressed(path, P=P.astype("f2" if abs(P).max() < 1 else "f4"), tag=tag)
    for _ in range(smooth):
        Q = np.pad(P, ((1, 1), (1, 1), (0, 0)), mode="reflect", reflect_type="odd")
        P = P * .5 + (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) * .125
    m.sheet_grid(P, mat, th, real)


def drape(m, x0, x1, ytop, z0, z1, mat, normal, seed=0, wave=.02, tw=1.0, size=None):
    """挂着的布：沿 y 展开（x0,x1 为 y 范围），normal=±x 方向。"""
    ph = np.random.default_rng(seed).uniform(0, 6.28, 4)
    m.sheet(lambda u, v: (ytop + normal * (wave * math.sin(u * 9 + ph[0]) * (.3 + v) + .5 * wave * math.sin(u * 17 + ph[1])), x0 + (x1 - x0) * (.5 + (u - .5) * (1 + (tw - 1) * v)), z1 + (z0 - z1) * v + .02 * math.sin(u * 5 + ph[2]) * v), 24, 20, mat, .007, size or (abs(x1 - x0), z1 - z0))


def mattress(m, L, side, y0, y1, z, mat, th=.08):
    b, p = L.D["bed"], L.D["bed"]["post"]
    f, k = (L.fw, L.x0) if side < 0 else (L.fe, L.x1)
    a, c = f + side * .06, k - side * .03
    w, d = abs(c - a), abs(y1 - y0) - .13
    with m.under(at((a + c) / 2, (y0 + y1) / 2, z + th / 2)):
        nx, ny = 24, 44
        rng = np.random.default_rng(int(abs(z * 100) + (side + 1) * 7 + abs(y0 * 10)))
        ph = rng.uniform(0, 6.28, 6)

        def fn(u, v):
            e = (max(0, 1 - abs(2 * u - 1) ** 18) * max(0, 1 - abs(2 * v - 1) ** 26)) ** .5
            wr = .006 * math.sin(u * 11 + 4 * math.sin(v * 5 + ph[0]) + ph[1]) + .005 * math.sin(v * 23 + 3 * math.sin(u * 4 + ph[2]))
            return ((u - .5) * w, (v - .5) * d, -th / 2 + (th + wr) * e)

        m.sheet(fn, nx, ny, mat, .004, (w, d))


def left_row(L):
    b = L.D["bed"]
    zt, lt = b["upper_rail_top"], b["lower_rail_top"]
    s = -1
    # 上铺：蓝格子床单 + 床帐（照片 3、4）
    m = Mesh("Bedding_Left_Upper")
    mattress(m, L, s, L.b0, L.b1, zt - .04, "plaid_blue", .10)
    up = [((L.x0, L.b2, zt - .2), (L.fw - .07, L.b0, zt + .05)), ((L.fw - .06, L.b2, zt - .1), (L.fw, L.b0, zt))]
    fold(m, "plaid_corner", (L.fw - .18, L.b1 + .10, zt + .05), (.9, .8), (.5, .5), up, "plaid_blue", .012, 5, 4, bend=.3)
    m.done(TEX)
    t = Mesh("Bed_Tent", props=dict(kind="tent", label="床帐"))
    xa, xb = L.fw - .045, L.x0 + .035
    ya, yb = L.b0 - .09, L.b1 + .10
    z0, z1, z2 = zt + .07, 2.72, 2.83
    t.box((xa + .01, ya + .01, z1 + .02), (xb - .01, yb - .01, z2), "navy", .012)
    t.sheet(lambda u, v: (xa + .012 + .006 * math.sin(u * 20) * v, ya + (yb - ya) * u, z2 - .015 - (.12 + .012 * math.sin(u * 7)) * v), 30, 3, "navy", .006)
    # 前面纱帘
    ph = 1.3
    t.sheet(lambda u, v: (xa + .010 * math.sin(u * 70 + 2 * math.sin(v * 3)) * (.35 + .65 * v) * (1 if not .28 < u < .52 else .15) - .03 * math.sin(v * math.pi) * .4, ya + (yb - ya) * (1 - u) * 1.0, z1 - (z1 - z0 - .10) * v), 120, 10, "tent_gauze", .004, (1.9, .9))
    t.sheet(lambda u, v: (xa - s * .018 - s * .004 * v, ya + (yb - ya) * (1 - u), z0 + .17 + .012 * math.sin(u * 11) - .23 * v), 40, 5, "navy", .006)
    for y in (ya, yb):
        t.sheet(lambda u, v, y=y: (xa + (xb - xa) * u, y + .012 * math.sin(u * 30) * v, z1 + .03 - (z1 + .03 - z0) * v), 40, 6, "grey_cloth", .005)
    # 白色包边
    e, zc = xa + .026, z0 + .02
    for q in ([(xa + .016, ya, z1 - .015), (xa + .016, yb, z1 - .015)],
              [(xa + .014, ya, z1), (e, ya - .005, z0 + .22), (e, ya - .02, z0 + .10), (e, ya - .07, zc + .02), (e, ya - .16, zc), (e, yb + .16, zc), (e, yb + .07, zc + .02), (e, yb + .02, z0 + .10), (e, yb + .005, z0 + .22), (xa + .014, yb, z1)],
              [(xa + .014, yb + .07, z1), (xa + .024, yb + .075, z0 + .24)]):
        t.tube(q, .005, "white", 6)
    t.box((xa + .012, ya - .30, z2 - .075), (xa + .017, ya - .20, z2 - .02), "paper", 0)
    t.done(TEX)
    # 里侧上铺：深色被子
    m = Mesh("Bedding_Left_Loft")
    mattress(m, L, s, L.b1, L.b2, zt - .04, "bucket_blue", .06)
    up = [((L.x0, L.b2, zt - .2), (L.fw - .07, L.b0, zt + .02))]
    fold(m, "loft_quilt", ((L.fw + L.x0) / 2, L.b1 - .80, zt + .03), (1.4, 1.7), (.8, 1.05), up, "navy", .03, 8, 5, waves=(1.7, 2.0), bend=1.2)
    fold(m, "loft_red", ((L.fw + L.x0) / 2 - .02, L.b2 + .42, zt + .03), (.9, .9), (.5, .5), up, "maroon", .012, 12, 4, bend=.3)
    m.done(TEX)
    # 下铺：木板 + 被褥（照片 2 右侧较暗处）
    m = Mesh("Bedding_Left_Lower")
    mattress(m, L, s, L.b0, L.b1 + .55, lt - .015, "grey_cloth", .07)
    fold(m, "lower_quilt", ((L.fw + L.x0) / 2, L.b0 - .85, lt + .06), (1.5, 1.6), (.78, .95), [((L.x0, L.b1, lt - .2), (L.fw - .05, L.b0, lt + .055))], "navy", .03, 21, 5, waves=(1.6, 2.0), bend=1.2)
    with m.under(at(L.x0 + .32, L.b0 - .20, lt + .17) @ rot("X", 28)):
        m.pillow((.52, .34, .13), "cream_cloth", noise=.05, seed=2)
    m.done(TEX)
    # 床下
    suitcase("Suitcase_Left", L.fw - .24, L.b1 + .42, 90, .62, .25, .40)
    m = Mesh("Boxes_Left")
    m.box((L.fw - .10, L.b0 - .14, 0), (L.fw - .42, L.b0 - .50, .28), "cardboard", .004)
    m.box((L.fw - .14, L.b0 - .55, 0), (L.fw - .48, L.b0 - .92, .22), "cardboard", .004)
    m.box((L.fw - .16, L.b0 - .20, .28), (L.fw - .36, L.b0 - .42, .36), "dark_grey", .01)
    m.done(TEX)


def right_row(L):
    b = L.D["bed"]
    zt, lt = b["upper_rail_top"], b["lower_rail_top"]
    s, f, w = 1, L.fe, L.x1
    top = lt - .015 + .08
    m = Mesh("Bedding_Right_Lower")
    mattress(m, L, s, L.b0, L.b1, lt - .015, "sheet_teal", .08)
    m.done(TEX)

    # 折叠躺椅 + 粉色长枕
    m = Mesh("Lounge_Chair")
    cx = f + .42
    with m.under(at(cx, L.b0 - .36, top + .02) @ rot("Z", -24) @ rot("X", 66)):
        for i in range(4):
            with m.under(at(0, .10 + i * .165, 0)):
                m.pillow((.54, .19, .11), "grey_cloth", 10, 5, .05, i)
        for sx in (-1, 1):
            m.box((sx * .285 - .012, .20, -.03), (sx * .285 + .012, .62, .02), "black", .006)
    m.done(TEX)
    m = Mesh("Pillow_Pink", (cx - .06, L.b0 - .48, top + .25))
    with m.under(at(cx - .09, L.b0 - .46, top + .27) @ rot("Z", -26) @ rot("X", 64)):
        m.pillow((.34, .58, .11), "pink", 14, 7, .07, 4)
        with m.under(at(0, -.17, .046) @ rot("X", 4)):
            m.pillow((.24, .13, .03), "cream_cloth", 10, 3, .02, 6)
    m.done(TEX)

    # 毛绒玩偶：普通小熊，不还原原来的角色
    m = Mesh("Plush", (w - .16, L.b0 - .36, top))
    x, y = w - .16, L.b0 - .40
    ball = lambda c, r, mat, n=16, sz=1: m.lathe([(r * math.sin(a), -r * sz * math.cos(a)) for a in [i * math.pi / 10 for i in range(11)]], mat, n, c)
    ball((x, y, top + .075), .058, "navy", 16, 1.15)
    ball((x, y, top + .19), .075, "offwhite", 20)
    for sx in (-1, 1):
        ball((x, y + sx * .052, top + .25), .024, "offwhite", 12)
        ball((x - .05, y + sx * .045, top + .03), .026, "navy", 12)
        ball((x - .035, y + sx * .062, top + .10), .020, "offwhite", 12)
        ball((x - .069, y + sx * .026, top + .20), .007, "black", 8)
    m.done(TEX)

    # 格子毯
    m = Mesh("Blanket")
    bed = [((f + .02, L.b1, top - .3), (w, L.b0, top))]
    fold(m, "plaid_blanket", (f + .40, L.b0 - 1.02, top), (1.45, 1.35), (.86, .80), bed, "plaid_blanket", .014, 41, 4, waves=(2.2, 1.8), bend=.5)
    m.done(TEX)

    # 床上小桌、笔记本、鼠标
    dy = L.b0 - 1.20
    m = Mesh("Lap_Desk", (f + .42, dy, top), dict(kind="table", label="小桌"))
    with m.under(at(f + .42, dy, top + .23) @ rot("Z", -4)):
        m.prism([(p[1], p[0]) for p in rrect(.40, .64, .05, 5)][::-1], .016, "light_wood", .003)
        m.box((-.30, -.17, .016), (.30, .17, .019), "mousepad", 0)
        for sx in (-1, 1):
            m.tube([(sx * .27, -.16, 0), (sx * .28, -.17, -.20), (sx * .28, -.15, -.225), (sx * .28, .15, -.225), (sx * .28, .17, -.20), (sx * .27, .16, 0)], .008, "white", 8)
    m.done(TEX)
    base = at(f + .42, dy, top + .23) @ rot("Z", -4)
    m = Mesh("Laptop", (f + .53, dy, top + .25), dict(kind="laptop", label="笔记本电脑"))
    with m.under(base @ at(.12, .0, .020) @ rot("Z", 0)):
        # 使用者坐在窗侧，屏幕朝窗
        m.box((-.18, -.13, 0), (.18, .13, .018), "black", .004)
        m.add([(.155, .035, .0186), (-.155, .035, .0186), (-.155, -.10, .0186), (.155, -.10, .0186)], [(0, 1, 2, 3)], "kb_dark", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        with m.under(at(0, -.13, .018) @ rot("X", 18)):
            m.box((-.18, -.007, 0), (.18, 0, .235), "black", .003)
            m.add([(.17, .0012, .012), (-.17, .0012, .012), (-.17, .0012, .226), (.17, .0012, .226)], [(0, 1, 2, 3)], "screen", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)
    m = Mesh("Mouse", (f + .22, dy, top + .25))
    with m.under(base @ at(-.17, .02, .020)):
        with m.under(at(0, 0, .010)):
            m.pillow((.062, .118, .042), "white", 12, 3, 0, 0)
        m.box((-.12, -.12, 0), (-.03, -.05, .016), "black", .003)
    m.done(TEX)

    # 床尾的黑色羽绒服/被子，搭到地上
    m = Mesh("Black_Quilt")
    edge = bed + [((f - .30, L.b1 - .1, -.02), (f - .10, L.b0, .9)), ((f - .02, L.b1 - .2, -.05), (w, L.b0, .0)), ((f, L.b1 - .3, 0), (w, L.b1 + .055, 1.1))]
    fold(m, "black_quilt", (f + .16, L.b1 + .46, top + .02), (2.3, 1.9), (.86, .74), edge, "black_cloth", .03, 51, 4, waves=(1.6, 1.8), bend=1.2, recenter=False)
    m.done(TEX)

    # 条纹浴巾、挂着的短裤和口罩
    z = L.D["bed"]["upper_rail_bottom"]
    m = Mesh("Towel_Striped", (f + .02, L.b1 + .82, z), dict(kind="towel", label="毛巾"))
    y0 = L.b1 + .56
    drape(m, y0 - .02, y0 + .44, f + .012, .92, z - .03, "stripes", -1, 3, .012, 1.02, (.42, .75))
    drape(m, y0 - .08, y0 + .05, f + .035, .72, z - .05, "stripes", -1, 9, .03, .8, (.2, .9))
    m.tube([(f + .02, y0 + .02, z - .035), (f + .02, y0 + .21, z + .02), (f + .02, y0 + .40, z - .035)], .003, "white", 6)
    for yy in (y0 + .02, y0 + .38):
        m.box((f - .008, yy - .012, z - .075), (f + .03, yy + .012, z - .005), "towel_blue", .003)
    m.done(TEX)
    m = Mesh("Shorts_Khaki")
    x = f + .20
    m.sheet(lambda u, v: (x - .09 + .18 * u, L.b1 + .30 + .03 * math.sin(u * 10 + v * 2), z - .10 - .52 * v), 16, 10, "khaki", .02)
    m.tube([(x - .08, L.b1 + .30, z - .10), (x, L.b1 + .30, z - .03), (x + .08, L.b1 + .30, z - .10)], .003, "white", 6)
    m.done(TEX)

    # 右侧上床下桌：键盘、线、小物
    dz, wd = L.D["loft"]["desk_z"], L.D["loft"]["desk_depth"]
    fx = w - wd
    m = Mesh("Keyboard_Blue", (fx + .18, L.b1 - .36, dz))
    with m.under(at(fx + .17, L.b1 - .36, dz) @ rot("Z", 82)):
        m.box((-.21, -.065, .004), (.21, .065, .028), "white", .004)
        m.add([(-.205, -.06, .0295), (.205, -.06, .0295), (.205, .06, .0295), (-.205, .06, .0295)], [(0, 1, 2, 3)], "kb_blue", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.tube([(fx + .22, L.b1 - .30, dz + .03), (fx + .28, L.b1 - .22, dz + .06), (fx + .34, L.b1 - .32, dz + .05), (fx + .25, L.b1 - .48, dz + .04), (fx + .33, L.b1 - .62, dz + .012), (fx + .42, L.b1 - .7, dz + .006)], .004, "offwhite", 6)
    m.done(TEX)
    m = Mesh("Desk_Items_Right")
    m.box((fx + .22, L.b2 + .22, dz), (fx + .40, L.b2 + .32, dz + .10), "dark_grey", .008)
    m.box((fx + .24, L.b2 + .325, dz + .02), (fx + .38, L.b2 + .33, dz + .08), "white", .001)
    m.box((fx + .24, L.b2 + .52, dz), (fx + .31, L.b2 + .58, dz + .03), "white", .004)
    cloth_heap(m, (w - .13, L.b1 - .95, dz + .001), (.16, .2, .15), "paper", 3, 14)
    m.box((fx + .06, L.b2 + .35, dz), (fx + .30, L.b2 + .75, dz + .004), "paper", 0)
    m.done(TEX)

    # 床与窗墙之间：深灰行李箱，上面杂物
    suitcase("Suitcase_Dark", f - .02, L.b0 + .24, 82, .44, .27, .62, "suitcase")
    m = Mesh("Suitcase_Clutter")
    cloth_heap(m, (f - .04, L.b0 + .26, .615), (.30, .22, .10), "paper", 61, 16)
    m.box((f + .02, L.b0 + .12, .63), (f + .16, L.b0 + .17, .66), "black", .005)
    m.box((f - .06, L.b0 + .30, .68), (f + .04, L.b0 + .36, .72), "gold", .01)
    m.tube([(f - .24, L.b0 + .30, .66), (f - .10, L.b0 + .22, .70), (f + .02, L.b0 + .28, .665), (f - .24, L.b0 + .30, .66)], .003, "bucket_blue", 6)
    m.done(TEX)

    # 床下杂物
    m = Mesh("Underbed_Right")
    m.box((f + .02, L.b0 - .14, 0), (f + .34, L.b0 - .46, .24), "cardboard", .004)
    cloth_heap(m, (f + .10, L.b0 - .28, .22), (.32, .30, .16), "paper", 71, 18)
    with m.under(at(f + .22, L.b0 - .66, 0) @ rot("Z", 18)):
        m.box((-.14, -.11, 0), (.14, .11, .20), "cardboard", .004)
    m.box((f + .05, L.b0 - .62, .245), (f + .02, L.b0 - .30, .25), "paper", 0)
    with m.under(at(f + .02, L.b1 + .42, 0) @ rot("Z", -12)):
        m.box((0, -.15, 0), (.36, .15, .30), "cardboard", .004)
    m.done(TEX)
    m = Mesh("Books")
    z = 0
    for i, (mt, a) in enumerate((("white", 4), ("book_red", -3), ("paper", 7), ("book_red", 0), ("book_yellow", -6), ("dark_grey", 10))):
        with m.under(at(f - .04, L.b0 - .82, z) @ rot("Z", 80 + a)):
            h = (.028, .02, .034, .016, .02, .022)[i]
            m.box((-.12, -.085, 0), (.12, .085, h), mt, .002)
        z += h
    m.done(TEX)

    m = Mesh("Bottles_Bags")
    bottle(m, f - .31, L.b0 - .52, 0, "red", .32, .046, "book_red")
    bottle(m, f - .17, L.b0 - .58, 0, "white", .33, .047, "paper")
    # 棕黑色纸袋
    px, py = f - .36, L.b0 - .33
    m.add([(px - .10, py - .05, 0), (px + .10, py - .05, 0), (px + .10, py + .05, 0), (px - .10, py + .05, 0), (px - .115, py - .045, .24), (px + .115, py - .045, .24), (px + .115, py + .045, .24), (px - .115, py + .045, .24)],
          [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], "brown")
    with m.under(at(f - .13, L.b0 - .40, .01) @ rot("Z", 30)):
        m.box((-.028, -.07, 0), (.028, .07, .02), "white", .004)
    m.done(TEX)

    m = Mesh("Shoes_Grey")
    shoe(m, f - .47, L.b0 - .90, 24, "shoe_grey", "offwhite")
    shoe(m, f - .37, L.b0 - .96, 18, "shoe_grey", "offwhite")
    m.done(TEX)
    m = Mesh("Slippers")
    for x, y, a in ((f - .02, L.b0 - 1.13, 160),):
        with m.under(at(x, y, 0) @ rot("Z", a)):
            o = [(.045 * math.cos(t) * (1.12 if math.sin(t) > 0 else .9), .135 * math.sin(t)) for t in [i * math.pi / 12 for i in range(24)]]
            m.prism(o, .028, "cream_cloth", .004)
            m.sheet(lambda u, v: (.052 * math.cos(math.pi * (1 - u)), -.01 + .10 * v, .02 + .055 * math.sin(math.pi * u) * (1 - .3 * v)), 12, 5, "cream_cloth", .008)
    m.done(TEX)


def middle(L):
    # 照片 2：椅子上的黑色背包和橙白键盘
    from .furniture import chair  # 位置与 furniture.build 中 Chair_2 对应
    cx, cy, a = -.12, -3.0, -62
    m = Mesh("Backpack")
    with m.under(at(cx, cy, .45) @ rot("Z", a)):
        cloth_heap(m, (0, -.07, 0), (.38, .30, .36), "black_cloth", 81, 24)
        m.tube([(-.1, .08, .2), (-.16, .1, .1), (-.14, .06, .02)], .012, "black", 6)
    m.done(TEX)
    m = Mesh("Keyboard_Orange")
    with m.under(at(cx, cy, .452) @ rot("Z", a)):
        m.box((-.17, .10, 0), (.17, .21, .022), "white", .004)
        m.add([(.165, .205, .0235), (-.165, .205, .0235), (-.165, .105, .0235), (.165, .105, .0235)], [(0, 1, 2, 3)], "kb_orange", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m.done(TEX)
    m = Mesh("Slippers_Black")
    shoe(m, -.48, L.b1 - .16, 75, "black", "black", True)
    shoe(m, -.50, L.b1 - .04, 62, "black", "black", True)
    m.done(TEX)

    # 左侧桌面
    dz, fx = L.D["loft"]["desk_z"], L.x0 + L.D["loft"]["desk_depth"]
    m = Mesh("Desk_Items_Left")
    bottle(m, L.x0 + .40, L.b1 - 1.12, dz, "red", .30, .042, "book_red")
    m.lathe([(0, 0), (.05, 0), (.085, .06), (.08, .06), (.045, .008), (0, .008)], "white", 24, (L.x0 + .44, L.b1 - 1.30, dz))
    with m.under(at(L.x0 + .42, L.b1 - .55, dz) @ rot("Z", 12)):
        m.box((-.13, -.17, 0), (.13, .17, .035), "red", .008)
    m.done(TEX)
    m = Mesh("Coat_Chair_Left")
    fold(m, "coat_left", (-.80, -3.95, .47), (.9, .9), (.38, .36), [((-1.0, -4.15, .3), (-.6, -3.75, .455)), ((-.62, -4.15, .5), (-.55, -3.75, .82))], "khaki", .012, 91, waves=(1.6, 1.8), bend=.1)
    m.done(TEX)
    m = Mesh("Coat_Chair_Right")
    fold(m, "coat_right", (.93, -3.95, .47), (.9, .9), (.38, .36), [((.73, -4.15, .3), (1.13, -3.75, .455)), ((.66, -4.15, .5), (.72, -3.75, .82))], "black_cloth", .012, 92, waves=(1.6, 1.8), bend=.1)
    m.done(TEX)

    # 书架上的书和杂物
    rng = np.random.default_rng(7)
    m = Mesh("Books_Shelves")
    mats = ["book_red", "book_blue", "book_yellow", "paper", "offwhite", "pink", "dark_grey", "green"]
    q = L.D["loft"]
    ya, yb = L.b1 - .03, L.b2 + .06
    cols = [ya + (yb - ya) * c for c in (.0, .27, .5, .73, 1.0)]
    for s, w in ((-1, L.x0), (1, L.x1)):
        for ci, z, n in (((3, q["shelf_boards"][0], 6), (2, q["shelf_boards"][1], 4)) if s > 0 else ((3, q["shelf_boards"][0], 7), (1, q["shelf_boards"][1], 5), (3, q["desk_z"], 6))):
            y = cols[ci] - .03
            for _ in range(n):
                t, h, d = rng.uniform(.014, .034), rng.uniform(.14, .19), rng.uniform(.12, .17)
                m.box((w - s * .03, y, z), (w - s * (.03 + d), y - t, z + h), mats[rng.integers(len(mats))], .002)
                y -= t + .002
    m.done(TEX)


def entry(L):
    # 鞋架：只有一个，在靠主房间的一侧
    x0, y0, w, n = L.pw + .015, L.py0 + .67, .23, .56
    c, zs = "black", (.06, .24, .42, .58)
    ya, yb = y0, y0 + n
    m = Mesh("Shoe_Rack")
    for z in zs:
        for i in range(5):
            x = x0 + .012 + i * (w - .024) / 4
            m.cyl((x, ya, z), (x, yb, z), .006, c, 6)
        for y in (ya, yb):
            m.box((x0, y - .008, z - .008), (x0 + w, y + .008, z + .008), c, .002)
    for y in (ya, yb):
        for x in (x0 + .01, x0 + w - .01):
            m.cyl((x, y, 0), (x, y, zs[-1] + .02), .010, c, 8)
        for z, z2 in zip(zs[:-1], zs[1:]):
            for sx in (-1, 1):
                m.tube([(x0 + w / 2 + sx * .06, y, z), (x0 + w / 2 + sx * .025, y, (z + z2) / 2), (x0 + w / 2 + sx * .06, y, z2)], .007, c, 6)
        m.tube([(x0 + .01, y, .58), (x0 + .015, y, .66), (x0 + .06, y, .68), (x0 + .17, y, .68), (x0 + .215, y, .66), (x0 + .22, y, .58)], .010, c, 8)
    m.done(TEX)
    collide(x0, ya - .02, x0 + w, yb + .02, 0, .9)
    m = Mesh("Shoes_Rack")
    for z, dy, mt, sole in ((.58, .15, "white", "offwhite"), (.58, .40, "shoe_grey", "white"), (.42, .15, "white", "offwhite"), (.42, .40, "white", "bristle"),
                            (.24, .15, "offwhite", "white"), (.24, .40, "black", "white"), (.06, .15, "black", "black"), (.06, .40, "dark_grey", "black")):
        for k in (-1, 1):
            shoe(m, x0 + .118, y0 + dy + k * .052, -90, mt, sole, z=z + .007, s=.92)
    m.done(TEX)

    # 扫把两件套：靠大门边的墙角直立；杆子与扫把头垂直（用户说明），尺寸按用户给的示意图
    bx, by = L.pw + .055, L.py0 + .47
    m = Mesh("Broom_Entry", (bx, by, 0), dict(kind="broom", label="扫把"))
    with m.under(at(bx, by, 0) @ rot("Z", 90)):     # 局部 x 为扫把头长边，贴墙放
        rng = np.random.default_rng(5)
        rows, cols = 5, 30
        for j in range(rows):
            for i in range(cols):
                u, v = (i + .5) / cols - .5, (j + .5) / rows - .5
                top = (u * .27, v * .036, .085)
                tip = (u * .30 + rng.uniform(-.003, .003), v * .056 + rng.uniform(-.003, .003), rng.uniform(0, .005))
                m.tube([top, tip], .0032, "bristle_grey", 4, r2=.0042, caps=False)
        with m.under(at(0, 0, .080)):
            m.prism(rrect(.28, .046, .012, 4), .030, "mint", .004, True)
        m.lathe([(.020, 0), (.016, .02), (.0135, .045), (0, .045)], "mint", 18, (0, 0, .108))
        m.cyl((0, 0, .14), (0, 0, .70), .0095, "chrome", 16)
        m.cyl((0, 0, .40), (0, 0, .45), .0125, "mint", 16)
        m.lathe([(0, 0), (.013, 0), (.0145, .01), (.0145, .125), (.011, .137), (0, .14)], "mint", 18, (0, 0, .68))
    m.done(TEX)
    px, py = L.pw + .165, L.py0 + .165
    m = Mesh("Dustpan_Entry", (px, py, 0), dict(kind="dustpan", label="簸箕"))
    with m.under(at(px, py, 0) @ rot("Z", 90)):     # 开口朝局部 -y（通道一侧）
        W, D, t = .26, .25, .004
        fy, ry = -D / 2, D / 2
        prof = [(fy, .004), (fy + .10, .012), (ry - .03, .016), (ry, .02)]          # 底面
        side = [(fy, .012), (fy + .05, .05), (ry - .10, .095), (ry - .06, .10), (ry, .092)]  # 侧板上沿
        m.sheet(lambda u, v: ((u - .5) * (W - .02 * v), fy + D * v, .006 + .012 * v), 6, 6, "mint", t)
        for sx in (-1, 1):
            def edge(u, v, sx=sx):
                y = fy + D * u
                h = float(np.interp(y, [q[0] for q in side], [q[1] for q in side]))
                return (sx * ((W - .02 * u) / 2 - .006 * v), y, .006 + .012 * u + (h - .006 - .012 * u) * v)
            m.sheet(edge, 12, 4, "mint", t)
        m.sheet(lambda u, v: ((u - .5) * (W - .02 - .012 * v), ry - .002 - .004 * v, .018 + .075 * v), 8, 4, "mint", t)
        m.sheet(lambda u, v: ((u - .5) * (W - .032), ry - .10 + .096 * v, .097 + .006 * math.sin(v * math.pi)), 8, 6, "mint", t)
        for i in range(26):                          # 黄色梳齿
            x = -.105 + .21 * i / 25
            m.box((x - .0026, ry - .114, .090), (x + .0026, ry - .092, .103), "comb_yellow", .001)
        m.box((-.112, ry - .098, .098), (.112, ry - .086, .105), "comb_yellow", .002)
        qy = ry - .045
        m.lathe([(.018, 0), (.0145, .018), (.013, .03), (0, .03)], "mint", 18, (0, qy, .098))
        m.cyl((0, qy, .12), (0, qy, .70), .0095, "chrome", 16)
        m.cyl((0, qy, .38), (0, qy, .43), .0125, "mint", 16)
        m.tube([(0, qy, .665), (0, qy, .735), (0, qy + .006, .752), (0, qy + .018, .768), (0, qy + .052, .808), (0, qy + .056, .814)], .0145, "mint", 16)
        m.box((-.012, qy - .034, .675), (.012, qy - .012, .705), "mint", .004)
    m.done(TEX)
    collide(L.pw, L.py0, L.pw + .29, by + .16, 0, .8)

    # 厕所门口的黑色地垫
    m = Mesh("Door_Mat")
    with m.under(at(L.pw + .24, L.bdoor0 + .24, 0)):
        m.prism(rrect(.42, .60, .04, 5), .012, "black", .003)
    m.done(TEX)

    # 大门边开放格里的日用品
    c, y0, y1 = L.D["cabinets"], L.py0 + .03, L.py0 + .012 + L.D["cabinets"]["open_shelf"]
    x = L.pc + .06
    sh = c["shelves"]
    m = Mesh("Shelf_Items")
    m.box((x + .02, y0 + .04, sh[1]), (x + .22, y1 - .05, sh[1] + .36), "dark_grey", .03)
    m.box((x + .012, y0 + .08, sh[1] + .06), (x + .02, y1 - .09, sh[1] + .22), "black", .01)
    for i in range(3):
        m.box((x + .01, y0 + .05, sh[2] + i * .068), (x + .2, y0 + .25, sh[2] + .064 + i * .068), ("bucket_blue", "bristle", "white")[i], .006)
        m.box((x + .006, y0 + .06, sh[2] + .006 + i * .068), (x + .01, y0 + .24, sh[2] + .054 + i * .068), "offwhite", .002)
    for i, (dy, mt, h) in enumerate(((.06, "white", .24), (.15, "book_blue", .20), (.24, "white", .22))):
        m.lathe([(0, 0), (.036, 0), (.038, .02), (.036, h * .75), (.015, h * .85), (.015, h), (0, h)], mt, 16, (x + .05, y0 + dy, sh[3]))
    m.box((x + .02, y0 + .10, sh[3] + .205), (x + .2, y0 + .32, sh[3] + .31), "book_blue", .02)
    m.box((x + .03, y0 + .03, sh[0]), (x + .3, y0 + .28, sh[0] + .16), "offwhite", .01)
    m.done(TEX)


def build(L, tex):
    global TEX
    TEX = tex
    left_row(L)
    right_row(L)
    middle(L)
    entry(L)
