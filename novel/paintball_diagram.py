"""Four-panel explainer for the paintball atlas, built from the real run data."""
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

from novel.cross_asset import gauss_curv
from novel.paintball import fib_cams, visibility
from traditional.core import face_adjacency, grow, normals_areas

WORK = ROOT / "work"
OUT = ROOT / "out/case003"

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
    d = np.load(WORK / "c3_150000.npz")
    pos, tri = d["pos"], d["tri"]
    cent = pos[tri].mean(1)
    cams = fib_cams(24)
    vis = visibility(pos, tri, cams)
    adj = face_adjacency(tri)
    n, _ = normals_areas(cent, pos, tri)
    dots = n @ cams.T
    k = np.abs(gauss_curv(pos, tri))
    kf = np.abs(k[tri].mean(1))
    kf /= max(float(np.percentile(kf, 95)), 1e-9)
    seeds, used = [], set()
    for c in range(24):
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

    lab = grow(adj, seeds, cost, 24)
    sizes = np.bincount(lab, minlength=24)
    big = int(np.argmax(sizes))

    cam = np.array([1.0, 0.55, 1.0])
    xy, depth = screen(cent, cam)
    order = np.argsort(depth)
    pal = plt.cm.turbo(np.linspace(0.05, 0.95, 24))

    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "text.color": TEXT,
        "axes.edgecolor": "#22252a", "font.family": "DejaVu Sans",
    })
    fig, axs = plt.subplots(2, 2, figsize=(13, 11.6), dpi=150,
                            gridspec_kw=dict(wspace=0.04, hspace=0.33))
    for ax in axs.ravel():
        ax.set_facecolor(BG)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#22252a")
        ax.set_aspect("equal")
        ax.set_box_aspect(1)

    cxy, cdepth = screen(cams * 0.78, cam)
    allx = np.concatenate([xy[:, 0], cxy[:, 0]])
    ally = np.concatenate([xy[:, 1], cxy[:, 1]])
    pad = 0.04
    lims = (allx.min() - pad, allx.max() + pad, ally.min() - pad, ally.max() + pad)

    # 01 — cameras on a shell, firing inward
    ax = axs[0, 0]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.35, c="#43474e", alpha=0.35, linewidths=0)
    ax.scatter(cxy[:, 0], cxy[:, 1], s=34, c=[GOLD], edgecolors="#1a1a1a", linewidths=0.6, zorder=5)
    for c in range(24):
        fs = np.nonzero(lab == c)[0]
        if not len(fs):
            continue
        pick = fs[np.argmax(dots[fs, c])]
        p2, _ = screen(pos[tri[pick]].mean(0)[None], cam)
        if c % 3 == 0:
            ax.plot([cxy[c, 0], p2[0, 0]], [cxy[c, 1], p2[0, 1]],
                    color=pal[c], lw=0.8, alpha=0.55, zorder=4)
    ax.set_title("01  FIRE", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "24 cameras on a shell. Each ray stops at the first surface it hits.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2])
    ax.set_ylim(*lims[2:4])

    # 02 — every face assigned to its best camera
    ax = axs[0, 1]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.5, c=pal[lab[order]], linewidths=0)
    ax.set_title("02  ASSIGN", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "Each face goes to the camera that sees it most head-on and unoccluded.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2])
    ax.set_ylim(*lims[2:4])

    # 03 — one camera, one chart, one image plane
    ax = axs[1, 0]
    mask = lab == big
    ax.scatter(xy[order, 0], xy[order, 1], s=0.4, c="#2c3036", alpha=0.55, linewidths=0)
    ax.scatter(xy[mask, 0], xy[mask, 1], s=1.2, c=GOLD, linewidths=0)
    c2, _ = screen(cams[big][None] * 0.78, cam)
    ax.scatter(c2[:, 0], c2[:, 1], s=34, c=[GOLD], edgecolors="#1a1a1a", linewidths=0.6, zorder=6)
    bb = xy[mask]
    x0, y0 = bb.min(0)
    x1, y1 = bb.max(0)
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ax.plot([c2[0, 0], cx], [c2[0, 1], cy], color=GOLD, lw=0.7, alpha=0.5)
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                               edgecolor=GOLD, lw=1.0, ls="--"))
    ax.set_title("03  GROW", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "Regions grow with a curvature penalty; each becomes a camera image plane.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2])
    ax.set_ylim(*lims[2:4])

    # 04 — the atlas
    ax = axs[1, 1]
    atlas = Image.open(OUT / "c3_paintball_150_4096_atlas.png").convert("RGB").resize((700, 700))
    ax.imshow(atlas)
    ax.set_title("04  BAKE", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "27 charts packed into one 4096² atlas. No stretch inside a chart.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")

    fig.suptitle("THE PAINTBALL ATLAS", x=0.035, y=0.975, ha="left",
                 color=GOLD, fontsize=22, fontweight="bold")
    fig.text(0.035, 0.938, "Cabinet 00009 · 149,992 triangles · 24 cameras · 45.91 dB",
             color=MUTED, fontsize=10)
    out = OUT / "paintball_explainer.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
