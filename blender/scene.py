# Minimal low-poly 3D character scene for a CPU render benchmark.
# Run: blender -b -P scene.py -- <outdir> <res_x> <res_y> <samples> <frames> <fps>
import bpy, sys, os, math

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
outdir, rx, ry, samples, frames, fps = argv[0], int(argv[1]), int(argv[2]), int(argv[3]), int(argv[4]), int(argv[5])
start = int(argv[6]) if len(argv) > 6 else 1
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, color, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m

skin, shirt, ink, white, floor = mat("skin", (0.95, 0.78, 0.62)), mat("shirt", (1.0, 0.42, 0.2)), mat("ink", (0.07, 0.06, 0.1)), mat("white", (0.97, 0.97, 0.97)), mat("floor", (0.12, 0.12, 0.16))

def obj(kind, loc, scale, material, rot=(0, 0, 0), **kw):
    getattr(bpy.ops.mesh, kind)(**kw)
    o = bpy.context.object
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    o.data.materials.append(material)
    return o

head = obj("primitive_cube_add", (0, 0, 2.25), (0.42, 0.38, 0.42), skin)
body = obj("primitive_cylinder_add", (0, 0, 1.15), (0.5, 0.5, 0.62), shirt, vertices=10)
for sx in (-1, 1):
    obj("primitive_cube_add", (sx * 0.62, 0, 1.15), (0.11, 0.11, 0.45), shirt, rot=(0, sx * 0.25, 0))
    eye = obj("primitive_uv_sphere_add", (sx * 0.16, -0.36, 2.32), (0.085, 0.05, 0.085), white, segments=10, ring_count=6)
    obj("primitive_uv_sphere_add", (sx * 0.16, -0.40, 2.32), (0.04, 0.02, 0.04), ink, segments=8, ring_count=5)
obj("primitive_cube_add", (0, -0.36, 2.08), (0.13, 0.03, 0.035), ink)  # mouth
obj("primitive_cube_add", (0, 0, 0), (6, 6, 0.02), floor)

bpy.ops.object.light_add(type="AREA", location=(2.4, -3.0, 3.4))
bpy.context.object.data.energy, bpy.context.object.data.size = 900, 3.0
bpy.ops.object.light_add(type="SUN", location=(-2, -2, 4))
bpy.context.object.data.energy = 2.0

bpy.ops.object.camera_add(location=(0, -6.2, 2.15), rotation=(math.radians(88), 0, 0))
sc.camera = bpy.context.object
sc.camera.data.lens = 52

sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.12, 1)

# a little motion so it is an animation, not a still
body.keyframe_insert("location", frame=1)
head.keyframe_insert("location", frame=1)
for f, dz in ((1, 0.0), (24, 0.06), (48, 0.0)):
    body.location.z = 1.15 + dz
    head.location.z = 2.25 + dz
    body.keyframe_insert("location", frame=f)
    head.keyframe_insert("location", frame=f)

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.resolution_percentage = 100
sc.render.fps = fps
sc.frame_start, sc.frame_end = start, start + frames - 1
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(outdir, "f_")
bpy.ops.render.render(animation=True)
