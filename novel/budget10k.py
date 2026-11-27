"""10k budget: retopo the cabinet to 10k, unwrap, and sweep the atlas size."""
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
from novel.core import finalize, hidetree
from traditional.core import (BLENDER, blender_unwrap, face_adjacency, project_uv,
                              segment_features, segment_spatial, segment_views,
                              normals_areas, curvature, build_topo)

WORK = ROOT / "work"
OUT = ROOT / "out/case002"
anatomy.OUT = OUT
TARGET = 10_000


def build():
    p = WORK / f"c2_{TARGET}.npz"
    if p.exists():
        d = np.load(p)
        return d["pos"], d["tri"], d["col"]
    base = np.load(WORK / "c2_proxy.npz")
    rp, rt, rc = base["pos"], base["tri"], base["col"]
    man = WORK / "c2_10k_manifest.json"
    man.write_text(json.dumps([dict(inp=str(WORK / "c2_proxy.npz"),
                                    out=str(WORK / "c2_10k_raw.npz"),
                                    mode="decimate", target=TARGET)], indent=2))
    subprocess.run([BLENDER, "-b", "--python", str(ROOT / "tools/remesh_parts.py"),
                    "--", str(man)], check=True)
    d = np.load(WORK / "c2_10k_raw.npz")
    v, f = d["pos"], d["tri"]
    _, nn = cKDTree(rp).query(v, k=1, workers=-1)
    np.savez_compressed(p, pos=v, tri=f, col=rc[nn])
    print("10k", v.shape, f.shape)
    return v, f, rc[nn]


def run(method, atlas):
    t0 = time.time()
    pos, tri, col = build()
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    nrm, _ = normals_areas(cent, pos, tri)
    name = f"k10_{method}_{atlas}"
    print(f"=== {name} · {len(tri)} tris ===")

    if method == "hidetree":
        charts = hidetree(pos, tri, col)
        if charts is None:
            raise SystemExit("no disk")
    elif method == "partkit":
        chart, _ = segment_spatial(adj, cent, 8)
        charts = blender_unwrap(pos, tri, chart, "c2_k10_partkit")
    elif method == "conformal":
        curv = curvature(build_topo(tri, len(pos)).f2f, nrm)
        chart, _ = segment_features(adj, cent, nrm, curv, 8)
        charts = blender_unwrap(pos, tri, chart, "c2_k10_conformal")
    elif method == "panels":
        chart, seeds, views = segment_views(adj, nrm, cent, 8)
        charts = blender_unwrap(pos, tri, chart, "c2_k10_panels")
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
        names = sorted(c["name"] for c in charts)
        rows = [names[i:i + 4] for i in range(0, len(names), 4)]
        from novel.anatomy import pack_rows
        rep = finalize(name, pos, tri, col, charts, dict(k=8), atlas=atlas,
                       packer=partial(pack_rows, rows=rows), out_dir=OUT)
        anatomy.write_labeled(name, charts)
        print("elapsed", round(time.time() - t0, 1))
        return rep
    else:
        raise ValueError(method)

    rep = finalize(name, pos, tri, col, charts, dict(method=method), atlas=atlas,
                   out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["hidetree", "partkit", "conformal", "panels"])
    ap.add_argument("--atlas", type=int, default=2048)
    a = ap.parse_args()
    run(a.method, a.atlas)
