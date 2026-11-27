"""Cut the SOURCE into parts, retopo each part, then unwrap the parts.

This is the alternative order to Case 001/002:
  source -> part labels -> per-part voxel remesh -> merge -> ABF -> atlas

The retopo is per part, so every part gets its own closed shell and the seams are
no longer shared topology.  The prototype measures and renders that trade-off.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas, load_glb_mesh
from novel.core import finalize
from traditional.core import (BLENDER, clean_mesh, face_adjacency,
                              segment_spatial, blender_unwrap)

SRC = r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_00008_.glb"
WORK = ROOT / "work"
OUT = ROOT / "out/case002"
NAME = "splitretopo"


def main():
    t0 = time.time()
    pos, tri, _ = (lambda d: (d["pos"], d["tri"], d["col"]))(
        np.load(WORK / "c2_proxy.npz"))
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    chart, _ = segment_spatial(adj, cent, 8)
    print("labels", np.bincount(chart), f"{time.time()-t0:.1f}s")

    src = load_glb_mesh(SRC)
    sv, sf = src["pos"], src["tri"]
    print("source", sv.shape, sf.shape)

    # the scan is 999 components; keep the main shell before splitting
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([sf[:, [0, 1]], sf[:, [1, 2]], sf[:, [2, 0]]], 0)
    A = coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])),
                   shape=(len(sv), len(sv))).tocsr()
    ncomp, lab = connected_components(A, directed=False)
    sizes = np.bincount(lab)
    keep = lab == int(np.argmax(sizes))
    sf = sf[keep[sf].all(1)]
    sv, sf = clean_mesh(sv, sf)
    print(f"kept main shell of {ncomp} components:", sv.shape, sf.shape)

    rvlab = np.zeros(len(pos), np.int32)
    for c in range(8):
        rvlab[tri[chart == c].ravel()] = c
    _, nn = cKDTree(pos).query(sv, k=1, workers=-1)
    slabel = rvlab[nn]
    print("label transfer", f"{time.time()-t0:.1f}s")

    parts, areas = [], []
    for c in range(8):
        sel = (slabel == c)[sf].any(1)          # one-ring dilation across the cut
        f = sf[sel]
        v, f = clean_mesh(sv, f)
        parts.append((v, f))
        areas.append(float(face_areas(v, f).sum()))
        np.savez_compressed(WORK / f"c2_split_p{c}.npz", pos=v, tri=f)
        print(f"part {c}: {len(f)} src faces, area {areas[-1]:.4f}")

    total = sum(areas)
    manifest = []
    for c, a in enumerate(areas):
        target = max(8000, int(300_000 * a / total))
        manifest.append(dict(inp=str(WORK / f"c2_split_p{c}.npz"),
                             out=str(WORK / f"c2_split_r{c}.npz"),
                             mode="decimate",
                             voxel=0.0028, target=target))
    man = WORK / "c2_split_manifest.json"
    man.write_text(json.dumps(manifest, indent=2))
    print("remeshing parts...")
    subprocess.run([BLENDER, "-b", "--python", str(ROOT / "tools/remesh_parts.py"),
                    "--", str(man)], check=True)

    all_v, all_f, face_chart = [], [], []
    off = 0
    for c in range(8):
        d = np.load(WORK / f"c2_split_r{c}.npz")
        v, f = d["pos"], d["tri"]
        all_v.append(v)
        all_f.append(f + off)
        face_chart.append(np.full(len(f), c, np.int32))
        off += len(v)
    pos2 = np.concatenate(all_v).astype(np.float32)
    tri2 = np.concatenate(all_f).astype(np.int32)
    chart2 = np.concatenate(face_chart)
    print("merged", pos2.shape, tri2.shape, "parts", len(np.unique(chart2)))

    _, nn = cKDTree(src["pos"]).query(pos2, k=1, workers=-1)
    col2 = src["col"][nn]
    charts = blender_unwrap(pos2, tri2, chart2, "c2_splitretopo")
    print("charts", len(charts))

    sizes = np.bincount(chart2, minlength=8).tolist()
    rep = finalize(NAME, pos2, tri2, col2, charts,
                   dict(order="source -> split -> per-part retopo -> unwrap",
                        part_faces=sizes, source_faces=int(len(sf))),
                   out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    main()
