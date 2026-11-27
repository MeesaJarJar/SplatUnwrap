"""xatlas baseline: unwrap the source mesh with xatlas, then bake with the lab pipeline."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import xatlas
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize
from novel.seam_audit import island_labels
from traditional.core import signed_area

OUT = ROOT / "out/case006"
OUT.mkdir(parents=True, exist_ok=True)

SRC = {
    "hippo": ROOT / "work/hippo_150000.npz",
    "hippo10": ROOT / "work/hippo_10000.npz",
    "cabinet": ROOT / "work/c3_150000.npz",
}


def xatlas_uv(pos, tri):
    t0 = time.time()
    vm, idx, uv = xatlas.parametrize(pos.astype(np.float32), tri.astype(np.uint32))
    print(f"xatlas {len(tri)} faces -> {len(vm)} verts  {time.time()-t0:.1f}s")
    new_pos = pos[vm]
    new_tri = idx.astype(np.int64)
    new_uv = uv
    _, fmap = cKDTree(pos[tri].mean(1)).query(
        new_pos[new_tri].mean(1), k=1, workers=-1)
    if len(np.unique(fmap)) != len(tri):
        raise RuntimeError("xatlas face mapping is not one-to-one")
    gpos = new_pos[new_tri]
    spos = pos[tri[fmap]]
    k = ((gpos[:, :, None, :] - spos[:, None, :, :]) ** 2).sum(-1).argmin(2)
    uvf = np.zeros((len(tri), 3, 2), np.float64)
    g = new_uv[new_tri]
    for j in range(3):
        uvf[fmap, k[:, j]] = g[:, j]
    return uvf


def main(asset="hippo", atlas=4096, name=None):
    d = np.load(SRC[asset])
    pos, tri, col = d["pos"], d["tri"], d["col"]
    uvf = xatlas_uv(pos, tri)
    lab, sizes = island_labels(uvf, tri)
    print("xatlas islands", len(sizes))
    charts = []
    for l in np.unique(lab):
        fs = np.nonzero(lab == l)[0]
        uv = uvf[fs]
        if float(signed_area(uv).sum()) < 0:
            uv = uv.copy()
            uv[..., 1] = -uv[..., 1]
        mn = uv.reshape(-1, 2).min(0)
        uv = uv - mn
        charts.append(dict(faces=fs, uv_face=uv,
                           w=max(float(uv[..., 0].max()), 1e-6),
                           h=max(float(uv[..., 1].max()), 1e-6),
                           area3d=float(face_areas(pos, tri[fs]).sum()),
                           kind="xatlas",
                           flips=int((signed_area(uv) < 0).sum())))
    return finalize(name or f"{asset}_xatlas_{atlas}", pos, tri, col, charts,
                    dict(method="xatlas", asset=asset), atlas=atlas,
                    out_dir=OUT)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--asset", default="hippo", choices=list(SRC))
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    main(a.asset, a.atlas, a.name)
