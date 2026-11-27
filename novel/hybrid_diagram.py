"""Four-panel explainer for the hybrid injective/conformal atlas."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.paintball import fib_cams, visibility
from traditional.core import face_adjacency, grow, normals_areas
from novel.cross_asset import gauss_curv

OUT = ROOT / "out/case004"
BG = "#0a0b0d"
TEXT = "#e9e7e2"
MUTED = "#8e9299"
GOLD = "#d9a05b"
BLUE = "#4a6fa5"


def screen(p, cam, up=(0, 1, 0)):
    f = -np.asarray(cam, float)
    f /= np.linalg.norm(f)
    up = np.asarray(up, float)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.stack([p @ r, p @ u], 1), p @ f


def main():
    d = np.load(ROOT / "work/hippo_150000.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    cams = fib_cams(64)
    vis = visibility(pos, tri, cams, S=2048)
    cent = pos[tri].mean(1)
    n, _ = normals_areas(cent, pos, tri)
    dots = n @ cams.T
    adj = face_adjacency(tri)
    k = np.abs(gauss_curv(pos, tri))
    kf = np.abs(k[tri].mean(1))
    kf /= max(float(np.percentile(kf, 95)), 1e-9)
    seeds, used = [], set()
    for c in range(64):
        order = np.argsort(-np.where(vis[:, c], dots[:, c], -1e9))
        for s in order:
            if int(s) not in used:
                used.add(int(s))
                seeds.append(int(s))
                break

    def cost(f, g, c):
        dg = float(dots[g, c])
        pen = 8.0 if dg <= 0 else 0.0
        if not vis[g, c]:
            pen += 25.0
        return 1.0 + 3.0 * (1.0 - dg) + pen + 6.0 * float(kf[g])

    raw = grow(adj, seeds, cost, 64)
    injective = np.zeros(len(tri), bool)
    for c in range(64):
        injective |= (raw == c) & vis[:, c] & (dots[:, c] > 0.05)

    cam = np.array([1.0, 0.55, 1.0])
    xy, depth = screen(cent, cam)
    order = np.argsort(depth)
    pal = plt.cm.turbo(np.linspace(0.02, 0.98, 64))

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#22252a",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(2, 2, figsize=(13, 11.6), dpi=150,
                            gridspec_kw=dict(wspace=0.04, hspace=0.30))
    for ax in axs.ravel():
        ax.set_facecolor(BG)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#22252a")
        ax.set_aspect("equal")
        ax.set_box_aspect(1)
    lims = (xy[:, 0].min() - 0.04, xy[:, 0].max() + 0.04,
            xy[:, 1].min() - 0.04, xy[:, 1].max() + 0.04)

    ax = axs[0, 0]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.5, c=pal[raw[order]], linewidths=0)
    ax.set_title("01  RAW", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "64 camera regions. Connected, but the projections fold.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[0, 1]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.5, c=np.where(injective[order], GOLD, "#2c3036"),
               linewidths=0)
    ax.set_title("02  INJECTIVE", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, f"{int(injective.sum()):,} visible faces keep their camera projection.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[1, 0]
    atlas = Image.open(OUT / "hippo_hybrid_c64_d05_150_4096_atlas.png").convert("RGB")
    ax.imshow(atlas.resize((700, 700), Image.LANCZOS))
    ax.set_title("03  PACK", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "334 charts, 1,668 islands, 0.038% overlap.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")

    ax = axs[1, 1]
    render = Image.open(OUT / "hybrid_c64_render.png").convert("RGB")
    ax.imshow(render)
    ax.set_title("04  RESULT", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "ΔE 0.01037 · 35.56 dB · 7.3 MB.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")

    fig.suptitle("INJECTIVE HYBRID", x=0.035, y=0.975, ha="left",
                 color=GOLD, fontsize=22, fontweight="bold")
    fig.text(0.035, 0.938, "Visible faces: camera projection, overlap-free · occluded faces: conformal",
             color=MUTED, fontsize=10)
    out = OUT / "hybrid_explainer.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
