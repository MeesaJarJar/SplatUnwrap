"""Test SplatBake: same charts, atlas painted from the real source point cloud."""
from __future__ import annotations

import sys
import time
from functools import partial
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import load_glb_mesh
from novel.core import finalize, hidetree
from novel.cross_asset import load
from novel.splatbake import splat_bake

SRC = {
    "cabinet": r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_00008_.glb",
    "hippo": r"C:\Users\meesa\Downloads\Royal_hippogriff(3).glb",
}
OUT = ROOT / "out/case002"


def run(asset, target, atlas):
    t0 = time.time()
    pos, tri, col = load(asset, target)
    charts = hidetree(pos, tri, col)
    if charts is None:
        raise SystemExit("no disk")
    src = load_glb_mesh(SRC[asset])
    print("source", src["pos"].shape, f"{time.time()-t0:.1f}s")
    name = f"{asset}_splatbake_{target // 1000}_{atlas}"
    rep = finalize(name, pos, tri, col, charts, dict(method="splatbake"),
                   atlas=atlas, out_dir=OUT,
                   baker=partial(splat_bake, pos=pos, src_pos=src["pos"],
                                 src_col=src["col"]))
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("--target", type=int, default=10_000)
    ap.add_argument("--atlas", type=int, default=2048)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas)
