"""Render a GLB with Blender Eevee, emission-only, for visual verification."""
import sys, os, math, time
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = argv[0], argv[1]

t0 = time.time()
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for im in list(bpy.data.images):
    if im.name not in ("Render Result", "Viewer Node"):
        bpy.data.images.remove(im)

bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("imported", len(meshes), "meshes %.1fs" % (time.time() - t0))

mins = Vector((1e9, 1e9, 1e9))
maxs = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        mins = Vector((min(mins[i], p[i]) for i in range(3)))
        maxs = Vector((max(maxs[i], p[i]) for i in range(3)))
center = (mins + maxs) * 0.5
size = max(maxs - mins)
print("bbox", tuple(round(v, 3) for v in mins), tuple(round(v, 3) for v in maxs))

# find an image texture, if any
img = None
for im in bpy.data.images:
    if im.name in ("Render Result", "Viewer Node"):
        continue
    if im.size[0] > 1 and im.size[1] > 1:
        img = im
        break
print("image", img.name if img else None, img.size[:] if img else None)

mat = bpy.data.materials.new("view")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
em = nt.nodes.new("ShaderNodeEmission")
nt.links.new(em.outputs[0], out.inputs[0])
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
    print("color attributes", names)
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
cam.location = center + direction * size * 2.1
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
sc.render.film_transparent = False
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

print("rendering %.1fs" % (time.time() - t0))
bpy.ops.render.render(write_still=True)
print("done %.1fs -> %s" % (time.time() - t0, OUT))
