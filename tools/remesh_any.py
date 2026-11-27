"""Blender: voxel-remesh any GLB, decimate, save NPZ (Blender Z-up).

Usage:
  blender -b --python tools/remesh_any.py -- <src.glb> <out.npz> <voxel> <target_faces>
"""
import sys
import numpy as np
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
VOXEL = float(argv[2]) if len(argv) > 2 else 0.0032
TARGET = int(argv[3]) if len(argv) > 3 else 300_000

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("imported", len(meshes), "meshes")
obj = meshes[0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

mod = obj.modifiers.new("remesh", "REMESH")
mod.mode = "VOXEL"
mod.voxel_size = VOXEL
mod.use_smooth_shade = False
bpy.ops.object.modifier_apply(modifier=mod.name)
print("remesh faces", len(obj.data.polygons))

faces = len(obj.data.polygons)
if faces > TARGET:
    dec = obj.modifiers.new("dec", "DECIMATE")
    dec.ratio = TARGET / faces
    bpy.ops.object.modifier_apply(modifier=dec.name)
print("decimated faces", len(obj.data.polygons))

mesh = obj.data
mesh.calc_loop_triangles()
v = np.empty((len(mesh.vertices), 3), np.float32)
mesh.vertices.foreach_get("co", v.ravel())
f = np.empty((len(mesh.loop_triangles), 3), np.int32)
mesh.loop_triangles.foreach_get("vertices", f.ravel())
np.savez_compressed(OUT, pos=v, tri=f)
print("saved", OUT, v.shape, f.shape)
