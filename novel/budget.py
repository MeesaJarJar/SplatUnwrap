"""Budget matrix: retopo to a target triangle count and run every unwrapper."""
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

from novel import anatomy
from novel.core import finalize, hidetree, rigidnet, seamhider
from traditional.core import (BLENDER, blender_unwrap, build_topo, curvature,
                              face_adjacency, normals_areas, project_uv,
                              segment_features, segment_spatial, segment_views)

WORK = ROOT / "work"
OUT = ROOT / "out/case002"
anatomy.OUT = OUT


def build(target):
    p = WORK / f"c2_{target}.npz"
    if p.exists():
        d = np.load(p)
        return d["pos"], d["tri"], d["col"]
    base = np.load(WORK / "c2_proxy.npz")
    rp, rt, rc = base["pos"], base["tri"], base["col"]
    man = WORK / f"c2_{target}_manifest.json"
    man.write_text(json.dumps([dict(inp=str(WORK / "c2_proxy.npz"),
                                    out=str(WORK / f"c2_{target}_raw.npz"),
                                    mode="decimate", target=target)], indent=2))
    subprocess.run([BLENDER, "-b", "--python", str(ROOT / "tools/remesh_parts.py"),
                    "--", str(man)], check=True)
    d = np.load(WORK / f"c2_{target}_raw.npz")
    v, f = d["pos"], d["tri"]
    _, nn = cKDTree(rp).query(v, k=1, workers=-1)
    np.savez_compressed(p, pos=v, tri=f, col=rc[nn])
    print("built", v.shape, f.shape)
    return v, f, rc[nn]


def run(method, target, atlas):
    t0 = time.time()
    pos, tri, col = build(target)
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    nrm, _ = normals_areas(cent, pos, tri)
    name = f"k{target // 1000}_{method}_{atlas}"
    print(f"=== {name} · {len(tri)} tris ===")

    if method == "hidetree":
        charts = hidetree(pos, tri, col)
        if charts is None:
            raise SystemExit("no disk")
    elif method == "partkit":
        chart, _ = segment_spatial(adj, cent, 8)
        charts = blender_unwrap(pos, tri, chart, f"c2_k{target}_partkit")
    elif method == "conformal":
        curv = curvature(build_topo(tri, len(pos)).f2f, nrm)
        chart, _ = segment_features(adj, cent, nrm, curv, 8)
        charts = blender_unwrap(pos, tri, chart, f"c2_k{target}_conformal")
    elif method == "panels":
        chart, seeds, views = segment_views(adj, nrm, cent, 8)
        charts = blender_unwrap(pos, tri, chart, f"c2_k{target}_panels")
        seen = {}
        for c in charts:
            n = nrm[c["faces"]].mean(0)
            ax = int(np.argmax(np.abs(n)))
            sg = 1 if n[ax] >= 0 else -1
            base = {(0, 1): "+X", (0, -1): "-X", (1, 1): "TOP",
                    (1, -1): "BOTTOM", (2, 1): "FRONT", (2, -1): "BACK"}[(ax, sg)]
            seen[base] = seen.get(base, 0) + 1
            c["name"] = base if seen[base] == 1 else f"{base}.{seen[base]}"
        from functools import partial
        from novel.anatomy import pack_rows
        names = sorted(c["name"] for c in charts)
        rows = [names[i:i + 4] for i in range(0, len(names), 4)]
        rep = finalize(name, pos, tri, col, charts, dict(k=8), atlas=atlas,
                       packer=partial(pack_rows, rows=rows), out_dir=OUT)
        anatomy.write_labeled(name, charts)
        print("elapsed", round(time.time() - t0, 1))
        return rep
    elif method == "seamhider":
        charts = seamhider(pos, tri, col, adj, cent, k=8, tag=f"_k{target}")
    elif method == "rigidnet":
        topo = build_topo(tri, len(pos))
        charts = rigidnet(pos, tri, topo.f2f, col, mode="spatial", k=256,
                          adj=adj, cent=cent)
    elif method == "fiveview":
        chart, _, views = segment_views(adj, nrm, cent, 6)
        charts = [project_uv(pos, tri, np.nonzero(chart == c)[0], view=views[c])
                  for c in range(6) if (chart == c).sum() >= 8]
    else:
        raise ValueError(method)

    rep = finalize(name, pos, tri, col, charts, dict(method=method), atlas=atlas,
                   out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["hidetree", "partkit", "conformal", "panels",
                                       "seamhider", "rigidnet", "fiveview"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=2048)
    a = ap.parse_args()
    run(a.method, a.target, a.atlas)
