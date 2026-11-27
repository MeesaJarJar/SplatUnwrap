"""Decimator ablation at 10k: voxel-remesh retopo vs Open3D QEM from source.

Both meshes get the same surface-barycentric colour transfer and 16-bit
encoding, so the only difference is the geometry/vertex distribution.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_rgb_to_oklab, load_glb_mesh, oklab_delta_e
from novel.reference_chain import align, closest_source_colour
from novel.vcol_glb import write_vcol_glb

OUT = ROOT / "out/case009/decimate"
OUT.mkdir(parents=True, exist_ok=True)
SRC = Path(r"C:\Users\meesa\Downloads\Royal_hippogriff(3).glb")

CASES = [
    ("voxel retopo", ROOT / "work/hippo_10000.npz"),
    ("Open3D QEM", ROOT / "work/hippo10_qem.npz"),
]
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"


def de(a, b):
    return oklab_delta_e(linear_rgb_to_oklab(a), linear_rgb_to_oklab(b))


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 10 * np.log10(1 / max(mse, 1e-12))


def main():
    src = load_glb_mesh(SRC)
    sp, sc, st = src["pos"], src["col"], src["tri"]
    rows = []
    for name, path in CASES:
        d = np.load(path)
        pos, tri = d["pos"], d["tri"]
        off = align(sp, pos)
        mesh = trimesh.Trimesh(vertices=sp + off, faces=st, process=False)
        bary, _ = closest_source_colour(mesh, sc, pos)
        true_c, _ = closest_source_colour(mesh, sc, pos[tri].mean(1))
        got = bary[tri].mean(1)
        de_c = de(got, true_c)
        # chamfer against the source surface
        sm = trimesh.Trimesh(vertices=sp + off, faces=st, process=False)
        rm = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
        a, _ = trimesh.sample.sample_surface(sm, 20000)
        b, _ = trimesh.sample.sample_surface(rm, 20000)
        from scipy.spatial import cKDTree
        d1, _ = cKDTree(a).query(b, workers=-1)
        d2, _ = cKDTree(b).query(a, workers=-1)
        chamfer = float((d1.mean() + d2.mean()) / 2)
        rows.append(dict(case=name, verts=int(len(pos)), tris=int(len(tri)),
                         de=float(de_c.mean()), psnr=float(psnr(got, true_c)),
                         chamfer=chamfer))
        print(f"{name:14} verts {len(pos):6} tris {len(tri):6} "
              f"dE {de_c.mean():.5f} PSNR {psnr(got, true_c):.2f} chamfer {chamfer:.5f}")
        p = OUT / f"hippo10_{'voxel' if 'voxel' in name else 'qem'}16.glb"
        write_vcol_glb(p, pos, tri, bary, bits=16, name=p.stem)

    json.dump(rows, open(OUT / "decimator_ablation.json", "w"), indent=2)

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), dpi=150)
    for ax, key, title in [(axs[0], "de", "direct ΔE vs source"),
                           (axs[1], "chamfer", "Chamfer to source")]:
        ax.set_facecolor(BG)
        vals = [r[key] for r in rows]
        ax.bar([r["case"] for r in rows], vals, color=["#d9a05b", "#5fb3c9"], width=0.55)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.5f}" if key == "de" else f"{v:.4f}",
                    ha="center", va="bottom", color=MUTED, fontsize=8)
        ax.set_title(title, loc="left", color=GOLD, fontsize=10, pad=6)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
    fig.suptitle("10K DECIMATOR ABLATION", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=14, fontweight="bold")
    fig.text(0.03, 0.90, "Same barycentric transfer + 16-bit encoding; only the decimator changes.",
             color=MUTED, fontsize=8)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT / "decimator_ablation.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "decimator_ablation.png")


if __name__ == "__main__":
    main()
