"""Vertex-colour vs atlas: 8-view SSIM/LPIPS against the source render."""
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
OUT = ROOT / "out/case009"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"

GROUPS = [
    ("hippo 150k", [
        ("atlas maxrects", "maxrect", V4),
        ("vertex 8-bit", "vcol150_8", V4),
        ("vertex 16-bit", "vcol150_16", V4),
    ], "gt", V4),
    ("hippo 10k", [
        ("atlas 2K", "atlas10", V4),
        ("vertex 8-bit", "vcol10_8", V4),
    ], "gt", V4),
    ("cabinet 150k", [
        ("paintball", "cab_pb9", V5),
        ("vertex 8-bit", "vcolcab_8", V5),
        ("vertex wedge", "vcolcab_w", V5),
    ], "cab_gt9", V5),
]


def load(path, size=512):
    im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0


def main():
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    import lpips
    net = lpips.LPIPS(net="alex").to(dev).eval()
    rows = {}
    for group, items, gt, gt_dir in GROUPS:
        for label, prefix, vdir in items:
            ss, lp = [], []
            for i in range(8):
                a = load(gt_dir / f"{gt}_{i:02d}.png")
                b = load(vdir / f"{prefix}_{i:02d}.png")
                ss.append(ssim(a, b, channel_axis=2, data_range=1.0))
                ta = torch.from_numpy(a).permute(2, 0, 1)[None].to(dev) * 2 - 1
                tb = torch.from_numpy(b).permute(2, 0, 1)[None].to(dev) * 2 - 1
                with torch.no_grad():
                    lp.append(float(net(ta, tb).item()))
            rows[f"{group} / {label}"] = dict(
                ssim=float(np.mean(ss)), lpips=float(np.mean(lp)))
            print(group, label, round(float(np.mean(ss)), 4), round(float(np.mean(lp)), 4))

    # pairwise vcol vs atlas, same geometry, for the 150k hippo
    for label, prefix in [("150k vcol8 vs atlas", "vcol150_8"),
                          ("150k vcol16 vs atlas", "vcol150_16"),
                          ("10k vcol8 vs atlas", "vcol10_8")]:
        ref = "maxrect" if "150k" in label else "atlas10"
        ss, lp = [], []
        for i in range(8):
            a = load(V4 / f"{ref}_{i:02d}.png")
            b = load(V4 / f"{prefix}_{i:02d}.png")
            ss.append(ssim(a, b, channel_axis=2, data_range=1.0))
            ta = torch.from_numpy(a).permute(2, 0, 1)[None].to(dev) * 2 - 1
            tb = torch.from_numpy(b).permute(2, 0, 1)[None].to(dev) * 2 - 1
            with torch.no_grad():
                lp.append(float(net(ta, tb).item()))
        rows[label] = dict(ssim=float(np.mean(ss)), lpips=float(np.mean(lp)))
        print(label, round(float(np.mean(ss)), 4), round(float(np.mean(lp)), 4))

    json.dump(rows, open(OUT / "vcol_eval.json", "w"), indent=2)

    names = list(rows)
    ss = [rows[n]["ssim"] for n in names]
    lp = [rows[n]["lpips"] for n in names]
    cols = [GOLD if "atlas" in n or "paintball" in n else "#5a7fb5" for n in names]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.4), dpi=150)
    for ax in axs:
        ax.set_facecolor(BG)
        ax.tick_params(colors=MUTED, labelsize=7)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
    axs[0].barh(range(len(names)), ss, color=cols)
    axs[0].set_yticks(range(len(names))); axs[0].set_yticklabels(names, color=MUTED, fontsize=7)
    axs[0].set_xlim(0.9, 1.0)
    axs[0].set_title("SSIM vs source render", loc="left", color=GOLD, fontsize=11, pad=8)
    axs[1].barh(range(len(names)), lp, color=cols)
    axs[1].set_yticks(range(len(names))); axs[1].set_yticklabels([])
    axs[1].set_title("LPIPS vs source render", loc="left", color=GOLD, fontsize=11, pad=8)
    for ax, vals, fmt in [(axs[0], ss, "{:.4f}"), (axs[1], lp, "{:.4f}")]:
        for i, v in enumerate(vals):
            ax.text(v, i, fmt.format(v), va="center", ha="left", color=TEXT, fontsize=7)
    fig.suptitle("VERTEX COLOUR VS ATLAS", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "8 views, source render as ground truth; gold = atlas, blue = vertex colour.",
             color=MUTED, fontsize=8)
    fig.tight_layout()
    out = OUT / "vcol_eval.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out)


if __name__ == "__main__":
    main()
