"""Transfer + encoding ablation on the same retopo mesh.

Three source->vertex colour transfers:
  existing              the pipeline's current npz colours (nearest/remesh)
  nearest vertex        nearest source vertex colour
  surface barycentric   exact closest point on the source surface

and two encodings: 8-bit and 16-bit COLOR_0.  Reports source-relative dE at
vertices and face centroids; the face term is what a renderer interpolates.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab, load_glb_mesh, oklab_delta_e
from novel.reference_chain import align, closest_source_colour
from novel.vcol_glb import write_vcol_glb

OUT = ROOT / "out/case009/transfer"
OUT.mkdir(parents=True, exist_ok=True)
SRC = Path(r"C:\Users\meesa\Downloads\Royal_hippogriff(3).glb")

CASES = [
    ("hippo150", ROOT / "work/hippo_150000.npz", ROOT / "work/hippo_150000_raw.npz"),
    ("hippo10", ROOT / "work/hippo_10000.npz", ROOT / "work/hippo_10000_raw.npz"),
]

BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"


def de(a, b):
    return oklab_delta_e(linear_rgb_to_oklab(a), linear_rgb_to_oklab(b))


def q(c, levels):
    return np.clip(np.round(c * levels), 0, levels) / levels


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 10.0 * np.log10(1.0 / max(mse, 1e-12))


def main():
    src = load_glb_mesh(SRC)
    sp, sc = src["pos"], src["col"]
    import trimesh
    from scipy.spatial import cKDTree
    rows = []
    for tag, npz, raw in CASES:
        d = np.load(npz)
        pos, tri, existing = d["pos"], d["tri"], d["col"]
        r = np.load(raw)
        if len(r["pos"]) != len(pos):
            raise RuntimeError(f"{tag}: raw has {len(r['pos'])} verts, npz {len(pos)}")
        off = align(sp, pos)
        mesh = trimesh.Trimesh(vertices=sp + off, faces=src["tri"], process=False)

        true, vdist = closest_source_colour(mesh, sc, pos)
        cent = pos[tri].mean(1)
        true_c, cdist = closest_source_colour(mesh, sc, cent)

        _, nn = cKDTree(sp + off).query(pos, k=1, workers=-1)
        maps = {
            "existing": existing,
            "nearest vertex": sc[nn],
            "surface barycentric": true,
        }
        row = dict(case=tag, verts=int(len(pos)), tris=int(len(tri)),
                   median_surface_dist=float(np.median(vdist)))
        for name, col in maps.items():
            v = de(col, true)
            f8 = de(q(col, 255)[tri].mean(1), true_c)
            f16 = de(q(col, 65535)[tri].mean(1), true_c)
            row[name] = dict(
                vertex_float=float(v.mean()),
                vertex_p95=float(np.percentile(v, 95)),
                face8=float(f8.mean()), face16=float(f16.mean()),
                face8_psnr=psnr(q(col, 255)[tri].mean(1), true_c),
                face16_psnr=psnr(q(col, 65535)[tri].mean(1), true_c))
            print(f"{tag:8} {name:20} vertex {v.mean():.5f}  "
                  f"face 8-bit {f8.mean():.5f}  16-bit {f16.mean():.5f}")
            if name != "existing":
                stem = "bary" if name.startswith("surface") else "nn"
                for bits in (8, 16):
                    p = OUT / f"{tag}_{stem}{bits}.glb"
                    write_vcol_glb(p, pos, tri, col, bits=bits,
                                   name=f"{tag}_{stem}{bits}")

        # existing colours, 16-bit, to isolate the encoding from the transfer
        p = OUT / f"{tag}_exist16.glb"
        write_vcol_glb(p, pos, tri, existing, bits=16, name=f"{tag}_exist16")
        rows.append(row)

    json.dump(rows, open(OUT / "transfer_ablation.json", "w"), indent=2)

    labels = [r["case"] for r in rows]
    methods = [("existing", "existing", "#8e9299"),
               ("nearest vertex", "nearest vertex", "#b5544a"),
               ("surface barycentric", "surface barycentric", "#5fb3c9")]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.4), dpi=150, sharey=False)
    for ax, key, title in [(axs[0], "vertex_float", "transfer error (float)"),
                           (axs[1], "face8", "8-bit face-centroid error")]:
        ax.set_facecolor(BG)
        x = np.arange(len(rows)); w = 0.26
        for i, (m, label, col) in enumerate(methods):
            vals = [r[m][key] for r in rows]
            ax.bar(x + (i - 1) * w, vals, width=w, color=col, label=label)
            for xx, v in zip(x + (i - 1) * w, vals):
                ax.text(xx, v, f"{v:.4f}", ha="center", va="bottom",
                        color=MUTED, fontsize=7)
        ax.set_xticks(x); ax.set_xticklabels(labels, color=TEXT, fontsize=8)
        ax.set_title(title, loc="left", color=GOLD, fontsize=10, pad=6)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
    axs[0].legend(frameon=False, labelcolor=MUTED, fontsize=8)
    fig.suptitle("TRANSFER + 8-BIT ENCODING", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=15, fontweight="bold")
    fig.text(0.03, 0.93, "Barycentric transfer is exact in float; 8-bit linear "
             "COLOR_0 adds the larger error.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(OUT / "transfer_ablation.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "transfer_ablation.png")


if __name__ == "__main__":
    main()
