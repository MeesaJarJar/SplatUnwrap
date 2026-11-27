"""Cross-asset test: curvature-driven splitting and the method rule at 150k.

curvature: seeds from spatial k-means, grow with a cost of |Gaussian curvature| so
           chart boundaries land on ridges and corners (developability, not semantics).
hidetree : one branched seam.
partkit  : spatial parts.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize, hidetree
from traditional.core import (BLENDER, blender_unwrap, face_adjacency, grow,
                              segment_spatial)

WORK = ROOT / "work"
OUT = ROOT / "out/case002"
BASES = {"cabinet": WORK / "c2_proxy.npz", "hippo": WORK / "proxy150.npz"}


def load(asset, target):
    p = WORK / f"{asset}_{target}.npz"
    if p.exists():
        d = np.load(p)
        return d["pos"], d["tri"], d["col"]
    base = np.load(BASES[asset])
    rp, rt, rc = base["pos"], base["tri"], base["col"]
    if target >= len(rt):
        return rp, rt, rc
    tmp = WORK / f"{asset}_{target}_in.npz"
    np.savez_compressed(tmp, pos=rp, tri=rt)
    man = WORK / f"{asset}_{target}_man.json"
    man.write_text(json.dumps([dict(inp=str(tmp), out=str(WORK / f"{asset}_{target}_raw.npz"),
                                    mode="decimate", target=target)], indent=2))
    subprocess.run([BLENDER, "-b", "--python", str(ROOT / "tools/remesh_parts.py"),
                    "--", str(man)], check=True)
    d = np.load(WORK / f"{asset}_{target}_raw.npz")
    v, f = d["pos"], d["tri"]
    _, nn = cKDTree(rp).query(v, k=1, workers=-1)
    np.savez_compressed(p, pos=v, tri=f, col=rc[nn])
    print("built", v.shape, f.shape)
    return v, f, rc[nn]


def gauss_curv(pos, tri):
    p = pos[tri].astype(np.float64)

    def ang(a, b):
        n = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)
        return np.arccos(np.clip((a * b).sum(1) / np.maximum(n, 1e-12), -1, 1))

    a0 = ang(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    a1 = ang(p[:, 2] - p[:, 1], p[:, 0] - p[:, 1])
    a2 = ang(p[:, 0] - p[:, 2], p[:, 1] - p[:, 2])
    va = np.zeros(len(pos))
    np.add.at(va, tri[:, 0], a0)
    np.add.at(va, tri[:, 1], a1)
    np.add.at(va, tri[:, 2], a2)
    ar = np.zeros(len(pos))
    fa = face_areas(pos, tri) / 3.0
    for k in range(3):
        np.add.at(ar, tri[:, k], fa)
    return (2 * np.pi - va) / np.maximum(ar, 1e-12)


def curvature_split(pos, tri, k=12, lam=30.0):
    from sklearn.cluster import KMeans
    cent = pos[tri].mean(1)
    adj = face_adjacency(tri)
    K = gauss_curv(pos, tri)
    kf = np.abs(K[tri].mean(1))
    kf = kf / max(float(np.percentile(kf, 95)), 1e-9)
    km = KMeans(n_clusters=k, n_init=5, random_state=0).fit(cent)
    seeds = []
    for c in km.cluster_centers_:
        s = int(np.argmin(np.linalg.norm(cent - c, axis=1)))
        if s not in seeds:
            seeds.append(s)
    while len(seeds) < k:
        s = int(np.argmax(np.min([np.linalg.norm(cent - cent[q], axis=1)
                                  for q in seeds], axis=0)))
        if s not in seeds:
            seeds.append(s)
    chart = grow(adj, seeds, lambda f, g, c: 1.0 + lam * float(kf[g]), k)
    return chart


def run(asset, method, target, atlas, k=12):
    t0 = time.time()
    pos, tri, col = load(asset, target)
    name = f"{asset}_{target // 1000}_{method}_{atlas}"
    print(f"=== {name} · {len(tri)} tris ===")
    if method == "hidetree":
        charts = hidetree(pos, tri, col)
        if charts is None:
            raise SystemExit("no disk")
    elif method == "partkit":
        chart, _ = segment_spatial(face_adjacency(tri), pos[tri].mean(1), 8)
        charts = blender_unwrap(pos, tri, chart, f"{asset}_{target}_partkit")
    elif method == "curvature":
        chart = curvature_split(pos, tri, k=k)
        charts = blender_unwrap(pos, tri, chart, f"{asset}_{target}_curv{k}")
    else:
        raise ValueError(method)
    rep = finalize(name, pos, tri, col, charts, dict(asset=asset, method=method,
                                                     k=k if method == "curvature" else None),
                   atlas=atlas, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("method", choices=["hidetree", "partkit", "curvature"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--k", type=int, default=12)
    a = ap.parse_args()
    run(a.asset, a.method, a.target, a.atlas, a.k)
