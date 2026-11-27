"""Blender: voxel-remesh each part from a manifest, decimate, save NPZ (Z-up)."""
import json
import sys

import bpy
import numpy as np

manifest = json.load(open(sys.argv[sys.argv.index("--") + 1]))
for i, job in enumerate(manifest):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    d = np.load(job["inp"])
    v, f = d["pos"], d["tri"]
    me = bpy.data.meshes.new(f"p{i}")
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    ob = bpy.data.objects.new(f"p{i}", me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)

    mod = ob.modifiers.new("remesh", "REMESH")
    if job.get("mode", "voxel") == "voxel":
        mod.mode = "VOXEL"
        mod.voxel_size = float(job["voxel"])
        mod.use_smooth_shade = False
        bpy.ops.object.modifier_apply(modifier=mod.name)
    else:
        ob.modifiers.remove(mod)

    me.calc_loop_triangles()
    tris = len(me.loop_triangles)
    if tris > int(job["target"]):
        dec = ob.modifiers.new("dec", "DECIMATE")
        dec.ratio = int(job["target"]) / tris
        bpy.ops.object.modifier_apply(modifier=dec.name)
    me.calc_loop_triangles()

    vv = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", vv.ravel())
    ff = np.empty((len(me.loop_triangles), 3), np.int32)
    me.loop_triangles.foreach_get("vertices", ff.ravel())
    np.savez_compressed(job["out"], pos=vv, tri=ff)
    print(f"part {i}: {len(ff)} tris")
