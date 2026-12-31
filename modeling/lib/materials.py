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
        jacket=((27, 28, 32), .72, 0, None, None),
        jacket_trim=((44, 46, 50), .5, .2, None, None),
        zipper=((70, 72, 76), .35, .7, None, None),
        hoodie=((132, 122, 94), .96, 0, None, None),
        sweater=((116, 44, 52), .96, 0, None, None),
        duvet=((48, 53, 76), .95, 0, None, None),
        pillow_cream=((226, 214, 190), .95, 0, None, None),
        cushion_pink=((224, 122, 150), .95, 0, None, None),
        bag_film=((238, 239, 240), .35, 0, None, None),
        shoe_white=((232, 231, 227), .5, 0, None, None),
        shoe_knit=((168, 164, 156), .95, 0, None, None),
        shoe_black=((36, 37, 40), .6, 0, None, None),
        sole=((222, 218, 206), .7, 0, None, None),
        lining=((196, 194, 188), .95, 0, None, None),
        lace=((236, 234, 228), .9, 0, None, None),
        eva=((222, 212, 188), .75, 0, None, None),
        fan_dusty=((255, 255, 255), .8, 0, "dusty", (.35, .35)),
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


# 细节：材质 -> (法线图, 平铺尺寸米, 强度)。没有写的用 n_smooth。
DETAIL = {}
for names, d in {
    "wall ceiling": ("n_plaster", .9, .5),
    "steel steel_plate weld grey_leg white_frame cream_frame dark_grey": ("n_powder", .10, .5),
    "steel_tread": ("n_tread", .06, 1.0),
    "curtain canopy night navy grey_cloth duvet plaid_blue sheet_teal pillow_cream cushion_pink cream_cloth khaki": ("n_weave", .035, .7),
    "stripes towel_blue fluff mat_pile": ("n_terry", .05, 1.2),
    "plaid_blanket hoodie sweater shoe_knit": ("n_knit", .035, .9),
    "jacket": ("n_wrinkle", .22, .55),
    "bag_film": ("n_wrinkle", .12, .9),
    "tent_gauze": ("n_weave", .012, .5),
    "laminate door_wood light_wood planks": ("n_wood", .5, .5),
    "shoe_white shoe_black": ("n_leather", .05, .45),
    "chair_blue suitcase": ("n_powder", .05, .35),
    "cardboard carton_print": ("n_wood", .25, .4),
}.items():
    for n in names.split():
        DETAIL[n] = d
PLAIN = {"tube_light", "foliage", "screen", "screen_game", "screen_laptop", "led_blue", "glass", "frosted", "dark_glass", "water_bottle", "water", "dust", "chrome", "gasket", "mirror", "lid_glass", "ceramic"}

EMIT = {"tube_light": 14.0, "screen": 1.6, "screen_game": 2.6, "screen_laptop": 2.2, "led_blue": 3.0, "kb_game": .5, "foliage": 1.0}
ALPHA = {"glass": .16, "frosted": .8, "water_bottle": .34, "water": .22, "bag_film": .86}
MASK = {"perforated"}
BLEND = {"dust"}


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


def detail_nodes(nt, b, src, name, col, rough, size):
    """给渲染用的节点；网页端在 world.ts 里按 manifest.details 挂同样的贴图。"""
    d = bpy.data.images

    def tex(img, scale, data=True):
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (size[0] / scale, size[1] / scale, 1)
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = d[img + ".png"]
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(uv.outputs[0], mp.inputs[0])
        nt.links.new(mp.outputs[0], t.inputs[0])
        return t

    n_, s_, k_ = DETAIL.get(name, ("n_smooth", .2, .3))
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nm.inputs["Strength"].default_value = k_
    nt.links.new(tex(n_, s_).outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("smudge", .8).outputs[0], sep.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = rough
    nt.links.new(sep.outputs["Green"], mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs["Roughness"])
    if src is None:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value = 1
        mx.inputs[6].default_value = col
        nt.links.new(tex("wear", .6, False).outputs[0], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])


def details(D):
    """网页用的细节表：材质名 -> 法线图、相对 UV0 的重复次数、强度。"""
    out = {}
    for name, (c, rough, metal, tx, size) in table(D).items():
        if name in PLAIN:
            continue
        n_, s_, k_ = DETAIL.get(name, ("n_smooth", .2, .3))
        w, h = (size or (1, 1))[:2]
        out[name] = dict(n=n_, r=[round(w / s_, 3), round(h / s_, 3)], k=k_, s=[round(w / .8, 3), round(h / .8, 3)], flat=tx is None, w=[round(w / .6, 3), round(h / .6, 3)])
    return out
