"""Blender: voxel-remesh the source to a watertight retopo, decimate, save NPZ."""
import sys, time, os
import numpy as np
import bpy

SRC = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
OUT = r"D:\repos\Novel\work\proxy_remesh.npz"
TARGET = 150_000

t0 = time.time()
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("imported", len(meshes), "%.1fs" % (time.time() - t0))
obj = meshes[0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

mod = obj.modifiers.new("remesh", "REMESH")
mod.mode = "VOXEL"
mod.voxel_size = 0.0032
mod.use_smooth_shade = False
bpy.ops.object.modifier_apply(modifier=mod.name)
print("remesh faces", len(obj.data.polygons), "%.1fs" % (time.time() - t0))

faces = len(obj.data.polygons)
if faces > TARGET:
    dec = obj.modifiers.new("dec", "DECIMATE")
    dec.ratio = TARGET / faces
    bpy.ops.object.modifier_apply(modifier=dec.name)
print("decimated faces", len(obj.data.polygons), "%.1fs" % (time.time() - t0))

mesh = obj.data
mesh.calc_loop_triangles()
v = np.empty((len(mesh.vertices), 3), np.float32)
mesh.vertices.foreach_get("co", v.ravel())
f = np.empty((len(mesh.loop_triangles), 3), np.int32)
mesh.loop_triangles.foreach_get("vertices", f.ravel())
print("proxy", v.shape, f.shape)
np.savez_compressed(OUT, pos=v, tri=f)
print("saved", OUT, "%.1fs" % (time.time() - t0))
