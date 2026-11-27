"""Paintball v2: visibility-constrained region growing instead of per-face argmax."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import finalize
from novel.paintball import fib_cams, visibility
from traditional.core import face_adjacency, grow, normals_areas, project_uv

OUT = ROOT / "out/case002"


def run(asset, target=150_000, atlas=4096, ncam=24, repair_mode=False, curv=0.0):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    cams = fib_cams(ncam)
    print("visibility...")
    vis = visibility(pos, tri, cams)
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    n, _ = normals_areas(cent, pos, tri)
    dots = n @ cams.T
    kf = np.zeros(len(tri))
    if curv > 0:
        from novel.cross_asset import gauss_curv
        k = np.abs(gauss_curv(pos, tri))
        kf = np.abs(k[tri].mean(1))
        kf /= max(float(np.percentile(kf, 95)), 1e-9)

    seeds, used = [], set()
    for c in range(ncam):
        order = np.argsort(-np.where(vis[:, c], dots[:, c], -1e9))
        for s in order:
            if int(s) not in used:
                used.add(int(s))
                seeds.append(int(s))
                break
    print("seeds", len(seeds), f"{time.time()-t0:.1f}s")

    def cost(f, g, c):
        dg = float(dots[g, c])
        pen = 8.0 if dg <= 0 else 0.0
        if not vis[g, c]:
            pen += 25.0
        return 1.0 + 3.0 * (1.0 - dg) + pen + curv * float(kf[g])

    lab = grow(adj, seeds, cost, ncam)
    tag = f"{asset}_paintball3_c{ncam}_k{int(curv)}"
    if repair_mode:
        from novel.repair import repair
        charts = repair(pos, tri, lab, tag, rounds=3, thr=0.004)
    else:
        charts = []
        for c in range(ncam):
            fs = np.nonzero(lab == c)[0]
            if len(fs) < 8:
                continue
            charts.append(project_uv(pos, tri, fs, view=cams[c]))
    print("charts", len(charts), f"{time.time()-t0:.1f}s")

    name = tag if repair_mode else f"{asset}_paintball2_c{ncam}"
    rep = finalize(f"{name}_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method=("paintball3" if repair_mode else "paintball2"),
                        cameras=int(ncam), charts=len(charts)),
                   atlas=atlas, out_dir=OUT, pad=6)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--cameras", type=int, default=24)
    ap.add_argument("--repair", action="store_true")
    ap.add_argument("--curv", type=float, default=0.0)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas, a.cameras, a.repair, a.curv)
