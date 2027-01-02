"""表面材质：每种都按真实结构一层层算出来（木纹的导管、釉面的针孔、喷粉漆的橘皮、布的经纬纱、毛巾的线圈），
颜色、凹凸、粗糙度、明暗四样来自同一份结构，所以互相对得上。全部可平铺，长度单位是米。

两档：
  大图（M_ 开头）   一遍 0.4 到 2 米，木纹走向、划痕、折痕、脏污
  细图（m_ 开头）   一遍 2 到 10 厘米，凑近到 30 厘米时看到的颗粒、纱线、线圈
每个函数返回 dict(size=一遍多少米, h=高度（米）, rough=粗糙度 0..1, mul=明暗倍数（1 为不变）, color=底色 sRGB 或没有)。"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd

SETS = {}


def surf(fn):
    SETS[fn.__name__] = fn
    return fn


# ---------- 工具 ----------
def R(seed):
    return np.random.default_rng(seed)


def spec(n, lo, hi, beta=1.0, ax=1.0, ay=1.0, seed=0, warp=None):
    """频谱合成的平铺噪声，标准差为 1。lo..hi 是一遍里的周期数；ax、ay 大于 1 表示这个方向变化更快（拉出条纹）。"""
    fy, fx = np.fft.fftfreq(n)[:, None] * n, np.fft.rfftfreq(n)[None, :] * n
    f = np.hypot(fx / ax, fy / ay)
    k = np.zeros_like(f)
    on = (f >= lo) & (f <= hi)
    k[on] = f[on] ** -beta
    k[(f > hi)] = (hi ** -beta) * np.exp(-((f[f > hi] - hi) / (hi * .35)) ** 2)
    k[0, 0] = 0
    r = R(seed)
    a = np.fft.irfft2(k * np.exp(2j * np.pi * r.random(f.shape)) * r.rayleigh(1, f.shape), (n, n))
    a = (a - a.mean()) / (a.std() + 1e-12)
    return sample(a, *warp) if warp else a


def sample(a, dx, dy):
    """按像素位移取样（边界循环）"""
    n = a.shape[0]
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    return nd.map_coordinates(a, [y + dy, x + dx], order=1, mode="grid-wrap")


def blur(a, s):
    return nd.gaussian_filter(a, s, mode="wrap")


def step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def strokes(n, lines, soft=0.0, base=0, ss=2):
    """画一批折线（循环边界），返回 0..1。lines: (点列, 宽度像素, 亮度 0..1)"""
    im = Image.new("L", (n * ss, n * ss), base)
    d = ImageDraw.Draw(im)
    N = n * ss
    for P, w, v in lines:
        P = np.asarray(P, float) * ss
        lo, hi = P.min(0) - w * ss, P.max(0) + w * ss
        for ox in range(-int(hi[0] // N), -int(lo[0] // N) + 1):
            for oy in range(-int(hi[1] // N), -int(lo[1] // N) + 1):
                d.line([(x + ox * N, y + oy * N) for x, y in P], fill=int(255 * v), width=max(1, round(w * ss)), joint="curve")
    a = np.asarray(im.resize((n, n), Image.BOX), "f4") / 255
    return blur(a, soft) if soft else a


def scratches(n, px, count, seed, mean=.05, width=.0003, bend=.5, dirs=None):
    """划痕：长短不一、略弯。px 每米像素数，mean 平均长度（米）"""
    r, out = R(seed), []
    for _ in range(count):
        l = min(r.exponential(mean) + .006, .5) * px
        q = r.uniform(0, np.pi) if dirs is None else r.normal(dirs, .25)
        c, t = r.normal(0, bend), np.linspace(0, 1, 9)
        p = r.uniform(0, n, 2)
        th = q + c * t
        out.append((p + np.cumsum(np.column_stack([np.cos(th), np.sin(th)]) * l / 9, 0), max(.5, width * px * r.uniform(.5, 1.6)), r.uniform(.25, 1) ** 1.5))
    return strokes(n, out)


def dots(n, count, rmin, rmax, seed, power=2.5):
    """散落的小点（坑、颗粒），返回 0..1"""
    r, im = R(seed), np.zeros((n, n), "f4")
    for _ in range(count):
        q = rmin + (rmax - rmin) * r.random() ** power
        k = int(math.ceil(q * 2))
        cy, cx = r.uniform(0, n, 2)
        iy, ix = np.arange(int(cy) - k, int(cy) + k + 1), np.arange(int(cx) - k, int(cx) + k + 1)
        d = np.hypot((iy - cy)[:, None], (ix - cx)[None] * r.uniform(.7, 1.3))
        g = np.ix_(iy % n, ix % n)
        im[g] = np.maximum(im[g], np.clip((q - d) + .5, 0, 1) * r.uniform(.5, 1))
    return im


def cells(n, k, seed, jitter=1.0):
    """沃罗诺伊：返回 (最近距离, 次近距离, 编号)，距离单位像素，循环边界"""
    from scipy.spatial import cKDTree
    r = R(seed)
    m = int(math.sqrt(k))
    g = (np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + .5 + r.uniform(-.5, .5, (m * m, 2)) * jitter) * n / m
    t = cKDTree(g % n, boxsize=n)
    y, x = np.mgrid[0:n, 0:n]
    d, i = t.query(np.stack([x, y], -1).reshape(-1, 2) + .25, 2)
    return d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), i[:, 0].reshape(n, n)


def rgb(c, m=1.0):
    return np.ones((1, 1, 3)) * np.array(c, float) * (m if np.isscalar(m) else m[..., None])


def lerp(a, b, t):
    return a + (b - a) * (t[..., None] if a.ndim == 3 or np.ndim(b) == 3 else t)


# ---------- 大图：硬的 ----------
def wear_layer(n, size, seed, scratch=900, prints=14):
    """手印、擦痕、细划痕，返回 (粗糙度增量, 划痕, 油渍)"""
    px = n / size
    s = scratches(n, px, scratch, seed, .035, .00022)
    wipe = spec(n, 2, 40, 1.1, 1, 3.5, seed + 1)
    r = R(seed + 2)
    g = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(g)
    for _ in range(prints):                     # 指印：一组四枚，里面是指纹弧线
        cx, cy, q = r.uniform(.08 * n, .92 * n), r.uniform(.08 * n, .92 * n), r.uniform(-.6, .6)
        for k in range(int(r.integers(1, 5))):
            x, y = cx + k * .019 * px * math.cos(q), cy + k * .019 * px * math.sin(q) + abs(k - 1.5) * .004 * px
            z = .0085 * px
            while z > .0012 * px:
                d.ellipse([x - z * .78, y - z * 1.2, x + z * .78, y + z * 1.2], outline=int(r.uniform(90, 190)), width=max(1, int(.00035 * px)))
                z -= .0009 * px
    oil = np.asarray(g.filter(ImageFilter.GaussianBlur(max(.6, .00025 * px))), "f4") / 255
    palm = step(spec(n, 1, 9, 1.4, seed=seed + 3), .9, 2.2)
    return s, oil * .8 + palm * .5, wipe


@surf
def M_wear():
    """通用：塑料、金属、陶瓷这类光面"""
    n, size = 1024, .6
    s, oil, wipe = wear_layer(n, size, 11, 420)
    sp = dots(n, 260, .6, 2.2, 15)
    return dict(size=size, h=-s * 9e-6 + sp * 1e-5, rough=np.clip(.5 + .05 * wipe + .16 * s - .15 * oil + .10 * spec(n, 2, 20, 1.2, seed=16), .05, 1), mul=1 + .012 * spec(n, 2, 30, 1.2, seed=17) - .10 * sp + .03 * s)


@surf
def M_laminate():
    """三聚氰胺饰面板：漂白浅木纹。木纹是印上去的，表面另有一层压出来的细导管；再加使用痕迹"""
    n, size = 2048, 1.2
    px = n / size
    wob = (spec(n, 1, 5, 1.6, 1, .5, 1) * 14, np.zeros((n, n), "f4"))
    # 粗纹：沿 y 走的深浅条带，宽窄不一，偶尔一束深色
    band = spec(n, 6, 60, .55, 1, .02, 2, wob)
    fine = spec(n, 60, 420, .30, 1, .035, 3, wob)
    hair = spec(n, 260, 980, .05, 1, .020, 8)
    dark = step(spec(n, 10, 120, .35, 1, .030, 4, wob), 1.0, 2.6)
    cloud = spec(n, 1, 6, 1.3, 1, .35, 5)
    # 导管：又短又细的深色竖线，成群出现
    r, L = R(6), []
    dens = np.clip(.5 + .5 * spec(256, 3, 24, .6, 1, .06, 7), .05, 1)
    while len(L) < 15000:
        x, y = r.uniform(0, n, 2)
        if r.random() > dens[int(y / 8) % 256, int(x / 8) % 256]:
            continue
        l = (r.exponential(.006) + .0016) * px
        L.append(([(x, y), (x + r.normal(0, .5), y + l * .5), (x + r.normal(0, .9), y + l)], r.uniform(.5, 1.0), r.uniform(.25, .95)))
    pores = sample(strokes(n, L), *wob)
    t = np.clip(.50 + .10 * band + .11 * fine + .05 * cloud + .09 * hair, 0, 1)
    c = lerp(rgb((193, 186, 178), np.ones((n, n))), rgb((234, 231, 226), np.ones((n, n))), t)
    c = lerp(c, np.array((166, 156, 147.0)), dark * np.clip(.34 + .10 * hair, 0, 1))
    c = lerp(c, np.array((150, 140, 131.0)), pores * .42)
    s, oil, wipe = wear_layer(n, size, 21, 900, 22)
    chip = dots(n, 46, .8, 4.2, 23, 4)
    c = lerp(c, np.array((120, 96, 72.0)), chip * .75)
    c = lerp(c, np.array((246, 244, 240.0)), s * .18)
    ring = np.zeros((n, n), "f4")                # 杯底的水渍圈
    y, x = np.mgrid[0:n, 0:n]
    for cx, cy, q in ((420, 1500, .036), (1480, 620, .033), (1180, 1760, .030)):
        d = np.hypot((x - cx + n / 2) % n - n / 2, (y - cy + n / 2) % n - n / 2) / px
        ring = np.maximum(ring, np.exp(-((d - q) / .0009) ** 2) * np.clip(.55 + .6 * np.sin(np.arctan2(y - cy, x - cx) * 2 + cx), 0, 1))
    c = lerp(c, np.array((150, 132, 108.0)), ring * .22)
    h = -pores * 2.6e-5 + fine * 3e-6 + band * 2e-6 - chip * 1.1e-4 - s * 1.2e-5
    rough = .44 + .05 * pores + .03 * band - .10 * oil + .13 * s + .035 * wipe + .25 * chip + .12 * ring
    return dict(size=size, color=c, h=h, rough=rough, mul=np.ones((n, n)))


@surf
def M_stone():
    """抛光砖：米黄砖坯里云状的渗花、丝絮状细纹和芝麻点，釉面上有走出来的细划痕、鞋底蹭的灰印、拖过地留下的水渍和几处小崩口。
    砖缝的积灰和每块砖的色差由摆放时再加"""
    n, size = 2048, 1.28
    px = n / size
    w = (spec(n, 1, 9, 1.5, seed=31) * 30, spec(n, 1, 9, 1.5, seed=32) * 30)
    cloud, mid = spec(n, 2, 30, 1.25, 1, .55, 33, w), spec(n, 14, 130, .9, 1, .45, 34, w)
    ridge = np.exp(-np.abs(spec(n, 3, 26, 1.2, 1, .6, 35, w)) / .06)
    vein = np.exp(-np.abs(spec(n, 6, 60, 1.1, 1, .35, 46, w)) / .05) * np.clip(.4 + .6 * spec(n, 2, 14, 1.2, seed=47), 0, 1)
    grain = spec(n, 300, 900, .1, seed=36)
    spk, lit = dots(n, 15000, .45, 1.5, 37), dots(n, 9000, .45, 1.3, 38)
    big = dots(n, 900, 1.2, 2.6, 48, 2)
    t = np.clip(.52 + .17 * cloud + .12 * mid - .15 * ridge - .12 * vein + .07 * spec(n, 90, 420, .5, seed=45), 0, 1)
    c = lerp(rgb((168, 153, 127), np.ones((n, n))), rgb((215, 204, 183), np.ones((n, n))), t)
    c = lerp(c, np.array((122, 103, 78.0)), np.clip(spk * .42 + big * .30, 0, 1))
    c = lerp(c, np.array((236, 229, 214.0)), lit * .40) + grain[..., None] * 1.8
    s = scratches(n, px, 1900, 39, .045, .00022, .6)
    s2 = scratches(n, px, 40, 40, .11, .0007, .3)
    rub = np.clip(.5 + .5 * spec(n, 50, 300, .2, seed=42), 0, 1)
    scuff = scratches(n, px, 34, 41, .05, .0034, .9) * rub + .7 * scratches(n, px, 60, 49, .016, .0018, .9) * rub       # 鞋底蹭的灰印
    c = lerp(c, np.array((88, 78, 66.0)), np.clip(scuff * .60 + s2 * .18, 0, 1))
    film = spec(n, 1, 12, 1.3, seed=44)
    grime = step(spec(n, 2, 40, 1.35, seed=61, warp=w), .55, 2.4)                          # 没拖干净的灰膜
    ring = np.exp(-np.abs(spec(n, 2, 16, 1.5, seed=62, warp=w) - 1.15) / .035)             # 水渍干了留下的边
    c = lerp(c, np.array((138, 122, 98.0)), np.clip(grime * .30 + ring * .16, 0, 1))
    pit = dots(n, 420, .6, 2.1, 43, 3)
    c = lerp(c, np.array((104, 88, 66.0)), pit * .7)
    rough = .115 + .045 * np.maximum(film, -1) + .22 * s + .30 * s2 + .38 * scuff + .3 * pit + .20 * grime + .14 * ring
    return dict(size=size, color=c, h=-s * 5e-6 - pit * 6e-5 - s2 * 1.5e-5, rough=rough, mul=np.ones((n, n)))


@surf
def M_wall():
    """乳胶漆墙：滚筒纹、批灰不平、补过的地方、蹭痕和细裂纹"""
    n, size = 2048, 2.2
    px = n / size
    roll = spec(n, 160, 620, .35, 1.25, 1, 51)
    lap = spec(n, 3, 9, 1.0, 1, .12, 52)
    w = (spec(n, 2, 30, 1.2, seed=53) * 9, spec(n, 2, 30, 1.2, seed=54) * 9)
    uneven = spec(n, 2, 14, 1.5, seed=55)
    patch = step(spec(n, 2, 12, 1.3, seed=56, warp=w), 1.35, 2.1)
    crack = np.zeros((n, n), "f4")
    r, L = R(57), []
    for _ in range(5):
        p, q = r.uniform(0, n, 2), r.uniform(0, 6.28)
        P = [p]
        for _ in range(int(r.integers(14, 42))):
            q += r.normal(0, .33)
            P.append(P[-1] + np.array((math.cos(q), math.sin(q))) * r.uniform(4, 15))
        L.append((P, .6, r.uniform(.5, .9)))
    crack = strokes(n, L)
    rub = scratches(n, px, 60, 58, .09, .0016, .5) * np.clip(.4 + .6 * spec(n, 40, 200, .3, seed=59), 0, 1)
    nick = dots(n, 70, .7, 4.0, 60, 4)
    m = 1 + .007 * uneven + .005 * lap + .004 * roll + .012 * spec(n, 1, 8, 1.3, seed=61)
    c = rgb((228, 227, 223), m)
    c = lerp(c, np.array((236, 236, 233.0)), patch * .35)
    c = lerp(c, np.array((168, 164, 158.0)), np.clip(rub * .30 + crack * .65, 0, 1))
    c = lerp(c, np.array((188, 182, 172.0)), nick * .7)
    h = roll * 2.4e-5 * (1 - .75 * patch) + uneven * 2.2e-4 + patch * 9e-5 - crack * 1.3e-4 - nick * 2.6e-4 + lap * 2e-5
    return dict(size=size, color=c, h=h, rough=.86 - .10 * rub + .02 * roll, mul=np.ones((n, n)))


@surf
def M_steel():
    """喷粉漆的铁架：细划痕、磕掉漆露出的底色和锈点、手摸过的亮斑、浮灰"""
    n, size = 2048, 1.0
    px = n / size
    s = scratches(n, px, 720, 71, .030, .00028, .4)
    deep = scratches(n, px, 60, 72, .022, .0007, .3)
    w = (spec(n, 8, 90, .8, seed=73) * 4, spec(n, 8, 90, .8, seed=74) * 4)
    chip = sample(dots(n, 95, .8, 6.5, 75, 4.5), *w)
    core = np.clip(nd.grey_erosion(chip, 3, mode="wrap") * 1.3 - .3, 0, 1)
    _, oil, wipe = wear_layer(n, size, 76, 10, 20)
    dust = np.clip(step(spec(n, 1, 12, 1.2, 1, .5, seed=77), -.6, 2.6) * (.55 + .30 * spec(n, 40, 500, .5, seed=70)), 0, 1)
    drip = step(spec(n, 6, 40, .7, 1, .06, 78), 1.3, 2.6)
    c = rgb((82, 91, 101), 1 + .020 * spec(n, 2, 24, 1.2, seed=79))
    c = lerp(c, np.array((126, 128, 126.0)), np.clip(dust * .42 + drip * .08, 0, 1))
    c = lerp(c, np.array((138, 146, 152.0)), s * .36)
    c = lerp(c, np.array((168, 170, 168.0)), np.clip(deep * .75 + chip * .85, 0, 1))
    c = lerp(c, np.array((104, 70, 48.0)), core * .85)
    h = -s * 1.1e-5 - np.maximum(deep * .7, chip) * 7e-5
    rough = .40 + .10 * dust + .04 * wipe - .11 * oil + .12 * s + .25 * np.maximum(chip, deep)
    return dict(size=size, color=c, h=h, rough=rough, mul=np.ones((n, n)))


@surf
def M_doorwood():
    """大门的仿木饰面：偏灰的棕色直纹"""
    n, size = 1024, .9
    wob = (spec(n, 1, 4, 1.6, 1, .5, 81) * 10, np.zeros((n, n), "f4"))
    a, b = spec(n, 5, 50, .6, 1, .025, 82, wob), spec(n, 60, 480, .15, 1, .030, 83, wob)
    dark = step(spec(n, 8, 90, .4, 1, .03, 84, wob), 1.0, 2.5)
    c = lerp(rgb((166, 152, 140), np.ones((n, n))), rgb((204, 193, 182), np.ones((n, n))), np.clip(.5 + .17 * a + .12 * b, 0, 1))
    c = lerp(c, np.array((128, 112, 98.0)), dark * .5)
    s, oil, wipe = wear_layer(n, size, 85, 420, 10)
    c = lerp(c, np.array((226, 220, 212.0)), s * .3)
    return dict(size=size, color=c, h=b * 4e-6 - dark * 1e-5 - s * 1.2e-5, rough=.48 + .03 * wipe - .1 * oil + .14 * s, mul=np.ones((n, n)))


@surf
def M_lightwood():
    """浅色实木/胶合板：年轮山纹、细导管"""
    n, size = 1024, .6
    y, x = np.mgrid[0:n, 0:n] / n
    f = 5.0 * np.sin(2 * np.pi * x) + 1.1 * np.sin(2 * np.pi * y) + .28 * spec(n, 1, 5, 1.5, 1, .25, 91)
    ring = (f * 2.1 + .05 * spec(n, 20, 120, .6, 1, .05, 92)) % 1
    late = ring ** 5
    fib = spec(n, 60, 420, .2, 1, .03, 93)
    c = lerp(rgb((232, 211, 176), np.ones((n, n))), rgb((198, 160, 112), np.ones((n, n))), np.clip(late * .75 + .10 + .09 * fib, 0, 1))
    r, L = R(94), []
    for _ in range(4200):
        p = r.uniform(0, n, 2)
        L.append(([p, p + (r.normal(0, .5), (r.exponential(.004) + .001) * n / size)], .7, r.uniform(.3, .9)))
    pores = strokes(n, L)
    c = lerp(c, np.array((150, 112, 74.0)), pores * .4)
    return dict(size=size, color=c, h=fib * 5e-6 - pores * 3e-5 + late * 8e-6, rough=.56 + .08 * pores, mul=np.ones((n, n)))


@surf
def M_planks():
    """床板：刨过的松木条，带节疤和毛刺"""
    n, size = 1024, .8
    k, out, H = 4, np.zeros((n, n, 3)), np.zeros((n, n))
    for i in range(k):
        r = R(100 + i)
        m = n // k
        y, x = np.mgrid[0:n, 0:n] / n
        f = (x * 1.0 + r.uniform(0, 9)) * 9 + .9 * np.sin(2 * np.pi * (y + r.random())) + .25 * spec(n, 1, 6, 1.4, 1, .3, 110 + i)
        kx, ky = r.uniform(.05, .2), r.uniform(.1, .9)
        d = np.hypot((x - kx) * 1.0, (y - ky) * .42)
        f = f + 2.6 * np.exp(-(d / .030) ** 2)
        late = (f % 1) ** 4
        fib = spec(n, 50, 360, .2, 1, .03, 120 + i)
        c = lerp(rgb((186, 142, 100), np.ones((n, n))), rgb((120, 78, 50), np.ones((n, n))), np.clip(late * .42 + .24 + .15 * fib, 0, 1)) * r.uniform(.82, 1.1)
        c = lerp(c, np.array((66, 38, 24.0)), np.exp(-(d / .012) ** 2) * .9)
        edge = np.minimum(np.arange(n) % m, m - 1 - np.arange(n) % m)[None]
        gap = np.exp(-(edge / 2.0) ** 2) * np.ones((n, 1))
        c = lerp(c, np.array((30, 20, 14.0)), gap)
        sl = slice(i * m, (i + 1) * m)
        out[:, sl], H[:, sl] = c[:, :m], (fib * 1.5e-5 + late * 3e-5 - gap * 4e-4)[:, :m]
    return dict(size=size, color=np.rot90(out), h=np.rot90(H), rough=np.full((n, n), .78), mul=np.ones((n, n)))


@surf
def M_card():
    """瓦楞纸箱：纸浆纤维、隐约的瓦楞印、压痕"""
    n, size = 1024, .45
    px = n / size
    y = np.arange(n)[:, None] / n
    flute = np.sin(2 * np.pi * y * round(size / .0078)) * np.ones((1, n))
    r, L, D = R(131), [], []
    for k in range(9000):
        p, q, l = r.uniform(0, n, 2), r.normal(0, .8), r.uniform(.0008, .0035) * px
        (L if k % 3 else D).append(([p, p + np.array((math.cos(q), math.sin(q))) * l], .6, r.uniform(.2, .9)))
    lt, dk = strokes(n, L), strokes(n, D)
    c = rgb((181, 141, 98), 1 + .018 * flute + .03 * spec(n, 2, 30, 1.0, seed=132) + .018 * spec(n, 60, 300, .2, seed=133))
    c = lerp(lerp(c, np.array((214, 178, 134.0)), lt * .28), np.array((122, 86, 54.0)), dk * .32)
    dent = scratches(n, px, 26, 134, .06, .0016, .3)
    c = c * (1 - .10 * dent[..., None])
    return dict(size=size, color=c, h=flute * 3.5e-5 + (lt - dk) * 6e-6 - dent * 1.6e-4, rough=.86 + .05 * dk, mul=np.ones((n, n)))


@surf
def M_bamboo():
    """竹凉席：一根根 4 毫米宽的竹篾，深浅不一，有竹节、竹筋，棉线穿过"""
    n, size = 2048, .512
    px = n / size
    k = 128
    m = n // k
    i = np.arange(n) // m
    e = np.sin((np.arange(n) % m + .5) / m * np.pi)[:, None]
    r = R(141)
    tone, hue = r.normal(0, 1, k)[i][:, None], r.normal(0, 1, k)[i][:, None]
    fib = np.zeros((n, n))
    big = spec(n, 40, 700, .25, .03, 1, 142)
    for q in range(k):
        fib[q * m:(q + 1) * m] = np.roll(big[q * m:(q + 1) * m], r.integers(n), 1)
    c = rgb((214, 168, 84), np.ones((n, n))) + tone[..., None] * np.array((11, 12, 10)) + hue[..., None] * np.array((3, -2, -7)) + fib[..., None] * np.array((8, 9, 9))
    node = np.zeros((n, n))
    for q in range(k):
        for _ in range(r.poisson(1.1)):
            x = (np.arange(n) - r.uniform(0, n) + n / 2) % n - n / 2
            node[q * m:(q + 1) * m] = np.maximum(node[q * m:(q + 1) * m], np.exp(-(x / (.0011 * px)) ** 2) + .35 * np.exp(-((x - .0025 * px) / (.0016 * px)) ** 2))
    c = lerp(c, np.array((132, 90, 40.0)), np.clip(node, 0, 1) * .6)
    c = c * (.52 + .48 * e ** .4)[..., None]
    h = (e ** .55) * 4.5e-4 + fib * 5e-6 + node * 6e-5
    x = np.arange(n)[None]
    th = np.exp(-((((x % (n // 4)) - n // 8) / (.0007 * px)) ** 4)) * np.ones((n, 1))
    over = ((i[:, None] + x // (n // 4)) % 2 == 0)
    tw = .78 + .22 * np.sin((np.arange(n)[:, None] + x * 1.2) * 2 * np.pi / 7)
    t = th * over
    c = lerp(c, np.array((222, 202, 150.0)) * tw[..., None], t)
    h = h * (1 - t * .5) + t * (4.6e-4 + 5e-5 * tw)
    return dict(size=size, color=c, h=h, rough=.40 + .25 * t + .03 * fib + .12 * (1 - e), mul=np.ones((n, n)))


@surf
def M_terrazzo():
    """水磨石：大小两级有棱角的石子，嵌在灰白水泥里"""
    n, size = 2048, .6
    c = rgb((224, 223, 218), 1 + .012 * spec(n, 3, 60, 1, seed=151) + .012 * spec(n, 200, 800, .1, seed=152))
    pal = np.array([(44, 45, 49), (68, 74, 88), (66, 106, 164), (192, 160, 112), (134, 74, 52), (152, 152, 154), (70, 104, 156), (60, 58, 58), (214, 190, 150), (238, 236, 230)], float)
    w = (spec(n, 12, 60, 1.2, seed=153) * 3, spec(n, 12, 60, 1.2, seed=154) * 3)
    chipm = np.zeros((n, n))
    for cnt, gap, keep, pr, sd in ((420, 13, .09, (.40, .25, .35, 0, 0, 0, 0, 0, 0, 0), 155), (4200, 4.4, .26, (.05, .05, 0, .27, .12, .15, .08, .10, .12, .06), 156), (22000, 2.0, .22, (.02, .02, 0, .24, .10, .22, .05, .13, .14, .08), 157)):
        d1, d2, i = cells(n, cnt, sd)
        r = R(sd + 9)
        m = int(math.sqrt(cnt)) ** 2
        on = (r.random(m) < keep)[i]
        col = pal[r.choice(10, m, p=pr)][i] * r.uniform(.88, 1.12, m)[i][..., None]
        k = np.clip((d2 - d1 - gap) * .6, 0, 1) * on
        k = sample(k.astype("f4"), *w) * (1 - chipm)           # 大石子里面不再长小石子
        vein = 1 + .05 * spec(n, 100, 600, .4, seed=sd + 20)
        c = lerp(c, col * vein[..., None], k)
        chipm = np.maximum(chipm, k)
    pit = dots(n, 700, .5, 2.0, 158, 3)
    c = lerp(c, np.array((120, 116, 108.0)), pit * .6)
    s = scratches(n, n / size, 700, 159, .03, .0002)
    return dict(size=size, color=c, h=chipm * 6e-6 - pit * 8e-5 - s * 5e-6, rough=.30 - .08 * chipm + .14 * s + .3 * pit + .05 * spec(n, 1, 10, 1.3, seed=160), mul=np.ones((n, n)))


@surf
def M_cloth():
    """布料通用的大图：压出来的细折痕、起球、线头、洗旧的深浅"""
    n, size = 1024, .5
    px = n / size
    a, b = spec(n, 2, 22, 1.5, seed=171), spec(n, 3, 26, 1.5, seed=172)
    cr = np.exp(-np.abs(a) / .10) * step(b, -.3, 1.2) + .6 * np.exp(-np.abs(b) / .07) * step(a, -.2, 1.3)
    cr = blur(cr, 1.4)
    pill = dots(n, 520, .9, 2.6, 173, 2)
    r, L = R(174), []
    for _ in range(46):                       # 沾上的线头
        q, P = r.uniform(0, 6.28), [r.uniform(0, n, 2)]
        for _ in range(9):
            q += r.normal(0, .6)
            P.append(P[-1] + np.array((math.cos(q), math.sin(q))) * r.uniform(1.5, 4.5))
        L.append((P, .7, r.uniform(.4, 1)))
    lint = strokes(n, L)
    h = cr * 2.6e-4 + a * 1.5e-4 + pill * 1.5e-4
    return dict(size=size, h=h, rough=np.full((n, n), .9), mul=1 + .035 * spec(n, 2, 20, 1.2, seed=175) + .10 * cr - .05 * step(-a, .5, 2) + .07 * pill + .55 * lint)


@surf
def M_vinyl():
    """厚一点的软塑料膜：被里面的东西撑着，只有软软的长褶和几道浅折痕，表面是滑的"""
    n, size = 1024, .40
    y, x = np.mgrid[0:n, 0:n] / n * 2 * math.pi
    r = R(191)
    h = np.zeros((n, n))
    for k in range(26):                     # 每道褶：一条弯曲的长脊，两头渐渐没入
        fx, fy = [(1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2), (-1, 2), (-2, 1), (-1, 3)][k % 9]
        p = fx * x + fy * y + r.uniform(0, 6.28) + .5 * np.sin(x * r.integers(1, 3) + r.uniform(0, 6.28)) + .5 * np.sin(y * r.integers(1, 3) + r.uniform(0, 6.28))
        q = np.cos(p / 2) ** 2
        seg = np.clip(np.sin(-fy * x + fx * y + r.uniform(0, 6.28)) - .1, 0, 1) ** .8
        w = r.uniform(.006, .030)
        h += r.uniform(.4, 1) * (1 if r.uniform() < .7 else -.6) * math.sqrt(w) * seg * w / (1 - q + w)
    h = blur(h, 2.2) * .0042
    return dict(size=size, h=h, rough=.20 + .05 * np.clip(h / h.max(), 0, 1), mul=np.ones((n, n)))


@surf
def M_film():
    """揉过的薄塑料：一块块小平面，交界是硬折线"""
    n, size = 1024, .30
    h = np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n]
    for k, amp, sd in ((49, 1.0, 181), (256, .42, 182), (1600, .12, 183)):
        from scipy.spatial import cKDTree
        r = R(sd)
        m = int(math.sqrt(k))
        g = ((np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + r.uniform(0, 1, (m * m, 2))) * n / m) % n
        t = cKDTree(g, boxsize=n)
        d, i = t.query(np.stack([x, y], -1).reshape(-1, 2) + .1, 2)
        d, i = d.reshape(n, n, 2), i[:, 0].reshape(n, n)
        G = r.normal(0, 1, (m * m, 2))[i]
        dx, dy = (x - g[i, 0] + n / 2) % n - n / 2, (y - g[i, 1] + n / 2) % n - n / 2
        w = n / m
        edge = np.clip((d[..., 1] - d[..., 0]) / (w * .16), 0, 1)
        h += amp * w * ((dx * G[..., 0] + dy * G[..., 1]) / w * .30 * edge + .16 * np.exp(-(d[..., 1] - d[..., 0]) / (w * .05)))
    h = blur(h, .8) * size / n * .4
    white = np.clip(blur(np.abs(nd.laplace(h, mode="wrap")), 1) / 5e-5, 0, 1)
    return dict(size=size, h=h, rough=.22 + .25 * white, mul=1 + .22 * white)


# ---------- 细图：硬的 ----------
@surf
def m_powder():
    """喷粉漆的橘皮和细颗粒"""
    n, size = 512, .030
    peel = blur(spec(n, 12, 34, .2, seed=201), 1)
    grit = dots(n, 300, .8, 2.2, 202)
    return dict(size=size, h=peel * 5.0e-6 + grit * 6e-6, rough=.5 + .04 * peel + .15 * grit, mul=1 + .02 * peel + .06 * grit)


@surf
def m_grain():
    """注塑件的火花纹：模具上细细的麻面"""
    n, size = 512, .020
    d1, d2, i = cells(n, 4900, 211)
    a = np.clip((d2 - d1) / 4.0, 0, 1)
    a = blur(a * R(212).uniform(.5, 1, 4900)[i], .8)
    return dict(size=size, h=a * 1.5e-5 + spec(n, 60, 200, .2, seed=213) * 1.5e-6, rough=.58 - .16 * a, mul=.94 + .10 * a)


@surf
def m_wood():
    """木纹饰面压出来的细棕眼"""
    n, size = 1024, .060
    r, L = R(221), []
    for _ in range(1500):
        p = r.uniform(0, n, 2)
        L.append(([p, p + (r.normal(0, 2), r.uniform(16, 120))], r.uniform(.8, 2.4), r.uniform(.3, 1)))
    po = strokes(n, L, .6)
    f = spec(n, 40, 300, .3, 1, .03, 222)
    return dict(size=size, h=-po * 2.2e-5 + f * 1.6e-6 + spec(n, 60, 200, .4, seed=223) * 1.2e-6, rough=.5 + .18 * po + .03 * f, mul=1 - .16 * po + .020 * f)


@surf
def m_glaze():
    """抛光釉面：极浅的水波纹，几个针孔"""
    n, size = 512, .080
    pin = dots(n, 26, .8, 2.0, 231)
    return dict(size=size, h=spec(n, 2, 9, 1.4, seed=232) * 5e-6 - pin * 2e-5, rough=.5 + .03 * spec(n, 30, 200, .4, seed=233) + .3 * pin, mul=1 - .25 * pin + .010 * spec(n, 60, 220, .2, seed=234))


@surf
def m_plaster():
    """滚筒涂料的小疙瘩"""
    n, size = 512, .070
    a = spec(n, 14, 48, .3, seed=241)
    b = np.maximum(a, -.4) ** 1.0
    return dict(size=size, h=blur(b, 1.2) * 3.4e-5 + spec(n, 80, 220, .3, seed=242) * 3e-6, rough=.5 - .03 * a, mul=1 + .016 * b + .012 * spec(n, 90, 240, .2, seed=243))


@surf
def m_brushed():
    """拉丝、抛光金属的细纹"""
    n, size = 512, .030
    a = spec(n, 30, 250, .1, 1, .012, 251)
    return dict(size=size, h=a * 7e-7, rough=.5 + .10 * a, mul=1 + .03 * a)


@surf
def m_paper():
    """纸：纤维"""
    n, size = 512, .030
    r, L = R(261), []
    for _ in range(2600):
        p, q = r.uniform(0, n, 2), r.uniform(0, 3.14)
        P = [p]
        for _ in range(5):
            q += r.normal(0, .35)
            P.append(P[-1] + np.array((math.cos(q), math.sin(q))) * r.uniform(3, 9))
        L.append((P, r.uniform(.6, 1.5), r.uniform(.2, .9)))
    f = strokes(n, L, .4)
    return dict(size=size, h=f * 1.0e-5 + spec(n, 10, 60, .6, seed=262) * 3e-6, rough=.5 + .05 * f, mul=.975 + .06 * f + .012 * spec(n, 60, 200, .2, seed=263))


@surf
def m_leather():
    """皮革和 PU：大小不一的皮粒，沟里有细纹"""
    n, size = 1024, .050
    w = (spec(n, 6, 40, .8, seed=271) * 7, spec(n, 6, 40, .8, seed=272) * 7)
    d1, d2, i = cells(n, 1600, 273)
    e1, e2, _ = cells(n, 9000, 274)
    a = sample(np.clip((d2 - d1) / 9, 0, 1) ** .6, *w)
    b = sample(np.clip((e2 - e1) / 4, 0, 1) ** .7, *w)
    return dict(size=size, h=a * 5.5e-5 + b * 1.2e-5 + blur(spec(n, 4, 20, 1, seed=275), 2) * 8e-6, rough=.62 - .18 * a - .04 * b, mul=.72 + .28 * a + .04 * b)


@surf
def m_rubber():
    n, size = 512, .030
    return dict(size=size, h=spec(n, 40, 200, .4, seed=281) * 4e-6, rough=.5 + .06 * spec(n, 10, 120, .6, seed=282), mul=1 + .04 * spec(n, 40, 220, .3, seed=283))


@surf
def m_dust():
    """积灰：绒絮和颗粒"""
    n, size = 1024, .060
    r, L = R(291), []
    for _ in range(2600):
        p, q = r.uniform(0, n, 2), r.uniform(0, 6.28)
        P = [p]
        for _ in range(7):
            q += r.normal(0, .7)
            P.append(P[-1] + np.array((math.cos(q), math.sin(q))) * r.uniform(3, 11))
        L.append((P, r.uniform(.7, 1.8), r.uniform(.2, 1)))
    f = strokes(n, L, .4)
    c = spec(n, 3, 40, .9, seed=292)
    g = dots(n, 2600, .8, 2.6, 293)
    return dict(size=size, h=f * 9e-5 + g * 7e-5 + c * 6e-5, rough=np.full((n, n), .6), mul=.86 + .22 * f + .10 * c - .16 * g)


# ---------- 细图：布 ----------
def woven(n, size, k, draft, seed, twist=.35, slub=.10, amp=.42, loose=.0, hair=900, fib=.10):
    """机织布。k 根经 × k 根纬，draft[j % J, i % I] 为 1 时经纱在上。每根纱有粗细、捻向、深浅，纱与纱之间露出暗缝。"""
    r = R(seed)
    c = n / k
    y, x = np.mgrid[0:n, 0:n].astype("f4") + .5
    wob = .10 * c
    X, Y = x + wob * spec(n, 2, k / 2, .8, seed=seed + 1), y + wob * spec(n, 2, k / 2, .8, seed=seed + 2)
    i, j = np.floor(X / c).astype(int), np.floor(Y / c).astype(int)
    u, v = X / c - i - .5, Y / c - j - .5
    i, j = i % k, j % k
    wi = np.clip(.47 + slub * .5 * sm(r, k, n, x, y, i, 1), .30, .52) - loose          # 每根纱沿长度变化的半宽
    wj = np.clip(.47 + slub * .5 * sm(r, k, n, x, y, j, 0), .30, .52) - loose
    D = np.asarray(draft)
    up = D[j % D.shape[0], i % D.shape[1]] > .5
    ab = lambda dj, di: D[(j + dj) % D.shape[0], (i + di) % D.shape[1]] > .5
    # 纱线沿长度方向起伏：被压下去的那头沉下去
    sv = np.where(v > 0, ab(1, 0) == up, ab(-1, 0) == up)
    su = np.where(u > 0, ab(0, 1) == up, ab(0, -1) == up)
    bend_v = np.where(sv, 1, np.cos(np.clip(np.abs(v) * 2, 0, 1) * np.pi / 2) ** .7)
    bend_u = np.where(su, 1, np.cos(np.clip(np.abs(u) * 2, 0, 1) * np.pi / 2) ** .7)
    pr = lambda t, w: np.sqrt(np.clip(1 - (t / w) ** 2, 0, 1))
    hw, hf = pr(u, wi) * (.45 + .55 * bend_v), pr(v, wj) * (.45 + .55 * bend_u)
    h = np.where(up, hw, hf)
    other = np.where(up, hf, hw) * .35
    top = h > other
    h = np.maximum(h, other)
    # 捻向：细纤维斜着绕
    tw = np.where(up, np.sin((v + u * twist * 2.2) * 2 * np.pi * 2.0 + i * 1.7), np.sin((u + v * twist * 2.2) * 2 * np.pi * 2.0 + j * 2.3))
    fz = spec(n, k * 1.5, n * .42, .2, seed=seed + 5)
    ti, tj = r.normal(0, 1, k)[i], r.normal(0, 1, k)[j]
    tone = np.where(up, ti, tj) * .045 + np.where(top, 0, -.10)
    d = size / k
    H = (h * amp + .035 * tw * h + .02 * fz * h) * d
    m = (.50 + .50 * h ** .8) * (1 + tone + fib * .5 * tw * h + fib * fz * .5)
    q, L = R(seed + 7), []                                  # 翘出来的毛羽
    for _ in range(hair):
        a, P = q.uniform(0, 6.28), [q.uniform(0, n, 2)]
        for _ in range(5):
            a += q.normal(0, .6)
            P.append(P[-1] + np.array((math.cos(a), math.sin(a))) * c * q.uniform(.15, .5))
        L.append((P, max(.6, c * .05), q.uniform(.2, .8)))
    f = strokes(n, L) if L else 0
    return dict(size=size, h=H + f * d * .12, rough=.90 - .08 * h, mul=np.clip(m / m.mean(), 0, 2) + f * .14)


def sm(r, k, n, x, y, idx, warp):
    """沿纱线长度缓慢变化的随机量（竹节）"""
    g = nd.gaussian_filter1d(r.normal(0, 1, (k, 64)), 1.6, axis=1, mode="wrap")
    g /= g.std()
    t = ((y if warp else x) / n * 64) % 64
    a = t.astype(int) % 64
    f = t - t.astype(int)
    return g[idx, a] * (1 - f) + g[idx, (a + 1) % 64] * f


PLAIN = [[1, 0], [0, 1]]
TWILL = [[1, 1, 0], [0, 1, 1], [1, 0, 1]]
BASKET = [[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 1, 1], [0, 0, 1, 1]]


@surf
def m_cotton():
    """床单、被套：平纹棉布"""
    return woven(1024, .030, 64, PLAIN, 301, hair=700, slub=.12)


@surf
def m_linen():
    """窗帘：粗细不匀的厚平纹，有竹节"""
    return woven(1024, .040, 56, PLAIN, 311, slub=.34, hair=500, fib=.13)


@surf
def m_twill():
    """长裤：斜纹"""
    return woven(1024, .0288, 60, TWILL, 321, hair=420, slub=.10)


@surf
def m_nylon():
    """背包：粗牛津布，两根一组"""
    return woven(1024, .034, 48, BASKET, 331, twist=.05, slub=.04, hair=0, fib=.16)


@surf
def m_web():
    """织带：竖着的人字棱"""
    return woven(512, .024, 24, [[1, 1, 1, 0], [1, 1, 0, 1], [1, 0, 1, 1], [0, 1, 1, 1]], 341, twist=.05, slub=.03, hair=0, fib=.14)


@surf
def m_knit():
    """针织：一行行 V 形线圈"""
    n, size, k, q = 1024, .0352, 32, 40
    a, b = n / k, n / q
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    x = x + 2.0 * spec(n, 2, 14, .8, seed=351)
    y = y + 2.0 * spec(n, 2, 14, .8, seed=352)
    h, tone = np.zeros((n, n)), np.zeros((n, n))
    r = R(353)
    T = r.normal(0, 1, (q + 4, k))
    for s in (-1, 1):                        # 左右两条腿，各斜着搭在上一行上
        u = (x / a) % 1 - .5 - s * .23
        for lift in (0, 1, 2):
            v = (y / b + lift) % q
            row = np.floor(y / b).astype(int)
            t = (y / b) % 1 + lift - .75       # 这一针的纵向位置，-0.75..1.25
            cx = s * (.10 - .17 * np.clip(t, -.6, 1.2))
            d = (u - cx) / .235
            e = np.clip(1 - ((t - .25) / .95) ** 2, 0, 1)
            z = np.sqrt(np.clip(1 - d * d, 0, 1)) * (.35 + .65 * e) - .16 * (t - .25)
            z = np.where(np.abs(d) < 1, z, 0)
            z = np.where(e > 0, z, 0)
            on = z > h
            fib = np.sin((t * 1.4 + d * .35 * s) * 2 * np.pi * 2.2)
            h = np.where(on, z + .03 * fib, h)
            tone = np.where(on, T[(row + lift) % q, (x / a).astype(int) % k] * .04 + .05 * fib, tone)
    h = np.clip(h, 0, 1.2)
    fz = spec(n, 90, 400, .2, seed=354)
    m = (.40 + .60 * np.clip(h, 0, 1) ** .8) * (1 + tone + .06 * fz)
    return dict(size=size, h=(h * .5 + .02 * fz * h) * size / k, rough=np.full((n, n), .93), mul=np.clip(m / m.mean(), 0, 2))


@surf
def m_terry():
    """毛巾：一个个立着的毛圈，朝向杂乱，圈与圈之间很深"""
    n, size = 1024, .048
    px = n / size
    r = R(361)
    h, tone = np.zeros((n, n), "f4"), np.zeros((n, n), "f4")
    yy, xx = np.mgrid[-17:18, -17:18].astype("f4")
    G = 88
    spot = r.permutation(G * G)
    for q0 in spot:
        cy, cx = ((q0 // G + r.uniform(-.1, 1.1)) * n / G) % n, ((q0 % G + r.uniform(-.1, 1.1)) * n / G) % n
        q, L, w = r.uniform(0, 3.14), r.uniform(9.5, 15.5), r.uniform(3.2, 4.6)
        c, s = math.cos(q), math.sin(q)
        fx, fy = cx % 1, cy % 1
        u, v = (xx - fx) * c + (yy - fy) * s, -(xx - fx) * s + (yy - fy) * c
        v = v - r.normal(0, .020) * u * u                        # 圈倒下来，弯成弧
        e = np.clip(1 - (u / L) ** 2, 0, 1)
        z = np.sqrt(np.clip(1 - (v / w) ** 2, 0, 1)) * .30 * (e > 0) + e ** .5 * .58
        z = np.where((np.abs(v) < w) & (e > 0), z * r.uniform(.66, 1.08), 0)
        t = .10 * np.sin((u * .9 + v * 1.5) * .95) + r.normal(0, .06)
        g = np.ix_((np.arange(-17, 18) + int(cy)) % n, (np.arange(-17, 18) + int(cx)) % n)
        o = h[g]
        k = z > o
        h[g] = np.where(k, z + .025 * t * 3, o)
        tone[g] = np.where(k, t, tone[g])
    fz = spec(n, 110, 420, .2, seed=362)
    deep = blur(h, 5)
    m = (.30 + .78 * np.clip(h, 0, 1)) * (1 + .35 * np.clip(h - deep, -.5, .5)) * (1 + tone + .05 * fz)
    return dict(size=size, h=(h + .02 * fz) * 1.05e-3, rough=np.full((n, n), .96), mul=np.clip(m / m.mean(), 0, 2))


@surf
def m_fleece():
    """抓绒、毛毯：倒向不一的短绒"""
    n, size = 1024, .060
    r = R(371)
    flow = spec(n, 2, 14, 1.2, seed=372) * .8
    L = []
    for _ in range(15000):
        p = r.uniform(0, n, 2)
        q = flow[int(p[1]) % n, int(p[0]) % n] + r.normal(0, .7)
        P = [p]
        for _ in range(4):
            q += r.normal(0, .30)
            P.append(P[-1] + np.array((math.cos(q), math.sin(q))) * r.uniform(5, 13))
        L.append((P, r.uniform(1.0, 2.2), r.uniform(.25, 1)))
    a = strokes(n, L, .5, ss=1)
    b = blur(a, 7)
    clump = spec(n, 6, 30, .8, seed=373)
    m = .62 + .42 * a + .10 * clump + .25 * (a - b)
    return dict(size=size, h=a * 2.6e-4 + clump * 2.4e-4, rough=np.full((n, n), .97), mul=np.clip(m / m.mean(), 0, 2))


@surf
def m_net():
    """椅背和背包侧袋的网布：细丝编成的六角孔"""
    n, size, k = 1024, .032, 16
    c = n / k
    y, x = np.mgrid[0:n, 0:n] + .5
    row = np.floor(y / (c * .5)).astype(int)
    X = (x + (row % 2) * c / 2) % c - c / 2
    Y = y % (c * .5) - c * .25
    d = np.hypot(X / (c * .30), Y / (c * .175))
    rim = np.clip((d - .92) * 3.2, 0, 1)
    th = np.sin((x * .9 + np.abs(X) * 1.1 + y * .5) * 2 * np.pi / 7.5) * .5 + .5
    h = rim * (.55 + .30 * th + .15 * np.clip(d - 1, 0, 1))
    m = .22 + rim * (.72 + .34 * th)
    return dict(size=size, h=h * 5.5e-4, rough=.78 - .1 * rim, mul=np.clip(m / m.mean(), 0, 2))


@surf
def m_foam():
    """EVA 鞋底、拖鞋：细密的发泡麻面"""
    n, size = 512, .030
    d1, d2, i = cells(n, 2500, 381)
    a = blur(np.clip((d2 - d1) / 6, 0, 1), .9)
    return dict(size=size, h=a * 2.2e-5 + spec(n, 50, 200, .3, seed=382) * 2e-6, rough=.60 - .10 * a, mul=.95 + .07 * a)


@surf
def m_tread():
    """梯子踏板：钢板上压出来的斜向凸点"""
    n, size, c = 1024, .060, 256
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    h = np.zeros((n, n))
    for i in range(4):
        for j in range(4):
            s = 1 if (i + j) % 2 else -1
            u, v = ((x - i * c - c / 2) + s * (y - j * c - c / 2)) / 1.414, ((x - i * c - c / 2) - s * (y - j * c - c / 2)) / 1.414
            h = np.maximum(h, step(1.25 - np.sqrt((u / 96) ** 2 + (v / 28) ** 2), 0, .55))
    peel, s = spec(n, 20, 60, .2, seed=391), scratches(n, n / size, 90, 392, .008, .00012)
    return dict(size=size, h=h * 5.5e-4 + peel * 4e-6 - s * 1e-5, rough=.5 - .16 * h + .12 * s + .03 * peel, mul=.92 + .12 * h + .20 * s * h + .02 * peel)


@surf
def m_rib():
    """罗纹：袖口、下摆"""
    n, size, k = 512, .032, 12
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    u = (x / n * k + .04 * spec(n, 1, 8, .8, seed=401)) % 1
    a = np.sqrt(np.clip(1 - ((u - .5) / .42) ** 2, 0, 1))
    t = np.sin((y / n * 44 + np.abs(u - .5) * 2.4) * 2 * np.pi)
    m = (.45 + .55 * a) * (1 + .10 * t * a + .05 * spec(n, 60, 220, .2, seed=402))
    return dict(size=size, h=(a + .12 * t * a) * 6e-4, rough=np.full((n, n), .93), mul=m / m.mean())


@surf
def M_crackle():
    """米白拖鞋：弯弯曲曲的压纹，沟里积了灰"""
    n, size = 1024, .16
    w = (spec(n, 6, 40, 1.0, seed=411) * 9, spec(n, 6, 40, 1.0, seed=412) * 9)
    d1, d2, _ = cells(n, 1300, 413)
    e = sample(np.clip((d2 - d1) / 8.5, 0, 1).astype("f4"), *w)
    e = e * e * (3 - 2 * e)
    dirt = np.clip(.55 + .30 * spec(n, 2, 30, 1.0, seed=414), 0, 1)
    c = lerp(rgb((228, 221, 203), 1 + .012 * spec(n, 2, 60, .8, seed=415)), np.array((150, 138, 116.0)), (1 - e) * (.35 + .45 * dirt))
    s = scratches(n, n / size, 120, 416, .012, .00025)
    return dict(size=size, color=c, h=e * 3.2e-4 - s * 1.5e-5, rough=.62 + .12 * (1 - e) + .05 * s, mul=np.ones((n, n)))


# ---------- 输出 ----------
def normals_of(s):
    n = s["h"].shape[0]
    d = s["size"] / n
    h = s["h"]
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d)
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * d)            # v 向上为正
    return gx, gy


def pack(s):
    """四格灰度拼图：左上 x 斜率、右上 y 斜率、左下粗糙度、右下明暗。返回图和斜率的倍数"""
    gx, gy = normals_of(s)
    k = float(max(np.percentile(np.abs(gx), 99.7), np.percentile(np.abs(gy), 99.7), .004)) * 1.15
    f = lambda a: np.clip(a * 255 + .5, 0, 255).astype("uint8")
    top = np.hstack([f(.5 - .5 * gx / k), f(.5 - .5 * gy / k)])
    bot = np.hstack([f(np.clip(s["rough"], 0, 1)), f(np.clip(s["mul"], 0, 2) / 2)])
    return np.vstack([top, bot]), k


def build(out):
    """算出全部材质，存成 <名字>.png（网页用的四格灰度）、<名字>_c.png（底色）、_n.png 和 _r.png（出图用）以及 surfaces.json"""
    os.makedirs(out, exist_ok=True)
    info = {}
    stamp = os.path.join(out, "surfaces.json")
    me = os.path.getmtime(os.path.abspath(__file__))
    if os.path.exists(stamp) and os.path.getmtime(stamp) > me:
        return json.load(open(stamp, encoding="utf-8"))
    for name in SETS:
        info[name] = one(name, out)
    print(f"  算好 {len(info)} 种表面材质", flush=True)
    json.dump(info, open(stamp, "w", encoding="utf-8"), indent=1)
    return info


def one(name, out):
    s = SETS[name]()
    s = {k: (np.asarray(v, "f8") if isinstance(v, np.ndarray) else v) for k, v in s.items()}
    im, k = pack(s)
    Image.fromarray(im).save(os.path.join(out, name + ".png"))
    gx, gy = normals_of(s)
    q = 1 / np.sqrt(gx * gx + gy * gy + 1)
    f = lambda a: Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype("uint8"))
    f(np.stack([-gx * q, -gy * q, q], -1) * .5 + .5).save(os.path.join(out, name + "_n.png"))
    f(np.stack([np.clip(s["rough"], 0, 1), np.clip(s["mul"], 0, 2) / 2, np.zeros_like(gx)], -1)).save(os.path.join(out, name + "_r.png"))
    d = dict(size=s["size"], n=s["h"].shape[0], k=round(k, 5), rough=round(float(np.mean(s["rough"])), 4), mul=round(float(np.mean(s["mul"])), 4), color=s.get("color") is not None)
    if d["color"]:
        Image.fromarray(np.clip(s["color"] + .5, 0, 255).astype("uint8")).save(os.path.join(out, name + "_c.png"))
    return d


if __name__ == "__main__":
    import sys
    import time
    for q in sys.argv[2:] or SETS:
        t = time.time()
        print(q, one(q, sys.argv[1]), f"{time.time() - t:.1f}s", flush=True)
