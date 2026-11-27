"""Case 003: the second splat reconstruction of the cabinet (ComfyUI_00009_.glb)."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import load_glb_mesh
from novel.core import finalize
from novel.cross_asset import curvature_split
from novel.portfolio import bake_de, pb_charts
from novel.repair import repair
from novel.repair_matrix import labels_for
from traditional.core import blender_unwrap, clean_mesh

SRC = r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_00009_.glb"
WORK = ROOT / "work"
OUT = ROOT / "out/case003"
OUT.mkdir(parents=True, exist_ok=True)
TARGET = 150_000


def build():
    p = WORK / "c3_150000.npz"
    if p.exists():
        d = np.load(p)
        return d["pos"], d["tri"], d["col"]
    print("remeshing splat mesh...")
    # use the generic importer/remesher, then decimate to 150k tris
    subprocess.run([r"C:\Program Files\Blender Foundation\Blender 5.1\blender.EXE",
                    "-b", "--python", str(ROOT / "tools/remesh_any.py"), "--",
                    SRC, str(WORK / "c3_remesh.npz"), "0.0028", "75000"], check=True)
    d = np.load(WORK / "c3_remesh.npz")
    v, f = d["pos"], d["tri"]
    v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)  # Z-up -> Y-up
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 0)
    A = coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])),
                   shape=(len(v), len(v))).tocsr()
    _, lab = connected_components(A, directed=False)
    sizes = np.bincount(lab)
    keep = np.isin(lab, np.nonzero(sizes >= 200)[0])
    f = f[keep[f].all(1)]
    v, f = clean_mesh(v, f)
    src = load_glb_mesh(SRC)
    _, nn = cKDTree(src["pos"]).query(v, k=1, workers=-1)
    col = src["col"][nn]
    np.savez_compressed(p, pos=v, tri=f, col=col)
    print("proxy", v.shape, f.shape)
    return v, f, col


def charts_for(method, pos, tri):
    if method == "curvature":
        lab = curvature_split(pos, tri, k=12)
        return blender_unwrap(pos, tri, lab, "c3_curv")
    if method == "conformal":
        lab = labels_for("conformal", pos, tri)
        return repair(pos, tri, lab, "c3_conf", rounds=4, thr=0.004)
    if method == "paintball":
        return pb_charts(pos, tri, tag="_c3")
    raise ValueError(method)


def run(method):
    t0 = time.time()
    pos, tri, col = build()
    print(f"=== {method} · {len(tri)} tris ===")
    if method == "portfolio":
        A = pb_charts(pos, tri, tag="_c3")
        B = charts_for("curvature", pos, tri)
        deA, mA, _ = bake_de(A, tri, col)
        deB, mB, _ = bake_de(B, tri, col)
        print(f"pb {mA:.5f}  curv {mB:.5f}")
        taken = np.zeros(len(tri), bool)
        keepA = []
        for c in A:
            if deA[c["faces"]].mean() <= deB[c["faces"]].mean():
                keepA.append(c)
                taken[c["faces"]] = True
        keepB = []
        for c in B:
            m = ~taken[c["faces"]]
            fs = c["faces"][m]
            if len(fs) < 8:
                continue
            uvf = c["uv_face"][m].copy()
            a3 = float(np.abs(np.cross(
                pos[tri[fs, 1]] - pos[tri[fs, 0]],
                pos[tri[fs, 2]] - pos[tri[fs, 0]])).sum() * 0.5)
            uva = float(np.abs(0.5 * ((uvf[:, 1, 0] - uvf[:, 0, 0]) * (uvf[:, 2, 1] - uvf[:, 0, 1]) -
                                      (uvf[:, 2, 0] - uvf[:, 0, 0]) * (uvf[:, 1, 1] - uvf[:, 0, 1]))).sum())
            uvf *= np.sqrt(a3 / max(uva, 1e-12))
            uvf -= uvf.reshape(-1, 2).min(0)
            keepB.append(dict(faces=fs, uv_face=uvf, w=float(uvf[..., 0].max()),
                              h=float(uvf[..., 1].max()), area3d=a3, kind="curv",
                              flips=0))
        charts = keepA + keepB
        print(f"kept pb {len(keepA)} / {len(A)}, curv {len(keepB)} / {len(B)}")
        rep = finalize("c3_portfolio_150_4096", pos, tri, col, charts,
                       dict(method="portfolio", paintball=len(keepA),
                            backfill=len(keepB), de_a=mA, de_b=mB),
                       atlas=4096, out_dir=OUT)
    else:
        charts = charts_for(method, pos, tri)
        rep = finalize(f"c3_{method}_150_4096", pos, tri, col, charts,
                       dict(method=method), atlas=4096, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["curvature", "conformal", "paintball", "portfolio"])
    a = ap.parse_args()
    run(a.method)
