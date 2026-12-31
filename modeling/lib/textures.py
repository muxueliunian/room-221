"""所有贴图都由程序生成，不使用任何照片。"""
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
    for c, k in (((196, 186, 162), 16), ((205, 212, 206), 14), ((128, 152, 154), 10)):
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
    n = 512
    a = flat(n, n, (82, 108, 150))
    for p in (60, 230, 400):
        a[p:p + 26] += 22
        a[:, p:p + 26] += 22
    a[300:306] = (200, 212, 226)
    a[:, 150:156] = (200, 212, 226)
    a[120:123] = (170, 86, 100)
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


def keyboard(base, k1, k2, accent_rows):
    w, h = 768, 256
    im = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(im)
    cw, ch = w / 18.5, h / 5.4
    for r in range(5):
        x = cw * .25
        c = 0
        while x < w - cw * .8:
            kw = cw * (1 if not (r == 4 and c in (3,)) else 5)
            if r == 2 and c in (0, 12):
                kw = cw * 1.7
            col = k2 if accent_rows(r, c) else k1
            d.rounded_rectangle([x + 2, ch * .2 + r * ch + 2, x + kw - 3, ch * .2 + (r + 1) * ch - 4], 5, fill=tuple(int(v * .82) for v in col))
            d.rounded_rectangle([x + 5, ch * .2 + r * ch + 3, x + kw - 6, ch * .2 + (r + 1) * ch - 10], 4, fill=col)
            x += kw
            c += 1
    return im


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
    moons = [(300, 330, 78), (1010, 300, 92)]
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
    for base, amp, c, s in ((.44, .09, (70, 74, 92), 1), (.57, .08, (50, 56, 78), 2), (.70, .05, (36, 44, 68), 3)):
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
    return im.filter(ImageFilter.GaussianBlur(.6))


def carbon():
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    c = 16
    s = ((x // c + y // c) % 4) < 2
    fib = np.where(s, np.sin(x * math.pi / c * 1.0) ** 2, np.sin(y * math.pi / c) ** 2)
    a = flat(n, n, (24, 25, 28)) + (fib * np.where(s, 26, 12))[..., None]
    return img(a)


def kb_game():
    w, h = 768, 256
    im = Image.new("RGB", (w, h), (18, 19, 22))
    d = ImageDraw.Draw(im)
    cw, ch = w / 15.5, h / 5.4
    for r in range(5):
        x, c = cw * .25, 0
        while x < w - cw * .8:
            kw = cw * (5 if r == 4 and c == 3 else 1.6 if c == 0 and r in (1, 2, 3) else 1)
            t = x / w
            glow = (int(60 + 60 * t), int(120 + 50 * (1 - t)), 230)
            d.rounded_rectangle([x + 1, ch * .2 + r * ch + 1, x + kw - 2, ch * .2 + (r + 1) * ch - 3], 5, fill=tuple(v // 2 for v in glow))
            d.rounded_rectangle([x + 4, ch * .2 + r * ch + 3, x + kw - 5, ch * .2 + (r + 1) * ch - 7], 4, fill=(38, 40, 46))
            d.rectangle([x + cw * .38, ch * .2 + r * ch + ch * .36, x + cw * .52, ch * .2 + r * ch + ch * .5], fill=glow)
            x += kw
            c += 1
    return im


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


def foliage():
    w, h = 1024, 512
    im = img(flat(h, w, (206, 216, 212)))
    d = ImageDraw.Draw(im)
    for layer, (c, r, k) in enumerate([((168, 182, 160), 26, 420), ((112, 132, 96), 17, 1100), ((70, 92, 54), 13, 1500), ((150, 164, 96), 5, 3200)]):
        for _ in range(k):
            x = rng.uniform(0, w)
            y = h * (1 - rng.beta(1.6, 1.25)) if layer else rng.uniform(0, h)
            q = r * rng.uniform(.4, 1.3)
            j = rng.uniform(.8, 1.2)
            d.ellipse([x - q, y - q * .7, x + q, y + q * .7], fill=tuple(int(min(255, v * j)) for v in c))
        im = im.filter(ImageFilter.GaussianBlur(2.2 - layer * .5))
        d = ImageDraw.Draw(im)
        if layer == 1:
            for _ in range(9):
                x = rng.uniform(0, w)
                d.line([(x, h), (x + rng.uniform(-90, 90), rng.uniform(0, 160))], fill=(74, 62, 50), width=int(rng.uniform(5, 13)))
    return im.filter(ImageFilter.GaussianBlur(1.2))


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


def mop():
    a = flat(128, 128, (44, 50, 86))
    k = rng.random((128, 128)) > .82
    a[k] = (214, 216, 226)
    return img(a).filter(ImageFilter.GaussianBlur(.7))


def fan_grille():
    """透明底的圆形网罩"""
    n = 512
    im = Image.new("RGBA", (n * 2, n * 2), (222, 222, 216, 0))
    d = ImageDraw.Draw(im)
    c = n
    for i in range(72):
        a = i * 2 * math.pi / 72
        b = a + .35
        d.line([(c + math.cos(a) * 180, c + math.sin(a) * 180), (c + math.cos(b) * 990, c + math.sin(b) * 990)], fill=(222, 222, 216, 255), width=7)
    for r in (330, 660, 985):
        d.ellipse([c - r, c - r, c + r, c + r], outline=(222, 222, 216, 255), width=12)
    return im.resize((n, n), Image.LANCZOS)


# ---------- 细节贴图（法线、磨损、灰尘），反复平铺 ----------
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
    for _ in range(2600):
        a, b = rng.integers(0, n, 2)
        h[np.ix_(np.arange(a - 4, a + 5) % n, np.arange(b - 4, b + 5) % n)] = np.maximum(h[np.ix_(np.arange(a - 4, a + 5) % n, np.arange(b - 4, b + 5) % n)], k * rng.uniform(.5, 1))
    return normal(h, 2.2)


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
    """粗糙度：G 通道，擦痕和手印"""
    n = 512
    g = .82 + noise(n, n, 3, 5) * .22 + np.maximum(0, noise(n, n, 9, 3) - .35) * .5
    o = np.ones((n, n))
    return img(np.stack([o, np.clip(g, .4, 1), o], -1) * 255)


def dusty():
    """积灰：灰黑色絮状灰尘盖在发黄的白色上"""
    n = 512
    k = np.clip(noise(n, n, 4, 5) * .85 + .50, .12, .92)[..., None]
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


DETAIL = dict(n_weave=n_weave, n_terry=n_terry, n_knit=n_knit, n_powder=n_powder, n_plaster=n_plaster, n_wood=n_wood, n_wrinkle=n_wrinkle,
              n_leather=n_leather, n_tread=n_tread, n_smooth=n_smooth, wear=wear, smudge=smudge)

ALL = dict(
    plaster=plaster, floor_tile=floor_tile, floor_tile_passage=lambda: floor_tile((204, 194, 183)), terrazzo=terrazzo, small_white_tile=small_white_tile,
    tile_blue=lambda: wall_tile((88, 128, 176)), tile_yellow=lambda: wall_tile((198, 160, 72)), dado_tile=dado_tile,
    laminate=lambda: laminate((207, 202, 195)), door_wood=lambda: laminate((186, 174, 164), 6), planks=planks, light_wood=light_wood,
    stripes=stripes, plaid_blanket=plaid_blanket, sheet_teal=sheet_teal, plaid_blue=plaid_blue, tent_gauze=tent_gauze, mousepad=mousepad,
    kb_blue=lambda: keyboard((214, 220, 226), (236, 232, 222), (126, 172, 206), lambda r, c: c > 11 or c == 0),
    kb_orange=lambda: keyboard((226, 224, 218), (232, 230, 222), (222, 104, 62), lambda r, c: (r == 4 and c in (3, 4)) or c == 0 or c > 14),
    kb_dark=lambda: keyboard((26, 27, 30), (40, 41, 45), (40, 41, 45), lambda r, c: False),
    screen=screen, notice=notice, foliage=foliage, perforated=perforated, granite=granite, cardboard=cardboard, mop=mop, fan_grille=fan_grille,
    dusty=dusty, dust_film=dust_film, label_red=label_red, label_white=label_white, box_side=box_side,
    night=night, carbon=carbon, kb_game=kb_game, screen_game=screen_game, screen_laptop=screen_laptop,
)


def build(out):
    os.makedirs(out, exist_ok=True)
    for k, fn in {**ALL, **DETAIL}.items():
        im = fn()
        im.save(f"{out}/{k}.png")
    return out
