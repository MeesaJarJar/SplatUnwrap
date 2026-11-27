"""Are the chart seams placed on colour/normal creases, or across smooth surface?"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab, oklab_delta_e
from traditional.core import normals_areas

CASES = [
    ("hippo paintball", "work/portfolio_pb_c24_k6_r2_charts.npz", "work/hippo_150000.npz"),
    ("hippo conformal", "work/hippo_conformal_rep_150000_final_charts.npz", "work/hippo_150000.npz"),
    ("cabinet paintball", "work/portfolio_pb_c3_c24_k6_r2_charts.npz", "work/c3_150000.npz"),
    ("cabinet curvature", "work/c3_curv_charts.npz", "work/c3_150000.npz"),
]


def seam_stats(chart_path, src_path):
    c = np.load(ROOT / chart_path)
    pos, tri, lab = c["pos"].astype(np.float64), c["tri"].astype(np.int64), c["chart"]
    s = np.load(ROOT / src_path)
    col = s["col"].astype(np.float64)
    if len(col) != len(pos):
        print("vertex mismatch", len(col), len(pos))
        return None

    cent = pos[tri].mean(1)
    n, a = normals_areas(cent, pos, tri)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], 0)
    fid = np.tile(np.arange(len(tri)), 3)
    e.sort(1)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    same = (e[1:, 0] == e[:-1, 0]) & (e[1:, 1] == e[:-1, 1])
    idx = np.nonzero(same)[0]
    f1, f2 = fid[idx], fid[idx + 1]
    a_i, b_i = e[idx, 0], e[idx, 1]
    cross = lab[f1] != lab[f2]

    length = np.linalg.norm(pos[a_i] - pos[b_i], axis=1)
    de = oklab_delta_e(linear_rgb_to_oklab(col[a_i]), linear_rgb_to_oklab(col[b_i]))
    cosn = np.clip((n[f1] * n[f2]).sum(1), -1, 1)
    angle = np.degrees(np.arccos(cosn))

    out = {}
    for tag, m in [("boundary", cross), ("interior", ~cross)]:
        w = length[m]
        out[tag] = dict(
            edges=int(m.sum()),
            length=float(w.sum()),
            de_w=float((de[m] * w).sum() / max(w.sum(), 1e-9)),
            de_p95=float(np.percentile(de[m], 95)) if m.any() else 0.0,
            angle_w=float((angle[m] * w).sum() / max(w.sum(), 1e-9)),
            angle_p95=float(np.percentile(angle[m], 95)) if m.any() else 0.0,
            frac_de_gt_01=float((de[m] > 0.1).mean()) if m.any() else 0.0,
        )
    out["seam_length"] = out["boundary"]["length"]
    out["total_edge_length"] = out["boundary"]["length"] + out["interior"]["length"]
    return out


for name, cpath, spath in CASES:
    st = seam_stats(cpath, spath)
    if st is None:
        continue
    b, i = st["boundary"], st["interior"]
    print(f"=== {name} ===")
    print(f"  seam length {b['length']:.1f}  ({100 * b['length'] / st['total_edge_length']:.2f}% of edges)")
    print(f"  colour dE across seam   {b['de_w']:.4f}   interior {i['de_w']:.4f}   ratio {b['de_w'] / max(i['de_w'], 1e-9):.2f}")
    print(f"  normal angle across seam {b['angle_w']:.1f} deg  interior {i['angle_w']:.1f} deg  ratio {b['angle_w'] / max(i['angle_w'], 1e-9):.2f}")
    print(f"  seams on strong colour edge (>0.1 dE): {100 * b['frac_de_gt_01']:.1f}%  (interior {100 * i['frac_de_gt_01']:.1f}%)")
    print()
