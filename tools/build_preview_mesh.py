"""Build a compact preview mesh by decimating each UV island of the shipped GLB separately."""
from pathlib import Path
import json
import struct
import sys

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
import open3d as o3d
import fast_simplification

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import (read_glb, _accessor, linear_rgb_to_oklab, srgb_to_linear,
                         oklab_delta_e)

ROOT = Path(r"D:\repos\Novel")
GLB = ROOT / "out/isochroma/hippogriff_isochroma_512_map.glb"
PROXY = ROOT / "work/proxy_raw.npz"
ATLAS = ROOT / "out/isochroma/atlas_512_map.png"
OUT = ROOT / "out/site/preview_mesh.bin"
OUT.parent.mkdir(parents=True, exist_ok=True)
TARGET = 220_000

print("reading", GLB, f"{GLB.stat().st_size/1e6:.1f} MB")
g, binary = read_glb(GLB)
prim = g["meshes"][0]["primitives"][0]
pos = _accessor(g, binary, prim["attributes"]["POSITION"]).astype(np.float32)
uv = _accessor(g, binary, prim["attributes"]["TEXCOORD_0"]).astype(np.float32)
tri = _accessor(g, binary, prim["indices"]).reshape(-1, 3).astype(np.int64)
print("full", pos.shape, uv.shape, tri.shape)

# UV islands are already separate components because seam vertices are duplicated.
V = len(pos)
r = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
c = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
A = sp.coo_matrix((np.ones(len(r), np.int8), (r, c)), shape=(V, V)).tocsr()
ncomp, lab = connected_components(A, directed=False)
face_comp = lab[tri[:, 0]]
assert (lab[tri[:, 1]] == face_comp).all() and (lab[tri[:, 2]] == face_comp).all()
counts = np.bincount(face_comp, minlength=ncomp)
print("components", ncomp, "face counts top", np.sort(counts)[-5:][::-1])

# Keep every accent/chart island at full resolution; spend the rest on the body.
body_ci = int(np.argmax(counts))
chart_total = int(counts.sum() - counts[body_ci])
targets = counts.astype(np.float64).copy()
targets[body_ci] = max(2000, TARGET - chart_total)
targets = np.minimum(targets, counts)
print("targets: body", int(targets[body_ci]), "charts", int(targets.sum() - targets[body_ci]))

all_pos, all_uv, all_tri = [], [], []
off = 0
for ci in range(ncomp):
    fs = np.nonzero(face_comp == ci)[0]
    if len(fs) < 4:
        continue
    vids = np.unique(tri[fs])
    remap = np.full(V, -1, np.int64)
    remap[vids] = np.arange(len(vids))
    lt = remap[tri[fs]]
    lp = pos[vids]
    luv = uv[vids]
    tgt = int(np.clip(round(targets[ci]), 4, len(fs)))
    if tgt >= len(fs):
        lv, lf, luv2 = lp, lt, luv
    else:
        lv, lf = fast_simplification.simplify(lp, lt, target_reduction=1.0 - tgt / len(fs))
        used = np.unique(lf)
        rm = np.full(len(lv), -1, np.int64)
        rm[used] = np.arange(len(used))
        lv = lv[used]
        lf = rm[lf]
        # transfer UVs from this island's original surface (no seams inside)
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.t.geometry.TriangleMesh(
            o3d.core.Tensor(lp), o3d.core.Tensor(lt.astype(np.uint32))))
        ans = scene.compute_closest_points(o3d.core.Tensor(lv.astype(np.float32)))
        qp = ans["points"].numpy().astype(np.float64)
        pid = ans["primitive_ids"].numpy().astype(np.int64)
        A3 = lp[lt[pid]].astype(np.float64)
        Q = qp
        v0 = A3[:, 1] - A3[:, 0]
        v1 = A3[:, 2] - A3[:, 0]
        v2 = Q - A3[:, 0]
        d00 = (v0 * v0).sum(1)
        d01 = (v0 * v1).sum(1)
        d11 = (v1 * v1).sum(1)
        d20 = (v2 * v0).sum(1)
        d21 = (v2 * v1).sum(1)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-20)
        b1 = (d11 * d20 - d01 * d21) / den
        b2 = (d00 * d21 - d01 * d20) / den
        b = np.stack([1 - b1 - b2, b1, b2], 1)
        b = np.clip(b, 0, 1)
        b /= np.maximum(b.sum(1, keepdims=True), 1e-9)
        luv2 = np.einsum("nc,ncd->nd", b, luv[lt[pid]])
    all_pos.append(lv)
    all_uv.append(luv2)
    all_tri.append(lf + off)
    off += len(lv)
    if ci % 8 == 0:
        print(f"  island {ci:3d}: {len(fs):8d} -> {len(lf):6d} tris, {len(lv):6d} verts")

v2 = np.concatenate(all_pos).astype(np.float32)
uv2 = np.concatenate(all_uv).astype(np.float32)
f2 = np.concatenate(all_tri)
print("preview", v2.shape, f2.shape, "idx max", f2.max())

p = v2[f2].astype(np.float64)
u = uv2[f2].astype(np.float64)
e3 = np.linalg.norm(p - np.roll(p, -1, axis=1), axis=2)
e2 = np.linalg.norm(u - np.roll(u, -1, axis=1), axis=2)
ratio = e2 / np.maximum(e3, 1e-9)
print("uv/3d edge ratio p50/p99/p99.9/max:",
      np.percentile(ratio, [50, 99, 99.9, 100]).round(2))

# validation against proxy colors
pnp = np.load(PROXY)
from scipy.spatial import cKDTree
_, nn = cKDTree(pnp["pos"]).query(v2, k=1, workers=-1)
ref = linear_rgb_to_oklab(pnp["col"][nn])
from PIL import Image
atlas = np.asarray(Image.open(ATLAS).convert("RGB")).astype(np.float32) / 255.0
H, W = atlas.shape[:2]
x = np.clip(uv2[:, 0], 0, 1) * W - 0.5
y = np.clip(uv2[:, 1], 0, 1) * H - 0.5
x0 = np.clip(np.floor(x).astype(int), 0, W - 1)
y0 = np.clip(np.floor(y).astype(int), 0, H - 1)
fx = (x - x0)[:, None]
fy = (y - y0)[:, None]
x1 = np.clip(x0 + 1, 0, W - 1)
y1 = np.clip(y0 + 1, 0, H - 1)
cc = (atlas[y0, x0] * (1 - fx) * (1 - fy) + atlas[y0, x1] * fx * (1 - fy) +
      atlas[y1, x0] * (1 - fx) * fy + atlas[y1, x1] * fx * fy)
got = linear_rgb_to_oklab(srgb_to_linear(cc))
de = oklab_delta_e(ref, got)
print("preview UV validation dE mean %.4f p95 %.4f max %.3f" %
      (de.mean(), np.percentile(de, 95), de.max()))

mn = v2.min(0).astype(np.float32)
mx = v2.max(0).astype(np.float32)
posq = np.round((v2 - mn) / np.maximum(mx - mn, 1e-9) * 65535).astype(np.uint16)
uvq = np.round(np.clip(uv2, 0, 1) * 65535).astype(np.uint16)
idx = f2.astype(np.uint32)

head = struct.pack("<4sII", b"NVP1", len(v2), len(f2))
head += mn.astype("<f4").tobytes() + mx.astype("<f4").tobytes()
blob = bytearray(head)
blob += posq.tobytes()
blob += uvq.tobytes()
blob += b"\0" * ((-len(blob)) % 4)
blob += idx.tobytes()
OUT.write_bytes(blob)
print("wrote", OUT, f"{len(blob)/1e6:.2f} MB")
json.dump({"nverts": int(len(v2)), "ntris": int(len(f2)),
           "min": mn.tolist(), "max": mx.tolist(),
           "bytes": len(blob), "uv_de_mean": float(de.mean())},
          open(OUT.with_suffix(".json"), "w"), indent=2)
