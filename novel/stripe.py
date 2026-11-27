"""Stripe-pattern unwrap.

Cut the surface into a disk along the hide tree, then build a seamless (u, v):

  u = geodesic distance from the nose on the cut disk  -> surface-conforming loops
  v = harmonic function with +/-pi on the two sides of the slit -> angular coordinate

Unlike the axial sweep, u follows the skin, so the belly and the wing roots get
their own loops instead of collapsing onto one angle.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import spsolve

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import build_topo, face_areas
from novel.core import build_cut_tree, finalize, split_by_cut, vertex_graph
from traditional.core import signed_area

WORK = ROOT / "work"
OUT = ROOT / "out/case002"


def stripe(pos, tri):
    paths, cut = build_cut_tree(pos, tri)
    print("cut", len(paths), "paths", len(cut), "edges")
    op, ot, src = split_by_cut(pos, tri, cut)
    print("disk", op.shape, ot.shape)
    topo = build_topo(ot, len(op))
    b = topo.boundary_directed
    bv = np.unique(ot[b[:, 0], b[:, 1]])
    print("boundary verts", len(bv))

    # pair the two sides of the slit by the original vertex they came from
    groups = {}
    for v in bv:
        groups.setdefault(int(src[v]), []).append(int(v))
    vals = {}
    for s, vs in groups.items():
        vs = sorted(vs)
        if len(vs) == 1:
            vals[vs[0]] = 0.0
        elif len(vs) == 2:
            vals[vs[0]], vals[vs[1]] = -np.pi, np.pi
        else:
            for i, v in enumerate(vs):
                vals[v] = -np.pi + 2 * np.pi * i / (len(vs) - 1)

    # uniform Laplacian on the disk
    F = len(ot)
    e = np.concatenate([ot[:, [0, 1]], ot[:, [1, 2]], ot[:, [2, 0]]], 0)
    r = np.concatenate([e[:, 0], e[:, 1]])
    c = np.concatenate([e[:, 1], e[:, 0]])
    A = sp.coo_matrix((np.ones(len(r)), (r, c)), shape=(len(op), len(op))).tocsr()
    deg = np.asarray(A.sum(1)).ravel()
    L = sp.diags(deg) - A

    bset = np.array(sorted(vals), np.int64)
    free = np.ones(len(op), bool)
    free[bset] = False
    vb = np.array([vals[i] for i in bset])
    Lff = L[free][:, free].tocsc()
    Lfb = L[free][:, bset]
    vf = spsolve(Lff, -Lfb @ vb)
    v = np.zeros(len(op))
    v[free] = vf
    v[bset] = vb
    print("harmonic v", float(v.min()), float(v.max()))

    # geodesic u from the nose on the cut disk
    nose = int(np.argmin(np.linalg.norm(op - pos[int(np.argmax(pos[:, 2]))], axis=1)))
    G = vertex_graph(op, ot)
    d = dijkstra(G, directed=False, indices=nose)
    u = d / max(float(np.percentile(d[np.isfinite(d)], 99)), 1e-9)
    u = np.clip(u, 0, 1)
    print("u range", float(u.min()), float(u.max()))

    uv = np.stack([u, v / (2 * np.pi)], 1)
    uvf = uv[ot]
    a3 = float(face_areas(pos, tri).sum())
    uva = float(np.abs(signed_area(uvf)).sum())
    uvf = uvf * np.sqrt(a3 / max(uva, 1e-12))
    uvf -= uvf.reshape(-1, 2).min(0)
    flips = int((signed_area(uvf) < 0).sum())
    print("flips", flips)
    return [dict(faces=np.arange(len(tri)), uv_face=uvf,
                 w=float(uvf[..., 0].max()), h=float(uvf[..., 1].max()),
                 area3d=a3, kind="stripe", flips=flips)]


def run(target=150_000, atlas=4096):
    t0 = time.time()
    d = np.load(WORK / f"hippo_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    charts = stripe(pos, tri)
    rep = finalize(f"hippo_stripe_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="stripe"), atlas=atlas, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    a = ap.parse_args()
    run(a.target, a.atlas)
