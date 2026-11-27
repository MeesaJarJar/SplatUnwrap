"""PerceptualAlloc: weight atlas area by colour detail instead of 3D area."""
from __future__ import annotations

import sys
import time
from functools import partial
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab
from novel.core import finalize
from novel.cross_asset import curvature_split
from traditional.core import blender_unwrap

OUT = ROOT / "out/case002"


def weights_for(charts, tri, col):
    w = []
    for c in charts:
        lab = linear_rgb_to_oklab(col[tri[c["faces"]]].reshape(-1, 3))
        w.append(float(lab.std(0).sum()))
    w = np.array(w)
    med = max(float(np.median(w)), 1e-9)
    return np.clip(np.sqrt(w / med), 0.7, 2.0)


def pack_weighted(charts, W, H, pad, weights):
    def place(s):
        rects = {}
        items = sorted(range(len(charts)), key=lambda i: -charts[i]["h"] * weights[i])
        x, y, shelf = pad, pad, 0.0
        for i in items:
            pw = charts[i]["w"] * s * weights[i]
            ph = charts[i]["h"] * s * weights[i]
            if x + pw > W - pad:
                x = pad
                y += shelf + pad
                shelf = 0.0
            if y + ph > H - pad:
                return None
            rects[i] = (x, y, pw, ph)
            x += pw + pad
            shelf = max(shelf, ph)
        return rects

    lo, hi, best = 0.0, 5000.0, None
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        r = place(mid)
        if r is None:
            hi = mid
        else:
            best, lo = r, mid
    if best is None:
        raise RuntimeError("alloc failed")
    for i, c in enumerate(charts):
        c["rect"] = best[i]
    return True


def run(asset, target=150_000, atlas=4096):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    labels = curvature_split(pos, tri, k=12)
    charts = blender_unwrap(pos, tri, labels, f"{asset}_{target}_alloc")
    w = weights_for(charts, tri, col)
    print("weights", np.round(w, 2), f"{time.time()-t0:.1f}s")
    rep = finalize(f"{asset}_alloc_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="curvature+alloc", weights=[float(x) for x in w]),
                   atlas=atlas, out_dir=OUT,
                   packer=partial(pack_weighted, weights=w))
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
