"""ConeCut: place cones at curvature peaks, cut a geodesic MST through them, ABF the disk."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import dijkstra, minimum_spanning_tree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import build_topo
from novel.core import (build_cut_tree, finalize, split_by_cut, vertex_graph)
from novel.cross_asset import gauss_curv
from traditional.core import blender_unwrap, signed_area

OUT = ROOT / "out/case002"


def cone_cut(pos, tri, k=8):
    G = vertex_graph(pos, tri)
    K = np.abs(gauss_curv(pos, tri))
    cand = np.argsort(-K)[:600]
    cones = [int(cand[0])]
    for _ in range(k - 1):
        d = np.min(np.linalg.norm(pos[cand][:, None] - pos[cones][None], axis=2), axis=1)
        cones.append(int(cand[int(np.argmax(d))]))
    print("cones", len(cones))

    D = np.zeros((k, k))
    P = []
    for i, c in enumerate(cones):
        dist, pred = dijkstra(G, directed=False, indices=c, return_predecessors=True)
        P.append(pred)
        D[i] = dist[cones]
    mst = minimum_spanning_tree(D).toarray()
    cut = set()
    for i in range(k):
        for j in range(i + 1, k):
            if mst[i, j] > 0 or mst[j, i] > 0:
                v = cones[j]
                path = [v]
                while v != cones[i]:
                    v = int(P[i][v])
                    if v < 0:
                        break
                    path.append(v)
                for a, b in zip(path[:-1], path[1:]):
                    cut.add((a, b) if a < b else (b, a))
    print("cut edges", len(cut))
    return cut


def run(asset, target=150_000, atlas=4096):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    cut = cone_cut(pos, tri, k=8)
    op, ot, src = split_by_cut(pos, tri, cut)
    topo = build_topo(ot, len(op))
    nb = len(np.unique(topo.boundary_directed[:, 0]))
    print("disk", op.shape, ot.shape, "boundary faces", nb)
    uv = blender_unwrap(op, ot, np.zeros(len(ot), np.int32), f"{asset}_{target}_conedisk")
    uvf = uv[0]["uv_face"] if isinstance(uv, list) else uv
    charts = [dict(faces=np.arange(len(tri)), uv_face=uvf,
                   w=float(uvf[..., 0].max()), h=float(uvf[..., 1].max()),
                   area3d=1.0, kind="conecut",
                   flips=int((signed_area(uvf) < 0).sum()))]
    rep = finalize(f"{asset}_conecut_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="conecut", cones=8), atlas=atlas, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas)
