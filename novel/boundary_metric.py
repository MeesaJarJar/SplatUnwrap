"""Boundary-aware colour error: centroid vs near-edge samples from the atlas."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab, oklab_delta_e, srgb_to_linear
from isochroma.pipeline import sample_bilinear
from novel.seam_audit import load_face_uvs

SRC = ROOT / "work/hippo_150000.npz"
CASES = [
    ("xatlas", ROOT / "out/case006/hippo_xatlas_4096.glb"),
    ("maxrects", ROOT / "out/case004/hippo_hybrid_maxrects_4096.glb"),
    ("hybrid", ROOT / "out/case004/hippo_hybrid_c64_d05_150_4096.glb"),
    ("conformal", ROOT / "out/case002/hippo_conformal_repair_150_4096.glb"),
    ("Reeb", ROOT / "out/case004/hippo_reeb_150_4096.glb"),
]


def main():
    rows = {}
    for name, glb in CASES:
        uvf, pos, tri, col, _ = load_face_uvs(glb, SRC)
        img = np.asarray(Image.open(glb.with_name(glb.stem + "_atlas.png"))
                         .convert("RGB"), np.float32) / 255.0
        lin = srgb_to_linear(img)
        cen = uvf.mean(1)
        src = col[tri].mean(1)
        got_c = sample_bilinear(lin, cen[:, 0], cen[:, 1])
        de_c = oklab_delta_e(linear_rgb_to_oklab(src), linear_rgb_to_oklab(got_c))
        des = []
        for k in range(3):
            p = (0.7 * uvf[:, k] + 0.15 * uvf[:, (k + 1) % 3] +
                 0.15 * uvf[:, (k + 2) % 3])
            got = sample_bilinear(lin, p[:, 0], p[:, 1])
            des.append(oklab_delta_e(linear_rgb_to_oklab(src),
                                     linear_rgb_to_oklab(got)))
        de_e = np.mean(des, axis=0)
        rows[name] = dict(centroid=float(de_c.mean()),
                          edge=float(de_e.mean()),
                          edge_p95=float(np.percentile(de_e, 95)))
        print(name, {k: round(v, 5) for k, v in rows[name].items()})

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(11, 4.8), dpi=150)
    ax.set_facecolor(BG)
    names = [c[0] for c in CASES]
    x = np.arange(len(names))
    ax.bar(x - 0.19, [rows[n]["centroid"] for n in names], 0.36,
           color="#5b6068", label="centroid")
    ax.bar(x + 0.19, [rows[n]["edge"] for n in names], 0.36,
           color=GOLD, label="near-edge")
    ax.set_xticks(x); ax.set_xticklabels(names, color=MUTED, fontsize=9)
    ax.set_ylabel("ΔE", color=MUTED, fontsize=9)
    ax.legend(frameon=False, labelcolor=MUTED, fontsize=8)
    ax.set_title("CENTROID VS NEAR-EDGE ERROR", loc="left", color=GOLD,
                 fontsize=14, fontweight="bold", pad=10)
    ax.grid(axis="y", color="#1a1c20", lw=0.6)
    ax.tick_params(colors=MUTED, labelsize=8)
    fig.tight_layout()
    out = ROOT / "out/case006/boundary_metric.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out)


if __name__ == "__main__":
    main()
