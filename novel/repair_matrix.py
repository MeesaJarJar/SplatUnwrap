"""RepairAny as the default: run every ABF method through the overlap loop."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import build_topo
from novel.anatomy import anatomy_seeds
from novel.core import finalize
from novel.cross_asset import curvature_split
from novel.repair import repair
from traditional.core import (blender_unwrap, curvature, face_adjacency, grow,
                              normals_areas, segment_features, segment_spatial,
                              segment_views)

OUT = ROOT / "out/case002"


def labels_for(method, pos, tri):
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    nrm, _ = normals_areas(cent, pos, tri)
    if method == "partkit":
        lab, _ = segment_spatial(adj, cent, 8)
        return lab
    if method == "conformal":
        cv = curvature(build_topo(tri, len(pos)).f2f, nrm)
        lab, _ = segment_features(adj, cent, nrm, cv, 8)
        return lab
    if method == "panels":
        lab, _, _ = segment_views(adj, nrm, cent, 8)
        return lab
    if method == "curvature":
        return curvature_split(pos, tri, k=12)
    if method == "anatomy":
        seeds, names = anatomy_seeds(pos, tri, cent)
        return grow(adj, seeds, lambda f, g, c: 1.0, len(seeds))
    raise ValueError(method)


def run(asset, method, target=150_000, atlas=4096, thr=0.004, raw=False):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    lab = labels_for(method, pos, tri)
    if raw:
        charts = blender_unwrap(pos, tri, lab, f"{asset}_{method}_raw_{target}")
        base = f"{asset}_{method}_raw_{target // 1000}_{atlas}"
        notes = dict(method=method + "+raw")
    else:
        tag = f"{asset}_{method}_rep{int(thr * 1000)}_{target}"
        charts = repair(pos, tri, lab, tag, rounds=4, thr=thr)
        base = f"{asset}_{method}_repair{int(thr * 1000)}_{target // 1000}_{atlas}"
        notes = dict(method=method + f"+repair{thr}")
    rep = finalize(base, pos, tri, col, charts, notes, atlas=atlas, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["hippo", "cabinet"])
    ap.add_argument("method", choices=["partkit", "conformal", "panels", "curvature", "anatomy"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--thr", type=float, default=0.02)
    ap.add_argument("--raw", action="store_true")
    a = ap.parse_args()
    run(a.asset, a.method, a.target, a.atlas, a.thr, a.raw)
