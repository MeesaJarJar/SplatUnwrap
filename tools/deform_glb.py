"""Bend a GLB with Blender's Simple Deform modifier and render it."""
import sys
import math
import time

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = argv[0], argv[1]
ANGLE = float(argv[2]) if len(argv) > 2 else 25.0
AXIS = argv[3] if len(argv) > 3 else "Z"
METHOD = argv[4] if len(argv) > 4 else "BEND"

t0 = time.time()
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for im in list(bpy.data.images):
    if im.name not in ("Render Result", "Viewer Node"):
        bpy.data.images.remove(im)

bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]

mins = Vector((1e9, 1e9, 1e9))
maxs = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], p[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], p[i]) for i in range(3)))
center = (mins + maxs) * 0.5

bpy.context.scene.cursor.location = center
for o in meshes:
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    mod = o.modifiers.new("bend", "SIMPLE_DEFORM")
    mod.deform_method = METHOD
    mod.deform_axis = AXIS
    mod.angle = math.radians(ANGLE)
    o.select_set(False)

# evaluated bbox after the modifier
dg = bpy.context.evaluated_depsgraph_get()
mins = Vector((1e9, 1e9, 1e9))
maxs = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    ev = o.evaluated_get(dg)
    for c in ev.bound_box:
        p = ev.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], p[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], p[i]) for i in range(3)))
center = (mins + maxs) * 0.5
size = max(maxs - mins)

img = None
for im in bpy.data.images:
    if im.name in ("Render Result", "Viewer Node"):
        continue
    if im.size[0] > 1 and im.size[1] > 1:
        img = im
        break

mat = bpy.data.materials.new("view")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
outn = nt.nodes.new("ShaderNodeOutputMaterial")
em = nt.nodes.new("ShaderNodeEmission")
nt.links.new(em.outputs[0], outn.inputs[0])
if img is not None:
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
else:
    vc = nt.nodes.new("ShaderNodeVertexColor")
    names = []
    for o in meshes:
        names += [a.name for a in o.data.color_attributes]
    vc.layer_name = names[0] if names else "Col"
    nt.links.new(vc.outputs["Color"], em.inputs["Color"])
for o in meshes:
    o.data.materials.clear()
    o.data.materials.append(mat)

empty = bpy.data.objects.new("target", None)
bpy.context.collection.objects.link(empty)
empty.location = center
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 50
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
direction = Vector((1.15, 0.55, 0.85)).normalized()
cam.location = center + direction * size * 2.2
tr = cam.constraints.new("TRACK_TO")
tr.target = empty
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"
bpy.context.scene.camera = cam

sc = bpy.context.scene
try:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
except Exception:
    sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 900
sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT
try:
    sc.eevee.taa_render_samples = 16
except Exception:
    pass
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.045, 0.045, 0.05, 1.0)
    bg.inputs[1].default_value = 1.0

print("rendering bend", ANGLE, AXIS)
bpy.ops.render.render(write_still=True)
print("done", round(time.time() - t0, 1), "->", OUT)
