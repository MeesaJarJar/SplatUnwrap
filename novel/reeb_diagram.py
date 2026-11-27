"""Four-panel explainer for the Reeb-style anatomical unwrap."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/case004"
BG = "#0a0b0d"
TEXT = "#e9e7e2"
MUTED = "#8e9299"
GOLD = "#d9a05b"


def screen(p, cam, up=(0, 1, 0)):
    f = -np.asarray(cam, float)
    f /= np.linalg.norm(f)
    up = np.asarray(up, float)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.stack([p @ r, p @ u], 1), p @ f


def main():
    d = np.load(OUT / "reeb_data.npz", allow_pickle=True)
    field, height = d["field"], d["height"]
    flab, names, ts, counts = d["flab"], d["names"], d["ts"], d["counts"]
    src = np.load(ROOT / "work/hippo_150000.npz")
    pos, tri = src["pos"], src["tri"]
    cent = pos[tri].mean(1)
    fld = field[tri].mean(1)
    hgt = height[tri].mean(1)

    cam = np.array([1.0, 0.55, 1.0])
    xy, depth = screen(cent, cam)
    order = np.argsort(depth)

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
    lims = (xy[:, 0].min() - 0.04, xy[:, 0].max() + 0.04,
            xy[:, 1].min() - 0.04, xy[:, 1].max() + 0.04)

    ax = axs[0, 0]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.5, c=fld[order], cmap="turbo", linewidths=0)
    ax.set_aspect("equal"); ax.set_box_aspect(1)
    ax.set_title("01  FIELD", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "Geodesic distance from the tail. Limbs are branches.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[0, 1]
    ax.plot(ts, counts, color=GOLD, lw=1.6)
    ax.fill_between(ts, 0, counts, color=GOLD, alpha=0.10)
    ax.set_title("02  BRANCHES", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "Sublevel components vs height: four legs merge into one body.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(0, 1); ax.set_ylim(0, max(counts) + 1)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.set_xlabel("height", color=MUTED, fontsize=8)
    ax.set_ylabel("components", color=MUTED, fontsize=8)
    ax.grid(color="#1a1c20", lw=0.6)

    ax = axs[1, 0]
    pal = plt.cm.tab10(np.arange(len(names)) % 10)
    ax.scatter(xy[order, 0], xy[order, 1], s=0.6, c=pal[flab[order] % 10], linewidths=0)
    ax.set_aspect("equal"); ax.set_box_aspect(1)
    ax.set_title("03  ANATOMY", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "Nine named parts: tail · nose · hind L/R · fore L/R · wing L/R · torso",
            transform=ax.transAxes, color=MUTED, fontsize=8.0, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[1, 1]
    render = Image.open(OUT / "reeb_render.png").convert("RGB")
    ax.imshow(render)
    ax.set_title("04  RESULT", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "15 charts, 18 islands, 1.11% seam, ΔE 0.01795.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")

    fig.suptitle("REEB ANATOMY", x=0.035, y=0.975, ha="left",
                 color=GOLD, fontsize=22, fontweight="bold")
    fig.text(0.035, 0.938, "Topology first: field → branches → named parts → atlas",
             color=MUTED, fontsize=10)
    out = OUT / "reeb_explainer.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
