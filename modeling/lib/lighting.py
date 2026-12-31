"""烘焙和预览共用的灯光：日光灯开着 + 阳台方向的天光。"""
import bpy


def setup(L, day=1.0, tubes=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (.95, .975, 1.0, 1)
    bg.inputs["Strength"].default_value = 2.4 * day

    def area(name, loc, size, energy, rot=(0, 0, 0), color=(1, 1, 1)):
        d = bpy.data.lights.new(name, "AREA")
        d.shape, d.size, d.size_y = "RECTANGLE", size[0], size[1]
        d.energy, d.color = energy, color
        o = bpy.data.objects.new(name, d)
        o.location, o.rotation_euler = loc, rot
        sc.collection.objects.link(o)
        o.visible_camera = False
        return o

    H = L.H
    x = L.D["room"]["aisle_center_x"]
    n = L.D["lights"]["tube_length"]
    for i, y in enumerate(L.D["lights"]["tube_y"]):
        area(f"L_tube_{i}", (x, y, H - .075), (n, .05), 34 * tubes, color=(1, .975, .93))
        area(f"L_tube_up_{i}", (x, y, H - .066), (n, .05), 3 * tubes, (3.14159, 0, 0), (1, .975, .93))
    area("L_passage", ((L.pw + L.pc) / 2, L.py0 + 1.1, L.ph - .06), (.24, .24), 18 * tubes, color=(1, .992, .98))
    area("L_bath", ((L.bx0 + L.bx1) / 2 + .05, (L.py0 + L.py1) / 2, L.ph - .02), (.3, .3), 32 * tubes, color=(1, .985, .96))

    # 床帘里很暗，补一点偏蓝的柔光（相当于屏幕光在帘子里来回反射）
    area("L_bunk", ((L.fe + L.x1) / 2, L.b0 - 1.0, L.D["bunk_setup"]["canopy_top"] - .06), (.6, 1.5), 3.2, color=(.72, .82, 1))

    # 下铺：手机照片里暗部被提亮过，这里补一点天花板反射光
    for s, x in (("l", (L.x0 + L.fw) / 2), ("r", (L.fe + L.x1) / 2)):
        area(f"L_low_{s}", (x, L.b0 - 1.0, L.D["bed"]["upper_rail_bottom"] - .04), (.7, 1.7), 4.5, color=(1, .97, .93))
        area(f"L_desk_{s}", (x, L.b1 - 1.0, L.D["bed"]["upper_rail_bottom"] - .04), (.7, 1.7), 3.0, color=(1, .97, .93))


def hide_backdrop():
    """背景板只给眼睛看，不参与照明，否则会把阳台染绿。"""
    for o in bpy.data.objects:
        if o.name == "Backdrop_Trees":
            o.visible_diffuse = o.visible_glossy = o.visible_shadow = False


def cycles(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples = "CPU", samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .02
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.transmission_bounces = 6, 5, 2, 12, 2
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 3
    return sc
