"""Episode 01 3D shots (Blender 4.2 as a Python module, Cycles CPU).

    .venv/bin/python episodes/ep01-earth-stops-spinning/scenes_blender.py build
    .venv/bin/python episodes/ep01-earth-stops-spinning/scenes_blender.py render SHOT [--frames 1 40] [--scale 100]

World axes: +X = east, +Y = north, +Z = up.  Shots (one Blender scene each):
  city_fly     – camera glides east down an equatorial boulevard (original procedural city, empty of people)
  street_stop  – street level, looking north (east = screen right); loose objects slide east after the stop
  toy_car      – tabletop: toy car brakes, wooden block slides forward into a foam bumper (+ slow-motion replay)
Frame counts and event times come from build/timeline.json (written by compose.py plan).
"""
import json, math, os, random, sys
import bpy
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
BLEND = os.path.join(BUILD, "ep01_shots.blend")
FPS = 30
RES = (720, 1280)


def tl():
    return json.load(open(os.path.join(BUILD, "timeline.json")))


# ----------------------------------------------------------------------------- helpers
def mat(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def facade_mat(name, wall, glass, floor_h=3.4, mull=2.2):
    """Wall colour with a grid of glass windows from world-space position (works on every face)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    def modlt(inp, period, frac):
        md = N.new("ShaderNodeMath"); md.operation = "FLOORED_MODULO"; md.inputs[1].default_value = period
        L.new(inp, md.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = period * frac
        L.new(md.outputs[0], lt.inputs[0]); return lt.outputs[0]
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    L.new(sep.outputs[0], add.inputs[0]); L.new(sep.outputs[1], add.inputs[1])
    zoff = N.new("ShaderNodeMath"); zoff.operation = "SUBTRACT"; zoff.inputs[1].default_value = 1.2
    L.new(sep.outputs[2], zoff.inputs[0])
    band = modlt(zoff.outputs[0], floor_h, 0.62)
    col = modlt(add.outputs[0], mull, 0.78)
    win = N.new("ShaderNodeMath"); win.operation = "MULTIPLY"
    L.new(band, win.inputs[0]); L.new(col, win.inputs[1])
    # above ground floor only
    gf = N.new("ShaderNodeMath"); gf.operation = "GREATER_THAN"; gf.inputs[1].default_value = 3.0
    L.new(sep.outputs[2], gf.inputs[0])
    w2 = N.new("ShaderNodeMath"); w2.operation = "MULTIPLY"
    L.new(win.outputs[0], w2.inputs[0]); L.new(gf.outputs[0], w2.inputs[1])
    # some window variation
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.35
    L.new(tc.outputs["Object"], noise.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c * 0.55 for c in glass], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * 1.25) for c in glass], 1)
    L.new(noise.outputs["Fac"], ramp.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*wall, 1)
    L.new(w2.outputs[0], mix.inputs[0]); L.new(ramp.outputs[0], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    rmix = N.new("ShaderNodeMapRange"); rmix.inputs[3].default_value = 0.75; rmix.inputs[4].default_value = 0.12
    L.new(w2.outputs[0], rmix.inputs[0]); L.new(rmix.outputs[0], b.inputs["Roughness"])
    return m


def pavers_mat():
    m = bpy.data.materials.new("pavers"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (0.62, 0.56, 0.48, 1); br.inputs["Color2"].default_value = (0.52, 0.47, 0.41, 1)
    br.inputs["Mortar"].default_value = (0.3, 0.28, 0.26, 1); br.inputs["Scale"].default_value = 1.4
    br.inputs["Mortar Size"].default_value = 0.012
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def box(name, loc, size, material, bevel=0.0, coll=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    if bevel:
        md = o.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = 3
        bpy.ops.object.shade_smooth()
    if coll:
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
    return o


def link_to(o, coll):
    for c in o.users_collection: c.objects.unlink(o)
    coll.objects.link(o)


def sky(scene, elev_deg, rot_deg, strength=0.9):
    w = bpy.data.worlds.new(scene.name + "_sky"); w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "NISHITA"
    s.sun_elevation = math.radians(elev_deg); s.sun_rotation = math.radians(rot_deg)
    s.altitude = 50; s.air_density = 1.4; s.dust_density = 1.2; s.sun_size = math.radians(1.2)
    nt.links.new(s.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    scene.world = w
    return w


def sun(coll, elev_deg, rot_deg, energy=4.0, color=(1.0, 0.9, 0.78)):
    d = bpy.data.lights.new("sun", "SUN"); d.energy = energy; d.color = color; d.angle = math.radians(1.5)
    o = bpy.data.objects.new("sun", d); coll.objects.link(o)
    # Nishita: rotation 0 = sun toward -Y; Blender sun points along its -Z
    az = math.radians(rot_deg); el = math.radians(elev_deg)
    dir_to_sun = Vector((math.sin(az), -math.cos(az), 0)) * math.cos(el) + Vector((0, 0, math.sin(el)))
    o.rotation_euler = dir_to_sun.to_track_quat("Z", "Y").to_euler()
    return o


def new_scene(name, frames):
    sc = bpy.data.scenes.new(name)
    sc.render.engine = "BLENDER_EEVEE_NEXT"   # software GL in the container: ~5 s/frame at 720x1280
    sc.eevee.taa_render_samples = 8
    sc.eevee.use_shadows = True
    sc.eevee.shadow_ray_count = 1
    sc.cycles.device = "CPU"
    sc.cycles.samples = 14
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 4
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, frames
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    sc.view_settings.exposure = -0.55
    return sc


def key_obj(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert("scale", frame=f)


def linear_fcurves(o):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"


def ease(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)


# ----------------------------------------------------------------------------- city
def palm(coll, loc, h=8.0, lean=(0, 0), seed=0, mats=None):
    rnd = random.Random(seed)
    root = bpy.data.objects.new(f"palm_{seed}", None); coll.objects.link(root); root.location = loc
    root.rotation_euler = (lean[0], lean[1], rnd.uniform(0, 6.28))
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.32, radius2=0.2, depth=h, location=(0, 0, h / 2))
    t = bpy.context.object; t.data.materials.append(mats["trunk"]); link_to(t, coll); t.parent = root
    bpy.ops.object.shade_smooth()
    for i in range(9):
        a = i / 9 * 6.283 + rnd.uniform(-0.2, 0.2)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=1, location=(0, 0, 0))
        f = bpy.context.object; f.scale = (2.6, 0.42, 0.06)
        bpy.ops.object.transform_apply(scale=True)
        f.data.materials.append(mats["frond"]); bpy.ops.object.shade_smooth()
        f.location = (math.cos(a) * 2.2, math.sin(a) * 2.2, h - 0.4 - rnd.uniform(0, 0.4))
        f.rotation_euler = (0, math.radians(rnd.uniform(18, 34)), a)
        link_to(f, coll); f.parent = root
    return root


def traffic_light(coll, loc, sd, mats):
    if "signal_dark" not in mats:
        mats["signal_dark"] = mat("signal_dark", (0.05, 0.05, 0.05), 0.5)
        mats["sig_r"] = mat("sig_r", (1, 0.1, 0.05), 0.4, emit=(1, 0.1, 0.05), emit_strength=6)
        mats["sig_y"] = mat("sig_y", (0.3, 0.25, 0.05), 0.4)
        mats["sig_g"] = mat("sig_g", (0.05, 0.3, 0.1), 0.4)
    x, y, z = loc
    box("sigpole", (x, y, z + 2.6), (0.16, 0.16, 5.2), mats["signal_dark"], coll=coll)
    box("sigarm", (x, y - sd * 2.4, z + 5.1), (0.12, 4.8, 0.12), mats["signal_dark"], coll=coll)
    hy = y - sd * 4.4
    box("sighead", (x, hy, z + 4.4), (0.45, 0.4, 1.3), mats["signal_dark"], 0.05, coll)
    for k, mm in enumerate(("sig_r", "sig_y", "sig_g")):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(x - 0.24, hy, z + 4.8 - 0.4 * k), segments=12, ring_count=8)
        o = bpy.context.object; o.data.materials.append(mats[mm]); link_to(o, coll)


def build_city(coll, seed=7, x_range=(-140, 520), near_detail=True, clear=None):
    rnd = random.Random(seed)
    mats = {
        "asphalt": mat("asphalt", (0.045, 0.047, 0.052), 0.85),
        "walk": pavers_mat(),
        "grass": mat("grass", (0.11, 0.25, 0.07), 0.9),
        "line": mat("paint", (0.9, 0.9, 0.85), 0.6),
        "yellow": mat("equator_paint", (0.95, 0.62, 0.05), 0.5, emit=(0.95, 0.62, 0.05), emit_strength=0.4),
        "trunk": mat("trunk", (0.33, 0.24, 0.16), 0.9),
        "frond": mat("frond", (0.09, 0.32, 0.08), 0.6),
        "ground": mat("ground", (0.25, 0.27, 0.2), 0.95),
        "roof": mat("roof", (0.35, 0.36, 0.37), 0.8),
    }
    warm = [facade_mat("fac_terracotta", (0.72, 0.36, 0.2), (0.05, 0.08, 0.1), 3.4, 2.6),
            facade_mat("fac_ochre", (0.86, 0.62, 0.18), (0.05, 0.08, 0.1), 3.4, 2.4),
            facade_mat("fac_salmon", (0.85, 0.5, 0.36), (0.05, 0.09, 0.12), 3.2, 2.5),
            facade_mat("fac_cream", (0.86, 0.8, 0.66), (0.05, 0.1, 0.14), 3.3, 2.3)]
    glass = [facade_mat("fac_glass", (0.25, 0.33, 0.38), (0.06, 0.2, 0.3), 3.6, 1.5),
             facade_mat("fac_teal", (0.2, 0.38, 0.42), (0.05, 0.16, 0.24), 3.2, 1.6),
             facade_mat("fac_slate", (0.3, 0.34, 0.4), (0.07, 0.18, 0.28), 3.8, 1.7)]
    x0, x1 = x_range
    xl = x1 - x0
    box("ground", ((x0 + x1) / 2, 0, -0.06), (xl + 1200, 1400, 0.1), mats["ground"], coll=coll)
    box("road", ((x0 + x1) / 2, 0, 0.0), (xl + 400, 16, 0.04), mats["asphalt"], coll=coll)
    box("median", ((x0 + x1) / 2, 0, 0.08), (xl + 400, 2.4, 0.16), mats["grass"], coll=coll)
    for s in (-1, 1):
        box(f"walk{s}", ((x0 + x1) / 2, s * 11, 0.08), (xl + 400, 6, 0.16), mats["walk"], coll=coll)
        # lane dashes
        for x in range(int(x0) - 100, int(x1) + 100, 9):
            box(f"dash{s}_{x}", (x, s * 4.2, 0.03), (3.2, 0.18, 0.02), mats["line"], coll=coll)
    # equator line across the boulevard, with "0°" painted on each carriageway
    eqx = 118
    box("equator_line", (eqx, 0, 0.035), (1.1, 60, 0.03), mats["yellow"], coll=coll)
    for s in (-1, 1):
        bpy.ops.object.text_add(location=(eqx - 3.2 if s < 0 else eqx + 3.2, s * 4.2, 0.05))
        t = bpy.context.object; t.data.body = "0°"; t.data.size = 4.2; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
        t.rotation_euler = (0, 0, math.radians(90 if s < 0 else -90)); t.data.extrude = 0.01
        t.data.materials.append(mats["yellow"]); link_to(t, coll)
    # equator monument: globe sculpture on the south sidewalk
    bpy.ops.mesh.primitive_cylinder_add(radius=1.4, depth=2.4, location=(eqx, -15.5, 1.2))
    ped = bpy.context.object; ped.data.materials.append(mats["walk"]); link_to(ped, coll)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, location=(eqx, -15.5, 4.7), segments=48, ring_count=24)
    g = bpy.context.object; g.data.materials.append(mat("bronze_globe", (0.55, 0.36, 0.16), 0.35, 1.0)); bpy.ops.object.shade_smooth(); link_to(g, coll)
    bpy.ops.mesh.primitive_torus_add(major_radius=2.35, minor_radius=0.09, location=(eqx, -15.5, 4.7))
    ring = bpy.context.object; ring.data.materials.append(mats["yellow"]); link_to(ring, coll)
    # cross streets (gaps in the blocks) with zebra crossings and traffic signals
    cross = [x for x in (-70, 30, 118, 210, 305, 400, 495) if x0 - 20 < x < x1 + 20]
    for cx in cross:
        box(f"xstreet_{cx}", (cx, 0, 0.005), (16, 400, 0.04), mats["asphalt"], coll=coll)
        for k in range(-7, 8):   # zebra across the boulevard, both sides of the junction
            for side in (-1, 1):
                box(f"zebra_{cx}_{k}_{side}", (cx + side * 11, k * 1.0, 0.04), (3.4, 0.5, 0.02), mats["line"], coll=coll)
        for sx in (-1, 1):
            for sy in (-1, 1):
                traffic_light(coll, (cx + sx * 9.5, sy * 8.6, 0.16), sy, mats)
    def in_cross(xa, xb):
        return any(xa < c + 9 and xb > c - 9 for c in cross)
    # buildings: warm low-rise blocks on the boulevard, glass towers behind
    awn_cols = [mat(f"awning{i}", c, 0.7) for i, c in enumerate(((0.1, 0.45, 0.35), (0.85, 0.75, 0.2), (0.75, 0.15, 0.12), (0.1, 0.3, 0.6)))]
    for sd in (-1, 1):
        for row in range(3):
            x = x0 + rnd.uniform(0, 10)
            while x < x1:
                w = rnd.uniform(26, 48) if row == 0 else rnd.uniform(16, 30)
                if in_cross(x, x + w):
                    x += 6; continue
                d = rnd.uniform(14, 22)
                y = sd * (14 + row * 28 + d / 2 + (0 if row == 0 else rnd.uniform(0, 6)))
                if row == 0:
                    h = rnd.uniform(13, 26); m = rnd.choice(warm)
                else:
                    core = 1 - abs((x - 200) / 420)
                    h = rnd.uniform(35, 70) + max(0, core) * rnd.choice([0, 30, 60, 90]) * (0.7 + row * 0.4); m = rnd.choice(glass)
                box(f"bld_{sd}_{row}_{int(x)}", (x + w / 2, y, h / 2), (w, d, h), m, coll=coll)
                box(f"roof_{sd}_{row}_{int(x)}", (x + w / 2, y, h + 0.5), (w * 0.35, d * 0.4, 1.0), mats["roof"], coll=coll)
                if row == 0:  # shop awnings along the ground floor
                    ax = x + 2
                    while ax < x + w - 5 and not (clear and sd < 0 and clear[0] - 6 < ax < clear[1]):
                        aw = rnd.uniform(4, 7)
                        a = box(f"awn_{sd}_{int(ax)}", (ax + aw / 2, sd * (14 - 0.9), 3.6), (aw, 1.8, 0.15), rnd.choice(awn_cols), coll=coll)
                        a.rotation_euler = (math.radians(-12 * sd), 0, 0)
                        ax += aw + rnd.uniform(1.0, 3.0)
                x += w + rnd.uniform(2, 5)
    # parked cars along both kerbs (empty: no people anywhere)
    car_cols = [mat(f"carpaint{i}", c, 0.3, 0.3) for i, c in enumerate(((0.75, 0.1, 0.08), (0.9, 0.9, 0.88), (0.08, 0.2, 0.5), (0.9, 0.6, 0.05), (0.15, 0.15, 0.16)))]
    glassm = mat("carglass", (0.05, 0.07, 0.09), 0.1)
    for sd in (-1, 1):
        x = x0
        while x < x1:
            if not in_cross(x - 4, x + 4) and not (clear and clear[0] < x < clear[1]) and rnd.random() < 0.55:
                cm = rnd.choice(car_cols); yy = sd * 6.6
                box(f"car_{sd}_{int(x)}", (x, yy, 0.75), (4.2, 1.8, 0.8), cm, 0.12, coll)
                box(f"cab_{sd}_{int(x)}", (x - 0.2, yy, 1.45), (2.3, 1.6, 0.65), glassm, 0.15, coll)
            x += rnd.uniform(6, 9)
    # palms along median and sidewalks
    k = 0
    for x in range(int(x0), int(x1), 16):
        if in_cross(x - 3, x + 3): continue
        palm(coll, (x + rnd.uniform(-2, 2), 0, 0.1), rnd.uniform(7, 9.5),
             (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06)), seed=k, mats=mats); k += 1
    return mats


# ----------------------------------------------------------------------------- shots
def shot_city_fly(T):
    n = T["shots"]["city_fly"]["render_frames"]
    sc = new_scene("city_fly", n)
    coll = bpy.data.collections.new("city_fly"); sc.collection.children.link(coll)
    build_city(coll, x_range=(-60, 260))
    sky(sc, 28, 135, 0.6); sun(coll, 28, 135, 3.8, (1.0, 0.92, 0.8))
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 20; cam_d.clip_end = 3000
    cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
    dur = n / FPS
    for f in range(1, n + 1):
        t = (f - 1) / FPS; u = t / dur
        # elevated glide east along the south kerb (~10 m up), looking north-east across the junctions;
        # last 0.9 s: crane up and tilt toward the sky (cut to the globe)
        x = 20 + 85 * u
        y = -11.5 + 1.5 * u
        z = 10.5 - 1.5 * u
        pitch = 74 + 2 * math.sin(u * 2.2)
        yaw = -48 + 8 * u
        pu = ease((t - (dur - 0.9)) / 0.9)
        z += 45 * pu ** 1.5; pitch += 26 * pu
        key_obj(cam, f, loc=(x, y, z), rot=(math.radians(pitch), 0, math.radians(yaw)))
    linear_fcurves(cam)
    return sc


def shot_street_stop(T):
    S = T["shots"]["street_stop"]; n = S["render_frames"]; t_drop = S["t_drop"]
    sc = new_scene("street_stop", n)
    coll = bpy.data.collections.new("street_stop"); sc.collection.children.link(coll)
    mats = build_city(coll, seed=11, x_range=(-120, 260), clear=(42, 66))
    sky(sc, 24, 120, 0.6); sun(coll, 24, 120, 3.8)
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 16; cam_d.clip_end = 3000
    cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
    X0 = 54.0
    rnd = random.Random(3)
    # loose objects on the near sidewalk / street (no people)
    wood = mat("crate", (0.55, 0.38, 0.2), 0.8); card = mat("cardboard", (0.62, 0.45, 0.27), 0.9)
    red = mat("ball_red", (0.8, 0.12, 0.08), 0.4); white = mat("ball_white", (0.9, 0.9, 0.9), 0.4)
    metal = mat("metal", (0.6, 0.62, 0.64), 0.35, 0.8); green = mat("bin_green", (0.1, 0.35, 0.2), 0.5)
    loose = []
    def add_loose(o, weight):
        loose.append((o, Vector(o.location), Euler(o.rotation_euler), weight))
    add_loose(box("crate1", (X0 - 2.2, -8.9, 0.45), (0.7, 0.7, 0.7), wood, 0.03, coll), 1.0)
    add_loose(box("crate2", (X0 - 2.1, -8.9, 1.15), (0.55, 0.55, 0.55), card, 0.02, coll), 1.3)
    add_loose(box("box3", (X0 + 1.6, -9.6, 0.36), (0.5, 0.45, 0.4), card, 0.02, coll), 1.4)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.33, location=(X0 - 0.6, -7.4, 0.33)); b = bpy.context.object
    b.data.materials.append(red); bpy.ops.object.shade_smooth(); link_to(b, coll); add_loose(b, 1.9)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=0.95, location=(X0 + 2.6, -9.6, 0.64)); bn = bpy.context.object
    bn.data.materials.append(green); link_to(bn, coll); add_loose(bn, 0.8)
    # café table + chairs
    tbl = bpy.data.objects.new("table", None); coll.objects.link(tbl); tbl.location = (X0 + 0.4, -10.4, 0.16)
    for p in [box("top", (0, 0, 0.74), (0.9, 0.9, 0.04), metal, 0.01, coll), box("leg", (0, 0, 0.37), (0.06, 0.06, 0.74), metal, 0, coll)]:
        p.parent = tbl
    add_loose(tbl, 0.7)
    for i, dx in enumerate((-0.8, 0.8)):
        ch = bpy.data.objects.new(f"chair{i}", None); coll.objects.link(ch); ch.location = (X0 + 0.4 + dx, -10.4, 0.16)
        for p in [box("seat", (0, 0, 0.45), (0.45, 0.45, 0.04), metal, 0.01, coll),
                  box("back", (0, 0.2, 0.7), (0.45, 0.04, 0.5), metal, 0.01, coll),
                  box("leg", (0, 0, 0.22), (0.05, 0.05, 0.45), metal, 0, coll)]:
            p.parent = ch
        add_loose(ch, 0.9)
    # leaves / litter: small flat cards
    leafm = mat("leaf", (0.5, 0.42, 0.12), 0.8)
    leaves = []
    for i in range(60):
        p = (X0 + rnd.uniform(-7, 7), rnd.uniform(-11, 6), 0.18 + rnd.uniform(0, 0.02))
        l = box(f"leaf{i}", p, (0.16, 0.09, 0.005), leafm, 0, coll); l.rotation_euler = (0, 0, rnd.uniform(0, 6))
        leaves.append((l, Vector(p), rnd.uniform(0.6, 1.6), rnd.uniform(0, 6)))
    # flag on the north sidewalk (air keeps moving east -> flag streams east)
    pole = box("flagpole", (X0 + 6, 9.5, 4.5), (0.1, 0.1, 9), metal, 0, coll)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); fl = bpy.context.object
    fl.scale = (1.8, 1.1, 1); bpy.ops.object.transform_apply(scale=True)
    for v in fl.data.vertices: v.co.x += 0.9
    fl.rotation_euler = (math.radians(90), 0, 0)
    fl.location = (X0 + 6.05, 9.5, 8.3); fl.data.materials.append(mat("flag", (0.05, 0.35, 0.75), 0.7)); link_to(fl, coll)
    sd = fl.modifiers.new("sub", "SUBSURF"); sd.levels = 3; sd.render_levels = 3; sd.subdivision_type = "SIMPLE"
    wave = fl.modifiers.new("wave", "WAVE"); wave.use_normal = False; wave.use_y = False
    wave.height = 0.08; wave.width = 0.7; wave.speed = 0.06
    palms = [o for o in coll.objects if o.name.startswith("palm_") and abs(o.location.x - X0) < 30]

    for f in range(1, n + 1):
        t = (f - 1) / FPS
        td = t - t_drop
        # ground decelerates over 1 s: relative (eastward) speed of anything loose grows to its full value
        g = 0.0 if td < 0 else (0.5 * td * td if td < 1 else td - 0.5)   # integral of ramp -> metres-ish
        shake = 0.0
        if 0 <= td < 1.2:
            amp = 0.06 * (1 - td / 1.2)
            shake = amp
        cx = X0 + 0.0 + shake * math.sin(t * 61) + 0.03 * math.sin(t * 0.9)
        cz = 1.45 + shake * math.sin(t * 47 + 1) + 0.015 * math.sin(t * 1.3)
        key_obj(cam, f, loc=(cx, -13.3, cz), rot=(math.radians(89.5 + 0.4 * math.sin(t * 0.7)), shake * 3 * math.sin(t * 53), 0))
        for o, p0, r0, wgt in loose:
            dx = 0.8 * g * wgt
            o.location = (p0.x + dx, p0.y, p0.z + (0.15 * abs(math.sin(dx * 1.3)) * min(1, dx / 2) if o.name.startswith("Sphere") else 0))
            tilt = min(1.0, dx / 1.5)
            o.rotation_euler = (r0.x, r0.y + (dx / 0.33 if o.name.startswith("Sphere") else tilt * 0.35), r0.z)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        for l, p0, sp, ph in leaves:
            dx = 2.0 * g * sp
            lift = 0.0 if td < 0 else min(1.2, 0.5 * td * sp) * (0.6 + 0.4 * math.sin(t * 7 + ph))
            l.location = (p0.x + dx, p0.y, p0.z + lift)
            l.rotation_euler = (td * 6 * sp if td > 0 else 0, td * 4 if td > 0 else 0, ph)
            l.keyframe_insert("location", frame=f); l.keyframe_insert("rotation_euler", frame=f)
        bend = 0.0 if td < 0 else 0.16 * (1 - math.exp(-td * 3)) * (1 + 0.15 * math.sin(td * 9) * math.exp(-td))
        for pl in palms:
            pl.rotation_euler.y = bend; pl.keyframe_insert("rotation_euler", index=1, frame=f)
        # flag: limp breeze before, streaming east after
        s = 0.0 if td < 0 else min(1.0, td)
        fl.rotation_euler = (math.radians(90 - 70 * (1 - s) * 0.9), 0, 0)
        wave.height = 0.06 + 0.12 * s; wave.speed = 0.04 + 0.12 * s
        fl.keyframe_insert("rotation_euler", frame=f)
        wave.keyframe_insert("height", frame=f); wave.keyframe_insert("speed", frame=f)
    return sc


def toy_car_sim(T):
    """Positions (car x, block x relative to car bed) as a function of shot time."""
    C = T["shots"]["toy_car"]
    tb, rep0, s0 = C["t_brake"], C["t_replay"], -0.25
    v0, Tb, mu, gap = 0.55, 0.32, 0.25, 0.075
    # sim time at which the block reaches the bumper -> replay rate so the hit lands on its word
    def rel_raw(ts):
        tt = min(ts, Tb); car = v0 * tt - v0 * tt * tt / (2 * Tb)
        return v0 * ts - 0.5 * mu * ts * ts - car
    th = 0.0
    while rel_raw(th) < gap: th += 0.001
    rate = (th - s0) / (C["t_hit_target"] - rep0)
    def sim(ts):  # ts = sim time relative to brake (negative = rolling)
        if ts < 0:
            return v0 * ts, 0.0
        tt = min(ts, Tb)
        car = v0 * tt - v0 * tt * tt / (2 * Tb)
        blk = v0 * ts - 0.5 * mu * ts * ts if ts < v0 / mu else v0 * v0 / (2 * mu)
        rel = blk - car
        if rel > gap:  # hits the foam bumper: squash a little and stop
            over = rel - gap
            rel = gap + 0.012 * (1 - math.exp(-over / 0.01))
        return car, rel
    def at(t):
        if t < rep0:
            return sim(t - tb) + (False,)
        return sim(s0 + (t - rep0) * rate) + (True,)
    return at


def shot_toy_car(T):
    C = T["shots"]["toy_car"]; n = C["render_frames"]
    sc = new_scene("toy_car", n)
    coll = bpy.data.collections.new("toy_car"); sc.collection.children.link(coll)
    sky(sc, 30, 140, 0.12)
    k = bpy.data.lights.new("key", "AREA"); k.energy = 55; k.size = 1.5; k.color = (1, 0.93, 0.85)
    ko = bpy.data.objects.new("key", k); coll.objects.link(ko); ko.location = (-0.6, -1.2, 1.4)
    ko.rotation_euler = (math.radians(50), 0, math.radians(-25))
    r = bpy.data.lights.new("rim", "AREA"); r.energy = 25; r.size = 1.0; r.color = (0.75, 0.85, 1.0)
    ro = bpy.data.objects.new("rim", r); coll.objects.link(ro); ro.location = (1.2, 1.0, 1.0)
    ro.rotation_euler = (math.radians(-55), 0, math.radians(140))
    # tabletop
    tm = bpy.data.materials.new("table"); tm.use_nodes = True
    nt = tm.node_tree; bsdf = nt.nodes["Principled BSDF"]
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 3; wv.inputs["Distortion"].default_value = 6
    wv.inputs["Detail"].default_value = 3
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.32, 0.18, 0.08, 1); cr.color_ramp.elements[1].color = (0.5, 0.3, 0.14, 1)
    nt.links.new(wv.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    box("table", (0, 0.1, -0.02), (8, 1.6, 0.04), tm, coll=coll)
    box("wall", (0, 1.2, 0.6), (10, 0.05, 1.6), mat("wall", (0.45, 0.6, 0.68), 0.9), coll=coll)
    # toy car (faceless, no driver): body, cab, flatbed, wheels, foam bumper at the front of the bed
    car = bpy.data.objects.new("car", None); coll.objects.link(car)
    yel = mat("car_body", (0.95, 0.55, 0.05), 0.35); blue = mat("car_cab", (0.1, 0.35, 0.8), 0.35)
    blk_m = mat("tyre", (0.03, 0.03, 0.03), 0.7); hub = mat("hub", (0.85, 0.85, 0.85), 0.3, 0.6)
    foam = mat("foam", (0.85, 0.15, 0.35), 0.9)
    parts = [box("chassis", (0, 0, 0.055), (0.34, 0.13, 0.04), yel, 0.01, coll),
             box("cab", (0.115, 0, 0.11), (0.11, 0.12, 0.08), blue, 0.015, coll),
             box("bed", (-0.06, 0, 0.083), (0.22, 0.13, 0.015), yel, 0.005, coll),
             box("bumper", (0.04, 0, 0.12), (0.02, 0.135, 0.06), foam, 0.006, coll)]
    for x in (-0.11, 0.11):
        for y in (-0.07, 0.07):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.032, depth=0.025, location=(x, y, 0.032), rotation=(math.radians(90), 0, 0))
            w = bpy.context.object; w.data.materials.append(blk_m); link_to(w, coll); bpy.ops.object.shade_smooth(); parts.append(w)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=0.027, location=(x, y, 0.032), rotation=(math.radians(90), 0, 0))
            h = bpy.context.object; h.data.materials.append(hub); link_to(h, coll); parts.append(h)
    for p in parts: p.parent = car
    bumper = parts[3]
    block = box("block", (0, 0, 0), (0.05, 0.05, 0.05), mat("block", (0.2, 0.62, 0.35), 0.5), 0.004, coll)
    block_x0 = -0.07  # block resting position on the bed (car frame)
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 32
    cam = bpy.data.objects.new("cam", cam_d); coll.objects.link(cam); sc.camera = cam
    at = toy_car_sim(T)
    for f in range(1, n + 1):
        t = (f - 1) / FPS
        cx, rel, replay = at(t)
        key_obj(car, f, loc=(cx, 0, 0))
        key_obj(block, f, loc=(cx + block_x0 + rel, 0, 0.115))
        sq = max(0.0, rel - 0.075) / 0.012
        bumper.scale = (1 - 0.45 * sq, 1, 1); bumper.location.x = 0.04 + 0.0045 * sq
        bumper.keyframe_insert("scale", frame=f); bumper.keyframe_insert("location", frame=f)
        # camera: side view, gently following the car; closer during the replay
        z = 0.2 if not replay else 0.16
        dist = 0.95 if not replay else 0.7
        key_obj(cam, f, loc=(cx - 0.02, -dist, z), rot=(math.radians(82 if not replay else 84), 0, 0))
    linear_fcurves(car); linear_fcurves(block); linear_fcurves(cam)
    return sc


def _animated(o):
    while o is not None:
        if o.animation_data and o.animation_data.action:
            return True
        o = o.parent
    return False


def join_static(sc):
    """Merge every non-animated mesh of a scene into one object (per-frame sync is the render bottleneck)."""
    bpy.context.window_manager  # noqa
    objs = [o for o in sc.collection.all_objects if o.type in ("MESH", "FONT") and not _animated(o)
            and not any(m.type == "WAVE" for m in getattr(o, "modifiers", []))]
    if len(objs) < 2:
        return
    with bpy.context.temp_override(scene=sc):
        for o in objs:
            if o.type == "FONT":
                me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                new = bpy.data.objects.new(o.name + "_m", me); new.matrix_world = o.matrix_world
                for c in o.users_collection: c.objects.link(new)
                bpy.data.objects.remove(o); objs[objs.index(o)] = new
        for o in objs:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
            for m in list(o.modifiers):
                with bpy.context.temp_override(object=o, active_object=o):
                    bpy.ops.object.modifier_apply(modifier=m.name)
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
            bpy.ops.object.join()
    print(sc.name, "joined", len(objs), "static objects; remaining", len(sc.collection.all_objects))


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    T = tl()
    for fn in (shot_city_fly, shot_street_stop, shot_toy_car):
        sc = fn(T)
        join_static(sc)
    for s in list(bpy.data.scenes):
        if s.name not in ("city_fly", "street_stop", "toy_car"):
            bpy.data.scenes.remove(s)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("saved", BLEND)


def render(shot, frames=None, scale=100, outdir=None):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    # keep only this shot's scene so it is the context scene and its animation is evaluated
    for s in list(bpy.data.scenes):
        if s.name != shot:
            bpy.data.scenes.remove(s, do_unlink=True)
    sc = bpy.context.scene
    assert sc.name == shot, sc.name
    sc.render.resolution_percentage = scale
    outdir = outdir or os.path.join(BUILD, "shots", shot)
    os.makedirs(outdir, exist_ok=True)
    fr = frames or list(range(sc.frame_start, sc.frame_end + 1))
    import time
    for f in fr:
        p = os.path.join(outdir, f"{f:04d}.png")
        if os.path.exists(p):
            continue
        t0 = time.time()
        sc.frame_set(f); sc.render.filepath = p
        bpy.ops.render.render(write_still=True, scene=sc.name)
        print(f"{shot} {f}/{fr[-1]} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd"); ap.add_argument("shot", nargs="?")
    ap.add_argument("--frames", type=int, nargs="*"); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--out")
    a = ap.parse_args(sys.argv[1:])
    if a.cmd == "build":
        build()
    else:
        render(a.shot, a.frames, a.scale, a.out)
