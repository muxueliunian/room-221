"""材质表。tex 的尺寸单位是米（宽, 高, 偏移x, 偏移y）。"""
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
        steel_plate=((92, 98, 104), .5, .3, None, None),
        chrome=((196, 198, 200), .22, .9, None, None),
        alu=((186, 188, 190), .35, .6, None, None),
        grey_leg=((150, 148, 146), .5, .2, None, None),
        mint=((190, 222, 224), .45, 0, None, None),
        comb_yellow=((238, 178, 44), .5, 0, None, None),
        bristle_grey=((70, 72, 76), .9, 0, None, None),
        canopy=((34, 36, 44), .95, 0, None, None),
        night=((255, 255, 255), .9, 0, "night", (1.63, 1.0)),
        carbon=((255, 255, 255), .35, .1, "carbon", (.16, .16)),
        kb_game=((255, 255, 255), .5, 0, "kb_game", (1, 1)),
        screen_game=((255, 255, 255), .3, 0, "screen_game", (1, 1)),
        screen_laptop=((255, 255, 255), .3, 0, "screen_laptop", (1, 1)),
        led_blue=((96, 170, 255), .5, 0, None, None),
        black=((26, 27, 29), .5, 0, None, None),
        black_cloth=((30, 31, 35), .95, 0, None, None),
        dark_grey=((66, 68, 72), .7, 0, None, None),
        grey_cloth=((92, 94, 98), .95, 0, None, None),
        suitcase=((70, 74, 80), .45, .1, None, None),
        navy=((44, 48, 68), .9, 0, None, None),
        white=((236, 236, 234), .45, 0, None, None),
        offwhite=((226, 222, 210), .6, 0, None, None),
        paper=((240, 240, 236), .9, 0, None, None),
        shoe_grey=((172, 168, 160), .9, 0, None, None),
        chair_blue=((120, 172, 214), .42, 0, None, None),
        curtain=((84, 122, 156), .95, 0, None, None),
        pink=((222, 118, 146), .9, 0, None, None),
        cream_cloth=((228, 216, 186), .95, 0, None, None),
        khaki=((134, 124, 96), .95, 0, None, None),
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
        maroon=((120, 44, 52), .95, 0, None, None),
        book_blue=((90, 130, 186), .6, 0, None, None),
        book_yellow=((222, 190, 104), .6, 0, None, None),
        laminate=((255, 255, 255), .5, 0, "laminate", (1, 1)),
        door_wood=((255, 255, 255), .5, 0, "door_wood", (1, 1)),
        planks=((255, 255, 255), .85, 0, "planks", (1, .45)),
        light_wood=((255, 255, 255), .55, 0, "light_wood", (.6, .6)),
        stripes=((255, 255, 255), .98, 0, "stripes", (.3, .6)),
        plaid_blanket=((255, 255, 255), .98, 0, "plaid_blanket", (.5, .5)),
        sheet_teal=((255, 255, 255), .95, 0, "sheet_teal", (.8, .8)),
        plaid_blue=((255, 255, 255), .95, 0, "plaid_blue", (.7, .7)),
        tent_gauze=((255, 255, 255), .95, 0, "tent_gauze", (1.9, .9)),
        mousepad=((255, 255, 255), .9, 0, "mousepad", (.6, .6)),
        kb_blue=((255, 255, 255), .55, 0, "kb_blue", (1, 1)),
        kb_orange=((255, 255, 255), .55, 0, "kb_orange", (1, 1)),
        kb_dark=((255, 255, 255), .55, 0, "kb_dark", (1, 1)),
        notice=((255, 255, 255), .9, 0, "notice", (1, 1)),
        granite=((255, 255, 255), .6, 0, "granite", (.25, .25)),
        cardboard=((255, 255, 255), .9, 0, "cardboard", (.5, .5)),
        mop=((255, 255, 255), 1, 0, "mop", (.12, .12)),
        perforated=((255, 255, 255), .5, .3, "perforated", (.1, .1)),
        fan_grille=((255, 255, 255), .5, .2, "fan_grille", (1, 1)),
        screen=((255, 255, 255), .3, 0, "screen", (1, 1)),
        foliage=((255, 255, 255), 1, 0, "foliage", (1, 1)),
        tube_light=((255, 255, 255), .5, 0, None, None),
        glass=((205, 220, 220), .06, 0, None, None),
        frosted=((222, 224, 220), .6, 0, None, None),
        dark_glass=((26, 32, 38), .1, 0, None, None),
        water_bottle=((214, 226, 230), .1, 0, None, None),
    )


EMIT = {"tube_light": 14.0, "screen": 1.6, "screen_game": 2.6, "screen_laptop": 2.2, "led_blue": 3.0, "kb_game": .5, "foliage": 1.0}
ALPHA = {"glass": .16, "frosted": .8, "water_bottle": .38}
MASK = {"perforated", "fan_grille"}


def build(D, tex_dir):
    for name, (c, rough, metal, tex, size) in table(D).items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        col = (*S(*c), 1)
        b.inputs["Base Color"].default_value = col
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        m.diffuse_color = col
        src = None
        if tex:
            src = nt.nodes.new("ShaderNodeTexImage")
            src.image = bpy.data.images.load(f"{tex_dir}/{tex}.png", check_existing=True)
            nt.links.new(src.outputs["Color"], b.inputs["Base Color"])
            TEX[name] = size
        if name in EMIT:
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = EMIT[name]
            if src:
                nt.links.new(src.outputs["Color"], b.inputs["Emission Color"])
        if name in ALPHA:
            b.inputs["Alpha"].default_value = ALPHA[name]
            m.surface_render_method = "BLENDED"
        if name in MASK:
            nt.links.new(src.outputs["Alpha"], b.inputs["Alpha"])
