"""素材目录。STUDIO：名字 -> 单独搭建这个素材的函数，给 studio.py 逐个检查用。"""
from lib.geom import Mesh, at, rot
from . import bunk, chair, daily, fixtures, openings, sanitary, shoes, soft, stuff, tech, wood

BED = [("box", (-.45, -1.0, -.3), (.45, 1.0, 0.0))]


def _one(fn):
    def run(L):
        m = Mesh("asset")
        fn(m)
        m.done()
    return run


STUDIO = {
    "office_chair": _one(lambda m: daily.office_chair(m, 0, 0, 0)),
    "sling": _one(lambda m: daily.sling_bag(m, at(0, 0, .06), [(.20, .02, .05), (.27, .03, .06), (.32, .05, .02), (.33, .06, -.10)])),
    "quilt_bag": _one(lambda m: daily.quilt_bag(m, at(0, 0, .15))),
    "water": _one(lambda m: daily.water_bottle(m, at(0, 0, 0))),
    "flat_bottle": _one(lambda m: daily.flat_bottle(m, at(0, 0, 0))),
    "pack_soft": _one(lambda m: daily.pack(m, at(0, 0, 0), .47, .155, .082, straps=False, teeth=False, slump=True)),
    "pack": _one(lambda m: daily.pack(m, at(0, 0, 0))),
    "pack_back": _one(lambda m: daily.pack(m, at(0, 0, 0) @ rot("Z", 180))),
    "cloth_strip": _one(lambda m: (daily.folded_cloth(m, at(0, 0, 0)), daily.flat_bottle(m, at(.25, 0, 0) @ rot("Z", 90)))),
    "film_bag": _one(lambda m: soft.plastic_bag(m, "t_film", at(0, 0, 0), [("box", (-1, -1, -.2), (1, 1, 0))], "bag_red", .34, .32, .5, film=True)),
    "coat": _one(lambda m: soft.garment(m, "t_coat", at(0, 0, .02), BED, "charcoal", scale=.80, fold_fn=daily.dropped, p=0, bend=.08, frames=36, h=.0125, gap=.005, sd=.003, friction=80, self_fr=60, wrinkle=daily.LIGHT)),
    "papers": _one(lambda m: (__import__("lib.dressing").dressing.papers(m, at(0, 0, 0), 3, 8), daily.small_tray(m, at(.2, .1, 0)))),
    "mat": _one(lambda m: daily.bamboo_mat(m, -.2, .2, .3, -.3, 0)),
    "bowl": _one(lambda m: (daily.bagged_bowl(m, at(0, 0, 0)), daily.small_tray(m, at(.17, -.05, 0)))),
    "umbrella": _one(lambda m: daily.umbrella(m, at(0, 0, 0) @ rot("Y", 60))),
    "tote_box": _one(lambda m: (daily.storage_tote(m, at(0, 0, 0)), daily.tall_box(m, at(.35, 0, 0)), daily.hard_case(m, at(.52, -.1, 0)), daily.lying_roll(m, at(.70, -.1, .045)), daily.flat_bottle(m, at(0, -.25, 0)), daily.tissue_ball(m, at(.2, -.25, 0)))),
    "tote": _one(lambda m: daily.tote(m, at(0, 0, .21) @ rot("X", 90))),
    "case_silver": lambda L: stuff.suitcase("s", 0, 0, 0, .42, .27, .62, "suitcase_silver", 15, True, side=5),
    "case_lay": lambda L: stuff.suitcase("s", 0, 0, 0, .44, .29, .66, lay=True),
    "cushion": _one(lambda m: soft.pink_cushion(m, at(0, 0, .3) @ rot("X", 70))),
    "pillow": _one(lambda m: soft.pillow(m, "pillow_bunk", at(0, 0, .06))),
    "lounge": _one(lambda m: soft.lounge_back(m, at(0, 0, .4) @ rot("X", 70))),
    "duvet": _one(lambda m: soft.duvet(m, "t_duvet", at(0, 0, 0), (1.5, 1.9), BED)),
    "jacket": _one(lambda m: soft.garment(m, "t_jacket", at(-.15, 0, .25) @ rot("Z", 70) @ rot("X", 14), BED + [("box", (-2, -2, -.9), (2, 2, -.55))], "jacket", True, trim="jacket_trim", fold_fn=soft.crumple_a, frames=60)),
    "windbreaker": _one(lambda m: soft.garment(m, "t_wind", at(-.30, 0, .25) @ rot("Z", 95) @ rot("X", 6), BED + [("box", (-2, -2, -.9), (2, 2, -.55))], "jacket", trim="jacket_trim", fold_fn=soft.flat_throw, frames=60, scale=1.2)),
    "hoodie": _one(lambda m: soft.garment(m, "t_hoodie", at(-.05, 0, .16) @ rot("Z", 20) @ rot("Y", 8), BED, "hoodie", fold_fn=soft.crumple_b, frames=60)),
    "blanket": _one(lambda m: soft.blanket(m, "t_blanket", (0, 0, 0), (1.45, 1.35), (.95, .88), BED, "plaid_blanket", 41)),
    "towel": _one(lambda m: soft.towel_hang(m, "t_towel", at(0, 0, 1), .82, .96, "stripes", (.06, .36, .80), gather=.683, pleats=2.6, bend=.30, th=.0085, frames=30)),
    "bag": _one(lambda m: soft.plastic_bag(m, "t_bag", at(0, 0, 0), [("box", (-1, -1, -.2), (1, 1, 0))], print_="red")),
    "shorts": _one(lambda m: soft.shorts(m, "t_shorts", at(0, 0, 1))),
    "curtain": _one(lambda m: soft.curtain(m, "t_curtain", (0, 2.68), 0, .75, .47, .35)),
    "chair": _one(lambda m: chair.chair(m, 0, 0, 0)),
    "shoe_court": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.COURT)),
    "shoe_run": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.RUN_G)),
    "shoe_panda": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.PANDA)),
    "slide": _one(lambda m: shoes.slide(m, at(0, 0, 0))),
    "shoe_new": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.CHUNKY)),
    "kb_blue": _one(lambda m: tech.keyboard(m, at(0, 0, 0), tech.FULL, "white", tech.BLUE_WHITE)),
    "kb_orange": _one(lambda m: tech.keyboard(m, at(0, 0, 0), tech.S75, "white", tech.ORANGE)),
    "laptop": _one(lambda m: tech.laptop(m, at(0, 0, 0))),
    "laptop_game": _one(lambda m: tech.laptop(m, at(0, 0, 0), 112, "screen_laptop", gaming=True)),
    "monitor": _one(lambda m: tech.monitor(m, at(0, 0, 0))),
    "mouse": _one(lambda m: tech.mouse(m, at(0, 0, 0))),
    "fan": lambda L: fixtures.fan(1, 0, 0, .5, -40, 10),
    "ac": _one(lambda m: fixtures.air_conditioner(m, L_AC)),
    "light": _one(lambda m: fixtures.tube_light(m, 0, 0, .1, .56)),
    "hardware": _one(lambda m: (fixtures.switch(m, at(-.1, 0, 0) @ rot("Z", 180), 1), fixtures.switch(m, at(0, 0, 0) @ rot("Z", 180), 1, True), fixtures.lever(m, at(.12, 0, 0) @ rot("Z", 180)), fixtures.hinge(m, (.20, 0, -.04)))),
    "bunk": lambda L: bunk.frame(L, 1),
    "desk": lambda L: wood.desk(L, -1),
    "cabinet": lambda L: wood.cabinets(L),
    "door_balcony": lambda L: openings.balcony_door(L),
    "door_entry": lambda L: [__import__("lib.geom").geom.OBJECTS.remove(o) or __import__("bpy").data.objects.remove(o) for o in list(openings.entry_door(L) or __import__("lib.geom").geom.OBJECTS) if o.name.startswith(("Wall", "Corr"))],
    "window": lambda L: openings.windows(L),
    "door_bath": lambda L: openings.bathroom_door(L),
    "squat": _one(lambda m: sanitary.squat_pan(m, at(0, 0, 0))),
    "valve": _one(lambda m: sanitary.flush_valve(m, 0, .06, 0)),
    "shower": _one(lambda m: sanitary.shower(m, 0, 0, 2.05)),
    "sink": _one(lambda m: sanitary.washbasin(m, 0, 0)),
    "washer": _one(lambda m: sanitary.washer(m, at(0, 0, 0))),
    "mops": _one(lambda m: (sanitary.mop(m, (0, 0, 0), (.1, .2, 1.1)), sanitary.broom_old(m, (.35, 0, 0), (.4, .2, 1.1)))),
    "buckets": _one(lambda m: (sanitary.bucket(m, at(0, 0, 0)), sanitary.basin(m, at(0, 0, .22) @ rot("X", 12)))),
    "plungers": _one(lambda m: (sanitary.plunger(m, 0, 0), sanitary.toilet_brush(m, .18, 0))),
    "bottles": _one(lambda m: (stuff.bottle(m, 0, 0, 0), stuff.bottle(m, .14, .03, 0, "white", "label_white", .33, .047, True))),
    "books": _one(lambda m: [stuff.book(m, at(0, 0, i * .03) @ rot("Z", i * 9), .15, .21, .028, stuff.COVERS[i], __import__("numpy").random.default_rng(i)) for i in range(4)]),
    "cartons": _one(lambda m: (stuff.carton(m, at(0, 0, 0), .32, .24, .22, True), stuff.carton(m, at(.42, .05, 0) @ rot("Z", 20), .30, .24, .2), stuff.paper_bag(m, at(.2, -.3, 0), .22, .1, .25))),
    "suitcase": lambda L: stuff.suitcase("s", 0, 0, 0, .44, .26, .64),
    "table": _one(lambda m: (stuff.fold_table(m, at(0, 0, 0)), stuff.remote(m, at(-.2, 0, .272)), tech.mouse(m, at(.2, 0, .272)))),
    "bear": _one(lambda m: stuff.bear(m, at(0, 0, 0))),
    "rack": lambda L: stuff.shoe_rack(L),
    "brooms": lambda L: stuff.broom_set(L),
}
L_AC = dict(x0=-.44, x1=.44, z0=0, z1=.27)
