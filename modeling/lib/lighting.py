"""灯光、设备选择、分层。
出静态图时有两种氛围。平时（day）：日光灯开着，阳台门和窗进天光。
阳光（sun）：下午的太阳从阳台门斜照进来，关灯，空气里有薄薄的浮尘。照片里没有这种光，是另做的氛围。"""
import math
import os
import bpy

SUN = dict(azimuth=-5, elevation=20)      # 度。方位角 0 为正对阳台门，负数为从左侧照进来


_device = None


def pick_device():
    global _device
    _device = _device or _pick()
    return _device


def _pick():
    """OptiX > CUDA > HIP > oneAPI > Metal > CPU。环境变量 ROOM221_DEVICE=CPU 可以强制用处理器。"""
    want = os.environ.get("ROOM221_DEVICE", "").upper()
    if want != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ([want] if want else ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"]):
            try:
                prefs.compute_device_type = kind
                prefs.refresh_devices()
            except (TypeError, ValueError, AttributeError):
                continue
            hit = [d for d in prefs.devices if d.type == kind]
            if hit:
                for d in prefs.devices:
                    d.use = d.type == kind
                print(f"渲染设备：{kind}，{'、'.join(d.name for d in hit)}", flush=True)
                return "GPU"
    print("渲染设备：CPU（没有找到可用的显卡，或已指定 CPU）", flush=True)
    return "CPU"


def _area(name, loc, size, energy, rot=(0, 0, 0), color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.shape, d.size, d.size_y = "RECTANGLE", size[0], size[1]
    d.energy, d.color = energy, color
    o = bpy.data.objects.new(name, d)
    o.location, o.rotation_euler = loc, rot
    bpy.context.scene.collection.objects.link(o)
    o.visible_camera = False
    return o


RIG = {}                                  # 层名 -> 灯
GLOW = {"screen": 1.6, "screen_game": 2.6, "screen_laptop": 2.2, "led_blue": 3.0}
# 试烘时比这还暗就当照不到
# 反弹光的亮度上限：压噪点用。太阳光斑本身很亮，上限低了屋里会暗得不真实
CLAMP = dict(sun=40, sky=12)
FAINT = dict(sky=.004, sun=.01, tube1=.002, tube2=.002, passage=.002, bath=.002, screens=.0006)


def setup(L, mood="day"):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    # 天空：上亮下暗，下半截是树和地面反上来的一点绿灰色
    tc, sep, rp = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB"))
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = .0, (.16, .19, .13, 1)
    e[1].position, e[1].color = .45, (.80, .90, 1.0, 1)
    m = e.new(.10)
    m.color = (.42, .48, .38, 1)
    nt.links.new(rp.outputs[0], bg.inputs["Color"])

    # 光门：告诉渲染器天光只从门窗进来，同样的采样数噪点少很多，不增加亮度
    RIG.clear()
    RIG["sky"] = []
    d, wn = L.D["balcony_door"], L.D["windows"]
    for i, (x0, x1, z0, z1) in enumerate([(d["x0"], d["x1"], 0, d["transom_top"])] + [(wn[q]["x0"], wn[q]["x1"], *wn[r]) for q in ("left", "right") for r in ("lower", "upper")]):
        o = _area(f"Portal_{i}", ((x0 + x1) / 2, L.W + .03, (z0 + z1) / 2), (x1 - x0, z1 - z0), 1, (-math.pi / 2, 0, 0))
        o.data.cycles.is_portal = True
        RIG["sky"].append(o)
    o = _area("Portal_Balcony", ((L.x0 + L.x1) / 2, L.bal + .02, 1.75), (L.x1 - L.x0, 1.5), 1, (-math.pi / 2, 0, 0))
    o.data.cycles.is_portal = True
    RIG["sky"].append(o)

    x, H, n = L.D["room"]["aisle_center_x"], L.H, L.D["lights"]["tube_length"]
    # 灯管：细长的光源，朝下一条、朝上从灯架反出来一条
    for i, y in enumerate(L.D["lights"]["tube_y"]):
        RIG[f"tube{i + 1}"] = [_area(f"L_tube_{i}", (x, y, H - .075), (n, .026), 44, color=(1, .965, .90)),
                               _area(f"L_tube_up_{i}", (x, y, H - .066), (n, .10), 24, (math.pi, 0, 0), (1, .965, .90))]
    RIG["passage"] = [_area("L_passage", ((L.pw + L.pc) / 2, L.py0 + 1.1, L.ph - .07), (.22, .22), 15, color=(1, .97, .92))]
    RIG["bath"] = [_area("L_bath", ((L.bx0 + L.bx1) / 2 + .05, (L.py0 + L.py1) / 2, L.ph - .07), (.22, .22), 18, color=(1, .98, .94))]
    a, el = math.radians(SUN["azimuth"]), math.radians(SUN["elevation"])
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy, d.angle, d.color = 40, math.radians(.9), (1, .80, .56)
    o = bpy.data.objects.new("Sun", d)
    o.rotation_euler = (math.pi / 2 - el, 0, math.pi + a)
    sc.collection.objects.link(o)
    RIG["sun"] = [o]
    RIG["screens"] = []
    tube = bpy.data.materials.get("tube_light")
    if tube:
        b = next(q for q in tube.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value = (1, .97, .90, 1)
    if mood == "sun":
        turn_on({"sky", "sun"}, 34.0)
        o.data.energy, o.data.color = 82, (1, .76, .50)
    else:
        turn_on({"sky", "tube1", "tube2", "passage", "bath", "screens"})


def turn_on(names, sky=2.6):
    """只开这几组灯，别的全关"""
    for k, obs in RIG.items():
        for o in obs:
            o.hide_render = k not in names
    w = bpy.context.scene.world
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = sky if "sky" in names else 0
    on = {"tube_light": 14 if names & {"tube1", "tube2"} else 0}
    for m, v in {**GLOW, **on}.items():
        q = bpy.data.materials.get(m)
        if q:
            b = next(n for n in q.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Emission Strength"].default_value = v if m == "tube_light" or "screens" in names else 0


def layer(name):
    """烘焙用：只留一层光。white 是均匀的白光，用来记录物件自己的遮挡"""
    bpy.context.scene.cycles.sample_clamp_indirect = CLAMP.get(name, 6)
    bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND")
    ramp = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "VALTORGB")
    nt = bpy.context.scene.world.node_tree
    for k in list(bg.inputs["Color"].links):
        nt.links.remove(k)
    if name == "white":
        turn_on(set())
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (1, 1, 1, 1), 1
        return
    nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    turn_on({name})
    tube = bpy.data.materials.get("tube_light")       # 灯管本身看着亮就行，照明由面光源负责，不重复算
    next(n for n in tube.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0


def haze(L, density=.010):
    """主房间里的薄雾，让光束看得见。只在阳光氛围的静态图里用。"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = "Haze"
    lo, hi = (L.x0 + .01, L.y0 + .01, .005), (L.x1 - .01, L.bal + .02, L.H - .01)
    o.location = [(p + q) / 2 for p, q in zip(lo, hi)]
    o.scale = [q - p for p, q in zip(lo, hi)]
    m = bpy.data.materials.new("haze")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, vs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value, vs.inputs["Anisotropy"].default_value = density, .55
    vs.inputs["Color"].default_value = (1, .97, .92, 1)
    nt.links.new(vs.outputs[0], out.inputs["Volume"])
    o.data.materials.append(m)
    c = bpy.context.scene.cycles
    c.volume_bounces = 0
    c.sample_clamp_indirect = 24            # 太阳光斑反弹到上铺和天花的光不能被削掉
    bpy.context.scene.world.cycles_visibility.scatter = False     # 只有太阳光打出光束，天光不参与，噪点少很多
    return o


def hide_backdrop():
    """背景板只给眼睛看，不参与照明，否则会把阳台染绿。"""
    for o in bpy.data.objects:
        if o.name.startswith("Backdrop_"):
            o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_volume_scatter = False


def look(exposure=0.0, contrast="AgX - Medium High Contrast"):
    """AgX 色调：亮部慢慢发白，不会一块死白，颜色也不那么艳。"""
    v = bpy.context.scene.view_settings
    v.view_transform = "AgX"
    try:
        v.look = contrast
    except TypeError:
        pass
    v.exposure = exposure


def cycles(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples = pick_device(), samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .02
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.transmission_bounces = 12, 6, 4, 20, 10
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    return sc
