"""Auction v2: global coordinate descent on measured ΔE, re-packing every bid."""
from __future__ import annotations

import sys
import time
from functools import partial
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab, oklab_delta_e, srgb_to_linear
from isochroma.pipeline import sample_bilinear
from novel.alloc import pack_weighted
from novel.core import finalize
from novel.cross_asset import curvature_split
from traditional.core import PAD, bake_atlas, blender_unwrap

OUT = ROOT / "out/case002"


def global_de(charts, tri, col, uv, img):
    lin = srgb_to_linear(img.astype(np.float32) / 255.0)
    fu = uv.mean(1)
    got = sample_bilinear(lin, fu[:, 0], fu[:, 1])
    de = oklab_delta_e(linear_rgb_to_oklab(col[tri].mean(1)), linear_rgb_to_oklab(got))
    return float(de.mean()), de


def run(asset, target=150_000, atlas=2048, sweeps=2):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    if asset == "hippo":
        from novel.repair import repair
        from novel.repair_matrix import labels_for
        lab = labels_for("conformal", pos, tri)
        charts = repair(pos, tri, lab, "hippo_auction2_base", rounds=4, thr=0.004)
    else:
        lab = curvature_split(pos, tri, k=12)
        charts = blender_unwrap(pos, tri, lab, f"{asset}_auction2_base")
    n = len(charts)
    print("charts", n)

    def evaluate(w):
        pack_weighted(charts, atlas, atlas, PAD, w)
        uv, img = bake_atlas(charts, tri, col, W=atlas, H=atlas)
        return global_de(charts, tri, col, uv, img)[0]

    w = np.ones(n)
    best = evaluate(w)
    print(f"uniform {best:.5f}")
    for s in range(sweeps):
        for i in range(n):
            for f in (1.3, 0.77):
                w2 = w.copy()
                w2[i] = np.clip(w2[i] * f, 0.6, 2.0)
                w2 /= w2.mean()
                e = evaluate(w2)
                if e < best - 1e-6:
                    best, w = e, w2
        print(f"sweep {s}: {best:.5f} weights {np.round(w, 2)}")

    for i in range(n):
        for f in (1.12, 0.89):
            w2 = w.copy()
            w2[i] = np.clip(w2[i] * f, 0.6, 2.0)
            w2 /= w2.mean()
            e = evaluate(w2)
            if e < best - 1e-6:
                best, w = e, w2
    print(f"fine: {best:.5f} weights {np.round(w, 2)}")

    rep = finalize(f"{asset}_auction2_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="auction2", uniform=float(evaluate(np.ones(n))),
                        best=best), atlas=atlas, out_dir=OUT,
                   packer=partial(pack_weighted, weights=w))
    rep["notes"]["weights"] = [float(x) for x in w]
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=2048)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas)
