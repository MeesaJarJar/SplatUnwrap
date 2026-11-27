"""Order test at a matched 150k budget.

whole : decimate the whole retopo to 150k -> segment 8 -> ABF
parts : split the retopo into 8 -> decimate each part to ~150k total -> ABF

`parts` is the "cut first, retopo each part" order.  Because the parts are
decimated independently, their shared boundaries no longer match: that is the
trade-off this prototype measures.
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

from common.mesh import build_topo, face_areas
from novel.core import finalize
from traditional.core import (BLENDER, clean_mesh, face_adjacency, segment_spatial,
                              blender_unwrap)

WORK = ROOT / "work"
OUT = ROOT / "out/case002"
BUDGET = 150_000


def cabinet_proxy():
    d = np.load(WORK / "c2_proxy.npz")
    return d["pos"], d["tri"], d["col"]


def decimate(jobs):
    man = WORK / "c2_order_manifest.json"
    man.write_text(json.dumps(jobs, indent=2))
    subprocess.run([BLENDER, "-b", "--python", str(ROOT / "tools/remesh_parts.py"),
                    "--", str(man)], check=True)


def load_back(path):
    d = np.load(path)
    return d["pos"].astype(np.float32), d["tri"].astype(np.int32)


def boundary_len(pos, tri):
    topo = build_topo(tri, len(pos))
    b = topo.boundary_directed
    if not len(b):
        return 0.0
    f, k = b[:, 0], b[:, 1]
    return float(np.linalg.norm(pos[tri[f, k]] - pos[tri[f, (k + 1) % 3]], axis=1).sum())


def run(mode):
    t0 = time.time()
    pos, tri, col = cabinet_proxy()
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    chart, _ = segment_spatial(adj, cent, 8)
    counts = np.bincount(chart, minlength=8)
    print("parts", counts.tolist())

    jobs = []
    if mode == "whole":
        np.savez_compressed(WORK / "c2_order_whole_in.npz", pos=pos, tri=tri)
        jobs.append(dict(inp=str(WORK / "c2_order_whole_in.npz"),
                         out=str(WORK / "c2_order_whole.npz"),
                         mode="decimate", target=BUDGET))
    else:
        for c in range(8):
            fs = np.nonzero(chart == c)[0]
            v, f = clean_mesh(pos, tri[fs])
            np.savez_compressed(WORK / f"c2_order_p{c}_in.npz", pos=v, tri=f)
            target = max(4000, int(BUDGET * counts[c] / counts.sum()))
            jobs.append(dict(inp=str(WORK / f"c2_order_p{c}_in.npz"),
                             out=str(WORK / f"c2_order_p{c}.npz"),
                             mode="decimate", target=target))
    decimate(jobs)
    tree = cKDTree(pos)

    if mode == "whole":
        v, f = load_back(WORK / "c2_order_whole.npz")
        _, nn = tree.query(v, k=1, workers=-1)
        col2 = col[nn]
        a2 = face_adjacency(f)
        c2 = v[f].mean(1)
        lab, _ = segment_spatial(a2, c2, 8)
        charts = blender_unwrap(v, f, lab, "c2_order_whole_uv")
        notes = dict(order="whole retopo 150k -> split", tris=len(f),
                     budget=BUDGET)
    else:
        vs, fs, labs = [], [], []
        off = 0
        for c in range(8):
            v, f = load_back(WORK / f"c2_order_p{c}.npz")
            vs.append(v)
            fs.append(f + off)
            labs.append(np.full(len(f), c, np.int32))
            off += len(v)
        v = np.concatenate(vs)
        f = np.concatenate(fs)
        lab = np.concatenate(labs)
        _, nn = tree.query(v, k=1, workers=-1)
        col2 = col[nn]
        charts = blender_unwrap(v, f, lab, "c2_order_parts_uv")
        notes = dict(order="split source -> retopo each part 150k", tris=len(f),
                     budget=BUDGET, boundary_len=boundary_len(v, f))

    print("boundary length", boundary_len(v, f))
    rep = finalize(mode + "150", v, f, col2, charts, notes, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["whole", "parts"])
    a = ap.parse_args()
    run(a.mode)
