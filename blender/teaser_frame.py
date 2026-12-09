# One EEVEE frame: realistic phone, screen content, glass sheen, edge highlight, floor reflection.
# blender -b -P blender/teaser_frame.py -- <outdir> <rx> <ry> [screen.png]
import bpy, sys, os, math, mathutils

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir = argv[0] if len(argv) > 0 else "out"
rx = int(argv[1]) if len(argv) > 1 else 1080
ry = int(argv[2]) if len(argv) > 2 else 1920
here = os.path.dirname(os.path.abspath(__file__))
beat = argv[3] if len(argv) > 3 else "storage"
screen_png = argv[4] if len(argv) > 4 else os.path.join(here, "assets", "screen_%s.png" % beat)
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'


def pbr(name, base, metallic=0.0, rough=0.4, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.05
    if "Alpha" in b.inputs:
        b.inputs["Alpha"].default_value = alpha
    return m


metal_m = pbr("metal", (0.34, 0.36, 0.40), metallic=1.0, rough=0.34)
back_m = pbr("backglass", (0.018, 0.022, 0.032), metallic=0.1, rough=0.12, coat=1.0)
glass_m = pbr("frontglass", (0.0, 0.0, 0.0), metallic=0.0, rough=0.02, alpha=0.035)
glass_m.blend_method = 'BLEND'
floor_m = pbr("floor", (0.010, 0.012, 0.018), metallic=0.5, rough=0.18)

W, H, D = 0.74, 1.52, 0.085


def box(size, loc, material, bevel=0.04, segments=6):
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    bpy.ops.mesh.primitive_cube_add(size=2.0)
    o = bpy.context.object
    o.scale = (hx, hy, hz)
    o.location = loc
    o.data.materials.append(material)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("bev", 'BEVEL')
    b.width = max(0.001, min(bevel, 0.45 * min(hx, hy, hz)))
    b.segments = segments
    b.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth()
    return o


phone = bpy.data.objects.new("phone", None)
bpy.context.collection.objects.link(phone)
phone.rotation_euler = (math.radians(92), 0.0, math.radians(-3))
phone.location = (0, 0, 1.547)

parts = []
parts.append(box((W, H, D), (0, 0, 0), metal_m, bevel=0.055))
parts.append(box((W - 0.03, H - 0.03, D * 0.7), (0, 0, -0.012), back_m, bevel=0.05))

screen_mat = bpy.data.materials.new("screen")
screen_mat.use_nodes = True
nt = screen_mat.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputMaterial")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(screen_png)
tex.extension = 'CLIP'
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 1.35
nt.links.new(tex.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
screen_mat.blend_method = 'CLIP'

bpy.ops.mesh.primitive_plane_add(size=1.0)
sp = bpy.context.object
sp.scale = (W - 0.045, H - 0.045, 1)
sp.location = (0, 0, D / 2 + 0.0015)
sp.data.materials.append(screen_mat)
parts.append(sp)

parts.append(box((W - 0.050, H - 0.050, 0.003), (0, 0, D / 2 + 0.006), glass_m, bevel=0.04, segments=4))

for o in parts:
    o.parent = phone
bpy.context.view_layer.update()

bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.002))
fl = bpy.context.object
fl.data.materials.append(floor_m)


def area(loc, rot, energy, size, color, shape='SQUARE', spec=1.0):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object
    l.data.energy = energy
    l.data.size = size
    l.data.color = color
    l.data.shape = shape
    if hasattr(l.data, "specular_factor"):
        l.data.specular_factor = spec
    return l

area((1.7, -2.4, 2.6), (math.radians(58), 0, math.radians(36)), 420, 2.2, (1.0, 0.92, 0.80), spec=0.0)
area((-2.3, -1.4, 1.9), (math.radians(76), 0, math.radians(-58)), 220, 2.0, (0.60, 0.74, 1.0), spec=0.0)
area((0.0, 2.4, 2.3), (math.radians(118), 0, 0), 420, 0.8, (0.55, 0.72, 1.0), spec=0.0)
area((0.0, -1.6, 3.4), (math.radians(18), 0, 0), 120, 0.5, (1.0, 0.74, 0.38), shape='RECTANGLE', spec=0.0)
bpy.context.object.data.size_y = 3.0
area((-1.4, -0.4, 0.35), (math.radians(100), 0, math.radians(-40)), 60, 1.0, (1.0, 0.85, 0.70))
area((-2.7, -0.9, 2.1), (math.radians(74), 0, math.radians(-64)), 340, 0.7, (0.86, 0.92, 1.0))   # crisp edge rim
area((0.0, 0.2, 4.2), (0, 0, 0), 320, 1.2, (0.75, 0.84, 1.0), spec=0.0)                                    # soft top, floor shadow
area((-2.4, -1.6, 3.0), (math.radians(52), 0, math.radians(-45)), 900, 0.10, (1.0, 1.0, 1.0))     # narrow glass streak

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.008, 0.011, 0.02, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

LENS = 85.0
SENSOR = 36.0
MARGIN = 1.16
corners = []
for o in parts:
    for c in o.bound_box:
        corners.append(o.matrix_world @ mathutils.Vector(c))
bb_min = mathutils.Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
bb_max = mathutils.Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
center = (bb_min + bb_max) / 2

half_h = math.tan(math.atan(SENSOR / (2 * LENS)))
half_w = half_h * (rx / ry)
_dir = mathutils.Vector((0.30, -0.94, 0.16)).normalized()


def fits(d):
    loc = center + _dir * d
    rot = (center - loc).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    inv = (mathutils.Matrix.Translation(loc) @ rot).inverted()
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

bpy.ops.object.camera_add(location=tuple(cam_loc))
cam = bpy.context.object
sc.camera = cam
cam.data.lens = LENS
cam.data.sensor_fit = 'AUTO'
cam.data.sensor_width = SENSOR
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = DIST
cam.data.dof.aperture_fstop = 2.8
tgt = bpy.data.objects.new("tgt", None)
bpy.context.collection.objects.link(tgt)
tgt.location = tuple(center)
c = cam.constraints.new('TRACK_TO')
c.target = tgt
c.track_axis = 'TRACK_NEGATIVE_Z'
c.up_axis = 'UP_Y'

avail = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in avail else 'BLENDER_EEVEE'
sc.render.engine = engine
ee = sc.eevee
for attr, val in [("taa_render_samples", 32), ("use_ssr", True), ("use_ssr_refraction", True),
                  ("use_gtao", True), ("use_raytracing", True), ("use_bloom", True)]:
    if hasattr(ee, attr):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
if hasattr(ee, "bloom_intensity"):
    ee.bloom_intensity = 0.02
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.join(outdir, "frame_%s.png" % beat)
sc.frame_start = sc.frame_end = 1
print("ENGINE", engine, "BEAT", beat, "SCREEN", screen_png)
bpy.ops.render.render(write_still=True)
print("RENDERED", sc.render.filepath)
