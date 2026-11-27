"""Compressed-atlas ladder: bytes vs source-relative SSIM/LPIPS.

Compares 4K/2K/1K/512 texture sizes, WebP90, Draco, and combinations
against the uncompressed atlas and the vertex-colour control.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image
from skimage.metrics import structural_similarity as ssim

ROOT = Path(r"D:\repos\Novel")
V4 = ROOT / "out/case004/views"
V5 = ROOT / "out/case005/views"
CV = ROOT / "out/case009/cviews"
C = ROOT / "out/case009/compress"
OUT = ROOT / "out/case009"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"


def size(name):
    return (C / name).stat().st_size / 1e6


GROUPS = [
    ("hippo 150k", V4, "gt", [
        ("atlas 4K PNG", "maxrect", V4, 8.71),
        ("4K WebP90", "h4kw", CV, size("hippo150_webp90.glb")),
        ("4K PNG + Draco", "h4kd", CV, size("hippo150_draco.glb")),
        ("2K PNG", "h2kp", CV, size("hippo150_2k.glb")),
        ("2K WebP + Draco", "h2k", CV, size("hippo150_2k_webp_draco.glb")),
        ("1K WebP + Draco", "h1k", CV, size("hippo150_1k_webp_draco.glb")),
        ("512 WebP + Draco", "h512", CV, size("hippo150_512_webp_draco.glb")),
    ]),
    ("hippo 10k", V4, "gt", [
        ("atlas 2K PNG", "atlas10", V4, 1.25),
        ("2K WebP90", "t10w", CV, size("hippo10_webp90.glb")),
        ("2K WebP + Draco", "t10wd", CV, size("hippo10_webp90_draco.glb")),
        ("1K WebP + Draco", "t10k", CV, size("hippo10_1k_webp_draco.glb")),
    ]),
    ("cabinet 150k", V5, "cab_gt9", [
        ("paintball 4K PNG", "cab_pb9", V5, 7.47),
        ("4K WebP90", "cbw", CV, size("cabinet150_webp90.glb")),
        ("4K WebP + Draco", "cbwd", CV, size("cabinet150_webp90_draco.glb")),
        ("2K WebP + Draco", "cb2k", CV, size("cabinet150_2k_webp_draco.glb")),
    ]),
]

VCOL = [
    ("hippo 150k vertex", 3.00, 0.9806, 0.0135),
    ("hippo 10k vertex", 0.20, 0.9480, 0.0590),
    ("cabinet 150k vertex", 3.00, 0.9875, 0.0132),
]


def load(path, sz=512):
    im = Image.open(path).convert("RGB").resize((sz, sz), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0


def metrics(a, b, net, dev):
    ss = float(ssim(a, b, channel_axis=2, data_range=1.0))
    ta = torch.from_numpy(a).permute(2, 0, 1)[None].to(dev) * 2 - 1
    tb = torch.from_numpy(b).permute(2, 0, 1)[None].to(dev) * 2 - 1
    with torch.no_grad():
        lp = float(net(ta, tb).item())
    return ss, lp


def main():
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    import lpips
    net = lpips.LPIPS(net="alex").to(dev).eval()
    rows = []
    for group, gt_dir, gt, items in GROUPS:
        ref_prefix, ref_dir = items[0][1], items[0][2]
        for label, prefix, vdir, mb in items:
            ss, lp, pair_ss, pair_lp = [], [], [], []
            for i in range(8):
                a = load(gt_dir / f"{gt}_{i:02d}.png")
                b = load(vdir / f"{prefix}_{i:02d}.png")
                s, l = metrics(a, b, net, dev)
                ss.append(s); lp.append(l)
                # pairwise against the uncompressed atlas, same group
                if prefix != ref_prefix:
                    r = load(ref_dir / f"{ref_prefix}_{i:02d}.png")
                    s2, l2 = metrics(r, b, net, dev)
                    pair_ss.append(s2); pair_lp.append(l2)
            row = dict(group=group, label=label, mb=float(mb),
                       ssim=float(np.mean(ss)), lpips=float(np.mean(lp)),
                       pair_ssim=float(np.mean(pair_ss)) if pair_ss else 1.0,
                       pair_lpips=float(np.mean(pair_lp)) if pair_lp else 0.0)
            rows.append(row)
            print(f"{group:14} {label:18} {mb:6.2f} MB  "
                  f"SSIM {row['ssim']:.4f}  LPIPS {row['lpips']:.4f}  "
                  f"pair {row['pair_ssim']:.4f}/{row['pair_lpips']:.4f}")

    json.dump(rows, open(OUT / "compress_eval.json", "w"), indent=2)

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    colors = {"hippo 150k": GOLD, "hippo 10k": "#5fb3c9", "cabinet 150k": "#b5544a"}
    for ax in axs:
        ax.set_facecolor(BG)
        ax.set_xscale("log")
        ax.set_xlabel("GLB size (MB, log)", color=MUTED, fontsize=9)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(color="#1a1c20", lw=0.6)

    for row in rows:
        c = colors[row["group"]]
        axs[0].scatter([row["mb"]], [row["ssim"]], s=60, c=c, zorder=4,
                       edgecolors="#1a1a1a", marker="o")
        axs[1].scatter([row["mb"]], [row["lpips"]], s=60, c=c, zorder=4,
                       edgecolors="#1a1a1a", marker="o")
        if row["group"] == "hippo 150k" and row["label"] in (
                "2K WebP + Draco", "512 WebP + Draco", "atlas 4K PNG"):
            axs[0].annotate(row["label"], (row["mb"], row["ssim"]),
                            textcoords="offset points", xytext=(6, 6),
                            color=c, fontsize=7)
    for label, mb, s, l in VCOL:
        axs[0].scatter([mb], [s], s=80, facecolors="none", edgecolors="#9d8cff",
                       marker="D", linewidths=1.4, zorder=5)
        axs[1].scatter([mb], [l], s=80, facecolors="none", edgecolors="#9d8cff",
                       marker="D", linewidths=1.4, zorder=5)
    axs[0].set_ylabel("SSIM vs source render", color=MUTED, fontsize=9)
    axs[1].set_ylabel("LPIPS vs source render", color=MUTED, fontsize=9)
    axs[0].set_title("SSIM  (higher is better)", loc="left", color=GOLD, fontsize=11, pad=8)
    axs[1].set_title("LPIPS  (lower is better)", loc="left", color=GOLD, fontsize=11, pad=8)
    axs[0].set_xlim(0.07, 12); axs[1].set_xlim(0.07, 12)
    fig.suptitle("COMPRESSED ATLAS LADDER", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "Circles = atlas variants, diamonds = vertex colour. "
             "Compression closes most of the byte gap.", color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "compress_pareto.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "compress_pareto.png")


if __name__ == "__main__":
    main()
