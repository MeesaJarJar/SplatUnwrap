"""Portfolio v2: one shared partition, choose projection or ABF per chart.

No partition mixing, so no fragments: every chart comes from the same
segmentation, only its unwrap method changes.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import finalize
from novel.cross_asset import curvature_split
from novel.paintball import fib_cams
from novel.portfolio import bake_de
from novel.repair import repair
from novel.repair_matrix import labels_for
from traditional.core import (blender_unwrap, normals_areas, project_uv)

OUT = ROOT / "out/case002"


def best_cam(fs, n, cams):
    score = (n[fs] @ cams.T).mean(0)
    return int(np.argmax(score))


def run(asset, target=150_000, atlas=4096, ncam=24):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    if asset == "cabinet":
        lab = curvature_split(pos, tri, k=12)
        base = blender_unwrap(pos, tri, lab, f"{asset}_pf2_base")
        bname = "curvature"
    else:
        lab = labels_for("conformal", pos, tri)
        base = repair(pos, tri, lab, f"{asset}_pf2_base", rounds=4, thr=0.004)
        bname = "conformal+repair"
    print("partition", len(base), bname, f"{time.time()-t0:.1f}s")

    cent = pos[tri].mean(1)
    n, _ = normals_areas(cent, pos, tri)
    cams = fib_cams(ncam)
    proj = [project_uv(pos, tri, c["faces"], view=cams[best_cam(c["faces"], n, cams)])
            for c in base]
    print("projected", len(proj), f"{time.time()-t0:.1f}s")

    deA, mA, _ = bake_de(base, tri, col, atlas)
    deP, mP, _ = bake_de(proj, tri, col, atlas)
    print(f"ABF {mA:.5f}  proj {mP:.5f}")

    keep = []
    nproj = 0
    for a, p in zip(base, proj):
        if deP[p["faces"]].mean() + 0.0002 < deA[a["faces"]].mean():
            keep.append(p)
            nproj += 1
        else:
            keep.append(a)
    print(f"projection charts {nproj} / {len(base)}")

    rep = finalize(f"{asset}_portfolio2_{target // 1000}_{atlas}", pos, tri, col, keep,
                   dict(method="portfolio2", partition=bname, proj_charts=nproj,
                        de_abf=mA, de_proj=mP), atlas=atlas, out_dir=OUT)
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
