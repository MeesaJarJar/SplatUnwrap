"""Baseline: Blender Smart UV Project on the 250k proxy. Writes UVs to NPZ."""
import sys, time, math
import numpy as np

sys.path.insert(0, r"D:\repos\Novel")
import bpy

PROXY = r"D:\repos\Novel\work\proxy_raw.npz"
OUT = r"D:\repos\Novel\work\proxy_smartuv.npz"

t0 = time.time()
p = np.load(PROXY)
pos = p["pos"].astype(np.float32)
tri = p["tri"].astype(np.int32)
print("proxy", pos.shape, tri.shape)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

mesh = bpy.data.meshes.new("proxy")
mesh.from_pydata(pos.tolist(), [], tri.tolist())
mesh.update()
obj = bpy.data.objects.new("proxy", mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
print("mesh built %.1fs" % (time.time() - t0))

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
t = time.time()
try:
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.002,
                             area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
except TypeError as e:
    print("smart_project signature fallback:", e)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.002)
print("smart uv %.1fs" % (time.time() - t))
bpy.ops.object.mode_set(mode="OBJECT")

uv_layer = mesh.uv_layers.active.data
uv = np.empty((len(mesh.loops), 2), np.float32)
uv_layer.foreach_get("uv", uv.ravel())
uv = uv.reshape(-1, 3, 2)
print("uv", uv.shape, "range", uv.min(), uv.max(), "loops", len(mesh.loops))
np.savez_compressed(OUT, uv=uv, tri=tri, pos=pos, col=p["col"])
print("saved", OUT, "total %.1fs" % (time.time() - t0))
