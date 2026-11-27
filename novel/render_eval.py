"""Multi-view SSIM / LPIPS audit of the hippogriff atlases against the source render."""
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
VIEWS = ROOT / "out/case004/views"
OUT = ROOT / "out/case004"
CANDS = ["portfolio", "conformal", "hybrid", "hybrid_filled", "maxrect", "xatlas", "jpeg"]
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"


def load(p, size=512):
    im = Image.open(p).convert("RGB").resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0


def main():
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    import lpips
    net = lpips.LPIPS(net="alex").to(dev).eval()
    rows = {}
    for c in CANDS:
        ss, lp = [], []
        for i in range(8):
            gt = load(VIEWS / f"gt_{i:02d}.png")
            im = load(VIEWS / f"{c}_{i:02d}.png")
            ss.append(ssim(gt, im, channel_axis=2, data_range=1.0))
            a = torch.from_numpy(gt).permute(2, 0, 1)[None].to(dev) * 2 - 1
            b = torch.from_numpy(im).permute(2, 0, 1)[None].to(dev) * 2 - 1
            with torch.no_grad():
                lp.append(float(net(a, b).item()))
        rows[c] = dict(ssim=float(np.mean(ss)), ssim_std=float(np.std(ss)),
                       lpips=float(np.mean(lp)), lpips_std=float(np.std(lp)))
        print(c, {k: round(v, 4) for k, v in rows[c].items()})

    json.dump(rows, open(OUT / "perceptual.json", "w"), indent=2)

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)
    for ax, key, title in [(axs[0], "ssim", "SSIM  (higher is better)"),
                           (axs[1], "lpips", "LPIPS  (lower is better)")]:
        ax.set_facecolor(BG)
        vals = [rows[c][key] for c in CANDS]
        cols = [GOLD if c == "hybrid" else "#5b6068" for c in CANDS]
        ax.bar(range(len(CANDS)), vals, color=cols, width=0.62)
        ax.set_xticks(range(len(CANDS)))
        ax.set_xticklabels(CANDS, rotation=18, ha="right", color=MUTED, fontsize=9)
        ax.set_title(title, loc="left", color=GOLD, fontsize=12, pad=10)
        ax.tick_params(colors=MUTED, labelsize=9)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", color=TEXT, fontsize=8)
    fig.suptitle("THE EYE TEST", x=0.03, y=1.0, ha="left", color=GOLD,
                 fontsize=18, fontweight="bold")
    fig.text(0.03, 0.93, "8 turntable views · source render as ground truth",
             color=MUTED, fontsize=9)
    fig.tight_layout()
    p = OUT / "perceptual.png"
    fig.savefig(p, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", p)


if __name__ == "__main__":
    main()
