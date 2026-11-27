"""Auction Atlas: allocate texels by measured marginal ΔE, not area or variance."""
from __future__ import annotations

import sys
import time
from functools import partial
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import build_topo, linear_rgb_to_oklab, srgb_to_linear, oklab_delta_e
from isochroma.pipeline import sample_bilinear
from novel.alloc import pack_weighted
from novel.core import finalize
from novel.cross_asset import curvature_split
from novel.repair import repair
from traditional.core import ATLAS, PAD, bake_atlas, blender_unwrap

OUT = ROOT / "out/case002"


def per_chart_de(charts, tri, col, uv, img):
    lin = srgb_to_linear(img.astype(np.float32) / 255.0)
    fu = uv.mean(1)
    got = sample_bilinear(lin, fu[:, 0], fu[:, 1])
    de = oklab_delta_e(linear_rgb_to_oklab(col[tri].mean(1)), linear_rgb_to_oklab(got))
    return np.array([de[c["faces"]].mean() for c in charts])


def run(asset, target=150_000, atlas=4096, rounds=3):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    if asset == "hippo":
        # best organic base: conformal + repair
        from novel.repair_matrix import labels_for
        lab = labels_for("conformal", pos, tri)
        charts = repair(pos, tri, lab, "hippo_auction_base", rounds=4, thr=0.004)
    else:
        lab = curvature_split(pos, tri, k=12)
        charts = blender_unwrap(pos, tri, lab, "cabinet_auction_base")
    print("charts", len(charts), f"{time.time()-t0:.1f}s")

    w = np.ones(len(charts))
    for r in range(rounds):
        pack_weighted(charts, atlas, atlas, PAD, w)
        uv, img = bake_atlas(charts, tri, col, W=atlas, H=atlas)
        e1 = per_chart_de(charts, tri, col, uv, img)

        w2 = w
        small = max(512, int(atlas * 0.8))
        pack_weighted(charts, small, small, PAD, w2)
        uv2, img2 = bake_atlas(charts, tri, col, W=small, H=small)
        e2 = per_chart_de(charts, tri, col, uv2, img2)

        slope = np.maximum((e2 - e1) / (0.2 * np.maximum(w, 1e-9)), 1e-6)
        areas = np.array([float(c.get("area3d", len(c["faces"]))) for c in charts])
        bid = slope * areas
        med = float(np.median(bid))
        w = np.clip(w * np.sqrt(bid / med), 0.6, 2.0)
        w /= w.mean()
        print(f"round {r}: E {e1.mean():.5f}, weights {np.round(w,2)}")

    rep = finalize(f"{asset}_auction_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="auction", weights=[float(x) for x in w]),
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
