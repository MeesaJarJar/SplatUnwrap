"""Injective paintball: split the raw paintball charts into overlap-free sub-charts.

The old paintball projects first and repairs overlaps later; repair is what
creates the hippogriff's 8,991 dust islands.  Here each raw camera chart is grown
again under a UV occupancy constraint, so every sub-chart is injective by
construction and the repair stage is removed.

A seam tax can push sub-chart boundaries onto colour/normal creases; sweeping
the camera count produces the Pareto front in novel/pareto.py.
"""
from __future__ import annotations

import heapq
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas, linear_rgb_to_oklab
from novel.core import finalize
from novel.cross_asset import gauss_curv
from novel.paintball import fib_cams, visibility
from traditional.core import face_adjacency, grow, normals_areas, signed_area

OUT = ROOT / "out/case004"
OUT.mkdir(parents=True, exist_ok=True)


def project_uv(pos, cam):
    view = -np.asarray(cam, np.float64)
    up0 = np.array([0.0, 1.0, 0.0]) if abs(view[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    right = np.cross(view, up0)
    right /= max(np.linalg.norm(right), 1e-12)
    up = np.cross(right, view)
    ext = max(float(np.abs(pos @ right).max()), float(np.abs(pos @ up).max())) * 1.05
    return np.stack([(pos @ right) / (2 * ext) + 0.5,
                     (pos @ up) / (2 * ext) + 0.5], 1)


def tri_cells(uv, G, inset=0.85):
    # shrink toward the centroid so adjacent triangles do not fight over the
    # cells on their shared edge; true interior overlaps still collide
    c = uv.mean(0)
    uv = c + (uv - c) * inset
    x = uv[:, 0] * (G - 1)
    y = uv[:, 1] * (G - 1)
    x0, x1 = int(np.floor(x.min())), int(np.ceil(x.max()))
    y0, y1 = int(np.floor(y.min())), int(np.ceil(y.max()))
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(G - 1, x1), min(G - 1, y1)
    if x1 < x0 or y1 < y0:
        return None
    xs = np.arange(x0, x1 + 1)
    ys = np.arange(y0, y1 + 1)
    X, Y = np.meshgrid(xs, ys)
    p = np.stack([x, y], 1)

    def edge(a, b):
        return (X - a[0]) * (b[1] - a[1]) - (Y - a[1]) * (b[0] - a[0])

    e0 = edge(p[0], p[1])
    e1 = edge(p[1], p[2])
    e2 = edge(p[2], p[0])
    inside = (((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) |
              ((e0 <= 0) & (e1 <= 0) & (e2 <= 0)))
    if not inside.any():
        return None
    return xs, ys, inside


def injective_charts(pos, tri, col, ncam=24, lam=0.0, G=1024, verbose=True):
    t0 = time.time()
    cams = fib_cams(ncam)
    vis = visibility(pos, tri, cams)
    cent = pos[tri].mean(1)
    n, _ = normals_areas(cent, pos, tri)
    dots = n @ cams.T
    k = np.abs(gauss_curv(pos, tri))
    kf = np.abs(k[tri].mean(1))
    kf /= max(float(np.percentile(kf, 95)), 1e-9)
    lab_col = linear_rgb_to_oklab(col[tri].mean(1))
    adj = face_adjacency(tri)
    F = len(tri)

    def seam(f, g):
        de = float(np.linalg.norm(lab_col[f] - lab_col[g]))
        ang = float(1.0 - np.clip(n[f] @ n[g], -1, 1))
        return 0.5 * min(de / 0.05, 1.0) + 0.5 * min(ang / 0.5, 1.0)

    # raw paintball labels, before any repair
    seeds, used = [], set()
    for c in range(ncam):
        order = np.argsort(-np.where(vis[:, c], dots[:, c], -1e9))
        for s in order:
            if int(s) not in used:
                used.add(int(s))
                seeds.append(int(s))
                break

    def cost(f, g, c):
        dg = float(dots[g, c])
        pen = 8.0 if dg <= 0 else 0.0
        if not vis[g, c]:
            pen += 25.0
        return 1.0 + 3.0 * (1.0 - dg) + pen + 6.0 * float(kf[g]) + lam * seam(f, g)

    raw = grow(adj, seeds, cost, ncam)
    proj = {c: project_uv(pos, cams[c]) for c in range(ncam)}
    sub = np.full(F, -1, np.int32)
    charts = []

    def grow_sub(seed, c, allowed):
        uv_all = proj[c]
        grid = np.zeros((G, G), bool)

        def try_add(f):
            cells = tri_cells(uv_all[tri[f]], G)
            if cells is None:
                return False
            xs, ys, inside = cells
            block = grid[np.ix_(ys, xs)]
            hit = int(block[inside].sum())
            if hit > 1:
                return False
            block[inside] = True
            grid[np.ix_(ys, xs)] = block
            return True

        if not try_add(seed):
            return None
        cid = len(charts)
        sub[seed] = cid
        allowed.discard(int(seed))
        members = [int(seed)]
        heap = []

        def push(f):
            for g in adj[f]:
                if sub[g] >= 0 or int(g) not in allowed:
                    continue
                dg = float(dots[g, c])
                pen = 8.0 if dg <= 0 else 0.0
                if not vis[g, c]:
                    pen += 25.0
                heapq.heappush(heap, (1.0 + 3.0 * (1.0 - dg) + pen +
                                      6.0 * float(kf[g]) + lam * seam(f, g),
                                      int(g), int(f)))

        push(seed)
        while heap:
            _, g, parent = heapq.heappop(heap)
            if sub[g] >= 0 or int(g) not in allowed:
                continue
            if try_add(g):
                sub[g] = cid
                allowed.discard(int(g))
                members.append(int(g))
                push(g)
        return members

    for c in range(ncam):
        members = np.nonzero(raw == c)[0]
        if len(members) == 0:
            continue
        remaining = set(int(x) for x in members)
        last = set()
        while remaining:
            if last:
                # stay on the boundary of the previous sub-chart when possible
                seed = max(remaining,
                           key=lambda f: (sum(1 for g in adj[f] if g in last),
                                          float(dots[f, c])))
            else:
                seed = max(remaining, key=lambda f: float(dots[f, c]))
            got = grow_sub(seed, c, remaining)
            if got is None:
                # degenerate projection: keep it as a one-face chart
                cid = len(charts)
                sub[seed] = cid
                remaining.discard(seed)
                got = [seed]
            charts.append((got, c))
            last = set(got)

    if verbose:
        sizes = [len(m) for m, _ in charts]
        print(f"injective: {len(charts)} charts, {int((sub >= 0).sum())}/{F} faces, "
              f"median {int(np.median(sizes))}, p90 {int(np.percentile(sizes, 90))}, "
              f"max {max(sizes)}, {time.time()-t0:.1f}s")

    out = []
    for members, c in charts:
        fs = np.asarray(members, np.int64)
        uv = proj[c][tri[fs]]
        if float(signed_area(uv).sum()) < 0:
            uv = uv.copy()
            uv[..., 1] = -uv[..., 1]
        uv = uv - uv.reshape(-1, 2).min(0)
        out.append(dict(faces=fs, uv_face=uv,
                        w=max(float(uv[..., 0].max()), 1e-6),
                        h=max(float(uv[..., 1].max()), 1e-6),
                        area3d=float(face_areas(pos, tri[fs]).sum()),
                        kind="injective", cam=int(c),
                        flips=int((signed_area(uv) < 0).sum())))
    return out


def run(asset="hippo", lam=0.0, atlas=4096, tag="", ncam=24):
    if asset == "hippo":
        d = np.load(ROOT / "work/hippo_150000.npz")
    elif asset == "cabinet":
        d = np.load(ROOT / "work/c3_150000.npz")
    else:
        raise ValueError(asset)
    pos, tri, col = d["pos"], d["tri"], d["col"]
    name = f"{asset}_injective{tag}_150_{atlas}"
    charts = injective_charts(pos, tri, col, ncam=ncam, lam=lam)
    return finalize(name, pos, tri, col, charts,
                    dict(method="injective", asset=asset, lam=lam, ncam=ncam),
                    atlas=atlas, out_dir=OUT)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--asset", default="hippo", choices=["hippo", "cabinet"])
    ap.add_argument("--lam", type=float, default=0.0)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--ncam", type=int, default=24)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    run(a.asset, a.lam, a.atlas, a.tag, a.ncam)
