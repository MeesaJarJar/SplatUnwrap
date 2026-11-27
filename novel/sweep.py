"""Sweep / ring unwrap: skeleton branches -> (arc length, angle) strips.

Inspired by the ring diagrams: sample a curve skeleton, build a parallel-transported
frame along each branch, and parameterise every face by (s, theta) around the
nearest branch.  The blue seam is theta = pi.

Branches: head / neck / torso / tail slices of the spine, four legs, two wings.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize, path_from_pred, vertex_graph
from traditional.core import build_topo, signed_area
from scipy.sparse.csgraph import dijkstra

WORK = ROOT / "work"
OUT = ROOT / "out/case002"


def skeleton(pos, tri):
    G = vertex_graph(pos, tri)
    z = pos[:, 2]
    nose, tail = int(np.argmax(z)), int(np.argmin(z))
    _, pred = dijkstra(G, directed=False, indices=nose, return_predecessors=True)
    spine = path_from_pred(pred, nose, tail)
    if spine is None:
        raise RuntimeError("no spine")
    # split the spine by arc length into head / neck / torso / tail
    P = pos[spine]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1]
    cuts = [0.0, 0.16, 0.30, 0.86, 1.0]
    paths = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        i0 = int(np.searchsorted(cum, a * total))
        i1 = int(np.searchsorted(cum, b * total))
        if i1 - i0 > 2:
            paths.append(spine[i0:i1 + 1])
    # limbs: bottom quadrant tips + lateral wing tips, each to the spine
    y = pos[:, 1]
    ymin, ymax = float(y.min()), float(y.max())
    band = y < ymin + 0.12 * (ymax - ymin)
    mid = 0.5 * (float(z.min()) + float(z.max()))
    tips = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            m = band & (np.sign(pos[:, 0]) == sx) & (np.sign(pos[:, 2]) == sz)
            idx = np.nonzero(m)[0]
            if len(idx):
                tips.append(int(idx[np.argmin(y[idx])]))
    tips += [int(np.argmax(pos[:, 0])), int(np.argmin(pos[:, 0]))]
    spine_set = set(spine)
    for tip in tips:
        d, p = dijkstra(G, directed=False, indices=tip, return_predecessors=True)
        sv = [v for v in spine if np.isfinite(d[v])]
        dst = int(min(sv, key=lambda v: d[v]))
        path = path_from_pred(p, tip, dst)
        if path and len(path) > 2:
            for i, v in enumerate(path):
                if v in spine_set and i > 0:
                    path = path[:i + 1]
                    break
            if len(path) > 2:
                paths.append(path)
    return paths


def rot(v, axis, ang):
    axis = axis / max(np.linalg.norm(axis), 1e-12)
    c, s = np.cos(ang), np.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


def frames(P):
    """Tangent + parallel-transported normal/binormal along a polyline."""
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]
    T[0] = P[1] - P[0]
    T[-1] = P[-1] - P[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    up = np.array([0.0, 1.0, 0.0])
    n = np.cross(T[0], up)
    if np.linalg.norm(n) < 1e-6:
        n = np.cross(T[0], np.array([1.0, 0.0, 0.0]))
    n /= np.linalg.norm(n)
    N = np.zeros_like(P)
    N[0] = n
    for i in range(1, len(P)):
        n = rot(N[i - 1], np.cross(T[i - 1], T[i]),
                np.arccos(np.clip(np.dot(T[i - 1], T[i]), -1, 1)))
        n -= T[i] * np.dot(n, T[i])
        n /= max(np.linalg.norm(n), 1e-12)
        N[i] = n
    B = np.cross(T, N)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return T, N, B, s


def sweep_chart(pos, tri, fs, P):
    T, N, B, s = frames(P)
    tree = cKDTree(P)
    _, idx = tree.query(pos[tri[fs]].reshape(-1, 3), k=1, workers=-1)
    idx = idx.reshape(-1, 3)
    q = pos[tri[fs]] - P[idx]
    ss = s[idx] + (q * T[idx]).sum(2)
    th = np.arctan2((q * B[idx]).sum(2), (q * N[idx]).sum(2))
    span = th.max(1) - th.min(1)
    for i in np.nonzero(span > np.pi)[0]:
        th[i, th[i] < 0] += 2 * np.pi
    dot = (q * T[idx]).sum(2)
    radial = q - dot[..., None] * T[idx]
    r = np.median(np.linalg.norm(radial, axis=2))
    uvf = np.stack([ss, th * max(r, 1e-4)], 2)
    a3 = float(face_areas(pos, tri[fs]).sum())
    uva = float(np.abs(signed_area(uvf)).sum())
    uvf = uvf * np.sqrt(a3 / max(uva, 1e-12))
    if signed_area(uvf).sum() < 0:
        uvf[..., 1] = -uvf[..., 1]
    uvf -= uvf.reshape(-1, 2).min(0)
    return dict(faces=fs, uv_face=uvf, w=float(uvf[..., 0].max()),
                h=float(uvf[..., 1].max()), area3d=a3, kind="sweep",
                flips=int((signed_area(uvf) < 0).sum()))


def medialize(pos, tri, paths):
    """Approximate the medial axis: pair each path vertex with the nearest opposite-facing vertex."""
    p = pos[tri]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    vn = np.zeros_like(pos)
    for k in range(3):
        np.add.at(vn, tri[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    tree = cKDTree(pos)
    out = []
    for path in paths:
        P = pos[path]
        N = vn[path]
        mid = P.copy()
        for i, (q, n) in enumerate(zip(P, N)):
            cand = tree.query_ball_point(q, 0.16)
            if not cand:
                continue
            cand = np.array(cand)
            opp = cand[vn[cand] @ n < -0.3]
            if not len(opp):
                continue
            d = np.linalg.norm(pos[opp] - q, axis=1)
            mid[i] = (q + pos[opp[np.argmin(d)]]) * 0.5
        for _ in range(4):
            mid[1:-1] = 0.25 * mid[:-2] + 0.5 * mid[1:-1] + 0.25 * mid[2:]
        out.append(mid)
    return out


def run(target=150_000, atlas=4096):
    t0 = time.time()
    d = np.load(WORK / f"hippo_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    paths = skeleton(pos, tri)
    paths = medialize(pos, tri, paths)
    print("branches", len(paths), [len(p) for p in paths])
    # all samples, for face assignment
    allP = np.concatenate(paths)
    owner = np.concatenate([np.full(len(p), b) for b, p in enumerate(paths)])
    tree = cKDTree(allP)
    cent = pos[tri].mean(1)
    _, bi = tree.query(cent, k=1, workers=-1)
    face_branch = owner[bi]

    charts = []
    for b, p in enumerate(paths):
        fs = np.nonzero(face_branch == b)[0]
        if len(fs) < 8:
            continue
        ch = sweep_chart(pos, tri, fs, p)
        charts.append(ch)
        print(f"branch {b}: {len(fs)} faces, flips {ch['flips']}")
    print("charts", len(charts), "flips", sum(c["flips"] for c in charts))
    rep = finalize(f"hippo_sweep_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="sweep", branches=len(charts)), atlas=atlas, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    a = ap.parse_args()
    run(a.target, a.atlas)
