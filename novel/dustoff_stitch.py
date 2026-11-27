"""DustOff-stitch: rigidly stitch the dust fragments back into larger charts.

The 9,241 dust faces are pieces of the paintball charts, split by overlap repair.
Unfolding them into the big conformal charts re-solves their parameterisation and
loses the paintball quality (ΔE 0.0131 -> 0.0176).  This pass instead aligns each
fragment to its neighbour with a similarity transform, preserving every face's
original projection, then merges the fragments into one chart per cluster.
"""
from __future__ import annotations

import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize
from novel.dustoff import corner
from novel.seam_audit import edge_pairs, island_labels, load_face_uvs
from traditional.core import signed_area

GLB = ROOT / "out/case002/hippo_portfolio_150_4096.glb"
SRC = ROOT / "work/hippo_150000.npz"
OUT = ROOT / "out/case002"
DUST_MAX = 16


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


def main():
    t0 = time.time()
    uvf, pos, tri, col, atlas = load_face_uvs(GLB, SRC)
    lab, sizes = island_labels(uvf, tri)
    dust = sizes[lab] <= DUST_MAX
    f1, f2, a, b = edge_pairs(tri)
    print(f"islands {len(sizes)}  dust {int((sizes <= DUST_MAX).sum())} "
          f"({int(dust.sum())} faces)")

    # dust clusters
    isl = np.unique(lab[dust])
    remap = np.full(len(sizes), -1, np.int64)
    remap[isl] = np.arange(len(isl))
    rows, cols = [], []
    for x, y in zip(remap[lab[f1]], remap[lab[f2]]):
        if x >= 0 and y >= 0 and x != y:
            rows.append(x); cols.append(y)
    A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)),
                   shape=(len(isl), len(isl)))
    ncl, cl = connected_components(A, directed=False)
    cl_of_island = np.full(len(sizes), -1, np.int64)
    cl_of_island[isl] = cl

    # island graph and one shared edge per pair
    edges = {}
    nbr = defaultdict(set)
    for x, y, va, vb in zip(f1, f2, a, b):
        if dust[x] and dust[y]:
            ix, iy = int(lab[x]), int(lab[y])
            if ix != iy:
                key = (min(ix, iy), max(ix, iy))
                edges.setdefault(key, (int(x), int(y), int(va), int(vb)))
                nbr[ix].add(iy); nbr[iy].add(ix)

    new_lab = lab.copy()
    next_label = int(lab.max()) + 1
    stitched = 0
    from novel.core import coverage_count
    for c in range(ncl):
        members = list(isl[cl == c])
        if len(members) < 2:
            continue
        seed = int(members[0])
        placed = {seed}
        stack = [seed]
        cl_faces = np.nonzero(np.isin(lab, members))[0]
        orig = uvf[cl_faces].copy()
        while stack:
            i = stack.pop()
            for j in nbr[i]:
                if j in placed or cl_of_island[j] != c:
                    continue
                x, y, va, vb = edges[(min(i, j), max(i, j))]
                if lab[x] != i:
                    x, y = y, x
                Ai = uvf[x, corner(tri, x, va)]
                Bi = uvf[x, corner(tri, x, vb)]
                Aj = uvf[y, corner(tri, y, va)]
                Bj = uvf[y, corner(tri, y, vb)]
                T = similarity(Ai, Bi, Aj, Bj)
                if T is None:
                    continue
                s, R, t = T
                fs = np.nonzero(lab == j)[0]
                uvf[fs] = s * (uvf[fs] @ R.T) + t
                placed.add(j)
                stack.append(j)
        if len(placed) > 1:
            fs = np.nonzero(np.isin(lab, list(placed)))[0]
            uvc = uvf[fs].reshape(-1, 2)
            mn, mx = uvc.min(0), uvc.max(0)
            uvc = (uvc - mn) / np.maximum(mx - mn, 1e-12)
            over, cov = coverage_count(uvc, 512, 512)
            print(f"  cluster {c}: {len(placed)} islands, {len(fs)} faces, "
                  f"overlap {100*over:.2f}%")
            if over < 0.01:
                new_lab[np.isin(lab, list(placed))] = next_label
                next_label += 1
                stitched += len(fs)
            else:
                uvf[cl_faces] = orig

    charts = []
    for l in np.unique(new_lab):
        fs = np.nonzero(new_lab == l)[0]
        uv = uvf[fs]
        mn = uv.reshape(-1, 2).min(0)
        mx = uv.reshape(-1, 2).max(0)
        uv_face = uv - mn
        charts.append(dict(faces=fs, uv_face=uv_face,
                           w=max(float(mx[0] - mn[0]), 1e-6),
                           h=max(float(mx[1] - mn[1]), 1e-6),
                           area3d=float(face_areas(pos, tri[fs]).sum()),
                           kind="dustoff_stitch",
                           flips=int((signed_area(uv_face) < 0).sum())))
    print(f"charts after stitch {len(charts)}  stitched faces {stitched}")
    print("elapsed", round(time.time() - t0, 1))
    rep = finalize("hippo_dustoff_stitch_150_4096", pos, tri, col, charts,
                   dict(method="dustoff_stitch", source="hippo_portfolio_150_4096",
                        stitched_faces=int(stitched), clusters=int(ncl)),
                   atlas=atlas, out_dir=OUT)
    np.savez_compressed(OUT / "hippo_dustoff_stitch_labels.npz",
                        lab=lab, new_lab=new_lab, dust=dust)
    print("elapsed total", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    main()
