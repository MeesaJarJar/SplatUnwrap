"""Baseline 2: Blender angle-based unwrap with auto seams, then pack islands."""
import sys, time, math
import numpy as np
import bpy
import bmesh

sys.path.insert(0, r"D:\repos\Novel")
PROXY = r"D:\repos\Novel\work\proxy_raw.npz"
OUT = r"D:\repos\Novel\work\proxy_autoseam.npz"

t0 = time.time()
p = np.load(PROXY)
pos = p["pos"].astype(np.float32)
tri = p["tri"].astype(np.int32)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
mesh = bpy.data.meshes.new("proxy")
mesh.from_pydata(pos.tolist(), [], tri.tolist())
mesh.update()
obj = bpy.data.objects.new("proxy", mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
print("built %.1fs" % (time.time() - t0))

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bm = bmesh.from_edit_mesh(mesh)
bm.edges.ensure_lookup_table()
n_seam = 0
thresh = math.cos(math.radians(60.0))
for e in bm.edges:
    if len(e.link_faces) != 2:
        e.seam = True
        n_seam += 1
    else:
        n0 = e.link_faces[0].normal
        n1 = e.link_faces[1].normal
        if n0.dot(n1) < thresh:
            e.seam = True
            n_seam += 1
print("seams", n_seam, "of", len(bm.edges))
bmesh.update_edit_mesh(mesh)

t = time.time()
try:
    bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=True, correct_aspect=True, margin=0.001)
except TypeError as e:
    print("unwrap fallback", e)
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.001)
print("unwrap %.1fs" % (time.time() - t))
t = time.time()
try:
    bpy.ops.uv.pack_islands(rotate=True, margin=0.002)
except TypeError as e:
    print("pack fallback", e)
    bpy.ops.uv.pack_islands(margin=0.002)
print("pack %.1fs" % (time.time() - t))
bpy.ops.object.mode_set(mode="OBJECT")

uv_layer = mesh.uv_layers.active.data
uv = np.empty((len(mesh.loops), 2), np.float32)
uv_layer.foreach_get("uv", uv.ravel())
uv = uv.reshape(-1, 3, 2)
print("uv range", uv.min(), uv.max())
np.savez_compressed(OUT, uv=uv, tri=tri, pos=pos, col=p["col"])
print("saved", OUT, "total %.1fs" % (time.time() - t0))
