"""所有贴图都由程序生成，不使用任何照片。"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(221)


def noise(h, w, cells, octaves=3, stretch=(1, 1)):
    """可平铺的柔和噪声，范围约 -1..1"""
    out = np.zeros((h, w))
    amp = 1.0
    for o in range(octaves):
        cy, cx = max(1, int(cells * 2 ** o * stretch[1])), max(1, int(cells * 2 ** o * stretch[0]))
        cy, cx = min(cy, h), min(cx, w)
        g = rng.uniform(-1, 1, (cy, cx))
        yy, xx = np.arange(h) / h * cy, np.arange(w) / w * cx
        y0, x0 = yy.astype(int), xx.astype(int)
        fy, fx = (yy - y0)[:, None], (xx - x0)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = g[y0 % cy][:, x0 % cx]
        b = g[y0 % cy][:, (x0 + 1) % cx]
        c = g[(y0 + 1) % cy][:, x0 % cx]
        d = g[(y0 + 1) % cy][:, (x0 + 1) % cx]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        amp *= 0.5
    return out / 1.75


def flat(h, w, c):
    return np.ones((h, w, 3)) * np.array(c, float)


def img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def plaster():
    a = flat(512, 512, (226, 227, 226))
    return img(a + noise(512, 512, 3, 5)[..., None] * 5)


def floor_tile(c=(206, 195, 175)):
    n = 512
    a = flat(n, n, c) + noise(n, n, 4, 4)[..., None] * 4 + rng.normal(0, 1.2, (n, n, 1))
    a[:1], a[-1:], a[:, :1], a[:, -1:] = (128, 114, 92), (128, 114, 92), (128, 114, 92), (128, 114, 92)
    return img(a)


def terrazzo():
    """水磨石地砖：大小两类圆钝的石子，疏密照照片 5、7"""
    n, k = 2048, 4
    im = img(flat(n, n, (226, 225, 222)) + noise(n, n, 6, 4)[..., None] * 3)
    d = ImageDraw.Draw(im)
    big = [((44, 45, 49), 15, 26), ((68, 74, 88), 6, 22), ((66, 106, 164), 13, 20)]
    small = [((192, 160, 112), 90, 10), ((134, 74, 52), 80, 8), ((152, 152, 154), 45, 9), ((70, 104, 156), 22, 10), ((60, 58, 58), 60, 6), ((214, 190, 150), 50, 7)]
    placed = []
    for grp, gapk in ((big, 5.2), (small, 1.7)):
        for c, count, r in grp:
            for _ in range(count):
                for _t in range(40):
                    x, y = rng.uniform(0, n, 2)
                    q = r * 1.42 * rng.uniform(.7, 1.35)
                    if all(min(abs(x - a), n - abs(x - a)) ** 2 + min(abs(y - b), n - abs(y - b)) ** 2 > ((q + e) * (gapk * .8 if e > 20 and q > 20 else 1.2)) ** 2 for a, b, e in placed):
                        break
                placed.append((x, y, q))
                m = int(rng.integers(5, 8))
                an = (np.arange(m) + rng.uniform(-.28, .28, m)) * 2 * math.pi / m
                rr = q * rng.uniform(.75, 1.15, m)
                th, sx = rng.uniform(0, 3.14), rng.uniform(.55, .85)
                px, py = rr * np.cos(an), rr * np.sin(an) * sx
                p = np.stack([px * math.cos(th) - py * math.sin(th), px * math.sin(th) + py * math.cos(th)], 1)
                for _s in range(2):      # 切角两次，边角变圆
                    nx = np.roll(p, -1, 0)
                    p = np.stack([p * .78 + nx * .22, p * .22 + nx * .78], 1).reshape(-1, 2)
                j = rng.uniform(.9, 1.1)
                for ox in (-n, 0, n):
                    for oy in (-n, 0, n):
                        if -60 < x + ox < n + 60 and -60 < y + oy < n + 60:
                            d.polygon([(x + ox + u, y + oy + v) for u, v in p], fill=tuple(int(min(255, z * j)) for z in c))
    im = im.filter(ImageFilter.GaussianBlur(.8))
    d = ImageDraw.Draw(im)
    for i in range(k + 1):
        p = min(i * n // k, n - 2)
        d.line([(p, 0), (p, n)], fill=(166, 163, 157), width=4)
        d.line([(0, p), (n, p)], fill=(166, 163, 157), width=4)
    return im.resize((1024, 1024), Image.LANCZOS)


def small_white_tile():
    n = 384
    a = flat(n, n, (232, 233, 234))
    c = n // 3
    y, x = np.mgrid[0:n, 0:n]
    e = np.minimum(np.minimum(x % c, c - x % c), np.minimum(y % c, c - y % c))
    a -= (np.exp(-e / 1.6) * 15)[..., None]
    inner = np.abs(e - 16)
    a -= (np.exp(-inner / 2.2) * 4)[..., None]
    return img(a)


def wall_tile(c, grout=(214, 214, 206)):
    w, h = 512, 256
    a = flat(h, w, c) + noise(h, w, 5, 4)[..., None] * 4
    a[:1], a[-1:], a[:, :1], a[:, -1:] = grout, grout, grout, grout
    return img(a)


def dado_tile():
    a = flat(256, 512, (214, 216, 217)) + noise(256, 512, 3, 3)[..., None] * 2
    a[:, :1], a[:, -1:] = (196, 197, 197), (196, 197, 197)
    a[:1], a[-1:] = (196, 197, 197), (196, 197, 197)
    return img(a)


def laminate(c, amp=7):
    n = 512
    s = noise(n, n, 2, 5, (40, 1))
    s2 = noise(n, n, 3, 3, (6, 1))
    return img(flat(n, n, c) + (s * amp + s2 * amp * .5)[..., None])


def planks():
    w, h = 512, 512
    out = np.zeros((h, w, 3))
    k = 4
    for i in range(k):
        c = np.array((112, 72, 48)) * rng.uniform(.82, 1.12)
        band = flat(h // k, w, c) + (noise(h // k, w, 3, 4, (1, 5)) * 14)[..., None]
        band[:3] *= .35
        out[i * h // k:(i + 1) * h // k] = band
    return img(out)


def light_wood():
    n = 512
    return img(flat(n, n, (224, 205, 172)) + (noise(n, n, 3, 4, (1, 12)) * 9)[..., None])


def stripes():
    """毛巾：浅米底，红黄紫橙绿横条"""
    h, w = 512, 128
    a = flat(h, w, (232, 226, 206))
    cols = [(196, 58, 74), (226, 204, 84), (110, 62, 128), (228, 160, 112), (186, 208, 112)]
    step = h / 10
    for i in range(10):
        y = int(i * step + step * .3)
        a[y:y + int(step * .36)] = cols[i % 5]
    a += rng.normal(0, 6, (h, w, 1))
    return img(a).filter(ImageFilter.GaussianBlur(.6))


def plaid_blanket():
    n = 512
    a = flat(n, n, (214, 192, 160))
    y, x = np.mgrid[0:n, 0:n]
    A, B = (x // 128) % 2, (y // 128) % 2
    a[(A == 1) & (B == 1)] = (92, 34, 40)
    m = (A ^ B) == 1
    st = ((x + y) // 5) % 2 == 0
    a[m & st] = (158, 104, 90)
    for p in range(0, n, 128):
        a[p + 62:p + 66] = (236, 224, 200)
        a[:, p + 62:p + 66] = (236, 224, 200)
    return img(a + rng.normal(0, 7, (n, n, 1)))


def sheet_teal():
    n = 512
    im = img(flat(n, n, (150, 170, 168)))
    d = ImageDraw.Draw(im)
    for c, k in (((174, 178, 164), 16), ((180, 194, 188), 14), ((136, 158, 158), 10)):
        for _ in range(k):
            x, y = rng.uniform(0, n, 2)
            for a in range(5):
                an = a * 1.257
                r = rng.uniform(14, 24)
                px, py = x + math.cos(an) * r, y + math.sin(an) * r
                for ox in (-n, 0, n):
                    for oy in (-n, 0, n):
                        d.ellipse([px - r + ox, py - r * .7 + oy, px + r + ox, py + r * .7 + oy], fill=c)
    return im.filter(ImageFilter.GaussianBlur(3))


def plaid_blue():
    """偏灰的蓝格床单：细密的小格，隔一段一道白线"""
    n = 512
    a = flat(n, n, (109, 118, 136))
    x = np.arange(n)
    b = np.where((x // 16) % 2 == 0, 5.0, -5.0) + np.where((x // 64) % 2 == 0, 7.0, -4.0)
    a += (b[None, :, None] + b[:, None, None]) * .8
    for p, w, k in ((40, 6, .55), (54, 2, .35), (168, 2, .30), (296, 6, .55), (310, 2, .35), (424, 2, .30)):
        a[p:p + w] += (np.array((214, 220, 228)) - a[p:p + w]) * k
        a[:, p:p + w] += (np.array((214, 220, 228)) - a[:, p:p + w]) * k
    return img(a + rng.normal(0, 4, (n, n, 1)))


def tent_gauze():
    h, w = 256, 512
    a = flat(h, w, (150, 147, 146))
    x = np.arange(w)
    a += (np.sin(x / 11) * 7 + np.sin(x / 4.3 + 1) * 4)[None, :, None]
    a[:, 130:270] = a[:, 130:270] * .62
    return img(a)


def mousepad():
    n = 512
    a = noise(n, n, 2, 3)
    b = noise(n, n, 3, 3)
    c = flat(n, n, (196, 206, 214))
    c += np.stack([a * -34, a * -22, a * 14], -1) + np.stack([b * 26, b * 14, b * 6], -1)
    return img(c)


def screen():
    w, h = 512, 320
    a = flat(h, w, (38, 42, 58)) + (np.linspace(-6, 26, w)[None, :, None] * np.array((.7, .8, 1.3)))
    im = img(a)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([24, 24, 330, 250], 8, fill=(56, 60, 80))
    d.rounded_rectangle([350, 24, 490, 180], 8, fill=(66, 70, 96))
    for i in range(8):
        d.rounded_rectangle([44, 46 + i * 24, 44 + int(rng.uniform(90, 250)), 54 + i * 24], 4, fill=(112, 118, 142))
    for i in range(5):
        d.rounded_rectangle([364, 42 + i * 25, 364 + int(rng.uniform(40, 110)), 50 + i * 25], 4, fill=(118, 124, 150))
    return im.filter(ImageFilter.GaussianBlur(1.6))


def night():
    """床帘：自己画的夜空、月亮、山和松林"""
    w, h = 1304, 800
    r = np.random.default_rng(88)
    y = np.linspace(0, 1, h)[:, None, None]
    a = np.array((112, 112, 128)) * (1 - y) + np.array((70, 76, 100)) * y
    im = img(np.broadcast_to(a, (h, w, 3)))
    glow = Image.new("L", (w, h), 0)
    g = ImageDraw.Draw(glow)
    moons = [(330, 226, 80), (985, 206, 92)]
    for x, yy, q in moons:
        g.ellipse([x - q * 1.5, yy - q * 1.5, x + q * 1.5, yy + q * 1.5], fill=120)
    im.paste((190, 192, 204), mask=glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(im)
    for _ in range(420):
        x, yy, q = r.uniform(0, w), r.uniform(0, h * .5), r.choice([.8, 1.1, 1.6, 2.4], p=[.5, .3, .15, .05])
        d.ellipse([x - q, yy - q, x + q, yy + q], fill=(222, 224, 232))
    for x, yy, q in moons:
        d.ellipse([x - q, yy - q, x + q, yy + q], fill=(236, 236, 232))
    x = np.arange(0, w + 8, 8)
    for base, amp, c, s in ((.47, .085, (70, 74, 92), 1), (.59, .075, (50, 56, 78), 2), (.71, .05, (36, 44, 68), 3)):
        t = x / w * 2 * math.pi
        yy = h * (base + amp * (np.sin(t * (s + 1) + s * 2.1) * .6 + np.sin(t * (s + 3) + s) * .4))
        d.polygon([(0, h), *zip(x, yy), (w, h)], fill=c)
    for row, (c, y0, s0, n) in enumerate((((92, 104, 132), .80, 95, 34), ((58, 70, 100), .92, 135, 30), ((20, 26, 44), 1.02, 160, 26))):
        for i in range(n):
            cx, by, s = (i + r.uniform(-.4, .4)) * w / n, h * y0 + r.uniform(-18, 18), s0 * r.uniform(.6, 1.2)
            for k in range(6):
                q = (k + 1) / 6
                d.polygon([(cx, by - s + s * q * .72 - s * .12), (cx - s * .27 * q, by - s + s * q * .95 + 4), (cx + s * .27 * q, by - s + s * q * .95 + 4)], fill=c)
            d.rectangle([cx - 2, by - 8, cx + 2, by + 30], fill=c)
    d.rectangle([0, h - 14, w, h], fill=(18, 26, 46))
    for _ in range(170):
        x_, yy, q = r.uniform(0, w), r.uniform(h * .45, h * .97), r.uniform(1, 3.4)
        d.ellipse([x_ - q, yy - q, x_ + q, yy + q], fill=(188, 196, 214))
    return im.filter(ImageFilter.GaussianBlur(.5))


def carbon():
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    c = 16
    s = ((x // c + y // c) % 4) < 2
    fib = np.where(s, np.sin(x * math.pi / c * 1.0) ** 2, np.sin(y * math.pi / c) ** 2)
    a = flat(n, n, (24, 25, 28)) + (fib * np.where(s, 26, 12))[..., None]
    return img(a)


def _scene(w, h, sky0, sky1, sun, hills, seed):
    r = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None, None]
    im = img(np.broadcast_to(np.array(sky0) * (1 - y) + np.array(sky1) * y, (h, w, 3)))
    d = ImageDraw.Draw(im)
    x, yy, q, c = sun
    d.ellipse([x * w - q, yy * h - q, x * w + q, yy * h + q], fill=c)
    im = im.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(im)
    xs = np.arange(0, w + 6, 6)
    for i, c in enumerate(hills):
        p = r.uniform(0, 6.28, 3)
        t = xs / w * 6.283
        yy = h * (.56 + .11 * i + .07 * np.sin(t * .8 + p[0]) + .035 * np.sin(t * 2.3 + p[1]) + .012 * np.sin(t * 6 + p[2]))
        d.polygon([(0, h), *zip(xs, yy), (w, h)], fill=c)
    return im.filter(ImageFilter.GaussianBlur(.8))


def screen_game():
    """显示器：抽象的日落山景，不是任何游戏画面"""
    return _scene(768, 448, (38, 40, 96), (232, 136, 110), (.66, .44, 34, (255, 226, 178)), [(118, 74, 122), (72, 52, 104), (38, 34, 74), (20, 20, 46)], 4)


def screen_laptop():
    return _scene(512, 320, (16, 52, 78), (92, 182, 178), (.3, .3, 22, (226, 244, 236)), [(40, 116, 126), (24, 80, 98), (14, 48, 66), (8, 28, 42)], 9)


def notice():
    """门上的告示：只有色块，没有任何可读文字"""
    w, h = 256, 384
    im = Image.new("RGB", (w, h), (238, 242, 246))
    d = ImageDraw.Draw(im)
    d.rectangle([24, 14, 232, 24], fill=(98, 132, 190))
    d.rectangle([44, 32, 212, 38], fill=(150, 170, 206))
    d.rectangle([16, 52, 240, 92], outline=(170, 176, 186), width=2)
    for i in range(20):
        d.rectangle([18, 104 + i * 10, 18 + int(rng.uniform(70, 108)), 107 + i * 10], fill=(176, 180, 190))
    for i in range(9):
        d.rounded_rectangle([142, 108 + i * 20, 236, 120 + i * 20], 3, fill=(182, 202, 232))
    d.rectangle([0, 336, w, h], fill=(158, 196, 226))
    return im.filter(ImageFilter.GaussianBlur(1.2))


def _tree(d, r, w, h, x, y, ang, n, q, tips, bark):
    """一根枝条：一段段画过去，变细、分叉，梢头记下来长叶子"""
    while n > 0:
        ang += r.normal(0, .13)
        k = r.uniform(.94, 1.05)
        x2, y2 = x + math.cos(ang) * n * .16, y - math.sin(ang) * n * .16
        for o in (-w, 0, w):
            d.line([(x + o, y), (x2 + o, y2)], fill=tuple(int(c * k) for c in bark), width=max(1, int(q)))
        x, y, q, n = x2, y2, q * .93, n * .90 - 3
        if q < 9 and r.random() < .55:
            tips.append((x, y))
        if q > 1.6 and r.random() < (.42 if q < 26 else .22):
            _tree(d, r, w, h, x, y, ang + r.choice([-1, 1]) * r.uniform(.35, .95), n * r.uniform(.55, .85), q * r.uniform(.4, .65), tips, bark)
    tips.append((x, y))


def _leaves(d, r, w, tips, per, size, spread, cols, lit):
    """叶子：细长的菱形，一簇一簇往下垂，朝光的几簇偏黄偏亮"""
    for x, y in tips:
        k = np.clip(r.normal(.42, .22) + lit(x, y), 0, 1)
        for _ in range(per):
            cx, cy = x + r.normal(0, spread), y + r.normal(spread * .35, spread * .8)
            a, l = r.normal(1.9, .75), size * r.uniform(.6, 1.35)
            q = l * r.uniform(.17, .30)
            c = np.clip(k + r.normal(0, .16), 0, 1) * (len(cols) - 1)
            i = min(int(c), len(cols) - 2)
            f = tuple(int(u + (v - u) * (c - i)) for u, v in zip(cols[i], cols[i + 1]))
            dx, dy = math.cos(a) * l, math.sin(a) * l
            nx, ny = -math.sin(a) * q, math.cos(a) * q
            for o in ((0,) if w * .02 < cx < w * .98 else (-w, 0, w)):
                d.polygon([(cx + o, cy), (cx + o + dx * .42 + nx, cy + dy * .42 + ny), (cx + o + dx, cy + dy), (cx + o + dx * .42 - nx, cy + dy * .42 - ny)], fill=f)


def foliage():
    """远处的树：三层由远到近，越远越淡越糊。照片里是贴着阳台的大树，偏橄榄绿，枝干看得见。"""
    w, h = 2048, 1024
    r = np.random.default_rng(221)
    ph = r.uniform(0, 6.28, 4)
    im = Image.fromarray((np.linspace(0, 1, h)[:, None, None] * (np.array([112, 120, 88]) - np.array([222, 230, 228])) + np.array([222, 230, 228])).repeat(w, 1).astype("uint8"))
    glow = lambda x, y: .22 * math.sin(x / w * 12.57 + ph[0]) + .16 * math.sin(y / h * 7 + x / w * 18.85 + ph[1])
    layers = [((104, 106, 84), 9, 8, 30, 9, 30, [(82, 92, 62), (124, 132, 92), (172, 176, 128), (206, 206, 160)], 2.2),
              ((84, 78, 62), 7, 15, 34, 12, 34, [(44, 52, 32), (78, 88, 50), (124, 128, 74), (190, 186, 112)], 1.0),
              ((70, 62, 50), 4, 25, 40, 15, 36, [(26, 32, 18), (58, 68, 34), (104, 112, 54), (190, 190, 96), (236, 232, 168)], .5)]
    for bark, trees, q, per, size, spread, cols, blur in layers:
        lay = im.copy()
        d = ImageDraw.Draw(lay)
        tips = []
        for i in range(trees):
            x = (i + r.uniform(.15, .85)) / trees * w
            _tree(d, r, w, h, x, h + 20, 1.57 + r.normal(0, .16), h * r.uniform(.95, 1.25), q * r.uniform(.8, 1.3), tips, bark)
            tips += [(x + r.normal(0, w / trees * .55), r.uniform(h * .05, h)) for _ in range(46)]
        r.shuffle(tips)
        _leaves(d, r, w, tips, per, size, spread, cols, glow)
        im = lay.filter(ImageFilter.GaussianBlur(blur))
    d = ImageDraw.Draw(im)                 # 叶缝里漏下来的天光
    for _ in range(170):
        x, y, q = r.uniform(0, w), h * r.beta(1.3, 1.9), r.uniform(1.0, 3.0)
        d.ellipse([x - q, y - q * .8, x + q, y + q * .8], fill=(238, 240, 226))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), 'f4')
    return img(a * .80 + a.mean(2, keepdims=True) * np.array([1.03, 1.0, .90]) * .20)      # 收一点饱和度，照片里偏灰


def leaves():
    """近处的几根枝条，单独一层、背景透明，走动时和远处的树有前后错动。"""
    w, h = 2048, 1024
    r = np.random.default_rng(12)
    im = Image.new("RGBA", (w, h), (74, 82, 48, 0))
    d = ImageDraw.Draw(im)
    tips = []
    for x, a, n, q in ((180, 1.35, 1.02, 34), (900, 1.72, .95, 22), (1500, 1.45, 1.05, 40)):
        _tree(d, r, w, h, x, h + 20, a, h * n, q, tips, (92, 82, 66))
    _leaves(d, r, w, tips[::3], 7, 22, 26, [(38, 44, 28), (74, 82, 46), (118, 122, 70), (188, 184, 112)], lambda x, y: .1 * math.sin(x / 160))
    return im


def perforated():
    n = 128
    im = Image.new("RGBA", (n, n), (92, 97, 102, 255))
    d = ImageDraw.Draw(im)
    for cx, cy in ((32, 32), (96, 96)):
        d.ellipse([cx - 19, cy - 19, cx + 19, cy + 19], fill=(92, 97, 102, 0))
    return im


def granite():
    return img(flat(128, 128, (112, 104, 100)) + rng.normal(0, 26, (128, 128, 1)))


def cardboard():
    return img(flat(256, 256, (168, 128, 86)) + noise(256, 256, 2, 4, (1, 14))[..., None] * 6)


def normal(h, strength):
    """高度图 -> 法线贴图（可平铺）"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return img((n * .5 + .5) * 255)


def n_weave():
    n, c = 256, 8
    y, x = np.mgrid[0:n, 0:n]
    o = ((x // c + y // c) % 2) == 0
    h = np.where(o, np.sin((x % c + .5) / c * math.pi) * (.7 + .3 * np.sin((y % c + .5) / c * math.pi)), np.sin((y % c + .5) / c * math.pi) * (.7 + .3 * np.sin((x % c + .5) / c * math.pi)))
    return normal(h + noise(n, n, 6, 3) * .5, 1.1)


def n_terry():
    n = 256
    h = np.zeros((n, n))
    y, x = np.mgrid[-4:5, -4:5]
    k = np.exp(-(x * x + y * y) / 5.0)
    for _ in range(3400):
        a, b = rng.integers(0, n, 2)
        h[np.ix_(np.arange(a - 4, a + 5) % n, np.arange(b - 4, b + 5) % n)] = np.maximum(h[np.ix_(np.arange(a - 4, a + 5) % n, np.arange(b - 4, b + 5) % n)], k * rng.uniform(.5, 1))
    return normal(h, 3.4)


def n_knit():
    n, w, hh = 256, 16, 12
    y, x = np.mgrid[0:n, 0:n * 1]
    u = (x % w) / w - .5
    v = ((y + np.abs(u) * 18) % hh) / hh
    h = np.sin(v * math.pi) * (1 - np.abs(np.abs(u) - .25) * 2.6)
    return normal(h, 1.6)


def n_powder():
    return normal(noise(256, 256, 40, 2), .55)


def n_plaster():
    return normal(noise(512, 512, 5, 6) + (rng.random((512, 512)) > .9985) * .25, 1.0)


def n_wood():
    return normal(noise(512, 512, 3, 4, (48, 1)) * .8, .8)


def n_wrinkle():
    n = 512
    a, b = noise(n, n, 3, 4), noise(n, n, 4, 4)
    return normal(1 - np.abs(a) ** .6 + .5 * (1 - np.abs(b) ** .7), 3.2)


def n_leather():
    n = 256
    p = rng.uniform(0, n, (420, 2))
    y, x = np.mgrid[0:n, 0:n]
    d1 = np.full((n, n), 1e9)
    d2 = np.full((n, n), 1e9)
    for a, b in p:
        dx, dy = np.abs(x - a), np.abs(y - b)
        d = np.minimum(dx, n - dx) ** 2 + np.minimum(dy, n - dy) ** 2
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    return normal(np.clip((np.sqrt(d2) - np.sqrt(d1)) / 3, 0, 1), 1.0)


def n_rib():
    """罗纹：袖口、下摆、裤腰"""
    n = 256
    x = np.arange(n)
    h = np.abs(np.sin(x * math.pi / 32))[None].repeat(n, 0) ** .6
    return normal(h + noise(n, n, 20, 2) * .12, 2.0)


def n_cloth():
    """哑光尼龙/斜纹布：细斜纹 + 揉过的细褶"""
    n = 512
    y, x = np.mgrid[0:n, 0:n]
    h = np.sin((x + y) * 2 * math.pi / 8) * .16 + noise(n, n, 5, 4) * 2.6 + np.abs(noise(n, n, 7, 3)) * 2.2
    return normal(h, 1.0)


def n_tread():
    """梯子踏板的凸起花纹"""
    n, c = 256, 64
    h = np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n]
    for i in range(4):
        for j in range(4):
            cx, cy = i * c + c / 2, j * c + c / 2
            s = 1 if (i + j) % 2 else -1
            u, v = ((x - cx) + s * (y - cy)) / 1.414, ((x - cx) - s * (y - cy)) / 1.414
            h = np.maximum(h, np.clip(1.25 - np.sqrt((u / 24) ** 2 + (v / 7) ** 2), 0, .5) * 2)
    return normal(h, 2.0)


def n_smooth():
    return normal(noise(256, 256, 8, 3), .35)


def wear():
    """乘在纯色上的轻微脏旧"""
    n = 512
    a = flat(n, n, (246, 246, 245)) + (noise(n, n, 4, 5) * 7 + noise(n, n, 14, 3) * 3)[..., None]
    im = img(a)
    return im.filter(ImageFilter.GaussianBlur(.5))


def smudge():
    """粗糙度图（绿色通道）：手印、擦过的水痕、细划痕。亮=更粗糙"""
    n = 1024
    a = np.clip(.86 + noise(n, n, 3, 5) * .30 + noise(n, n, 14, 3) * .10, 0, 1)
    im = Image.fromarray((a * 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(17)
    for _ in range(260):                        # 细划痕
        x, y, q, l = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 3.14), r.exponential(60) + 8
        v = int(r.choice([150, 178, 250, 255]))
        c = r.uniform(-.25, .25)
        p = [(x + l * t * math.cos(q + c * t), y + l * t * math.sin(q + c * t)) for t in np.linspace(0, 1, 8)]
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d.line([(u + ox, w + oy) for u, w in p], fill=v, width=1)
    g = Image.new("L", (n, n), 0)               # 指印：几枚一组的椭圆，边缘带指纹弧线
    d = ImageDraw.Draw(g)
    for _ in range(16):
        cx, cy, q = r.uniform(60, n - 60), r.uniform(60, n - 60), r.uniform(-.6, .6)
        for k in range(int(r.integers(1, 5))):
            x, y = cx + k * 24 * math.cos(q), cy + k * 24 * math.sin(q) + abs(k - 1.5) * 6
            for z in range(11, 2, -2):
                d.ellipse([x - z * .8, y - z * 1.25, x + z * .8, y + z * 1.25], outline=int(r.uniform(60, 130)))
    im = Image.composite(Image.new("L", (n, n), 140), im.filter(ImageFilter.GaussianBlur(.6)), g.filter(ImageFilter.GaussianBlur(1.0)))
    return Image.merge("RGB", (im, im, im))


def dusty(k0=.50):
    """积灰：灰黑色絮状灰尘盖在发黄的白色上"""
    n = 512
    k = np.clip(noise(n, n, 4, 5) * .85 + k0, .12, .95)[..., None]
    return img(flat(n, n, (204, 199, 186)) * (1 - k) + (np.array((106, 101, 93)) + noise(n, n, 40, 2)[..., None] * 9) * k)


def dust_film():
    n = 256
    a = np.clip(noise(n, n, 5, 5) * .7 + .55, 0, 1)
    rgb = flat(n, n, (150, 144, 134))
    return Image.fromarray(np.dstack([rgb, a * 150]).clip(0, 255).astype("uint8"), "RGBA")


def label_red():
    n = 256
    im = Image.new("RGB", (n * 2, n), (188, 34, 42))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 2 * n, 22], fill=(236, 236, 232))
    for k in (0, n):
        d.ellipse([k + 60, 60, k + 170, 170], fill=(240, 238, 232))
        d.ellipse([k + 82, 82, k + 148, 148], fill=(66, 138, 72))
        for i in range(4):
            d.rectangle([k + 186, 70 + i * 24, k + 236, 78 + i * 24], fill=(236, 206, 206))
    return im


def label_white():
    n = 256
    im = Image.new("RGB", (n * 2, n), (232, 234, 236))
    d = ImageDraw.Draw(im)
    for k in (0, n):
        d.rectangle([k + 70, 30, k + 116, 196], fill=(44, 48, 54))
        d.rectangle([k + 140, 40, k + 152, 170], fill=(120, 126, 134))
        d.rectangle([k + 166, 40, k + 174, 140], fill=(160, 166, 172))
    return im


def box_side():
    """纸箱侧面：箱型符号和色块，没有文字"""
    n = 512
    a = flat(n, n, (170, 131, 90)) + noise(n, n, 2, 4, (1, 14))[..., None] * 6
    im = img(a)
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, 150, 118], outline=(120, 86, 54), width=4)
    d.polygon([(70, 104), (95, 58), (120, 104)], fill=(120, 86, 54))
    d.rectangle([300, 330, 470, 440], fill=(232, 230, 222))
    for i in range(18):
        d.rectangle([312 + i * 8, 344, 312 + i * 8 + int(rng.integers(2, 6)), 394], fill=(40, 40, 42))
    for i in range(3):
        d.rectangle([312, 404 + i * 11, 312 + int(rng.uniform(80, 140)), 409 + i * 11], fill=(150, 150, 148))
    return im


# ---------- 2026-12-31 新照片里的东西 ----------
def _slats(n, w, seed):
    """竹席：横着的细篾条，每根宽 w 像素，按篾条给深浅，隔一段压一道棉线"""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n]
    i = y // w
    return r, x, y, i, np.sin((y % w + .5) / w * math.pi)


def bamboo():
    n, w = 512, 8
    r, x, y, i, e = _slats(n, w, 5)
    tone = r.normal(0, 1, (n // w, 1))
    fib = noise(n, n, 6, 4, (1, 24))
    a = np.array((200, 163, 94.0)) + tone[i[:, 0]][..., None] * np.array((13, 13, 12)) + fib[..., None] * np.array((15, 15, 13))
    a *= (.66 + .34 * e ** .5)[..., None]
    for k in range(n // w):                     # 竹节：偶尔一道深色
        for _ in range(r.integers(0, 2)):
            c = r.integers(0, n - 6)
            a[k * w + 1:(k + 1) * w - 1, c:c + 4] *= .78
    t = np.abs((x % 256) - 128) < 3             # 棉线
    a[t & ((i + x // 256) % 2 == 0)] = (212, 186, 122)
    return img(a)


def n_bamboo():
    n, w = 256, 8
    r, x, y, i, e = _slats(n, w, 5)
    return normal(e ** .6 * 1.2 + noise(n, n, 4, 3, (1, 20)) * .25, 1.2)


def _worm(n=256):
    """拖鞋面上弯弯曲曲的凸纹"""
    r = np.random.default_rng(9)
    p, d1, d2 = r.uniform(0, n, (190, 2)), np.full((n, n), 1e9), np.full((n, n), 1e9)
    y, x = np.mgrid[0:n, 0:n]
    x, y = x + 5 * np.sin(y * 2 * math.pi * 6 / n), y + 5 * np.sin(x * 2 * math.pi * 5 / n)
    for a, b in p:
        dx, dy = np.abs(x - a) % n, np.abs(y - b) % n
        d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    return np.clip((d2 - d1) / 4.5, 0, 1)


def eva_crackle():
    h = _worm()[..., None]
    return img(np.array((228, 221, 203.0)) * h + np.array((190, 178, 152.0)) * (1 - h))


def n_crackle():
    return normal(_worm(), 1.8)


def checks(c, k=16):
    """泡泡纱小方格"""
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    a = ((x // k) % 2 + (y // k) % 2)[..., None] / 2.0
    b = np.array(c, float) * (1 - a) + (np.array(c, float) * .45 + 255 * .55) * a
    return img(b + noise(n, n, 12, 3)[..., None] * 8)


def floral_peach():
    """粉橙底的小花被面：成簇的小花、小叶，浅蓝和米黄的底色块"""
    n = 1024
    r = np.random.default_rng(31)
    k = np.clip(noise(n, n, 2, 3) * 1.6 + .30, 0, 1)[..., None]
    q = np.clip(noise(n, n, 2, 3) * 1.8 - .10, 0, 1)[..., None]
    a = flat(n, n, (233, 192, 166)) * (1 - q) + np.array((190, 210, 206.0)) * q
    a = a * (1 - .45 * k) + np.array((238, 214, 178.0)) * .45 * k
    im = img(a)
    d = ImageDraw.Draw(im)
    pal = ((216, 128, 112), (236, 160, 128), (246, 236, 222), (222, 168, 92), (134, 168, 170))

    def put(fn):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                fn(ox, oy)

    for _ in range(62):
        cx, cy = r.uniform(0, n, 2)
        for _ in range(r.integers(3, 6)):
            x, y, s, t = cx + r.normal(0, 30), cy + r.normal(0, 30), r.uniform(6, 12), r.uniform(0, 6.28)
            c = pal[r.integers(5)]
            for i in range(5):
                px, py = x + math.cos(t + i * 1.2566) * s, y + math.sin(t + i * 1.2566) * s
                put(lambda ox, oy: d.ellipse([px - s * .72 + ox, py - s * .72 + oy, px + s * .72 + ox, py + s * .72 + oy], fill=c))
            put(lambda ox, oy: d.ellipse([x - s * .4 + ox, y - s * .4 + oy, x + s * .4 + ox, y + s * .4 + oy], fill=(240, 214, 140)))
        for _ in range(4):
            x, y, t = cx + r.normal(0, 44), cy + r.normal(0, 44), r.uniform(0, 6.28)
            put(lambda ox, oy: d.line([x + ox, y + oy, x + 20 * math.cos(t) + ox, y + 20 * math.sin(t) + oy], fill=(142, 160, 124), width=5))
    return im.resize((512, 512), Image.LANCZOS)


def quilt_film():
    """收纳袋的半透明薄膜：白里透出里面被子的灰影，顺着折痕有深浅"""
    n = 512
    a, b, c = noise(n, n, 2, 4), noise(n, n, 3, 4), noise(n, n, 5, 3, (1, 4))
    g = 176 + a * 20 + c * 8
    g -= 34 * np.exp(-(np.abs(a - .05) / .05)) * np.clip(b + .55, 0, 1)
    g -= 15 * np.exp(-(np.abs(b + .1) / .035))
    return img(np.stack([g * .985, g * .995, g], -1))


def n_crumple():
    """揉过的塑料薄膜：一块块小平面，中间是尖的折线（可平铺）"""
    n = 256
    r = np.random.default_rng(17)
    y, x = np.mgrid[0:n, 0:n] / n
    h = np.zeros((n, n))
    for k, amp in ((26, 1.0), (90, .45)):
        P = r.uniform(0, 1, (k, 2))
        G = r.normal(0, 1, (k, 2))
        D = np.stack([np.minimum(abs(x - p[0]), 1 - abs(x - p[0])) ** 2 + np.minimum(abs(y - p[1]), 1 - abs(y - p[1])) ** 2 for p in P])
        i = D.argmin(0)
        dx, dy = (x - P[i, 0] + .5) % 1 - .5, (y - P[i, 1] + .5) % 1 - .5
        d = np.sqrt(np.sort(D, 0)[:2])
        h += amp * ((dx * G[i, 0] + dy * G[i, 1]) * 26 * np.clip((d[1] - d[0]) * k ** .5 * 2.2, 0, 1) + np.exp(-(d[1] - d[0]) * k ** .5 * 7) * 1.6)
    return normal(h, .8)


def n_twill():
    """斜纹布：清楚的斜向纹路，没有大起伏"""
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    h = np.abs(np.sin((x + y) * math.pi / 16)) * .8 + np.sin(x * 2 * math.pi / 8) * .18
    return normal(h + noise(n, n, 12, 2) * .12, .9)


def box_black():
    """黑色包装盒正面：图标和色块，没有可读的字和品牌"""
    w, h = 256, 768
    im = img(flat(h, w, (24, 25, 28)) + noise(h, w, 3, 3)[..., None] * 3)
    d = ImageDraw.Draw(im)
    d.rectangle([96, 330, 150, 384], fill=(196, 200, 204))
    r = np.random.default_rng(4)
    for _ in range(90):
        x, y = 98 + 5 * r.integers(0, 10), 332 + 5 * r.integers(0, 10)
        d.rectangle([x, y, x + 4, y + 4], fill=(24, 25, 28))
    for j in range(3):
        for i in range(3):
            x, y = 34 + i * 70, 430 + j * 62
            c = ((168, 172, 176), (70, 168, 178), (190, 160, 96))[(i * 2 + j) % 3]
            (d.ellipse if (i + j) % 2 else d.rectangle)([x, y, x + 34, y + 22], outline=c, width=3)
            d.rectangle([x - 2, y + 30, x + 38, y + 33], fill=(120, 124, 128))
    d.rectangle([52, 668, 204, 690], fill=(206, 208, 210))
    d.polygon([(52, 690), (76, 668), (52, 668)], fill=(24, 25, 28))
    d.rectangle([64, 702, 192, 707], fill=(120, 124, 128))
    return im


def label_blue():
    """矿泉水标签：亮蓝到深蓝，上沿一条浅边；白底竖排条码、抽象小字、一个自己画的水波圆标"""
    w, h = 1024, 232
    k = np.linspace(0, 1, w)[None, :, None]
    t = .5 - .5 * np.cos((k - .47) * 2 * math.pi)                 # 条码左边最亮，右边渐深
    a = np.array((20, 96, 206.0)) * t + np.array((24, 70, 150.0)) * (1 - t)
    a = np.repeat(a, h, 0) - np.linspace(0, 16, h)[:, None, None]
    im = img(a)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 11], fill=(126, 170, 210))
    d.rectangle([0, 12, w, 15], fill=(226, 238, 248))
    d.rectangle([0, h - 5, w, h], fill=(16, 56, 128))
    r = np.random.default_rng(4)
    c = w // 4 + 10                                               # 局部 -y 往右一点
    x = c - 10
    d.rectangle([x - 34, 34, x + 34, h - 20], fill=(236, 240, 244))
    y = 60
    while y < h - 34:
        q = int(r.integers(2, 6))
        d.rectangle([x - 24, y, x + 16, y + q], fill=(34, 40, 52))
        y += q + int(r.integers(2, 6))
    for i in range(12):
        d.rectangle([x + 21, 62 + i * 11, x + 26, 68 + i * 11], fill=(70, 78, 92))
    for j in range(3):
        d.rectangle([x - 24, 41 + j * 5, x + 6 + j * 6, 43 + j * 5], fill=(110, 120, 134))
    for x0, n, m in ((x - 150, 9, 96), (x + 46, 11, 58)):         # 小字：只有长短不一的细线
        for i in range(n):
            d.rectangle([x0, 38 + i * 15, x0 + int(m * r.uniform(.5, 1)), 42 + i * 15], fill=(146, 186, 232))
    for cx in (x + 158, x + 158 + w // 2):                        # 圆标：几道水波
        cy = 112
        d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], outline=(240, 246, 252), width=7)
        for j in range(3):
            P = [(cx - 34 + i * 4, cy - 14 + j * 16 + 7 * math.sin(i * .62 + j)) for i in range(18)]
            d.line(P, fill=(240, 246, 252), width=6)
        d.rectangle([cx - 62, 180, cx + 62, 190], fill=(226, 238, 248))
        d.rectangle([cx - 40, 197, cx + 40, 203], fill=(170, 204, 238))
    return img(np.roll(np.asarray(im), -w // 4, 1))              # 贴图从瓶子的局部 -y 开始


def bowl_guochao():
    """外卖碗的国潮贴图，来源和许可见 modeling/third_party/README.md"""
    return Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "third_party", "bowl_guochao.png")).convert("RGB")


def deskmat():
    """黑色桌垫：一角有压印的小六边形"""
    n = 512
    im = img(flat(n, n, (38, 39, 42)) + noise(n, n, 4, 4)[..., None] * 3)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(2)
    for i in range(6):
        for j in range(7):
            if r.random() < i * .14:
                continue
            x, y, q = 34 + i * 40 + (j % 2) * 20, 34 + j * 36, 11
            d.polygon([(x + q * math.cos(a * 1.0472 + .52), y + q * math.sin(a * 1.0472 + .52)) for a in range(6)], outline=(62, 64, 68))
    return im


def n_net():
    """网布：一格一格的孔"""
    n, c = 256, 16
    y, x = np.mgrid[0:n, 0:n]
    h = 1 - np.clip(1.5 - np.hypot(((x + (y // c % 2) * c // 2) % c - c / 2 + .5) / 5.6, (y % c - c / 2 + .5) / 5.6), 0, .8)
    return normal(h * 2, 1.6)


DETAIL = dict(n_weave=n_weave, n_terry=n_terry, n_knit=n_knit, n_powder=n_powder, n_plaster=n_plaster, n_wood=n_wood, n_wrinkle=n_wrinkle,
              n_leather=n_leather, n_tread=n_tread, n_rib=n_rib, n_cloth=n_cloth, n_smooth=n_smooth, wear=wear, smudge=smudge, n_bamboo=n_bamboo, n_crackle=n_crackle, n_net=n_net, n_twill=n_twill, n_crumple=n_crumple)

ALL = dict(
    plaster=plaster, floor_tile=floor_tile, floor_tile_passage=lambda: floor_tile((204, 194, 183)), terrazzo=terrazzo, small_white_tile=small_white_tile,
    tile_blue=lambda: wall_tile((88, 128, 176)), tile_yellow=lambda: wall_tile((198, 160, 72)), dado_tile=dado_tile,
    laminate=lambda: laminate((207, 202, 195)), door_wood=lambda: laminate((186, 174, 164), 6), planks=planks, light_wood=light_wood,
    stripes=stripes, plaid_blanket=plaid_blanket, sheet_teal=sheet_teal, plaid_blue=plaid_blue, tent_gauze=tent_gauze, mousepad=mousepad,
    screen=screen, notice=notice, foliage=foliage, leaves=leaves, perforated=perforated, granite=granite, cardboard=cardboard,
    dusty=dusty, dusty_wire=lambda: dusty(.86), dust_film=dust_film, label_red=label_red, label_white=label_white, box_side=box_side,
    night=night, carbon=carbon, screen_game=screen_game, screen_laptop=screen_laptop,
    bamboo=bamboo, eva_crackle=eva_crackle, check_pink=lambda: checks((232, 138, 164)), check_yellow=lambda: checks((238, 206, 112), 8),
    floral_peach=floral_peach, box_black=box_black, label_blue=label_blue, bowl_guochao=bowl_guochao, deskmat=deskmat, quilt_film=quilt_film,
)


SCANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".textures")


def build(out):
    """生成全部贴图。modeling/.textures/ 里有同名的扫描贴图（fetch_textures.py 下载）就用扫描的，没有就用程序生成的。"""
    os.makedirs(out, exist_ok=True)
    conf = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scan_textures.json"), encoding="utf-8"))
    for k, fn in {**ALL, **DETAIL}.items():
        im = fn()
        scan = os.path.join(SCANS, k + ".png")
        v = conf.get(k, {})
        if os.path.exists(scan) and v.get("enabled", True):
            im = Image.open(scan).convert("RGB")
            if v.get("map") == "Rough":        # 粗糙度的强弱：往平均值收
                g = np.asarray(im, "f4")
                im = img(g.mean() + (g - g.mean()) * v.get("strength", 1))
            print("  用扫描贴图", k)
        im.save(f"{out}/{k}.png")
    return out
