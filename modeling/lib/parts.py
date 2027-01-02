"""网页里会动的东西：哪些能推能拿、多重、碰撞用什么形状、哪些绑在一起；以及能拉动的布。
坐标沿用建模坐标（z 向上），导出时再换成网页坐标。"""
import math
import numpy as np
from . import geom

# 名字: (质量 kg, 形状, 绑在它身上一起动的物件)
#   box   自动取最贴的方盒      round  竖着的圆柱形，按方盒算但容易滚倒
BODIES = {
    "Chair_1": (3.0, "chair", ("Pants_Chair", "Tote_Olive")),
    "Chair_2": (3.0, "chair", ()),
    "Chair_3": (3.4, "chair", ("Seat_Bags_Right",)),
    "Chair_4": (3.0, "chair", ()),
    "Office_Chair_1": (11, "office", ("Coat_Office", "Tote_Black", "Umbrella")),
    "Office_Chair_2": (13, "office", ("Backpack_Hung",)),
    "Suitcase_Silver": (5, "box", ()),
    "Suitcase_Dark": (6, "box", ("Suitcase_Clutter",)),
    "Box_Black": (1.6, "box", ()),
    "Carton_Open": (.8, "box", ()),
    "Storage_Tote": (2.0, "box", ()),
    "Backpack": (3.0, "box", ()),
    "Slipper_1": (.16, "box", ()),
    "Slipper_2": (.16, "box", ()),
    "Shoe_White_L": (.4, "box", ()),
    "Shoe_White_R": (.4, "box", ()),
    "Water_Blue": (.35, "round", ()),
    "Water_White": (.12, "round", ()),
    "Jar_Clear": (.10, "round", ()),
    "Bottle_Big": (.9, "round", ()),
    "Bottle_Flat": (.03, "box", ()),
    "Cola": (.25, "round", ()),
    "Flat_Box": (.4, "box", ()),
    "Bowl": (.35, "box", ()),
    "Tray_Mint": (.08, "box", ()),
    "Tissue_Ball": (.02, "box", ()),
    "Desk_Clock": (.3, "box", ()),
    "Pillow_Pink": (.5, "box", ()),
    "Pillow_Yellow": (.3, "box", ()),
    "Broom_Entry": (.6, "box", ()),
    "Dustpan_Entry": (.5, "box", ()),
    "Bucket": (.6, "box", ("Basin_Green",)),
    "Broom": (.5, "box", ()),
    "Mop": (.8, "box", ()),
}
SLIM = {"Backpack": .05}                  # 肩带甩在外面的，碰撞盒只包住包身
WELD = {c: n for n, b in BODIES.items() for c in b[2]}
CLOTH = {"Towel_Striped": ("stripes",), "Towel_Blue": ("towel_blue",), "Curtain_Left": ("curtain", "white"), "Curtain_Right": ("curtain", "white")}
HINGE = ("BalconyDoor_Leaf", "BathroomDoor_Leaf", "EntryDoor_Leaf", "Cabinet_Lower_", "Cabinet_Upper_")
SPIN = ("Fan_1_Head", "Fan_2_Head", "Fan_1_Blades", "Fan_2_Blades", "Rocker_", "Knob_")
OCCLUDE = HINGE[:3]                        # 会动，但平时关着，烘焙时仍然挡光

# 椅子的碰撞形状：局部坐标里的方盒 (中心, 半边长)，+y 是坐着时的前方
CHAIR = [((0, .02, .440), (.205, .195, .022)), ((0, -.222, .700), (.185, .026, .065)), ((-.212, .06, .715), (.018, .15, .038)), ((.212, .06, .715), (.018, .15, .038)),
         ((-.205, .220, .21), (.018, .018, .21)), ((.205, .220, .21), (.018, .018, .21)), ((-.200, -.190, .32), (.018, .030, .32)), ((.200, -.190, .32), (.018, .030, .32))]
OFFICE = [((0, 0, .045), (.235, .235, .045)), ((0, 0, .26), (.035, .035, .17)), ((0, 0, .462), (.235, .225, .035)), ((0, -.285, .80), (.215, .045, .25)), ((0, -.305, 1.16), (.15, .045, .07)),
          ((-.281, .0, .56), (.035, .12, .11)), ((.281, .0, .56), (.035, .12, .11))]


def name_in(n, group):
    return any(n == g or (g.endswith("_") and n.startswith(g)) for g in group)


def moves(n):
    """这件东西会不会动（会动的不进固定的光照贴图）"""
    return n in BODIES or n in WELD or n in CLOTH or name_in(n, HINGE) or name_in(n, SPIN)


def occludes(n):
    """烘焙固定物件的光照时要不要挡光"""
    return not moves(n) or n in OCCLUDE


def verts(o):
    a = np.empty(len(o.data.vertices) * 3, "f4")
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3) + np.array(o.location)


def obb(P, shrink=.0015):
    """绕竖轴转到最贴合的方盒：(中心, 半边长, 角度)"""
    best = None
    q = P[:, :2]
    for a in np.radians(np.arange(0, 90, 2)):
        c, s = math.cos(a), math.sin(a)
        r = q @ np.array([[c, -s], [s, c]])
        lo, hi = r.min(0), r.max(0)
        k = np.prod(hi - lo)
        if best is None or k < best[0]:
            best = (k, a, lo, hi)
    _, a, lo, hi = best
    m = (lo + hi) / 2
    c, s = math.cos(a), math.sin(a)
    z0, z1 = P[:, 2].min(), P[:, 2].max()
    return (m[0] * c - m[1] * s, m[0] * s + m[1] * c, (z0 + z1) / 2), tuple(np.maximum((hi - lo) / 2 - shrink, .004)) + ((z1 - z0) / 2 - shrink * .5,), a


def bodies(yaw):
    """给网页的刚体表。yaw：椅子的朝向（度）"""
    obs = {o.name: o for o in geom.OBJECTS}
    out = []
    for n, (mass, kind, weld) in BODIES.items():
        o = obs[n]
        px, py, pz = o.location
        if kind in ("chair", "office"):
            a = math.radians(yaw[n])
            c, s = math.cos(a), math.sin(a)
            B = [((x * c - y * s, x * s + y * c, z), h, a) for (x, y, z), h in (CHAIR if kind == "chair" else OFFICE)]
            for w in weld:
                if w.startswith(("Backpack", "Seat_Bags")):
                    C, h, b = obb(verts(obs[w]))
                    B.append(((C[0] - px, C[1] - py, C[2] - pz), h, b))
        else:
            C, h, a = obb(verts(o), SLIM.get(n, .0015))
            B = [((C[0] - px, C[1] - py, C[2] - pz), h, a)]
        f = lambda v: round(float(v), 4)
        out.append(dict(node=n, label=o.get("label", ""), mass=mass, kind=kind, weld=list(weld),
                        boxes=[[f(C[0]), f(C[2]), f(-C[1]), f(h[0]), f(h[2]), f(h[1]), f(a)] for C, h, a in B]))
    return out


SOLID = ("Wall_", "Floor_", "Ceiling_", "Desk_Left", "Desk_Right", "Bookshelf_", "Bunk_", "Cabinet_Body", "Window_", "BalconyDoor_Frame", "BathroomDoor_Frame", "EntryDoor_Frame", "Balcony_Walls", "Balcony_Railing", "Bathroom_Walls", "Corridor_Blocker")
WHOLE = ("Washer", "Suitcase_Left", "Quilt_Bag", "Boxes_Left", "Underbed_Right", "Monitor_Right", "Laptop_Stand", "AirConditioner", "Shoe_Rack", "Shoes_Rack")


def solids(L):
    """固定的碰撞方盒 [x0,x1,y0,y1,z0,z1]（网页坐标，y 向上）"""
    out = []
    add = lambda a, b: out.append([round(float(v), 4) for v in (a[0], b[0], a[2], b[2], -b[1], -a[1])])
    for n, bs in geom.BOXES.items():
        if moves(n) or not any(n.startswith(s) for s in SOLID) or n.startswith(("Bunk_Left_Boards", "Bunk_Right_Boards")):
            continue
        for a, b in bs:
            d = sorted(b[i] - a[i] for i in range(3))
            if d[1] > .035 and d[2] > .10:
                add(a, b)
    obs = {o.name: o for o in geom.OBJECTS}
    for n in WHOLE:
        P = verts(obs[n])
        add(P.min(0), P.max(0))
    b = L.D["bed"]
    lt, zt = b["lower_rail_top"], b["upper_rail_top"]
    for x0, x1, y0, y1, z0, z1 in ((L.x0, L.fw - .05, L.b1, L.b0, lt - .06, lt + .052), (L.fe + .05, L.x1, L.b1, L.b0, lt - .06, lt + .068),
                                   (L.x0, L.fw - .05, L.b2, L.b0, zt - .09, zt + .05), (L.fe + .05, L.x1, L.b2, L.b0, zt - .09, zt + .05)):
        add((x0, y0, z0), (x1, y1, z1))
    f = L.fe                                # 白腿小桌的桌面
    tx, ty = f - .10, L.b0 - .625
    add((tx - .29, ty - .19, .235), (tx + .29, ty + .19, .268))
    xs = L.bx0 + L.D["bathroom"]["west_step"]
    add((L.bx0, (L.cub + L.py1) / 2 - .24, .68), (L.bx0 + .38, (L.cub + L.py1) / 2 + .24, .80))
    return out


def rods(L):
    """细长的圆杆（梯子立杆）：给布料碰撞用，[x0,y0,z0, x1,y1,z1, 半径]"""
    out = []
    lad = L.D["ladder"]
    yc = L.b0 - lad["center_from_window"]
    for s, f in ((-1, L.fw), (1, L.fe)):
        fx = lambda z: f - s * (.020 + lad["foot_out"] * (1 - z / 1.80))
        for dy in (-lad["width"] / 2, lad["width"] / 2):
            out.append([round(v, 4) for v in (fx(.01), .01, -(yc + dy), fx(1.83), 1.83, -(yc + dy), .0175)])
    return out


def coarse(name, P0, T, P, h, pins=(), rail=(), **kw):
    """从精细的裁片重新划一张粗网格，位置按原来的三角形插值。pins、rail 是判断裁片坐标 (u, v) 的函数"""
    from .sim import panel
    lo, hi = P0.min(0), P0.max(0)
    Q, F, _, _ = panel([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], h)
    A, B, C = P0[T[:, 0]], P0[T[:, 1]], P0[T[:, 2]]
    den = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
    den = np.where(abs(den) < 1e-12, 1e-12, den)
    V = []
    for p in Q:
        a = ((B[:, 1] - C[:, 1]) * (p[0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (p[1] - C[:, 1])) / den
        b = ((C[:, 1] - A[:, 1]) * (p[0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (p[1] - C[:, 1])) / den
        m = np.minimum(np.minimum(a, b), 1 - a - b)
        i = int(np.argmax(m))
        w = np.array([a[i], b[i], 1 - a[i] - b[i]])
        V.append(w @ P[T[i]])
    V = np.array(V)
    store(name, V, F, [i for i, p in enumerate(Q) if pins and pins(*p)], [i for i, p in enumerate(Q) if rail and rail(*p)], **kw)


def store(name, V, F, pins, rail, **kw):
    geom.CLOTHS[name] = dict(pos=[round(float(v), 4) for p in V for v in (p[0], p[2], -p[1])], tri=[int(i) for f in F for i in f], pins=[int(i) for i in pins], rail=[int(i) for i in rail], mats=list(CLOTH[name]), **kw)
