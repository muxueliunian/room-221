"""素材目录。STUDIO：名字 -> 单独搭建这个素材的函数，给 studio.py 逐个检查用。"""
from lib.geom import Mesh, at, rot
from . import chair, fixtures, shoes, soft, tech

BED = [("box", (-.45, -1.0, -.3), (.45, 1.0, 0.0))]


def _one(fn):
    def run(L):
        m = Mesh("asset")
        fn(m)
        m.done()
    return run


STUDIO = {
    "cushion": _one(lambda m: soft.pink_cushion(m, at(0, 0, .3) @ rot("X", 70))),
    "pillow": _one(lambda m: soft.pillow(m, "pillow_bunk", at(0, 0, .06))),
    "lounge": _one(lambda m: soft.lounge_back(m, at(0, 0, .4) @ rot("X", 70))),
    "duvet": _one(lambda m: soft.duvet(m, "t_duvet", at(0, 0, 0), (1.5, 1.9), BED)),
    "jacket": _one(lambda m: soft.garment(m, "t_jacket", at(-.15, 0, .25) @ rot("Z", 70) @ rot("X", 14), BED + [("box", (-2, -2, -.9), (2, 2, -.55))], "jacket", True, trim="jacket_trim", fold_fn=soft.crumple_a, frames=60)),
    "hoodie": _one(lambda m: soft.garment(m, "t_hoodie", at(0, 0, .25) @ rot("Z", 20) @ rot("Y", 25), BED, "hoodie", fold_fn=soft.crumple_b, frames=60)),
    "blanket": _one(lambda m: soft.blanket(m, "t_blanket", (0, 0, 0), (1.45, 1.35), (.95, .88), BED, "plaid_blanket", 41)),
    "towel": _one(lambda m: soft.towel_hang(m, "t_towel", at(0, 0, 1), .62, .95, "stripes", (.12, .72))),
    "bag": _one(lambda m: soft.plastic_bag(m, "t_bag", at(0, 0, 0), [("box", (-1, -1, -.2), (1, 1, 0))], print_="red")),
    "shorts": _one(lambda m: soft.shorts(m, "t_shorts", at(0, 0, 1))),
    "curtain": _one(lambda m: soft.curtain(m, "t_curtain", (0, 2.68), 0, .75, .47, .35)),
    "chair": _one(lambda m: chair.chair(m, 0, 0, 0)),
    "shoe_court": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.COURT)),
    "shoe_run": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.RUN_G)),
    "shoe_panda": _one(lambda m: shoes.pair(m, 0, 0, 0, **shoes.PANDA)),
    "slide": _one(lambda m: shoes.slide(m, at(0, 0, 0))),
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
}
L_AC = dict(x0=-.44, x1=.44, z0=0, z1=.27)
