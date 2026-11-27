"""Blender: unwrap each segmented chart with its boundary marked as a seam."""
import sys
import numpy as np
import bpy
import bmesh

argv = sys.argv[sys.argv.index("--") + 1:]
INP, OUT = argv[0], argv[1]
d = np.load(INP)
pos, tri, chart = d["pos"], d["tri"], d["chart"]
F = len(tri)
uv_all = np.full((F, 3, 2), np.nan, np.float32)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

for c in range(int(chart.max()) + 1):
    fs = np.nonzero(chart == c)[0]
    if len(fs) < 8:
        continue
    vids = np.unique(tri[fs])
    remap = np.full(len(pos), -1, np.int64)
    remap[vids] = np.arange(len(vids))
    ltri = remap[tri[fs]]
    mesh = bpy.data.meshes.new(f"chart{c}")
    mesh.from_pydata(pos[vids].tolist(), [], ltri.tolist())
    mesh.update()
    mesh.uv_layers.new(name="UVMap")
    obj = bpy.data.objects.new(f"chart{c}", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    try:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bm = bmesh.from_edit_mesh(mesh)
        bm.edges.ensure_lookup_table()
        for e in bm.edges:
            if len(e.link_faces) == 1:
                e.seam = True
        bmesh.update_edit_mesh(mesh)
        bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=True,
                          correct_aspect=True, margin=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        loops = mesh.loops
        uv = np.empty((len(loops), 2), np.float32)
        mesh.uv_layers.active.data.foreach_get("uv", uv.ravel())
        uv = uv.reshape(-1, 3, 2)
        if len(uv) == len(fs):
            uv_all[fs] = uv
            print("chart", c, "faces", len(fs), "uv range", float(uv.min()), float(uv.max()))
    except Exception as ex:
        print("chart", c, "failed", repr(ex))
    finally:
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            pass
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

np.savez_compressed(OUT, uv=uv_all)
print("saved", OUT, "valid charts", int(np.isfinite(uv_all).all(axis=2).any(axis=1).sum()))
