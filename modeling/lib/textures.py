"""所有贴图都由程序生成，不使用任何照片。"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import surfaces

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


def stripes():
    """毛巾：浅米底，红黄紫橙绿横条"""
    h, w = 1024, 64
    a = flat(h, w, (232, 226, 206))
    cols = [(196, 58, 74), (226, 204, 84), (110, 62, 128), (228, 160, 112), (186, 208, 112)]
    step = h / 10
    for i in range(10):
        y = int(i * step + step * .3)
        a[y:y + int(step * .36)] = cols[i % 5]
    return img(a).filter(ImageFilter.GaussianBlur(.8))


def plaid_blanket():
    n = 1024
    a = flat(n, n, (214, 192, 160))
    y, x = np.mgrid[0:n, 0:n]
    A, B = (x // 256) % 2, (y // 256) % 2
    a[(A == 1) & (B == 1)] = (92, 34, 40)
    m = (A ^ B) == 1
    st = ((x + y) // 8) % 2 == 0
    a[m & st] = (158, 104, 90)
    for p in range(0, n, 256):
        a[p + 124:p + 132] = (236, 224, 200)
        a[:, p + 124:p + 132] = (236, 224, 200)
    return img(a).filter(ImageFilter.GaussianBlur(.7))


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
    n, q = 1024, 2
    a = flat(n, n, (109, 118, 136))
    x = np.arange(n) // q
    b = np.where((x // 16) % 2 == 0, 5.0, -5.0) + np.where((x // 64) % 2 == 0, 7.0, -4.0)
    a += (b[None, :, None] + b[:, None, None]) * .8
    for p, w, k in ((40, 6, .55), (54, 2, .35), (168, 2, .30), (296, 6, .55), (310, 2, .35), (424, 2, .30)):
        p, w = p * q, w * q
        a[p:p + w] += (np.array((214, 220, 228)) - a[p:p + w]) * k
        a[:, p:p + w] += (np.array((214, 220, 228)) - a[:, p:p + w]) * k
    return img(a)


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
    return im


def quilt_film():
    """收纳袋的半透明薄膜：白里透出里面被子的灰影，顺着折痕有深浅"""
    n = 512
    a, b, c = noise(n, n, 2, 4), noise(n, n, 3, 4), noise(n, n, 5, 3, (1, 4))
    g = 176 + a * 20 + c * 8
    g -= 34 * np.exp(-(np.abs(a - .05) / .05)) * np.clip(b + .55, 0, 1)
    g -= 15 * np.exp(-(np.abs(b + .1) / .035))
    return img(np.stack([g * .985, g * .995, g], -1))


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


def print_a():
    """打印的复习资料：标题、正文、示意图、表格，黄色荧光笔和红笔圈画。字都是笔画一样的短线，读不出内容"""
    w, h = 768, 1086
    im = img(flat(h, w, (243, 242, 237)) + noise(h, w, 3, 3)[..., None] * 2.5)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(21)

    def glyphs(x, y, x1, s, ink):
        """一行像汉字的小方块笔画"""
        while x < x1 - s:
            if r.uniform() > .06:
                for _ in range(int(r.integers(3, 6))):
                    a, b = r.uniform(0, s * .86, 2)
                    if r.uniform() < .55:
                        d.line([x + a * .3, y + b, x + s * .55 + a * .3, y + b], fill=ink, width=max(1, int(s / 9)))
                    else:
                        d.line([x + a, y + b * .3, x + a, y + s * .5 + b * .35], fill=ink, width=max(1, int(s / 9)))
            x += s * 1.06
    d.rectangle([150, 424, 560, 444], fill=(250, 236, 120))
    d.rectangle([64, 868, 420, 888], fill=(250, 236, 120))
    glyphs(190, 62, 590, 28, (28, 28, 32))
    glyphs(290, 104, 480, 13, (90, 90, 94))
    y = 146
    while y < 560:
        para = y in (146, 300, 424)
        glyphs(64 + (32 if para else 0), y, 704 if r.uniform() < .8 else r.uniform(300, 620), 15, (44, 44, 50))
        y += 22
    d.rectangle([84, 590, 380, 790], outline=(70, 70, 76), width=2)                 # 示意图
    pts = [(104 + i * 6.4, 760 - 130 * math.exp(-((i - 21) / 9) ** 2) - 20 * math.sin(i / 5)) for i in range(41)]
    d.line(pts, fill=(40, 60, 120), width=3)
    d.line([104, 770, 366, 770], fill=(60, 60, 64), width=2)
    d.line([104, 604, 104, 770], fill=(60, 60, 64), width=2)
    for i in range(6):                                                                # 表格
        d.line([430, 600 + i * 36, 700, 600 + i * 36], fill=(80, 80, 84), width=2)
        if i < 5:
            for k in range(3):
                glyphs(440 + k * 90, 610 + i * 36, 440 + k * 90 + r.uniform(36, 76), 13, (54, 54, 60))
    for k in range(4):
        d.line([430 + k * 90, 600, 430 + k * 90, 780], fill=(80, 80, 84), width=2)
    y = 824
    while y < 1010:
        glyphs(64, y, 704 if r.uniform() < .75 else r.uniform(260, 600), 15, (44, 44, 50))
        y += 22
    red = (196, 46, 44)
    d.arc([420, 590, 540, 650], 20, 350, fill=red, width=3)
    d.line([(150 + i * 9, 575 + 3 * math.sin(i * 1.3)) for i in range(34)], fill=red, width=3)
    for k in range(7):
        x0 = 600 + k * 15
        d.line([(x0 + r.uniform(0, 12), 560 + r.uniform(0, 18)) for _ in range(4)], fill=red, width=2)
    return im


def print_b():
    """横线本撕下来的一页：手写的笔记，蓝黑墨水，连笔，读不出内容"""
    w, h = 768, 1086
    im = img(flat(h, w, (242, 240, 230)) + noise(h, w, 3, 3)[..., None] * 3)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(22)
    for y in range(96, 1060, 40):
        d.line([0, y, w, y], fill=(176, 194, 214), width=2)
    d.line([86, 0, 86, h], fill=(222, 160, 158), width=2)
    for j, y in enumerate(range(96, 900, 40)):
        x, end = 104 + (34 if j % 6 == 0 else 0), 700 if r.uniform() < .7 else r.uniform(260, 560)
        ink = (34, 46, 96) if j % 9 else (170, 40, 40)
        while x < end:
            s = r.uniform(18, 25)
            p = [(x + r.uniform(0, s), y - 5 - r.uniform(0, s)) for _ in range(int(r.integers(4, 7)))]
            for a, b in zip(p[:-1], p[1:]):
                q = ((a[0] + b[0]) / 2 + r.uniform(-4, 4), (a[1] + b[1]) / 2 + r.uniform(-4, 4))
                d.line([a, q, b], fill=ink, width=2)
            x += s + r.uniform(2, 7)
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


def tiled(key, k, t, grout, gw, tint=(1, 1, 1), px=1024):
    """出静态图用：把连续的石材切成 k×k 块砖，每块取不同的位置和深浅，画上砖缝。网页里砖缝和色差由着色器现算。"""
    def fn():
        src = Image.open(os.path.join(OUT, key + "_c.png")).convert("RGB") if key else None
        size = INFO[key]["size"] if key else 1
        r = np.random.default_rng(5)
        w, h = (px, round(px * t[1] / t[0]))
        im = Image.new("RGB", (w * k, h * k))
        for i in range(k):
            for j in range(k):
                if src:
                    s = np.asarray(src, "f4")
                    n = s.shape[0]
                    ys, xs = (np.arange(h) * t[1] / h / size * n + r.integers(n)).astype(int) % n, (np.arange(w) * t[0] / w / size * n + r.integers(n)).astype(int) % n
                    a = s[np.ix_(ys, xs)]
                else:
                    a = np.full((h, w, 3), 255.0)
                a = a * np.array(tint) * (1 + r.normal(0, .016))
                e = np.minimum(np.minimum(np.arange(w), w - 1 - np.arange(w))[None] * t[0] / w, np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None] * t[1] / h)
                g = np.clip((gw / 2 - e) / (t[0] / w) + .5, 0, 1)[..., None]
                im.paste(img(a * (1 - g) + np.array(grout) * g), (i * w, j * h))
        return im
    return fn


TILED = dict(
    floor_tile=tiled("M_stone", 3, (.6, .6), (116, 100, 78), .0020), floor_tile_passage=tiled("M_stone", 3, (.6, .6), (116, 100, 78), .0020, (.99, .985, 1.03)),
    terrazzo=tiled("M_terrazzo", 4, (.3, .3), (150, 146, 138), .0022, px=512), small_white_tile=tiled(None, 3, (.1, .1), (196, 196, 192), .0022, (.915, .92, .925), 256),
    tile_blue=tiled(None, 2, (.6, .3), (206, 206, 198), .0024, (.345, .502, .69), 512), tile_yellow=tiled(None, 2, (.6, .3), (206, 206, 198), .0024, (.776, .627, .282), 512),
    dado_tile=tiled(None, 2, (.6, .3), (186, 186, 184), .0018, (.84, .847, .85), 512),
)
ALL = dict(
    stripes=stripes, plaid_blanket=plaid_blanket, sheet_teal=sheet_teal, plaid_blue=plaid_blue, tent_gauze=tent_gauze, mousepad=mousepad,
    screen=screen, notice=notice, foliage=foliage, leaves=leaves, perforated=perforated, granite=granite,
    dusty=dusty, dusty_wire=lambda: dusty(.86), dust_film=dust_film, label_red=label_red, label_white=label_white, box_side=box_side,
    night=night, carbon=carbon, screen_game=screen_game, screen_laptop=screen_laptop,
    check_pink=lambda: checks((232, 138, 164)), check_yellow=lambda: checks((238, 206, 112), 16),
    floral_peach=floral_peach, box_black=box_black, label_blue=label_blue, print_a=print_a, print_b=print_b, bowl_guochao=bowl_guochao, deskmat=deskmat, quilt_film=quilt_film,
    **TILED,
)
OUT, INFO = "", {}


def build(out):
    """生成全部贴图：surfaces.py 里的表面材质，加上这里的印花、标签、屏幕画面。没改过代码就不重算。"""
    global OUT
    os.makedirs(out, exist_ok=True)
    OUT = out
    INFO.update(surfaces.build(out))
    stamp = os.path.join(out, "ok.txt")
    src = max(os.path.getmtime(os.path.abspath(f)) for f in (__file__, surfaces.__file__))
    if not (os.path.exists(stamp) and os.path.getmtime(stamp) > src):
        for k, fn in ALL.items():
            fn().save(f"{out}/{k}.png")
        open(stamp, "w").write("ok")
    return out
