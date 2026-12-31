"""蓝色塑料椅：一体注塑。对照照片 1、2、6：座面前宽后窄、边缘下卷，靠背是一条宽带，
从背后绕到两侧变成短扶手；后腿往上长成靠背的支柱。"""
import math
from lib.geom import collide, at, rot
from lib.sim import organic


def _build(q):
    # 座面：略凹的壳，边缘下卷
    n = 40

    def rim(t, k):
        a = t * 2 * math.pi
        c, s = math.cos(a), math.sin(a)
        e = 2 / 3.4
        x = .228 * math.copysign(abs(c) ** e, c)
        y = .215 * math.copysign(abs(s) ** e, s)
        x *= 1 - .10 * max(0, -s) + .03 * max(0, s)
        return x * k, y * k + .012

    rings = [(1.0, .418), (1.012, .432), (1.0, .446), (.93, .4535), (.75, .449), (.5, .444), (.25, .442), (.02, .441)]
    V = [(*rim(i / n, k), z + .006 * max(0, rim(i / n, k)[1] / .2) ** 2 * (1 if z > .43 else 0) - .010 * (abs(rim(i / n, k)[0]) / .22) ** 2 * (1 if k < .97 else 0)) for k, z in rings for i in range(n)]
    under = [(.96, .420), (.75, .424), (.4, .422), (.02, .421)]
    base = len(V)
    V += [(*rim(i / n, k), z) for k, z in under for i in range(n)]
    F = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rings) - 1) for i in range(n)]
    F += [((base if r == 0 else base + r * n) + i, base + (r + 1) * n + i, base + (r + 1) * n + (i + 1) % n, base + r * n + (i + 1) % n) for r in range(3) for i in range(n)]
    F += [(i, base + i, base + (i + 1) % n, (i + 1) % n) for i in range(n)]
    F += [tuple(7 * n + i for i in range(n)), tuple(base + 3 * n + i for i in range(n))[::-1]]
    q.add(V, F, "x", True)

    def limb(pts, prof):
        """prof：每点的半宽 (a,b)，椭圆截面"""
        import numpy as np
        P = np.array(pts, float)
        seg = 14
        V, F = [], []
        for i, p in enumerate(P):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            t /= np.linalg.norm(t)
            r = np.array((p[0], p[1], 0.0))
            r = r - t * r.dot(t)
            r /= np.linalg.norm(r) + 1e-9
            s = np.cross(t, r)
            a, b = prof[i]
            V += [tuple(p + r * a * math.cos(k * 2 * math.pi / seg) + s * b * math.sin(k * 2 * math.pi / seg)) for k in range(seg)]
        for i in range(len(P) - 1):
            F += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
        F += [tuple(range(seg))[::-1], tuple((len(P) - 1) * seg + k for k in range(seg))]
        q.add(V, F, "x", True)

    for s in (-1, 1):
        # 前腿：根部宽，和座面圆滑相接
        limb([(s * .150, .150, .426), (s * .172, .172, .410), (s * .188, .188, .375), (s * .200, .200, .30), (s * .212, .214, .15), (s * .222, .226, 0)],
             [(.040, .046), (.032, .040), (.0235, .029), (.0195, .023), (.0165, .0185), (.0145, .0155)])
        # 后腿一直长到靠背
        limb([(s * .232, -.268, 0), (s * .222, -.246, .15), (s * .206, -.218, .30), (s * .188, -.192, .40), (s * .181, -.180, .46), (s * .179, -.176, .54), (s * .176, -.172, .62), (s * .170, -.163, .72)],
             [(.0145, .0155), (.0165, .019), (.0195, .024), (.024, .032), (.023, .030), (.018, .026), (.017, .034), (.016, .050)])
        limb([(s * .182, -.184, .425), (s * .150, -.145, .428), (s * .11, -.10, .430)], [(.024, .030), (.014, .040), (.008, .035)])

    # 座面底下的加强筋和一圈凸缘，弯腰就能看到
    for k in range(6):
        a = k * math.pi / 3 + .26
        c, s_ = math.cos(a), math.sin(a)
        V = [(c * r_ - s_ * w_, s_ * r_ + c * w_, z_) for r_, z_ in ((.055, .4285), (.055, .4075), (.150, .4145), (.150, .4300)) for w_ in (-.0022, .0022)]
        q.add(V, [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 7, 5), (0, 6, 4, 2), (1, 3, 5, 7)], "x", False)
    q.add([(r_ * math.cos(t_), r_ * math.sin(t_), z_) for r_, z_ in ((.052, .4285), (.052, .4045), (.056, .4045), (.056, .4285)) for t_ in [i * math.pi / 16 for i in range(32)]],
          [(j * 32 + i, j * 32 + (i + 1) % 32, (j + 1) * 32 + (i + 1) % 32, (j + 1) * 32 + i) for j in range(3) for i in range(32)], "x", True)

    # 靠背宽带
    m, w = 60, 9
    V, F = [], []
    for side in (0, 1):
        for i in range(m + 1):
            u = i / m
            a = math.radians(-196 + 212 * u)
            e = abs(u - .5) * 2
            R = .238 + .012 * (1 - e)
            t = .0085 + .003 * (1 - e)
            h = .150 * (1 - .60 * max(0, (e - .30) / .70) ** 1.25)
            zc = .760 - .052 * max(0, (e - .25) / .75) ** 1.4 + .006
            if e > .93:
                h *= math.sqrt(max(.02, 1 - ((e - .93) / .07) ** 2))
            for j in range(w + 1):
                v = j / w - .5
                r = R + .016 * v + (t if side else -t) * math.sqrt(max(.05, 1 - (abs(v) * 2) ** 6))
                V.append((r * math.cos(a) * .96, r * math.sin(a) * .98 + .012, zc + v * h))
    W = w + 1
    K = (m + 1) * W
    for i in range(m):
        for j in range(w):
            a, b = i * W + j, (i + 1) * W + j
            F += [(a, a + 1, b + 1, b), (K + a, K + b, K + b + 1, K + a + 1)]
        for j in (0, w):
            a, b = i * W + j, (i + 1) * W + j
            F.append((a, b, K + b, K + a) if j == 0 else (a, K + a, K + b, b))
    for i in (0, m):
        for j in range(w):
            a = i * W + j
            F.append((a, K + a, K + a + 1, a + 1) if i == 0 else (a, a + 1, K + a + 1, K + a))
    q.add(V, F, "x", True)


def chair(m, x, y, deg, name=None):
    V, F = organic("chair_v2", _build, .0042, 5, 9000)
    with m.under(at(x, y, 0) @ rot("Z", deg)):
        m.raw(V, F, "chair_blue", True)
        for sx, sy, yy in ((-1, 1, .226), (1, 1, .226), (-1, -1, .268), (1, -1, .268)):
            m.cyl((sx * (.222 if sy > 0 else .232), sy * yy, -.001), (sx * (.222 if sy > 0 else .232), sy * yy, .006), .0165, "dark_grey", 14)
        # 座面底部加强筋
        for k in (-.09, 0, .09):
            m.box((k - .002, -.13, .405), (k + .002, .15, .424), "chair_blue", .001)
    if name:
        collide(x - .22, y - .22, x + .22, y + .22, 0, .8, tag=name)
    return V, F
