"""Layered depth panorama (LDP).

Every face gets a ray from the centre to its centroid.  The number of surface
crossings in front of it is its depth layer.  Each layer is a radial graph over
the sphere, so each layer is injective even when the whole surface is not
star-shaped.  One chart per layer (equirectangular) or six cube faces per layer.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import finalize
from novel.panorama import chart_for
from traditional.core import face_adjacency

from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = ROOT / "out/case008"
OUT.mkdir(parents=True, exist_ok=True)


def load(asset):
    if asset == "sphere":
        from novel.panorama import sphere_asset
        pos, tri, col = sphere_asset()
        return pos, tri, col, np.zeros(3)
    if asset == "box":
        from novel.panorama import box_asset
        pos, tri, col = box_asset()
        return pos, tri, col, np.zeros(3)
    d = np.load(ROOT / ("work/hippo_150000.npz" if asset == "hippo" else "work/c3_150000.npz"))
    pos, tri, col = d["pos"], d["tri"], d["col"]
    m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
    return pos, tri, col, m.centroid


def face_layers(m, pos, tri, center, chunk=256, max_layers=6, eps=2e-4):
    F = len(tri)
    layer = np.zeros(F, np.int32)
    nlayers = 1
    t0 = time.time()
    for s in range(0, F, chunk):
        fs = np.arange(s, min(s + chunk, F))
        targets = pos[tri[fs]].mean(1)
        d = targets - center
        dist = np.linalg.norm(d, axis=1)
        ok = dist > 1e-9
        fs, d = fs[ok], d[ok] / dist[ok, None]
        loc, ir, it = m.ray.intersects_location(
            ray_origins=np.tile(center, (len(d), 1)), ray_directions=d,
            multiple_hits=True)
        if len(ir) == 0:
            continue
        hd = np.linalg.norm(loc - center, axis=1)
        order = np.lexsort((hd, ir))
        ir, it, hd = ir[order], it[order], hd[order]
        start = 0
        for k in range(1, len(ir) + 1):
            if k == len(ir) or ir[k] != ir[start]:
                ray = int(ir[start])
                ds = hd[start:k]
                faces = it[start:k]
                cluster = np.concatenate([[0], np.cumsum(np.diff(ds) > eps)])
                target = int(fs[ray])
                sel = np.nonzero(faces == target)[0]
                lay = int(cluster[sel[0]]) if len(sel) else 0
                layer[target] = min(lay, max_layers - 1)
                nlayers = max(nlayers, min(lay, max_layers - 1) + 1)
                start = k
        if (s // chunk) % 100 == 0:
            print(f"  {s + len(fs)}/{F} faces  layers {nlayers}  {time.time()-t0:.0f}s",
                  flush=True)
    return layer, nlayers


def cube_charts(fs, pos, tri, center, tag):
    fs = np.asarray(fs, np.int64)
    if len(fs) == 0:
        return []
    d = pos[tri[fs]] - center
    dc = d.mean(1)
    ax = np.abs(dc).argmax(1)
    out = []
    for a in range(3):
        for sgn in (-1, 1):
            m = (ax == a) & (np.sign(dc[:, a]) == sgn)
            sub = fs[m]
            if len(sub) == 0:
                continue
            dd = pos[tri[sub]] - center
            other = [i for i in range(3) if i != a]
            u = dd[..., other[0]] / np.maximum(np.abs(dd[..., a]), 1e-12)
            v = dd[..., other[1]] / np.maximum(np.abs(dd[..., a]), 1e-12)
            uv = np.stack([u, v], -1)
            mn = uv.reshape(-1, 2).min(0)
            uv = uv - mn
            out.append(dict(faces=sub, uv_face=uv,
                            w=max(float(uv[..., 0].max()), 1e-6),
                            h=max(float(uv[..., 1].max()), 1e-6),
                            area3d=float(np.linalg.norm(np.cross(
                                pos[tri[sub, 1]] - pos[tri[sub, 0]],
                                pos[tri[sub, 2]] - pos[tri[sub, 0]]), axis=1).sum() * 0.5),
                            kind=tag, flips=0))
    return out


def smooth_labels(layer, tri, nlayers, iters=3):
    adj = face_adjacency(tri)
    A = np.array([(list(row) + [row[0]] * 3)[:3] for row in adj], np.int64)
    lab = layer.copy()
    for _ in range(iters):
        counts = np.zeros((len(lab), nlayers), np.int32)
        rows = np.repeat(np.arange(len(lab)), 3)
        np.add.at(counts, (rows, lab[A].reshape(-1)), 1)
        counts[np.arange(len(lab)), lab] += 1
        lab = counts.argmax(1).astype(np.int32)
    return lab


def cleanup_layers(layer, tri, min_size=80, iters=4):
    adj = face_adjacency(tri)
    A = np.array([(list(row) + [row[0]] * 3)[:3] for row in adj], np.int64)
    lab = layer.copy()
    for it in range(iters):
        moved = 0
        for l in np.unique(lab):
            fs = np.nonzero(lab == l)[0]
            if len(fs) < min_size:
                continue
            idx = -np.ones(len(lab), np.int64)
            idx[fs] = np.arange(len(fs))
            rows, cols = [], []
            for f in fs:
                for g in A[f]:
                    if idx[g] >= 0:
                        rows.append(idx[f]); cols.append(idx[g])
            if not rows:
                continue
            n, comp = connected_components(
                coo_matrix((np.ones(len(rows), np.int8), (rows, cols)),
                           shape=(len(fs), len(fs))), directed=False)
            sizes = np.bincount(comp)
            small = np.isin(comp, np.nonzero(sizes < min_size)[0])
            for f in fs[small]:
                neigh = lab[A[f]]
                vals, cnt = np.unique(neigh[neigh != l], return_counts=True)
                if len(vals):
                    lab[f] = vals[np.argmax(cnt)]
                    moved += 1
        print(f"cleanup {it}: moved {moved}")
        if moved == 0:
            break
    return lab


def run(asset, mode="eq", atlas=4096, smooth=0, cleanup=False):
    pos, tri, col, center = load(asset)
    m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
    cache = ROOT / "work" / f"ldp_{asset}_layers.npz"
    if cache.exists():
        d = np.load(cache)
        layer, nlayers = d["layer"], int(d["nlayers"])
        print("loaded layers", cache.name)
    else:
        layer, nlayers = face_layers(m, pos, tri, center)
        np.savez_compressed(cache, layer=layer, nlayers=nlayers)
    if smooth and asset in ("hippo", "cabinet"):
        layer = smooth_labels(layer, tri, nlayers, smooth)
        print("smoothed", smooth, "counts", np.bincount(layer).tolist())
    if cleanup and asset in ("hippo", "cabinet"):
        layer = cleanup_layers(layer, tri)
        nlayers = int(layer.max()) + 1
        print("cleaned counts", np.bincount(layer).tolist())
    print("layers", nlayers, "counts", np.bincount(layer).tolist())
    charts = []
    for l in range(nlayers):
        fs = np.nonzero(layer == l)[0]
        if len(fs) == 0:
            continue
        if mode == "eq":
            charts.append(chart_for(fs, pos, tri, center, f"ldp_l{l}"))
        else:
            charts.extend(cube_charts(fs, pos, tri, center, f"ldp_cube_l{l}"))
    print("charts", len(charts))
    name = f"ldp_{asset}_{mode}_s{smooth}_c{int(cleanup)}_{atlas}"
    return finalize(name, pos, tri, col, charts,
                    dict(method="ldp", asset=asset, mode=mode,
                         layers=nlayers, counts=np.bincount(layer).tolist()),
                    atlas=atlas, out_dir=OUT)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["sphere", "box", "hippo", "cabinet"])
    ap.add_argument("--mode", choices=["eq", "cube"], default="eq")
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--smooth", type=int, default=0)
    ap.add_argument("--cleanup", action="store_true")
    a = ap.parse_args()
    run(a.asset, a.mode, a.atlas, a.smooth, a.cleanup)
