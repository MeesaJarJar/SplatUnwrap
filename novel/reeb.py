"""Reeb-style anatomical unwrap.

A scalar field (geodesic distance from the tail) defines a merge tree.  Its
branches give anatomical seeds; a geodesic Voronoi assigns every face to a named
part (tail, torso, head, wings, legs), and each part is unwrapped with ABF.
This is the topology-first alternative to camera charts.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import vertex_graph
from traditional.core import blender_unwrap, face_adjacency

OUT = ROOT / "out/case004"


def field_and_seeds(pos, tri):
    G = vertex_graph(pos, tri)
    z = pos[:, 2]
    tail = int(np.argmin(z))
    nose = int(np.argmax(z))
    d, _ = dijkstra(G, directed=False, indices=tail, return_predecessors=True)
    d = d / max(float(np.nanmax(d)), 1e-9)

    y = pos[:, 1]
    band = y < y.min() + 0.12 * (y.max() - y.min())
    seeds = [("tail", tail), ("nose", nose)]
    for sx, name in ((-1, "L"), (1, "R")):
        for sz, part in ((-1, "hind"), (1, "fore")):
            m = band & (np.sign(pos[:, 0]) == sx) & (np.sign(pos[:, 2]) == sz)
            if m.any():
                idx = np.nonzero(m)[0]
                seeds.append((f"{part} {name}", int(idx[np.argmin(y[idx])])))
    seeds.append(("wing L", int(np.argmin(pos[:, 0]))))
    seeds.append(("wing R", int(np.argmax(pos[:, 0]))))
    seeds.append(("torso", int(np.argmin(np.linalg.norm(pos - pos.mean(0), axis=1)))))
    return G, d, seeds


def reeb_profile(G, field, levels=40):
    ts = np.linspace(0.0, 1.0, levels)
    counts = []
    for t in ts:
        idx = np.nonzero(field <= t)[0]
        n, _ = connected_components(G[idx][:, idx], directed=False)
        counts.append(int(n))
    return ts, np.array(counts)


def anatomy_labels(pos, tri, G, d, seeds):
    D = []
    for _, s in seeds:
        dd = dijkstra(G, directed=False, indices=s)
        D.append(dd)
    D = np.stack(D, 1)
    vlab = np.argmin(D, 1)
    counts = np.stack([vlab[tri[:, k]] for k in range(3)], 1)
    flab = np.zeros(len(tri), np.int32)
    for f in range(len(tri)):
        vals, cnt = np.unique(counts[f], return_counts=True)
        flab[f] = vals[np.argmax(cnt)]
    return flab, vlab


def run(atlas=4096):
    d = np.load(ROOT / "work/hippo_150000.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    G, field, seeds = field_and_seeds(pos, tri)
    height = (pos[:, 1] - pos[:, 1].min()) / max(float(pos[:, 1].max() - pos[:, 1].min()), 1e-9)
    ts, counts = reeb_profile(G, height)
    print("seeds", [s[0] for s in seeds], "profile", counts.tolist())
    flab, vlab = anatomy_labels(pos, tri, G, field, seeds)
    print("labels", np.bincount(flab).tolist())
    from novel.repair import repair
    charts = repair(pos, tri, flab, "reeb_anatomy", rounds=4, thr=0.004)
    print("charts", len(charts))
    from novel.core import finalize
    rep = finalize("hippo_reeb_150_4096", pos, tri, col, charts,
                   dict(method="reeb", seeds=[s[0] for s in seeds],
                        profile=counts.tolist()),
                   atlas=atlas, out_dir=OUT)
    np.savez_compressed(OUT / "reeb_data.npz", field=field, height=height,
                        flab=flab, vlab=vlab,
                        seeds=np.array([s[1] for s in seeds]),
                        names=np.array([s[0] for s in seeds]),
                        ts=ts, counts=counts)
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas", type=int, default=4096)
    a = ap.parse_args()
    run(a.atlas)
