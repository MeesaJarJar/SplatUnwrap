"""RepairAny: split any chart whose UVs self-overlap, re-unwrap, repeat."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import build_topo
from novel.core import (PatchRaster, bipartition, finalize)
from traditional.core import blender_unwrap


def repair(pos, tri, labels, name, rounds=4, thr=0.004, min_faces=300):
    labels = labels.astype(np.int64).copy()
    f2f = build_topo(tri, len(pos)).f2f
    raster = PatchRaster(256)
    nid = int(labels.max()) + 1
    for r in range(rounds):
        charts = blender_unwrap(pos, tri, labels, f"{name}_r{r}")
        bad = []
        for c in charts:
            if len(c["faces"]) > min_faces and raster.overlap(c["uv_face"]) > thr:
                bad.append(c)
        print(f"round {r}: {len(charts)} charts, {len(bad)} overlapping")
        if not bad:
            break
        for c in bad:
            p0, p1 = bipartition(c["faces"], f2f)
            if len(p0) < 8 or len(p1) < 8:
                continue
            labels[p1] = nid
            nid += 1
    return blender_unwrap(pos, tri, labels, f"{name}_final")


def run(asset="hippo", target=150_000, atlas=4096):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    if asset == "hippo":
        from novel.cross_asset import curvature_split
        labels = curvature_split(pos, tri, k=12)
        base = f"hippo_curv_repair_{target // 1000}_{atlas}"
    else:
        from novel.cross_asset import curvature_split
        labels = curvature_split(pos, tri, k=12)
        base = f"cabinet_curv_repair_{target // 1000}_{atlas}"
    charts = repair(pos, tri, labels, f"{asset}_repair_{target}")
    print("charts", len(charts), "flips", sum(c["flips"] for c in charts))
    rep = finalize(base, pos, tri, col, charts, dict(method="curvature+repair"),
                   atlas=atlas, out_dir=ROOT / "out/case002")
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["hippo", "cabinet"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas)
