# Realistic 3D phone scene for the Kapten Beta teaser stills.
# Run: blender -b -P blender/teaser_scene.py -- <outdir> <beat> <rx> <ry> <samples>
# beat: storage | heat | cache
import bpy, sys, os, math

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = argv[0] if len(argv) > 0 else "out/still3d"
beat = argv[1] if len(argv) > 1 else "storage"
rx = int(argv[2]) if len(argv) > 2 else 1080
ry = int(argv[3]) if len(argv) > 3 else 1920
samples = int(argv[4]) if len(argv) > 4 else 64
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'


def pbr(name, base, metallic=0.0, rough=0.4, emission=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


GOLD = (1.0, 0.69, 0.13)
frame_m = pbr("frame", (0.34, 0.36, 0.40), metallic=1.0, rough=0.22)
body_m = pbr("body", (0.025, 0.03, 0.045), metallic=0.2, rough=0.18, coat=0.6)
glass_m = pbr("glass", (0.01, 0.012, 0.02), metallic=0.0, rough=0.05, coat=1.0)
screen_m = pbr("screen", (0.015, 0.02, 0.03), rough=0.25, emission=(0.05, 0.07, 0.12), strength=1.6)
ui_m = pbr("ui", (0.0, 0.0, 0.0), emission=GOLD, strength=6.0)
ui_dim_m = pbr("ui_dim", (0.0, 0.0, 0.0), emission=(0.35, 0.42, 0.6), strength=1.6)
ui_hot_m = pbr("ui_hot", (0.0, 0.0, 0.0), emission=(1.0, 0.28, 0.1), strength=7.0)
floor_m = pbr("floor", (0.015, 0.017, 0.026), metallic=0.35, rough=0.12)

W, H, D = 0.74, 1.52, 0.085   # phone half sizes in metres-ish units


def rounded(size, loc, material, bevel=0.045, rot=(0, 0, 0), segments=6):
    # size = full width/height/depth in scene units
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    bpy.ops.mesh.primitive_cube_add(size=2.0)
    o = bpy.context.object
    o.scale = (hx, hy, hz)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(material)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("bev", 'BEVEL')
    b.width = max(0.001, min(bevel, 0.45 * min(hx, hy, hz)))
    b.segments = segments
    b.limit_method = 'ANGLE'
    b.use_clamp_overlap = True
    bpy.ops.object.shade_smooth()
    return o


# ---- phone body -------------------------------------------------------------
phone = bpy.data.objects.new("phone", None)
bpy.context.collection.objects.link(phone)
phone.rotation_euler = (math.radians(96), math.radians(-14), math.radians(-3))
phone.location = (0, 0, 1.60)

parts = []
parts.append(rounded((W, H, D), (0, 0, 0), frame_m, bevel=0.075))          # metal chassis
parts.append(rounded((W - 0.055, H - 0.055, D + 0.012), (0, 0, 0), body_m, bevel=0.07))  # back glass
scr = rounded((W - 0.075, H - 0.075, 0.006), (0, 0, D / 2 + 0.004), screen_m, bevel=0.05)  # screen panel
parts.append(scr)
gl = rounded((W - 0.07, H - 0.07, 0.004), (0, 0, D / 2 + 0.012), glass_m, bevel=0.05)      # screen glass
parts.append(gl)

# ---- on-screen UI: bars + ring, built from geometry -------------------------
UIZ = D / 2 + 0.011
sw = W - 0.16

def ui_bar(y, frac, material, h=0.032):
    o = rounded((sw, h, 0.003), (0, y, UIZ), ui_dim_m, bevel=0.012, segments=3)
    parts.append(o)
    if frac > 0:
        o2 = rounded((sw * frac, h, 0.004), (-sw * (1 - frac) / 2, y, UIZ + 0.001), material,
                     bevel=0.012, segments=3)
        parts.append(o2)

def ui_ring(radius, frac, material):
    bpy.ops.mesh.primitive_torus_add(location=(0, 0.30, UIZ + 0.002), major_radius=radius,
                                     minor_radius=0.014, major_segments=64, minor_segments=12)
    t = bpy.context.object
    t.rotation_euler = (math.radians(90), 0, 0)
    t.data.materials.append(ui_dim_m)
    parts.append(t)
    bpy.ops.mesh.primitive_torus_add(location=(0, 0.30, UIZ + 0.003), major_radius=radius,
                                     minor_radius=0.016, major_segments=64, minor_segments=12)
    t2 = bpy.context.object
    t2.rotation_euler = (math.radians(90), 0, 0)
    # show only a slice of the ring by scaling a boolean-free approach: use a cut cube below
    t2.data.materials.append(material)
    parts.append(t2)
    return t2

if beat == "storage":
    ui_ring(0.115, 0.91, ui_m)
    for i, f in enumerate((0.92, 0.62, 0.31, 0.18)):
        ui_bar(-0.05 - i * 0.115, f, ui_m)
elif beat == "heat":
    ui_ring(0.115, 0.78, ui_hot_m)
    for i, f in enumerate((0.86, 0.74, 0.52, 0.24)):
        ui_bar(-0.05 - i * 0.115, f, ui_hot_m)
else:  # cache
    ui_ring(0.115, 0.44, ui_m)
    for i, f in enumerate((0.15, 0.22, 0.09, 0.05)):
        ui_bar(-0.05 - i * 0.115, f, ui_m)

for o in parts:
    o.parent = phone
bpy.context.view_layer.update()

# ---- set -------------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, -0.02))
fl = bpy.context.object
fl.data.materials.append(floor_m)


def area(loc, rot, energy, size, color, shape='SQUARE'):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object
    l.data.energy = energy
    l.data.size = size
    l.data.color = color
    l.data.shape = shape
    return l

area((1.9, -2.2, 2.4), (math.radians(58), 0, math.radians(40)), 260, 1.6, (1.0, 0.90, 0.74))   # warm key
area((-2.1, -0.9, 1.7), (math.radians(78), 0, math.radians(-62)), 150, 1.2, (0.62, 0.76, 1.0))  # cool fill
area((0.0, 2.3, 2.0), (math.radians(115), 0, 0), 320, 1.0, (0.55, 0.70, 1.0))                   # rim
area((0.0, -1.2, 3.1), (math.radians(20), 0, 0), 90, 0.35, (1.0, 0.72, 0.35), shape='RECTANGLE')  # gold streak
bpy.context.object.data.size_y = 2.6

if beat == "heat":
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.05, location=(0, 0.60, 1.75))
    glow = bpy.context.object
    glow.data.materials.append(pbr("glow", (0, 0, 0), emission=(1.0, 0.30, 0.06), strength=2.2))
    glow.scale = (1.0, 0.10, 1.20)
    bpy.ops.object.light_add(type='POINT', location=(0.0, 0.30, 1.20))
    hl = bpy.context.object
    hl.data.energy = 200
    hl.data.color = (1.0, 0.35, 0.12)
    hl.data.shadow_soft_size = 0.5

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.016, 0.028, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

# ---- camera ----------------------------------------------------------------
LENS = 70.0
SENSOR = 36.0
MARGIN = 1.14          # how much empty room around the phone in frame

import mathutils
bpy.context.view_layer.update()

# world-space bounding box of the phone and everything parented to it
corners = []
for o in parts:
    for c in o.bound_box:
        corners.append(o.matrix_world @ mathutils.Vector(c))
bb_min = mathutils.Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
bb_max = mathutils.Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
center = (bb_min + bb_max) / 2
print("BBOX", tuple(round(v, 3) for v in bb_min), tuple(round(v, 3) for v in bb_max))

half_h = math.tan(math.atan(SENSOR / (2 * LENS)))
half_w = half_h * (rx / ry)
_dir = mathutils.Vector((0.06, -0.978, 0.115)).normalized()

def fits(d):
    loc = center + _dir * d
    rot = (center - loc).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    m = mathutils.Matrix.Translation(loc) @ rot
    inv = m.inverted()
    for c in corners:
        v = inv @ c
        z = -v.z
        if z <= 0.05:
            return False
        if abs(v.x / z) > half_w / MARGIN or abs(v.y / z) > half_h / MARGIN:
            return False
    return True

lo, hi = 2.0, 40.0
for _ in range(40):
    mid = (lo + hi) / 2
    if fits(mid):
        hi = mid
    else:
        lo = mid
DIST = round(hi, 3)
cam_loc = center + _dir * DIST
print("CAMERA", tuple(round(v, 3) for v in cam_loc), "DIST", DIST)

bpy.ops.object.camera_add(location=tuple(cam_loc), rotation=(0, 0, 0))
cam = bpy.context.object
sc.camera = cam
cam.data.lens = LENS
cam.data.sensor_fit = 'AUTO'
cam.data.sensor_width = SENSOR
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = DIST
cam.data.dof.aperture_fstop = 3.2
tgt = bpy.data.objects.new("tgt", None)
bpy.context.collection.objects.link(tgt)
tgt.location = tuple(center)
c = cam.constraints.new('TRACK_TO')
c.target = tgt
c.track_axis = 'TRACK_NEGATIVE_Z'
c.up_axis = 'UP_Y'

# ---- render ----------------------------------------------------------------
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.join(outdir, "still_%s.png" % beat)
sc.frame_start = sc.frame_end = 1
bpy.ops.render.render(write_still=True)
print("RENDERED", sc.render.filepath)
