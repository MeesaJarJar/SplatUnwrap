"""Chart fusion: merge adjacent injective charts with a similarity transform.

Each pair of charts that share a 3D edge is aligned by the transform that maps the
shared edge onto its neighbour, then accepted only if the union's UV overlap is
below a threshold.  The goal is the hybrid's colour at a much smaller chart count.
"""
from __future__ import annotations

import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import coverage_count, finalize
from novel.seam_audit import edge_pairs, island_labels, load_face_uvs
from traditional.core import signed_area

GLB = ROOT / "out/case004/hippo_hybrid_c64_d05_150_4096.glb"
SRC = ROOT / "work/hippo_150000.npz"
OUT = ROOT / "out/case004"
DUST_MAX = 16


def corner(tri, f, v):
    return int(np.where(tri[f] == v)[0][0])


def similarity(Ai, Bi, Aj, Bj):
    di, dj = Bi - Ai, Bj - Aj
    si, sj = np.linalg.norm(di), np.linalg.norm(dj)
    if si < 1e-12 or sj < 1e-12:
        return None
    c = float(np.dot(di, dj) / (si * sj))
    sn = float((dj[0] * di[1] - dj[1] * di[0]) / (si * sj))
    R = np.array([[c, -sn], [sn, c]])
    s = si / sj
    t = Ai - s * (R @ Aj)
    return s, R, t


def main(max_pairs=4000, overlap_thr=0.004):
    t0 = time.time()
    uvf, pos, tri, col, atlas = load_face_uvs(GLB, SRC)
    lab, sizes = island_labels(uvf, tri)
    f1, f2, a, b = edge_pairs(tri)
    pair_edges = defaultdict(list)
    for x, y, va, vb in zip(f1, f2, a, b):
        i, j = int(lab[x]), int(lab[y])
        if i != j:
            key = (min(i, j), max(i, j))
            pair_edges[key].append((int(x), int(y), int(va), int(vb)))
    print(f"islands {len(sizes)}  adjacent pairs {len(pair_edges)}", flush=True)

    parent = np.arange(len(sizes))
    root_of_face = lab.copy()

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return int(x)

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx
            root_of_face[root_of_face == ry] = rx
        return rx

    accepted = 0
    for k, ((i, j), edges) in enumerate(
            sorted(pair_edges.items(), key=lambda kv: -len(kv[1]))[:max_pairs]):
        ri, rj = find(i), find(j)
        if ri == rj:
            continue
        x, y, va, vb = edges[0]
        Ai = uvf[x, corner(tri, x, va)]
        Bi = uvf[x, corner(tri, x, vb)]
        Aj = uvf[y, corner(tri, y, va)]
        Bj = uvf[y, corner(tri, y, vb)]
        T = similarity(Ai, Bi, Aj, Bj)
        if T is None:
            continue
        s, R, t = T
        fs_i = np.nonzero(root_of_face == ri)[0]
        fs_j = np.nonzero(root_of_face == rj)[0]
        trial_j = s * (uvf[fs_j] @ R.T) + t
        allf = np.concatenate([uvf[fs_i].reshape(-1, 2),
                               trial_j.reshape(-1, 2)])
        mn, mx = allf.min(0), allf.max(0)
        uvn = (allf - mn) / np.maximum(mx - mn, 1e-12)
        over, _ = coverage_count(uvn, 512, 512)
        if over <= overlap_thr:
            uvf[fs_j] = trial_j
            union(i, j)
            accepted += 1
        if (k + 1) % 100 == 0:
            print(f"  {k+1} pairs, accepted {accepted}, {time.time()-t0:.1f}s", flush=True)

    groups = root_of_face
    print(f"accepted {accepted}  charts {len(np.unique(groups))}  "
          f"{time.time()-t0:.1f}s", flush=True)

    # chained transforms drift; normalise each group to the median UV-per-3D
    # density so the packer sees bounded rectangles with consistent texel size
    gl = []
    for g in np.unique(groups):
        fs = np.nonzero(groups == g)[0]
        auv = float(np.abs(signed_area(uvf[fs])).sum())
        a3 = float(face_areas(pos, tri[fs]).sum())
        if auv > 1e-14 and a3 > 1e-14:
            gl.append(auv / a3)
    ratio = float(np.median(gl)) if gl else 1.0
    print("median uv/3d", ratio)

    charts = []
    for g in np.unique(groups):
        fs = np.nonzero(groups == g)[0]
        uv = uvf[fs].copy()
        auv = float(np.abs(signed_area(uv)).sum())
        a3 = float(face_areas(pos, tri[fs]).sum())
        if auv > 1e-14:
            uv *= np.sqrt(a3 * ratio / auv)
        if float(signed_area(uv).sum()) < 0:
            uv[..., 1] = -uv[..., 1]
        mn = uv.reshape(-1, 2).min(0)
        uv = uv - mn
        charts.append(dict(faces=fs, uv_face=uv,
                           w=max(float(uv[..., 0].max()), 1e-6),
                           h=max(float(uv[..., 1].max()), 1e-6),
                           area3d=a3, kind="fused",
                           flips=int((signed_area(uv) < 0).sum())))
    print(f"charts after fusion {len(charts)}")
    return finalize("hippo_hybrid_fused_150_4096", pos, tri, col, charts,
                    dict(method="fusion", source=GLB.name, accepted=accepted,
                         charts_before=int(len(sizes)), charts_after=len(charts)),
                    atlas=atlas, out_dir=OUT)


if __name__ == "__main__":
    main()
