"""素材合影：python modeling/gallery.py shoes tech --long 2560 --samples 48 --out 目录
把同类素材摆在一张台面上近距离渲染，检查细节用。"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from lib import dressing, geom, layout, lighting, materials, textures  # noqa: E402
from lib.geom import Mesh, at, rot  # noqa: E402
from assets import bunk, chair, daily, fixtures, openings, sanitary, shoes, soft, stuff, tech, wood  # noqa: E402

GROUND = [("box", (-3, -3, -.3), (3, 3, 0))]


def one(fn):
    m = Mesh("asset")
    fn(m)
    m.done()


def moved(fn, M):
    """给自带坐标的素材整体换个位置"""
    n = len(geom.OBJECTS)
    fn()
    for o in geom.OBJECTS[n:]:
        o.matrix_world = M @ Matrix.Translation(o.location)


def g_soft(L):
    one(lambda m: soft.pink_cushion(m, at(-.62, .30, .30) @ rot("Z", 8) @ rot("X", 74)))
    one(lambda m: soft.pillow(m, "", at(-.22, .44, .215) @ rot("Z", -6) @ rot("X", 66), .50, .33, seed=5))
    one(lambda m: soft.blanket(m, "g_blanket", (-.40, -.28, 0), (1.35, 1.2), (.72, .62), GROUND, "plaid_blanket", 41, waves=(2.0, 1.7)))
    one(lambda m: soft.garment(m, "g_jacket", at(.42, -.24, .10) @ rot("Z", 58), GROUND, "jacket", trim="jacket_trim", fold_fn=soft.flat_throw, frames=56, p=.5))
    one(lambda m: soft.towel_hang(m, "g_towel", at(.42 - .13, .52, 1.02), .82, .96, "stripes", (.06, .36, .80), gather=.683, pleats=2.6, bend=.30, th=.0085, frames=30))
    def rail(m):
        m.cyl((.10, .52, 1.05), (1.75, .52, 1.05), .012, "steel", 18)
        for q in (.06, .36, .80):
            soft.clip(m, at(.42 + .56 * q, .52, 1.026), "towel_blue")
        soft.hanger(m, at(1.38, .52, .975), .40, "alu")
        for s in (-1, 1):
            soft.clip(m, at(1.38 + s * .115, .52, .883), "grey_leg")
    one(rail)
    one(lambda m: soft.shorts(m, "g_shorts", at(1.38, .52, .88)))


def g_shoes(L):
    M = lambda x, y, a: dict(x=x, y=y, deg=a)
    for i, (st, x, y, a) in enumerate(((shoes.COURT, -.50, .10, 205), (shoes.PANDA, -.17, .14, 200), (shoes.RUN_G, .17, .14, 196), (shoes.RUN_C, .50, .10, 190))):
        one(lambda m: shoes.pair(m, x, y, a, .108, **st))
    one(lambda m: shoes.slide(m, at(-.34, -.30, 0) @ rot("Z", 214)))
    one(lambda m: shoes.slide(m, at(-.22, -.27, 0) @ rot("Z", 200)))
    one(lambda m: shoes.pair(m, .20, -.26, 214, .108, **shoes.BLACK))
    one(lambda m: shoes.slide(m, at(.52, -.27, 0) @ rot("Z", 168), "shoe_black", "rubber", False))


def g_tech(L):
    one(lambda m: tech.monitor(m, at(-.36, .36, 0) @ rot("Z", 14)))
    one(lambda m: tech.laptop(m, at(.18, .24, 0) @ rot("Z", -6), 106, "screen_laptop", gaming=True))
    one(lambda m: tech.laptop(m, at(.64, .24, 0) @ rot("Z", -22), 108))
    one(lambda m: tech.keyboard(m, at(-.40, .01, 0) @ rot("Z", 6), tech.FULL, "white", tech.BLUE_WHITE))
    one(lambda m: tech.keyboard(m, at(.10, -.09, 0) @ rot("Z", -3), tech.S75, "white", tech.ORANGE))
    one(lambda m: tech.keyboard(m, at(-.34, -.18, 0) @ rot("Z", 8), tech.S75, "black", tech.DARK, led="led_blue"))
    one(lambda m: tech.mouse(m, at(.35, -.08, 0) @ rot("Z", 150)))
    one(lambda m: dressing.power_bank(m, at(.46, -.06, 0) @ rot("Z", -24)))
    one(lambda m: stuff.remote(m, at(.58, -.06, 0) @ rot("Z", 18)))
    one(lambda m: dressing.clock(m, at(.76, .02, 0) @ rot("Z", -24)))


def g_ceiling(L):
    fixtures.fan(1, -.62, -.42, 1.30, -52, -18)
    fixtures.fan(2, .08, -.42, 1.30, 40, 24)
    one(lambda m: fixtures.air_conditioner(m, dict(x0=.42, x1=1.30, z0=.92, z1=1.19)))
    one(lambda m: fixtures.tube_light(m, 1.02, -.62, 1.30, .46))
    def walls(m):
        m.box((-6, 0, -3), (6, .05, 1.3), "wall", 0)
        m.box((-6, -6, 1.3), (6, .05, 1.35), "ceiling", 0)
    one(walls)


def g_wet(L):
    one(lambda m: sanitary.washer(m, at(-.95, .18, 0) @ rot("Z", 14)))
    one(lambda m: (sanitary.bucket(m, at(-.42, -.28, 0) @ rot("Z", 30)), sanitary.basin(m, at(-.42, -.28, .247) @ rot("X", 9))))
    one(lambda m: sanitary.mop(m, (-.48, .22, 0), (-.40, .485, 1.12)))
    one(lambda m: sanitary.broom_old(m, (-.20, .30, 0), (-.17, .485, 1.08)))
    one(lambda m: sanitary.squat_pan(m, at(.16, -.18, .10) @ rot("Z", -20) @ rot("X", 12)))
    one(lambda m: (sanitary.plunger(m, .56, -.22), sanitary.toilet_brush(m, .72, -.12)))
    moved(lambda: one(lambda m: sanitary.washbasin(m, 0, 0)), at(1.02, .5, 0) @ rot("Z", -90))
    moved(lambda: one(lambda m: sanitary.shower(m, 0, 0, 2.05)), at(.33, .5, -.35) @ rot("Z", 180))
    moved(lambda: one(lambda m: sanitary.flush_valve(m, 0, .06, 0)), at(.62, .5, 0) @ rot("Z", -90))
    one(lambda m: m.box((-6, .5, 0), (6, .55, 4), "wall", 0))


def g_clutter(L):
    rng = np.random.default_rng(3)
    one(lambda m: stuff.carton(m, at(-.55, .30, 0) @ rot("Z", 14), .36, .30, .26, True, seed=5))
    one(lambda m: soft.plastic_bag(m, "g_bag", at(-.84, -.16, 0) @ rot("Z", 20), GROUND, w=.34, h=.34, print_="red", p=1.4))
    one(lambda m: (stuff.bottle(m, -.24, .12, 0), stuff.bottle(m, -.10, .20, 0, "white", "label_white", .33, .047, True)))
    one(lambda m: stuff.paper_bag(m, at(.10, .30, 0) @ rot("Z", -12), .22, .10, .25))
    def books(m):
        z = 0
        for i, (mt, a, t) in enumerate((("book_white", 4, .028), ("book_red", -3, .020), ("book_blue", 7, .032), ("book_teal", -8, .016), ("book_yellow", -6, .020), ("dark_grey", 14, .022))):
            stuff.book(m, at(-.42, -.18, z) @ rot("Z", 104 + a), .165, .235, t, mt, rng)
            z += t + .0004
    one(books)
    one(lambda m: stuff.bear(m, at(-.10, -.16, 0) @ rot("Z", 6)))
    one(lambda m: (dressing.detergent(m, at(.12, -.10, 0) @ rot("Z", 8), "white", .235), dressing.detergent(m, at(.22, -.05, 0) @ rot("Z", -8), "book_blue", .20), dressing.tissue(m, at(.24, -.24, 0) @ rot("Z", -12))))
    moved(lambda: stuff.suitcase("s", 0, 0, 0, .44, .27, .64), at(.52, .34, 0) @ rot("Z", -22))
    one(lambda m: daily.pack(m, at(.60, -.12, 0) @ rot("Z", -16)))
    one(lambda m: chair.chair(m, 1.08, .20, 212))
    k = Matrix.Translation((-(L.pw + .1), -(L.py0 + .3), 0))
    moved(lambda: stuff.broom_set(L), at(-1.10, .36, 0) @ rot("Z", -70) @ k)


def g_hardware(L):
    """门和五金：只留门扇附近，近看型材、把手、压花"""
    d = L.D["entry_door"]
    moved(lambda: openings.entry_door(L), rot("Z", 180) @ at(-(d["x0"] + d["x1"]) / 2 - 1.05, -L.py0, 0))
    moved(lambda: openings.balcony_door(L), at(.10, 0, 0))
    n = len(geom.OBJECTS)
    c = L.D["cabinets"]
    for o in list(geom.OBJECTS):
        if o.name.startswith(("Wall_Entry", "Corridor")):
            geom.OBJECTS.remove(o)
            bpy.data.objects.remove(o)
    one(lambda m: (m.box((-3, .12, -.01), (3, .20, 3.2), "wall", 0),))


# 名字: (函数, 目标点, 水平角, 俯角, 视野宽(米), 画幅, 焦距, 台面)
SETS = {
    "soft": (g_soft, (.17, .10, .43), -4, 17, 2.95, 1.6, 50, True),
    "shoes": (g_shoes, (0, -.06, .03), 10, 32, 1.30, 1.7, 65, True),
    "tech": (g_tech, (.12, .12, .10), 4, 36, 1.62, 1.7, 60, True),
    "ceiling": (g_ceiling, (.36, -.30, 1.16), 8, -20, 2.3, 1.7, 45, False),
    "wet": (g_wet, (.02, .10, .86), 6, 13, 3.3, 1.6, 45, True),
    "clutter": (g_clutter, (.06, .10, .38), 6, 22, 2.85, 1.8, 55, True),
    "doors": (g_hardware, (.60, 0, 1.02), -6, 5, 2.75, 1.25, 50, True),
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--long", type=int, default=1280)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--work", default=os.path.join(HERE, ".work"))
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    tex = os.path.join(a.work, "tex")
    if not os.path.exists(os.path.join(tex, "smudge.png")):
        textures.build(tex)
    L = layout.load(os.path.join(HERE, "dimensions.json"))
    for name in a.names:
        fn, tgt, ang, pit, wide, asp, lens, floor = SETS[name]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        geom.OBJECTS.clear()
        materials.build(L.D, tex)
        geom.TEX_SIZE = materials.TEX
        fn(L)
        if floor:
            st = bpy.data.materials.new("studio")
            st.use_nodes = True
            b = next(n for n in st.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.46, .45, .435, 1), .7
            g = Mesh("Ground")
            g.box((-30, -30, -.06), (30, 30, -.0004), "studio", 0)
            g.done({})
        sc = lighting.cycles(a.samples)
        sc.cycles.use_denoising = True
        w = bpy.data.worlds.new("w")
        sc.world = w
        w.use_nodes = True
        next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.36, .37, .39, 1)
        c, r = Vector(tgt), wide / 2
        ls = [((-1.5, -1.5, 1.9), 52, 1.1), ((1.9, -1.1, 1.2), 20, .9), ((.2, .3, 2.6), 26, 1.0)] if floor else [((-1.0, -2.2, -1.0), 15, 1.2), ((1.5, -1.6, .0), 9, .7)]
        for loc, e, s in ls:
            d = bpy.data.lights.new("l", "AREA")
            d.energy, d.size = e * r * r, s * r
            o = bpy.data.objects.new("l", d)
            o.location = c + Vector(loc) * r
            o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
            o.visible_camera = False
            sc.collection.objects.link(o)
        cam = bpy.data.cameras.new("c")
        cam.lens, cam.clip_start = lens, .01
        o = bpy.data.objects.new("c", cam)
        y, p = math.radians(ang), math.radians(pit)
        o.location = c + Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * (wide * lens / 36)
        o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
        sc.camera = o
        sc.render.resolution_x, sc.render.resolution_y = a.long, int(a.long / asp)
        lighting.look(.4)
        out = a.out or os.path.join(a.work, "gallery")
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("GALLERY", name, flush=True)
