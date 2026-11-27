"""Why the paintball/portfolio fails on the hippogriff, from the real GLB."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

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


def uv_islands(mesh):
    if hasattr(mesh, "geometry"):
        mesh = list(mesh.geometry.values())[0]
    v = np.asarray(mesh.vertices, np.float64)
    f = np.asarray(mesh.faces, np.int64)
    uv = np.asarray(mesh.visual.uv, np.float64)
    uvf = uv[f]
    c = np.stack([f.reshape(-1),
                  np.round(uvf[..., 0].reshape(-1), 6),
                  np.round(uvf[..., 1].reshape(-1), 6)], 1)
    _, inv = np.unique(c, axis=0, return_inverse=True)
    cf = inv.reshape(-1, 3)
    edges = {}
    for i in range(len(cf)):
        for k in range(3):
            a, b = int(cf[i, k]), int(cf[i, (k + 1) % 3])
            edges.setdefault((min(a, b), max(a, b)), []).append(i)
    rows, cols = [], []
    for fs in edges.values():
        if len(fs) > 1:
            for j in range(1, len(fs)):
                rows += [fs[0], fs[j]]
                cols += [fs[j], fs[0]]
    A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(f), len(f)))
    n, lab = connected_components(A, directed=False)
    return v, f, lab, n


def main():
    d = np.load(WORK / "hippo_150000.npz")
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

    gv, gf, ilab, nisl = uv_islands(trimesh.load(ROOT / "out/case002/hippo_portfolio_150_4096.glb",
                                                process=False))
    gcent = gv[gf].mean(1)
    print("islands", nisl)

    cam = np.array([1.0, 0.55, 1.0])
    xy, depth = screen(cent, cam)
    order = np.argsort(depth)
    cxy, _ = screen(cams * 0.82, cam)
    gxy, gdepth = screen(gcent, cam)
    gorder = np.argsort(gdepth)
    pal = plt.cm.turbo(np.linspace(0.05, 0.95, 24))
    icol = plt.cm.turbo((ilab * 0.61803398875) % 1.0)

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#22252a",
                         "font.family": "DejaVu Sans"})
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
    allx = np.concatenate([xy[:, 0], cxy[:, 0]])
    ally = np.concatenate([xy[:, 1], cxy[:, 1]])
    lims = (allx.min() - 0.04, allx.max() + 0.04, ally.min() - 0.04, ally.max() + 0.04)

    ax = axs[0, 0]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.35, c="#43474e", alpha=0.32, linewidths=0)
    ax.scatter(cxy[:, 0], cxy[:, 1], s=32, c=[GOLD], edgecolors="#1a1a1a", linewidths=0.6, zorder=5)
    for c in range(24):
        fs = np.nonzero(lab == c)[0]
        if not len(fs) or c % 3:
            continue
        pick = fs[np.argmax(dots[fs, c])]
        p2, _ = screen(pos[tri[pick]].mean(0)[None], cam)
        ax.plot([cxy[c, 0], p2[0, 0]], [cxy[c, 1], p2[0, 1]],
                color=pal[c], lw=0.8, alpha=0.55)
    ax.set_title("01  FIRE", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "24 cameras, same shell as the cabinet.", transform=ax.transAxes,
            color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[0, 1]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.5, c=pal[lab[order]], linewidths=0)
    ax.set_title("02  ASSIGN", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "The torso is split across many cameras; the boundaries are dense.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[1, 0]
    mask = lab == big
    ax.scatter(xy[order, 0], xy[order, 1], s=0.4, c="#2c3036", alpha=0.55, linewidths=0)
    ax.scatter(xy[mask, 0], xy[mask, 1], s=1.0, c=GOLD, linewidths=0)
    c2, _ = screen(cams[big][None] * 0.82, cam)
    ax.scatter(c2[:, 0], c2[:, 1], s=32, c=[GOLD], edgecolors="#1a1a1a", linewidths=0.6, zorder=6)
    bb = xy[mask]
    x0, y0 = bb.min(0); x1, y1 = bb.max(0)
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ax.plot([c2[0, 0], cx], [c2[0, 1], cy], color=GOLD, lw=0.6, alpha=0.45)
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, edgecolor=GOLD, lw=1.0, ls="--"))
    ax.set_title("03  ONE REGION", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, "A valid camera chart — but it cannot cover the torso alone.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")
    ax.set_xlim(*lims[0:2]); ax.set_ylim(*lims[2:4])

    ax = axs[1, 1]
    ax.scatter(gxy[gorder, 0], gxy[gorder, 1], s=0.6, c=icol[gorder], linewidths=0)
    ax.set_title("04  FRAGMENT", loc="left", color=GOLD, fontsize=13, fontweight="bold", pad=14)
    ax.text(0.0, -0.10, f"{nisl:,} UV islands after mixing paintball with conformal.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, va="top")

    fig.suptitle("WHY IT FAILS ON THE HIPPOGRIFF", x=0.035, y=0.975, ha="left",
                 color=GOLD, fontsize=22, fontweight="bold")
    fig.text(0.035, 0.938, "Same 24-camera paintball · portfolio ΔE 0.0131 · 33.1 dB · 8,991 islands",
             color=MUTED, fontsize=10)
    out = OUT / "hippo_fragmentation.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
