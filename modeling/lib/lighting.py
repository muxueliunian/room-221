"""灯光、设备选择和两种氛围。
平时（day）：日光灯开着，阳台门和窗进天光，只有一片朝上的柔光代替地面的反光。
阳光（sun）：下午的太阳从阳台门斜照进来，关灯，空气里有薄薄的浮尘。照片里没有这种光，是另做的氛围。"""
import math
import os
import bpy

SUN = dict(azimuth=-5, elevation=20)      # 度。方位角 0 为正对阳台门，负数为从左侧照进来


def pick_device():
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


def setup(L, mood="day"):
    sc = bpy.context.scene
    sun = mood == "sun"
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
    bg.inputs["Strength"].default_value = 34.0 if sun else 2.6

    # 光门：告诉渲染器天光只从门窗进来，同样的采样数噪点少很多，不增加亮度
    d, wn = L.D["balcony_door"], L.D["windows"]
    for i, (x0, x1, z0, z1) in enumerate([(d["x0"], d["x1"], 0, d["transom_top"])] + [(wn[q]["x0"], wn[q]["x1"], *wn[r]) for q in ("left", "right") for r in ("lower", "upper")]):
        o = _area(f"Portal_{i}", ((x0 + x1) / 2, L.W + .03, (z0 + z1) / 2), (x1 - x0, z1 - z0), 1, (-math.pi / 2, 0, 0))
        o.data.cycles.is_portal = True

    x, H, n = L.D["room"]["aisle_center_x"], L.H, L.D["lights"]["tube_length"]
    k = 0.0 if sun else 1.0
    tube = bpy.data.materials.get("tube_light")
    if tube:
        b = next(q for q in tube.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Strength"].default_value = 14 * k
        b.inputs["Emission Color"].default_value = (1, .97, .90, 1)
    if k:
        # 灯管：细长的光源
        for i, y in enumerate(L.D["lights"]["tube_y"]):
            _area(f"L_tube_{i}", (x, y, H - .075), (n, .026), 34, color=(1, .965, .90))
            _area(f"L_tube_up_{i}", (x, y, H - .066), (n, .10), 20, (math.pi, 0, 0), (1, .965, .90))
        # 地面和桌面反上去的光：朝上的大片柔光，只照天花和上半截墙，再弹回下铺，天花不发灰、床底看得清
        _area("L_bounce", (x, L.y0 / 2, 1.75), (1.3, 4.3), 30, (math.pi, 0, 0), (1, .975, .94))
        _area("L_passage", ((L.pw + L.pc) / 2, L.py0 + 1.1, L.ph - .07), (.22, .22), 15, color=(1, .97, .92))
        _area("L_bath", ((L.bx0 + L.bx1) / 2 + .05, (L.py0 + L.py1) / 2, L.ph - .02), (.24, .24), 24, color=(1, .98, .94))
    else:
        a, el = math.radians(SUN["azimuth"]), math.radians(SUN["elevation"])
        d = bpy.data.lights.new("Sun", "SUN")
        d.energy, d.angle, d.color = 82, math.radians(.7), (1, .76, .50)
        o = bpy.data.objects.new("Sun", d)
        o.rotation_euler = (math.pi / 2 - el, 0, math.pi + a)
        sc.collection.objects.link(o)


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
