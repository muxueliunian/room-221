"""材质表。tex 的尺寸单位是米（宽, 高, 偏移x, 偏移y）。"""
import json
import os
import bpy

S = lambda *c: tuple((v / 255 / 12.92) if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in c)
TEX = {}


def table(D):
    t, oy = D["room"]["floor_tile"], D["room"]["floor_tile_offset_y"]
    bw, bh = D["bathroom"]["wall_tile"]
    ft = D["bathroom"]["floor_tile"] * 4
    ent = -D["room"]["length"] - D["room"]["wall"] - D["passage"]["length"]
    b0 = ent
    return dict(
        # 名称: (颜色, 粗糙度, 金属度, 贴图, 贴图尺寸)
        wall=((255, 255, 255), .92, 0, "plaster", (2, 2)),
        ceiling=((250, 250, 250), .95, 0, "plaster", (2, 2)),
        floor=((250, 250, 252), .16, 0, "floor_tile", (t, t, 0, oy)),
        floor_passage=((255, 255, 255), .2, 0, "floor_tile_passage", (t, t, 0, ent + .02)),
        skirting=((176, 158, 130), .3, 0, None, None),
        dado=((255, 255, 255), .25, 0, "dado_tile", (.6, .3)),
        terrazzo=((255, 255, 255), .28, 0, "terrazzo", (ft, ft)),
        white_tile=((255, 255, 255), .3, 0, "small_white_tile", (.3, .3)),
        tile_blue=((255, 255, 255), .32, 0, "tile_blue", (bw, bh)),
        tile_yellow=((255, 255, 255), .32, 0, "tile_yellow", (bw, bh, b0 + .2, 0)),
        white_frame=((232, 234, 235), .4, 0, None, None),
        cream_frame=((214, 204, 184), .4, .1, None, None),
        steel=((70, 77, 84), .42, .25, None, None),
        chrome=((196, 198, 200), .22, .9, None, None),
        alu=((186, 188, 190), .35, .6, None, None),
        grey_leg=((150, 148, 146), .5, .2, None, None),
        mint=((190, 222, 224), .45, 0, None, None),
        comb_yellow=((238, 178, 44), .5, 0, None, None),
        bristle_grey=((70, 72, 76), .9, 0, None, None),
        canopy=((34, 36, 44), .95, 0, None, None),
        night=((255, 255, 255), .9, 0, "night", (1.63, 1.0)),
        carbon=((255, 255, 255), .35, .1, "carbon", (.16, .16)),
        screen_game=((255, 255, 255), .3, 0, "screen_game", (1, 1)),
        screen_laptop=((255, 255, 255), .3, 0, "screen_laptop", (1, 1)),
        led_blue=((96, 170, 255), .5, 0, None, None),
        mirror=((206, 214, 216), .03, 1.0, None, None),
        lid_glass=((38, 40, 44), .08, 0, None, None),
        mop_navy=((46, 54, 92), .98, 0, None, None),
        mop_white=((206, 208, 214), .98, 0, None, None),
        page=((232, 226, 210), .95, 0, None, None),
        book_white=((226, 226, 222), .5, 0, None, None),
        book_teal=((74, 128, 130), .5, 0, None, None),
        book_cream=((222, 206, 172), .6, 0, None, None),
        bag_dark=((58, 34, 30), .6, 0, None, None),
        fluff=((214, 206, 196), 1, 0, None, None),
        rack_black=((30, 31, 34), .55, 0, None, None),
        edge_band=((188, 180, 168), .55, 0, None, None),
        steel_tread=((92, 98, 104), .5, .3, None, None),
        weld=((62, 68, 74), .6, .35, None, None),
        bolt=((150, 152, 154), .35, .8, None, None),
        rubber=((34, 35, 37), .85, 0, None, None),
        mat_pile=((54, 56, 60), 1, 0, None, None),
        gasket=((30, 31, 33), .8, 0, None, None),
        jacket=((47, 48, 54), .97, 0, None, None),
        jacket_trim=((56, 57, 63), 1, 0, None, None),
        pack=((42, 43, 48), .85, 0, None, None),
        zipper=((70, 72, 76), .35, .7, None, None),
        hoodie=((132, 122, 94), .96, 0, None, None),
        sweater=((116, 44, 52), .96, 0, None, None),
        duvet=((48, 53, 76), .95, 0, None, None),
        pillow_cream=((226, 214, 190), .95, 0, None, None),
        cushion_pink=((224, 122, 150), .95, 0, None, None),
        bag_film=((238, 239, 240), .35, 0, None, None),
        shoe_white=((232, 231, 227), .5, 0, None, None),
        shoe_mesh=((214, 212, 208), .9, 0, None, None),
        shoe_air=((196, 204, 210), .12, 0, None, None),
        reflect=((168, 166, 158), .34, .45, None, None),
        shoe_knit=((168, 164, 156), .95, 0, None, None),
        shoe_black=((36, 37, 40), .6, 0, None, None),
        sole=((222, 218, 206), .7, 0, None, None),
        lining=((196, 194, 188), .95, 0, None, None),
        lace=((236, 234, 228), .9, 0, None, None),
        eva=((222, 212, 188), .75, 0, None, None),
        fan_dusty=((255, 255, 255), .8, 0, "dusty", (.35, .35)),
        fan_wire=((255, 255, 255), .9, 0, "dusty_wire", (.35, .35)),
        fan_hub=((214, 204, 176), .55, 0, None, None),
        dust=((255, 255, 255), 1, 0, "dust_film", (.4, .4)),
        ceramic=((240, 240, 238), .12, 0, None, None),
        keycap_white=((228, 226, 218), .6, 0, None, None),
        keycap_blue=((128, 174, 208), .6, 0, None, None),
        keycap_orange=((222, 106, 64), .6, 0, None, None),
        keycap_dark=((44, 46, 52), .6, 0, None, None),
        label_red=((255, 255, 255), .4, 0, "label_red", (1, 1)),
        label_white=((255, 255, 255), .4, 0, "label_white", (1, 1)),
        carton_print=((255, 255, 255), .9, 0, "box_side", (1, 1)),
        tape=((196, 158, 104), .25, 0, None, None),
        water=((226, 236, 240), .05, 0, None, None),
        black=((26, 27, 29), .5, 0, None, None),
        dark_grey=((66, 68, 72), .7, 0, None, None),
        grey_cloth=((92, 94, 98), .95, 0, None, None),
        suitcase=((70, 74, 80), .45, .1, None, None),
        navy=((44, 48, 68), .9, 0, None, None),
        white=((236, 236, 234), .45, 0, None, None),
        offwhite=((226, 222, 210), .6, 0, None, None),
        paper=((240, 240, 236), .9, 0, None, None),
        chair_blue=((140, 173, 205), .40, 0, None, None),
        curtain=((100, 118, 142), .95, 0, None, None),
        pink=((222, 118, 146), .9, 0, None, None),
        khaki=((122, 116, 94), .95, 0, None, None),
        red=((196, 44, 42), .4, 0, None, None),
        green=((130, 200, 62), .4, 0, None, None),
        bucket_blue=((36, 84, 178), .4, 0, None, None),
        gold=((198, 164, 112), .35, .4, None, None),
        yellow=((228, 206, 80), .8, 0, None, None),
        magenta=((206, 74, 128), .8, 0, None, None),
        towel_blue=((58, 128, 200), .95, 0, None, None),
        brown=((110, 78, 52), .8, 0, None, None),
        bristle=((196, 176, 136), .95, 0, None, None),
        book_red=((184, 52, 52), .6, 0, None, None),
        book_blue=((90, 130, 186), .6, 0, None, None),
        book_yellow=((222, 190, 104), .6, 0, None, None),
        laminate=((255, 255, 255), .5, 0, "laminate", (1, 1)),
        door_wood=((255, 255, 255), .5, 0, "door_wood", (1, 1)),
        planks=((255, 255, 255), .85, 0, "planks", (1, .45)),
        light_wood=((255, 255, 255), .55, 0, "light_wood", (.6, .6)),
        stripes=((255, 255, 255), .98, 0, "stripes", (.3, .6)),
        plaid_blanket=((255, 255, 255), .98, 0, "plaid_blanket", (.5, .5)),
        sheet_teal=((255, 255, 255), .95, 0, "sheet_teal", (.8, .8)),
        plaid_blue=((255, 255, 255), .95, 0, "plaid_blue", (.36, .36)),
        tent_gauze=((255, 255, 255), .95, 0, "tent_gauze", (1.9, .9)),
        mousepad=((255, 255, 255), .9, 0, "mousepad", (.6, .6)),
        notice=((255, 255, 255), .9, 0, "notice", (1, 1)),
        granite=((255, 255, 255), .6, 0, "granite", (.25, .25)),
        cardboard=((255, 255, 255), .9, 0, "cardboard", (.5, .5)),
        perforated=((255, 255, 255), .5, .3, "perforated", (.1, .1)),
        screen=((255, 255, 255), .3, 0, "screen", (1, 1)),
        foliage=((255, 255, 255), 1, 0, "foliage", (1, 1)),
        leaves=((255, 255, 255), 1, 0, "leaves", (1, 1)),
        tube_light=((255, 255, 255), .5, 0, None, None),
        glass=((205, 220, 220), .06, 0, None, None),
        frosted=((222, 224, 220), .6, 0, None, None),
        dark_glass=((26, 32, 38), .1, 0, None, None),
        water_bottle=((214, 226, 230), .1, 0, None, None),
        # 新照片里的东西
        bamboo=((255, 255, 255), .46, 0, "bamboo", (.128, .128)),
        mat_edge=((186, 160, 62), .8, 0, None, None),
        charcoal=((62, 63, 66), .97, 0, None, None),
        white_cloth=((226, 226, 224), .95, 0, None, None),
        cloth_black=((34, 35, 39), .95, 0, None, None),
        pants_grey=((110, 112, 103), .95, 0, None, None),
        olive=((94, 108, 58), .92, 0, None, None),
        umbrella=((118, 140, 164), .7, 0, None, None),
        quilt_film=((255, 255, 255), .34, 0, "quilt_film", (.62, .62)),
        umbrella_grip=((150, 182, 210), .36, 0, None, None),
        zip_teeth=((31, 32, 35), .45, .2, None, None),
        pu_soft=((22, 23, 29), .46, 0, None, None),
        leather_black=((30, 31, 36), .34, 0, None, None),
        webbing=((26, 27, 30), .8, 0, None, None),
        net_black=((50, 51, 55), .8, 0, None, None),
        chair_black=((30, 31, 33), .48, 0, None, None),
        bag_red=((186, 30, 48), .24, 0, None, None),
        bag_green=((140, 206, 40), .3, 0, None, None),
        wrap_blue=((30, 66, 178), .22, 0, None, None),
        mint_green=((150, 206, 160), .4, 0, None, None),
        carton_black=((24, 25, 28), .45, 0, None, None),
        film_clear=((232, 236, 238), .12, 0, None, None),
        # 点名重做的外卖碗、矿泉水
        bowl_guochao=((255, 255, 255), .38, 0, "bowl_guochao", (1, 1)),
        bowl_seam=((206, 44, 46), .4, 0, None, None),
        kraft=((214, 186, 146), .75, 0, None, None),
        soup=((172, 128, 70), .12, 0, None, None),
        noodle=((232, 206, 150), .4, 0, None, None),
        chili=((176, 48, 20), .1, 0, None, None),
        film_glint=((250, 251, 252), .10, 0, None, None),
        pet_clear=((196, 208, 216), .04, 0, None, None),
        pet_line=((226, 234, 240), .08, 0, None, None),
        label_back=((196, 210, 226), .5, 0, None, None),
        pet_dark=((52, 62, 72), .08, 0, None, None),
        water_top=((214, 226, 234), .02, 0, None, None),
        cap_blue=((44, 118, 206), .38, 0, None, None),
        bottle_deep=((22, 44, 176), .16, 0, None, None),
        cola=((44, 18, 12), .1, 0, None, None),
        suitcase_silver=((142, 146, 146), .30, .65, None, None),
        suitcase_plum=((64, 61, 72), .42, .1, None, None),
        eva_crackle=((255, 255, 255), .75, 0, "eva_crackle", (.055, .055)),
        check_pink=((255, 255, 255), .95, 0, "check_pink", (.12, .12)),
        check_yellow=((255, 255, 255), .95, 0, "check_yellow", (.12, .12)),
        floral_peach=((255, 255, 255), .95, 0, "floral_peach", (.50, .50)),
        box_black=((255, 255, 255), .45, 0, "box_black", (1, 1)),
        label_blue=((255, 255, 255), .4, 0, "label_blue", (1, 1)),
        deskmat=((255, 255, 255), .85, 0, "deskmat", (.6, .6)),
    )


# 细节：材质 -> (法线图, 平铺尺寸米, 强度)。没有写的用 n_smooth。
DETAIL = {}
for names, d in {
    "wall ceiling": ("n_plaster", .9, .5),
    "steel weld grey_leg white_frame cream_frame dark_grey": ("n_powder", .035, .22),
    "steel_tread": ("n_tread", .06, 1.0),
    "curtain canopy night navy grey_cloth duvet plaid_blue sheet_teal pillow_cream cushion_pink": ("n_weave", .035, .7),
    "stripes towel_blue fluff mat_pile": ("n_terry", .045, 1.9),
    "khaki": ("n_cloth", .14, .8),
    "plaid_blanket hoodie sweater shoe_knit shoe_mesh": ("n_knit", .035, .9),
    "jacket": ("n_cloth", .16, .8),
    "jacket_trim": ("n_rib", .04, .9),
    "bag_film": ("n_wrinkle", .12, .9),
    "tent_gauze": ("n_weave", .012, .5),
    "laminate door_wood light_wood planks": ("n_wood", .5, .5),
    "shoe_white shoe_black": ("n_leather", .05, .45),
    "chair_blue suitcase": ("n_powder", .05, .35),
    "cardboard carton_print": ("n_wood", .25, .4),
    "bamboo": ("n_bamboo", .064, .8),
    "eva_crackle": ("n_crackle", .055, 1.6),
    "net_black": ("n_net", .030, 1.0),
    "leather_black": ("n_leather", .045, .5),
    "quilt_film": ("n_wrinkle", .34, .55),
    "bag_red bag_green wrap_blue": ("n_crumple", .15, .9),
    "bottle_deep": ("n_crumple", .10, .6),
    "white_cloth check_pink check_yellow floral_peach umbrella deskmat webbing mat_edge": ("n_weave", .030, .7),
    "pack": ("n_weave", .014, .55),
    "cloth_black charcoal": ("n_weave", .020, .75),
    "olive pants_grey": ("n_twill", .030, .8),
    "suitcase_silver suitcase_plum chair_black": ("n_powder", .05, .3),
}.items():
    for n in names.split():
        DETAIL[n] = d
_d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCAN = {}                                  # 下载过、且没关掉的扫描贴图
for n, v in json.load(open(os.path.join(_d, "scan_textures.json"), encoding="utf-8")).items():
    if isinstance(v, dict) and v.get("enabled", True) and os.path.exists(os.path.join(_d, ".textures", n + ".png")):
        SCAN[n] = v
for n, (t_, s_, k_) in list(DETAIL.items()):
    if t_ in SCAN:
        DETAIL[n] = (t_, SCAN[t_]["size"], round(k_ * SCAN[t_]["strength"], 3))
SMUDGE = SCAN.get("smudge", {}).get("size", .8)
PLAIN = {"film_clear", "tube_light", "foliage", "leaves", "screen", "screen_game", "screen_laptop", "led_blue", "glass", "frosted", "dark_glass", "water_bottle", "water", "dust", "gasket", "mirror", "lid_glass", "cola", "film_glint", "pet_clear", "pet_line", "pet_dark", "water_top", "soup", "chili"}

EMIT = {"tube_light": 14.0, "screen": 1.6, "screen_game": 2.6, "screen_laptop": 2.2, "led_blue": 3.0, "foliage": .8, "leaves": .8}
ALPHA = {"glass": .07, "frosted": .97, "water_bottle": .18, "water": .07, "bag_film": .86, "film_clear": .21, "film_glint": .62, "pet_clear": .075, "pet_line": .46, "pet_dark": .36, "water_top": .22, "bottle_deep": .90, "bag_red": .76, "bag_green": .74}
MASK = {"perforated", "leaves"}
BLEND = {"dust"}


# 布料：几乎没有镜面高光，边缘有一层绒光
CLOTH = set("jacket jacket_trim pack khaki hoodie sweater duvet stripes towel_blue plaid_blanket plaid_blue sheet_teal curtain canopy night navy grey_cloth pillow_cream cushion_pink tent_gauze fluff mat_pile charcoal white_cloth cloth_black pants_grey olive umbrella webbing net_black check_pink check_yellow floral_peach deskmat mat_edge".split())


def build(D, tex_dir):
    from . import textures
    for k in textures.DETAIL:
        bpy.data.images.load(f"{tex_dir}/{k}.png", check_existing=True)
    for name, (c, rough, metal, tex, size) in table(D).items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        col = (*S(*c), 1)
        b.inputs["Base Color"].default_value = col
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if name in CLOTH:
            b.inputs["Specular IOR Level"].default_value = .10
            b.inputs["Sheen Weight"].default_value = .45
            b.inputs["Sheen Roughness"].default_value = .45
            b.inputs["Sheen Tint"].default_value = (*(min(1, v * .6 + .25) for v in col[:3]), 1)
        if name in SSS:
            b.inputs["Subsurface Weight"].default_value = SSS[name]
            b.inputs["Subsurface Scale"].default_value = .012
            b.inputs["Subsurface Radius"].default_value = (1, .8, .7)
        if name == "ceramic":
            b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .6, .04
        m.diffuse_color = col
        src = None
        if tex:
            src = nt.nodes.new("ShaderNodeTexImage")
            src.image = bpy.data.images.load(f"{tex_dir}/{tex}.png", check_existing=True)
            uvn = nt.nodes.new("ShaderNodeUVMap")
            uvn.uv_map = "UVMap"
            nt.links.new(uvn.outputs[0], src.inputs[0])
            nt.links.new(src.outputs["Color"], b.inputs["Base Color"])
            TEX[name] = size
        if name in EMIT:
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = EMIT[name]
            if name in ("tube_light", "foliage", "leaves", "led_blue"):      # 真正照明的是旁边的面光源，这些只负责“看起来亮”，不抢采样
                m.cycles.emission_sampling = "NONE"
            if src:
                nt.links.new(src.outputs["Color"], b.inputs["Emission Color"])
        if name in ALPHA:
            b.inputs["Alpha"].default_value = ALPHA[name]
            m.surface_render_method = "BLENDED"
        if name not in PLAIN:
            detail_nodes(nt, b, src, name, col, rough, size or (1, 1))
        if name in BLEND:
            m.surface_render_method = "BLENDED"
            nt.links.new(src.outputs["Alpha"], b.inputs["Alpha"])
        if name in MASK:
            nt.links.new(src.outputs["Alpha"], b.inputs["Alpha"])


# ---------- 旧化 ----------
# 分类 -> 旧化参数。
# macro 大块色差；dirt 缝隙里的脏；dust 朝上面的浮灰；edge 棱边磨损（颜色, 强度, 半径）；rv 粗糙度起伏；bump 低频不平
AGE = {
    "cloth": dict(macro=.13, dirt=.35, dust=.10, rv=.06, cavity=.55),
    "dark": dict(macro=.035, dirt=.18, dust=.05, rv=.05, cavity=.35),
    "steel": dict(macro=.07, dirt=.55, dust=.30, edge=((128, 126, 120), .8, .0030), rv=.30, bump=.05),
    "plastic": dict(macro=.05, dirt=.55, dust=.22, edge=((214, 214, 210), .45, .0030), rv=.26, bump=.03),
    "white": dict(macro=.05, dirt=.75, dust=.18, edge=((150, 142, 128), .5, .0025), rv=.24, bump=.03),
    "wood": dict(macro=.07, dirt=.55, dust=.16, edge=((132, 112, 90), .55, .0020), rv=.22, bump=.02),
    "wall": dict(macro=.075, dirt=.80, dust=.0, rv=.10, bump=.30, stain=.55),
    "ceiling": dict(macro=.035, dirt=.40, dust=.0, rv=.10, bump=.30, stain=.20),
    "tile": dict(macro=.05, dirt=.75, dust=.12, rv=.34, bump=.05, stain=.30),
    "metal": dict(macro=.04, dirt=.65, dust=.14, rv=.75),
    "ceramic": dict(macro=.03, dirt=.70, dust=.0, rv=.45, stain=.18),
    "paper": dict(macro=.08, dirt=.40, dust=.10, edge=((206, 190, 164), .5, .0015), rv=.08),
}
KIND = {}
for k_, names in {
    "steel": "steel steel_tread weld dark_grey rack_black perforated",
    "plastic": "chair_blue suitcase mint black rubber offwhite green bucket_blue red eva keycap_white keycap_blue keycap_orange keycap_dark sole shoe_white shoe_mesh shoe_air shoe_black led_case eva_crackle leather_black pu_soft chair_black mint_green suitcase_silver suitcase_plum umbrella_grip zip_teeth quilt_film bag_red bag_green film_clear wrap_blue bottle_deep cap_blue grey_leg fan_dusty fan_wire fan_hub",
    "white": "white white_frame cream_frame skirting edge_band",
    "wood": "laminate door_wood light_wood planks bamboo",
    "wall": "wall",
    "ceiling": "ceiling",
    "metal": "chrome alu bolt zipper gold",
    "ceramic": "ceramic",
    "tile": "floor floor_passage dado terrazzo white_tile tile_blue tile_yellow granite",
    "paper": "cardboard carton_print paper page book_red book_blue book_yellow book_white book_teal book_cream bag_dark brown notice label_red label_white label_blue bowl_guochao bowl_seam kraft noodle box_black carton_black",
}.items():
    for n_ in names.split():
        KIND[n_] = k_
KIND.update({n_: "cloth" for n_ in CLOTH})
KIND.update({n_: "dark" for n_ in "pu_soft pack cloth_black charcoal webbing net_black jacket jacket_trim deskmat leather_black chair_black zip_teeth quilt_film white_cloth umbrella bag_red bag_green film_clear".split()})      # 新东西、深色布：不要大块斑驳
SSS = {"chair_blue": .10, "mint": .10, "eva": .25, "green": .12, "bucket_blue": .06, "white": .05, "keycap_white": .08, "cushion_pink": .08, "pillow_cream": .08, "fluff": .15}
DUST = S(150, 142, 130)


def detail_nodes(nt, b, src, name, col, rough, size):
    """渲染用的节点。分两层：
    1. 平铺细节：法线、粗糙度、磨损贴图，网页端在 world.ts 里挂同样的图；
    2. 旧化：按世界坐标、缝隙、棱边算出来的脏、灰、掉漆，烘焙时乘进光照贴图（见 bake.py），网页不用再算。"""
    N, K = nt.nodes, nt.links
    d = bpy.data.images
    a = AGE[KIND.get(name, "plastic")]

    def node(kind, **kw):
        n = N.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math_(op, x, y=None, clamp=False):
        n = node("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((x, y)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                K.new(v, n.inputs[i])
        return n.outputs[0]

    def ramp(x, lo, hi):
        n = node("MapRange", interpolation_type="SMOOTHSTEP")
        K.new(x, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs["Result"]

    def mix(f, x, y, mode="MIX"):
        n = node("Mix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, f), (6, x), (7, y)):
            if isinstance(v, (int, float)) and i == 0:
                n.inputs[0].default_value = v
            elif isinstance(v, tuple):
                n.inputs[i].default_value = (*v[:3], 1)
            else:
                K.new(v, n.inputs[i])
        return n.outputs[2]

    geo = node("NewGeometry")
    pos = geo.outputs["Position"]

    def noise(scale, detail=3, rgh=.55, off=(0, 0, 0), squash=(1, 1, 1)):
        mp = node("Mapping")
        mp.inputs["Location"].default_value, mp.inputs["Scale"].default_value = off, squash
        K.new(pos, mp.inputs[0])
        n = node("TexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rgh
        K.new(mp.outputs[0], n.inputs["Vector"])
        return n.outputs[0]

    def tex(img, scale, data=True):
        uv = node("UVMap", uv_map="UVMap")
        mp = node("Mapping")
        mp.inputs["Scale"].default_value = (size[0] / scale, size[1] / scale, 1)
        t = node("TexImage")
        t.image = d[img + ".png"]
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        K.new(uv.outputs[0], mp.inputs[0])
        K.new(mp.outputs[0], t.inputs[0])
        return t

    # --- 平铺细节
    n_, s_, k_ = DETAIL.get(name, ("n_smooth", .2, .3))
    nmap = tex(n_, s_)
    nm = node("NormalMap", uv_map="UVMap")
    nm.inputs["Strength"].default_value = k_
    K.new(nmap.outputs[0], nm.inputs["Color"])
    base = src.outputs["Color"] if src else mix(1.0, col, tex("wear", .6, False).outputs[0], "MULTIPLY")
    cav = a.get("cavity", 0) * (SCAN[DETAIL[name][0]]["strength"] if name in DETAIL and DETAIL[name][0] in SCAN else 1)
    if cav:                    # 织纹凹处更暗，颜色才有线的感觉
        sep = node("SeparateColor")
        K.new(nmap.outputs[0], sep.inputs[0])
        c = math_("ADD", math_("MULTIPLY", ramp(sep.outputs["Blue"], .62, 1.0), cav), 1.08 - cav)
        base = mix(1.0, base, _grey(nt, c), "MULTIPLY")

    # --- 旧化
    big, mid, fine = noise(1.7), noise(9, 4, .6, (3, 7, 1)), noise(70, 3, .6, (9, 2, 5))
    m = math_("ADD", math_("MULTIPLY", math_("SUBTRACT", big, .5), a["macro"] * 2.6), 1)
    m = math_("ADD", m, math_("MULTIPLY", math_("SUBTRACT", mid, .5), a["macro"] * 1.3))
    aged = _grey(nt, m)
    ao = node("AmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = .10 if a is AGE["wall"] or a is AGE["tile"] else .022
    occ = math_("SUBTRACT", 1, ao.outputs["AO"])
    grime = math_("MULTIPLY", ramp(math_("ADD", occ, math_("MULTIPLY", math_("SUBTRACT", mid, .5), .55)), .22, .95), a["dirt"], True)
    if a.get("stain"):                     # 墙根的鞋印和水渍、地砖上走出来的灰
        sx = node("SeparateXYZ")
        K.new(pos, sx.inputs[0])
        low = math_("SUBTRACT", 1, ramp(sx.outputs["Z"], .02, .85)) if a is AGE["wall"] else 1.0
        blot = ramp(noise(3.1, 5, .66, (5, 1, 8), (1, 1, .55)), .52, .78)
        drip = ramp(noise(5.5, 4, .7, (2, 9, 4), (1, 1, .10)), .60, .86)
        st = math_("MULTIPLY", math_("MULTIPLY", blot, low), a["stain"])
        st = math_("ADD", st, math_("MULTIPLY", drip, a["stain"] * (.22 if a is AGE["wall"] else .35)), True)
        grime = math_("MAXIMUM", grime, math_("MULTIPLY", st, .55))
    aged = mix(math_("MULTIPLY", grime, .75), aged, mix(1.0, aged, (.52, .45, .36), "MULTIPLY"))
    full = mix(1.0, base, aged, "MULTIPLY")
    r = math_("MULTIPLY", rough, 1)
    if a.get("edge"):
        ec, ek, er = a["edge"]
        bv = node("Bevel", samples=4)
        bv.inputs["Radius"].default_value = er
        dot = node("VectorMath", operation="DOT_PRODUCT")
        K.new(bv.outputs[0], dot.inputs[0])
        K.new(geo.outputs["Normal"], dot.inputs[1])
        e = math_("SUBTRACT", 1, dot.outputs["Value"])
        chip = math_("MULTIPLY", ramp(e, .012, .10), ramp(math_("ADD", math_("MULTIPLY", mid, .6), math_("MULTIPLY", fine, .4)), .535, .60))
        chip = math_("MULTIPLY", chip, ek, True)
        full = mix(chip, full, S(*ec))
        r = math_("ADD", r, math_("MULTIPLY", chip, .12))
    if a["dust"]:                          # 朝上的面积灰，常摸的地方被蹭掉
        nz = node("SeparateXYZ")
        K.new(geo.outputs["Normal"], nz.inputs[0])
        du = math_("MULTIPLY", ramp(nz.outputs["Z"], .45, 1.0), ramp(math_("ADD", mid, math_("MULTIPLY", fine, .35)), .48, .95))
        du = math_("MULTIPLY", du, a["dust"], True)
        full = mix(du, full, DUST)
        r = math_("ADD", r, math_("MULTIPLY", du, .5))
    r = math_("ADD", r, math_("MULTIPLY", grime, .22))

    # 粗糙度：手印、擦痕、局部磨亮
    sm = node("SeparateColor")
    K.new(tex("smudge", SMUDGE).outputs[0], sm.inputs[0])
    q = math_("ADD", math_("MULTIPLY", math_("SUBTRACT", sm.outputs["Green"], .88), 1.9), math_("MULTIPLY", math_("SUBTRACT", mid, .5), 1.5))
    r = math_("ADD", r, math_("MULTIPLY", q, a["rv"] * max(rough, .22)))
    n = node("Clamp")
    K.new(r, n.inputs[0])
    n.inputs["Min"].default_value = .06
    K.new(n.outputs[0], b.inputs["Roughness"])

    nrm = nm.outputs[0]
    if a.get("bump"):                      # 腻子不平、喷漆橘皮
        bp = node("Bump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = a["bump"], .012
        K.new(math_("ADD", noise(6.5, 2), math_("MULTIPLY", noise(23, 2, .5, (4, 4, 4)), .25)), bp.inputs["Height"])
        K.new(nrm, bp.inputs["Normal"])
        nrm = bp.outputs[0]
    K.new(nrm, b.inputs["Normal"])
    K.new(full, b.inputs["Base Color"])

    # 烘焙用：旧化后的颜色 / 平铺颜色，存在一个没有接到输出的自发光节点上
    dv = node("Mix", data_type="RGBA", blend_type="DIVIDE")
    dv.inputs[0].default_value = 1
    K.new(full, dv.inputs[6])
    K.new(mix(1.0, base, (1, 1, 1), "MULTIPLY"), dv.inputs[7])
    em = node("Emission")
    em.name = "__age"
    K.new(dv.outputs[2], em.inputs[0])


def _grey(nt, v):
    n = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def details(D):
    """网页用的细节表：材质名 -> 法线图、相对 UV0 的重复次数、强度。"""
    out = {}
    for name, (c, rough, metal, tx, size) in table(D).items():
        if name in PLAIN:
            continue
        n_, s_, k_ = DETAIL.get(name, ("n_smooth", .2, .3))
        w, h = (size or (1, 1))[:2]
        out[name] = dict(n=n_, r=[round(w / s_, 3), round(h / s_, 3)], k=k_, s=[round(w / SMUDGE, 3), round(h / SMUDGE, 3)], flat=tx is None, w=[round(w / .6, 3), round(h / .6, 3)])
        if name in CLOTH:
            out[name]["cloth"] = True
    return out


def for_export(D):
    """导出给网页前，把材质还原成“底色 + 平铺贴图”的简单形式。旧化已经烘进光照贴图，细节贴图由网页自己挂。"""
    for name, (c, rough, metal, tex, size) in table(D).items():
        m = bpy.data.materials.get(name)
        if not m or not m.users:
            continue
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for s in b.inputs:
            if s.is_linked and not s.name.startswith("Emission") and s.name != "Alpha":
                nt.links.remove(s.links[0])
        for k, v in {"Sheen Weight": 0, "Coat Weight": 0, "Subsurface Weight": 0, "Specular IOR Level": .5, "Roughness": rough, "Metallic": metal}.items():
            b.inputs[k].default_value = v
        b.inputs["Base Color"].default_value = (*S(*c), 1)
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(b.outputs[0], out.inputs["Surface"])
        if tex:
            src = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and os.path.basename(n.image.filepath) == f"{tex}.png")
            nt.links.new(src.outputs["Color"], b.inputs["Base Color"])
