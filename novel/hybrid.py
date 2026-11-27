"""Hybrid: injective paintball where a camera sees the surface, conformal elsewhere.

Centroid visibility only covers ~44% of the hippogriff.  For those faces a camera
projection is injective by construction, so they need no repair.  The occluded
remainder keeps the clean conformal parameterisation from the 14-island asset.
The result should keep paintball's colour accuracy without paintball's 8,991
dust islands.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas, linear_rgb_to_oklab
from novel.core import finalize
from novel.cross_asset import gauss_curv
from novel.injective import project_uv
from novel.paintball import fib_cams, visibility
from novel.seam_audit import edge_pairs, island_labels, load_face_uvs
from traditional.core import face_adjacency, grow, normals_areas, signed_area

SRC = ROOT / "work/hippo_150000.npz"
CONF = ROOT / "out/case002/hippo_conformal_repair_150_4096.glb"
OUT = ROOT / "out/case004"
OUT.mkdir(parents=True, exist_ok=True)


def main(ncam=24, atlas=4096, min_dot=0.1, src=SRC, conf=CONF, out=OUT,
         name=None, lam=0.0):
    t0 = time.time()
    d = np.load(src)
    pos, tri, col = d["pos"], d["tri"], d["col"]
    F = len(tri)
    cams = fib_cams(ncam)
    vis = visibility(pos, tri, cams, S=2048)
    cent = pos[tri].mean(1)
    n, _ = normals_areas(cent, pos, tri)
    dots = n @ cams.T
    adj = face_adjacency(tri)
    k = np.abs(gauss_curv(pos, tri))
    kf = np.abs(k[tri].mean(1))
    kf /= max(float(np.percentile(kf, 95)), 1e-9)
    lab_col = linear_rgb_to_oklab(col[tri].mean(1))

    seeds, used_seed = [], set()
    for c in range(ncam):
        order = np.argsort(-np.where(vis[:, c], dots[:, c], -1e9))
        for s in order:
            if int(s) not in used_seed:
                used_seed.add(int(s))
                seeds.append(int(s))
                break

    def seam(f, g):
        de = float(np.linalg.norm(lab_col[f] - lab_col[g]))
        ang = float(1.0 - np.clip(n[f] @ n[g], -1, 1))
        return 0.5 * min(de / 0.05, 1.0) + 0.5 * min(ang / 0.5, 1.0)

    def cost(f, g, c):
        dg = float(dots[g, c])
        pen = 8.0 if dg <= 0 else 0.0
        if not vis[g, c]:
            pen += 25.0
        return (1.0 + 3.0 * (1.0 - dg) + pen + 6.0 * float(kf[g])
                + lam * seam(f, g))

    raw = grow(adj, seeds, cost, ncam)

    f1, f2, _, _ = edge_pairs(tri)
    A = coo_matrix((np.ones(len(f1), np.int8), (f1, f2)), shape=(F, F)).tocsr()
    proj = {c: project_uv(pos, cams[c]) for c in range(ncam)}

    charts = []
    used = np.zeros(F, bool)
    for c in range(ncam):
        idx = np.nonzero((raw == c) & vis[:, c] & (dots[:, c] > min_dot))[0]
        if len(idx) == 0:
            continue
        sub = A[idx][:, idx]
        kk, lab = connected_components(sub, directed=False)
        for j in range(kk):
            fs = idx[lab == j]
            uv = proj[c][tri[fs]]
            if float(signed_area(uv).sum()) < 0:
                uv = uv.copy()
                uv[..., 1] = -uv[..., 1]
            uv = uv - uv.reshape(-1, 2).min(0)
            charts.append(dict(faces=fs, uv_face=uv,
                               w=max(float(uv[..., 0].max()), 1e-6),
                               h=max(float(uv[..., 1].max()), 1e-6),
                               area3d=float(face_areas(pos, tri[fs]).sum()),
                               kind="injective", cam=int(c),
                               flips=int((signed_area(uv) < 0).sum())))
            used[fs] = True
    print(f"injective charts {len(charts)}  faces {int(used.sum())}")

    cuv, _, _, _, _ = load_face_uvs(conf, src)
    clab, csizes = island_labels(cuv, tri)
    hidden = ~used
    hch = 0
    for l in np.unique(clab[hidden]):
        fs = np.nonzero((clab == l) & hidden)[0]
        if len(fs) == 0:
            continue
        uv = cuv[fs].copy()
        if float(signed_area(uv).sum()) < 0:
            uv[..., 1] = -uv[..., 1]
        uv = uv - uv.reshape(-1, 2).min(0)
        charts.append(dict(faces=fs, uv_face=uv,
                           w=max(float(uv[..., 0].max()), 1e-6),
                           h=max(float(uv[..., 1].max()), 1e-6),
                           area3d=float(face_areas(pos, tri[fs]).sum()),
                           kind="conformal", cam=-1,
                           flips=int((signed_area(uv) < 0).sum())))
        hch += 1
    print(f"conformal hidden charts {hch}  total {len(charts)}")

    rep = finalize(name or f"hippo_hybrid_c{ncam}_d{int(min_dot*100):02d}_l{lam}_{len(tri)}_{atlas}",
                   pos, tri, col, charts,
                   dict(method="hybrid", injective_faces=int(used.sum()),
                        injective_charts=len(charts) - hch,
                        conformal_charts=hch, ncam=ncam, min_dot=min_dot),
                   atlas=atlas, out_dir=out)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ncam", type=int, default=24)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--min-dot", type=float, default=0.1)
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--conf", default=str(CONF))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--name", default=None)
    ap.add_argument("--lam", type=float, default=0.0)
    a = ap.parse_args()
    main(a.ncam, a.atlas, a.min_dot, Path(a.src), Path(a.conf), Path(a.out),
         a.name, a.lam)
