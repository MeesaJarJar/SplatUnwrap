"""Diagnostic: are the hippogriff portfolio's tiny UV islands the high-error faces?"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab, oklab_delta_e, srgb_to_linear
from isochroma.pipeline import sample_bilinear

GLB = ROOT / "out/case002/hippo_portfolio_150_4096.glb"
ATLAS = ROOT / "out/case002/hippo_portfolio_150_4096_atlas.png"
SRC = ROOT / "work/hippo_150000.npz"


def island_labels(f, uv):
    uvf = uv[f]
    key = np.concatenate([f.reshape(-1, 1).astype(float), uvf.reshape(-1, 2)], 1)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    cf = inv.reshape(-1, 3)
    e = np.concatenate([cf[:, [0, 1]], cf[:, [1, 2]], cf[:, [2, 0]]], 0)
    e.sort(1)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e = e[order]
    fid = np.repeat(np.arange(len(cf)), 3)[order]
    same = (e[1:, 0] == e[:-1, 0]) & (e[1:, 1] == e[:-1, 1])
    idx = np.nonzero(same)[0]
    A = coo_matrix((np.ones(len(idx), np.int8), (fid[idx], fid[idx + 1])),
                   shape=(len(cf), len(cf)))
    n, lab = connected_components(A, directed=False)
    return lab, np.bincount(lab)


def main():
    m = trimesh.load(GLB, process=False)
    if hasattr(m, "geometry"):
        m = list(m.geometry.values())[0]
    v = np.asarray(m.vertices, np.float64)
    f = np.asarray(m.faces, np.int64)
    uv = np.asarray(m.visual.uv, np.float64)
    print("glb", v.shape, f.shape, uv.shape)

    lab, sizes = island_labels(f, uv)
    dust = sizes[lab] <= 16
    print("dust faces", int(dust.sum()), f"{100 * dust.mean():.2f}%",
          "islands", len(sizes), "dust islands", int((sizes <= 16).sum()))

    d = np.load(SRC)
    spos, stri, scol = d["pos"], d["tri"], d["col"]
    scent = spos[stri].mean(1)
    gcent = v[f].mean(1)
    _, nn = cKDTree(scent).query(gcent, k=1, workers=-1)
    print("centroid match err", float(np.abs(scent[nn] - gcent).max()))

    lin = srgb_to_linear(np.asarray(Image.open(ATLAS).convert("RGB"), np.float32) / 255.0)
    fu = uv[f].mean(1).copy()
    fu[:, 1] = 1.0 - fu[:, 1]  # glTF export flips V relative to the baked atlas
    got = sample_bilinear(lin, fu[:, 0], fu[:, 1])
    src = scol[stri[nn]].mean(1)
    de = oklab_delta_e(linear_rgb_to_oklab(src), linear_rgb_to_oklab(got))

    print(f"all      mean {de.mean():.5f}  p50 {np.percentile(de, 50):.5f}  p95 {np.percentile(de, 95):.5f}")
    print(f"dust     mean {de[dust].mean():.5f}  p50 {np.percentile(de[dust], 50):.5f}  p95 {np.percentile(de[dust], 95):.5f}")
    print(f"non-dust mean {de[~dust].mean():.5f}  p50 {np.percentile(de[~dust], 50):.5f}  p95 {np.percentile(de[~dust], 95):.5f}")
    print("dust share of total error", f"{100 * de[dust].sum() / de.sum():.1f}%")
    print("dust share of faces", f"{100 * dust.mean():.1f}%")

    # how much would the mean improve if dust faces matched the non-dust mean?
    de_fix = de.copy()
    de_fix[dust] = de[~dust].mean()
    print(f"mean if dust were as good as the rest: {de_fix.mean():.5f}")


if __name__ == "__main__":
    main()
