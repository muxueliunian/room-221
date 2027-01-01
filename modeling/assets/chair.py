"""蓝色塑料椅：一体注塑。靠背、扶手和两条后腿是同一片弯板，座面边缘下卷，四条腿外撇，相接处都是大圆角。
对照实拍的正面、侧面、背面。"""
import math
import numpy as np
from lib.geom import collide, at, rot
from lib.sdf import chaikin, dense, shape2, smin, solid, step

# 弯板展开后的右半边轮廓：(沿弯板的弧长, 高度)
EDGE = [(0, .760), (.10, .762), (.19, .766), (.25, .772), (.295, .780), (.330, .782), (.362, .775), (.392, .760), (.425, .749), (.470, .744), (.520, .741), (.540, .738), (.548, .722),
        (.547, .690), (.540, .673), (.518, .668), (.460, .667), (.400, .664), (.345, .652), (.300, .628), (.268, .592), (.246, .545), (.236, .49), (.232, .43), (.227, .28), (.219, .10), (.214, -.02),
        (.186, -.02), (.187, .10), (.188, .28), (.186, .43), (.181, .49), (.168, .540), (.146, .576), (.110, .597), (.06, .606), (0, .608)]
EDGE = [(s * .925, z if z < .46 else .46 + (z - .46) * .88) for s, z in EDGE]


def _plan():
    """弯板的平面走向：后面是半个椭圆，两侧往前伸直成扶手"""
    a = np.linspace(-math.pi / 2, 0, 90)
    q = [(.223 * math.cos(t), -.020 + .206 * math.sin(t)) for t in a] + [(.223 - .008 * k * k, -.020 + .21 * k) for k in np.linspace(.05, 1, 20)]
    P = np.array(q)
    P = np.vstack([P[:0:-1] * (-1, 1), P])
    P = dense(P, .002, False)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return P, L - L[-1] / 2


def _field(X, Y, Z):
    from scipy.ndimage import map_coordinates
    from scipy.spatial import cKDTree
    # ---- 弯板：先把每个点换成（弧长、高度、离板面的距离）
    P, L = _plan()
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    N = np.column_stack([t[:, 1], -t[:, 0]])                       # 朝外
    x, y, z = X[:, 0, 0], Y[0, :, 0], Z[0, 0, :]
    q = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2)
    _, i = cKDTree(P).query(q)
    d = q - P[i]
    s = (L[i] + (d * t[i]).sum(1)).reshape(len(x), len(y))
    o = (d * N[i]).sum(1).reshape(len(x), len(y))
    lean = .030 * np.clip((z - .45) / .28, 0, 1.2) ** 1.5 + .088 * np.clip((.49 - z) / .49, 0, 1.1) ** 1.3
    E = chaikin([(a, b) for a, b in EDGE] + [(-a, b) for a, b in EDGE[-2:0:-1]], 3)
    h = .0015
    gs, gz = np.arange(-.62, .62, h), np.arange(-.06, .84, h)
    S2 = shape2(E, np.stack(np.meshgrid(gs, gz, indexing="ij"), -1).reshape(-1, 2)).reshape(len(gs), len(gz))
    D2 = map_coordinates(S2, [np.broadcast_to(((s + .62) / h)[..., None], X.shape), np.broadcast_to((z + .06) / h, X.shape)], order=1, mode="nearest")
    T = .0050 + .0080 * (1 - step(.50, .620, z))
    u, v = np.maximum(D2 + T, 0), np.maximum(np.abs(o[..., None] - lean), 0)
    back = np.hypot(u, v) - T

    # ---- 座面：平面轮廓 + 从边缘往下卷的剖面
    k = 72
    O = []
    for j in range(k):
        a = 2 * math.pi * j / k
        c, s_ = math.cos(a), math.sin(a)
        e = 2 / 3.6
        yy = .198 * math.copysign(abs(s_) ** e, s_)
        O.append((.212 * math.copysign(abs(c) ** e, c) * (1 - .24 * step(.10, -.20, yy)), yy + .020))
    d2 = -shape2(chaikin(O, 1), q).reshape(len(x), len(y))
    xx, yy = q[:, 0].reshape(d2.shape), q[:, 1].reshape(d2.shape)
    side = np.exp(-(np.maximum(d2, 0) / .042) ** 1.6) * step(.10, .16, np.abs(xx))
    z0 = .447 - .009 * np.exp(-(xx / .13) ** 2 - ((yy + .03) / .12) ** 2) - .014 * step(.11, .24, yy) + .017 * side * step(.06, -.09, yy)
    r = .020
    w = Z - z0[..., None]
    dd = d2[..., None]
    drop = (.036 + .020 * step(.10, -.10, yy) * step(.10, .16, np.abs(xx)))[..., None]
    top = np.where(dd >= r, np.abs(w), np.hypot(dd - r, w))
    arc = np.where((dd < r) & (w > -r), np.abs(np.hypot(dd - r, w + r) - r), 9)
    wall = np.hypot(dd, np.maximum(np.maximum(w + r, -drop - w), 0))
    seat = np.minimum(np.minimum(top, arc), wall) - .0042

    # ---- 前腿：上粗下细，根部融进座面前角
    A, B = np.array((.167, .179, .452)), np.array((.215, .234, -.03))
    v_ = B - A
    X_ = np.abs(X)
    t_ = np.clip(((X_ - A[0]) * v_[0] + (Y - A[1]) * v_[1] + (Z - A[2]) * v_[2]) / v_.dot(v_), 0, 1)
    dx, dy, dz = X_ - A[0] - t_ * v_[0], Y - A[1] - t_ * v_[1], Z - A[2] - t_ * v_[2]
    c = math.sqrt(.5)
    dn, dm = (dx + dy) * c, (dx - dy) * c                           # 截面偏扁：朝外的方向薄一点
    R = .0215 - .0065 * t_ ** .7
    leg = (np.sqrt((dn * 1.18) ** 2 + dm ** 2 + dz ** 2) - R) * .92
    # ---- 座面后角伸出来接到后腿上
    j = int(np.argmin(np.abs(L - .1915)))
    A = np.array((*P[j], .428))
    B = np.array((A[0] * .70, A[1] + .075, .438))
    A = A + (B - A) * .30
    v_ = B - A
    t_ = np.clip(((X_ - A[0]) * v_[0] + (Y - A[1]) * v_[1] + (Z - A[2]) * v_[2]) / v_.dot(v_), 0, 1)
    p = [X_ - A[0] - t_ * v_[0], Y - A[1] - t_ * v_[1], Z - A[2] - t_ * v_[2]]
    web = np.sqrt((p[0] ** 2 + p[1] ** 2) * .7 + p[2] ** 2) - .0165
    f = smin(smin(smin(seat, leg, .034), web, .030), back, .030)
    f = np.maximum(f, z0[..., None] * 0 - Z)                        # 脚底削平
    return np.maximum(f, w - .0045 - np.maximum(leg - .006, 0) * 1.5).astype("f4")   # 腿根不顶穿座面


def chair(m, x, y, deg, name=None):
    V, F = solid("chair_v4", _field, (-.300, -.340, -.006), (.300, .280, .800), .003, 11000, "9b")
    with m.under(at(x, y, 0) @ rot("Z", deg)):
        m.raw(V, F, "chair_blue", True)
        for k in (-.08, 0, .08):                                    # 座面底部加强筋
            m.box((k - .0015, -.12, .412), (k + .0015, .13, .436), "chair_blue")
    if name:
        collide(x - .22, y - .22, x + .22, y + .22, 0, .8, tag=name)
    return V, F
