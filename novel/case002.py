"""Case 002: run every unwrap setup on the ComfyUI cabinet GLB."""
from __future__ import annotations

import json
import sys
import time
from functools import partial
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import build_topo, load_glb_mesh
from novel import anatomy
from novel.core import finalize, hidetree, rigidnet, seamhider
from traditional.core import (ATLAS, PAD, blender_unwrap, clean_mesh, curvature,
                              face_adjacency, normals_areas, project_uv, segment_features,
                              segment_spatial, segment_views)

SRC = r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_00008_.glb"
WORK = ROOT / "work"
OUT = ROOT / "out/case002"
OUT.mkdir(parents=True, exist_ok=True)
anatomy.OUT = OUT


def build_asset():
    p = WORK / "c2_proxy.npz"
    if p.exists():
        d = np.load(p)
        return d["pos"], d["tri"], d["col"]
    print("building proxy...")
    d = np.load(WORK / "c2_remesh.npz")
    v, f = d["pos"], d["tri"]
    # Blender saved Z-up; back to glTF Y-up
    v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 0)
    A = coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])),
                   shape=(len(v), len(v))).tocsr()
    _, lab = connected_components(A, directed=False)
    sizes = np.bincount(lab)
    keep = np.isin(lab, np.nonzero(sizes >= 200)[0])
    f = f[keep[f].all(1)]
    v, f = clean_mesh(v, f)
    src = load_glb_mesh(SRC)
    tree = cKDTree(src["pos"])
    _, nn = tree.query(v, k=1, workers=-1)
    col = src["col"][nn]
    np.savez_compressed(p, pos=v, tri=f, col=col)
    print("proxy", v.shape, f.shape)
    return v, f, col


def base(pos, tri):
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    nrm, area = normals_areas(cent, pos, tri)
    return adj, cent, nrm, area


def run(method):
    t0 = time.time()
    pos, tri, col = build_asset()
    print(f"=== {method} · {len(tri)} tris ===")
    adj, cent, nrm, area = base(pos, tri)
    packer = None
    pad = PAD

    if method == "partkit":
        chart, _ = segment_spatial(adj, cent, 8)
        charts = blender_unwrap(pos, tri, chart, "c2_partkit")
        notes = dict(k=8)
    elif method == "fiveview":
        chart, _, views = segment_views(adj, nrm, cent, 6)
        charts = [project_uv(pos, tri, np.nonzero(chart == c)[0], view=views[c])
                  for c in range(6) if (chart == c).sum() >= 8]
        notes = dict(k=6)
    elif method == "conformal":
        curv = curvature(build_topo(tri, len(pos)).f2f, nrm)
        chart, _ = segment_features(adj, cent, nrm, curv, 8)
        charts = blender_unwrap(pos, tri, chart, "c2_conformal")
        notes = dict(k=8)
    elif method == "rigidnet":
        topo = build_topo(tri, len(pos))
        charts = rigidnet(pos, tri, topo.f2f, col, mode="spatial", k=256,
                          adj=adj, cent=cent)
        notes = dict(mode="spatial", k=256)
        pad = 6 if len(charts) > 500 else PAD
    elif method == "hidetree":
        charts = hidetree(pos, tri, col)
        if charts is None:
            raise SystemExit("no disk")
        notes = dict(seams="cut tree")
    elif method == "seamhider":
        charts = seamhider(pos, tri, col, adj, cent, k=8, tag="_c2")
        notes = dict(k=8)
    elif method == "panels":
        chart, seeds, views = segment_views(adj, nrm, cent, 8)
        charts = blender_unwrap(pos, tri, chart, "c2_panels")
        seen = {}
        for c in charts:
            n = nrm[c["faces"]].mean(0)
            ax = int(np.argmax(np.abs(n)))
            sg = 1 if n[ax] >= 0 else -1
            base_name = {(0, 1): "+X", (0, -1): "-X", (1, 1): "TOP",
                         (1, -1): "BOTTOM", (2, 1): "FRONT", (2, -1): "BACK"}[(ax, sg)]
            seen[base_name] = seen.get(base_name, 0) + 1
            c["name"] = base_name if seen[base_name] == 1 else f"{base_name}.{seen[base_name]}"
        names = sorted(c["name"] for c in charts)
        rows = [names[i:i + 4] for i in range(0, len(names), 4)]
        packer = partial(anatomy.pack_rows, rows=rows)
        notes = dict(k=8)
    else:
        raise ValueError(method)

    rep = finalize(method, pos, tri, col, charts, notes, pad=pad,
                   packer=packer, out_dir=OUT)
    if method == "panels":
        anatomy.write_labeled(method, charts)
        with open(OUT / f"{method}_labels.json", "w") as f:
            json.dump([dict(name=c["name"], rect=[float(x) for x in c["rect"]])
                       for c in charts], f, indent=2)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["partkit", "fiveview", "conformal",
                                       "rigidnet", "hidetree", "seamhider", "panels"])
    a = ap.parse_args()
    run(a.method)
