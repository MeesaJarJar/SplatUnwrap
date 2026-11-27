"""Controls: vertex colour vs atlas, bytes-vs-quality, component bars."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
V4 = ROOT / "out/case004/views"
V5 = ROOT / "out/case005/views"
OUT = ROOT / "out/case009"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"

ROWS = [
    (V4 / "maxrect_02.png", "HIPPO 150K · ATLAS", "8.7 MB · SSIM .9798 · LPIPS .0151",
     V4 / "vcol150_8_02.png", "HIPPO 150K · VERTEX", "3.0 MB · SSIM .9806 · LPIPS .0135"),
    (V4 / "atlas10_02.png", "HIPPO 10K · ATLAS", "1.25 MB · SSIM .9482 · LPIPS .0559",
     V4 / "vcol10_8_02.png", "HIPPO 10K · VERTEX", "0.20 MB · SSIM .9480 · LPIPS .0590"),
    (V5 / "cab_pb9_02.png", "CABINET 150K · PAINTBALL", "7.5 MB · SSIM .9879 · LPIPS .0150",
     V5 / "vcolcab_8_02.png", "CABINET 150K · VERTEX", "3.0 MB · SSIM .9875 · LPIPS .0132"),
]


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def compare():
    size, cap = 560, 66
    canvas = Image.new("RGB", (size * 2, (size + cap) * 3), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    for r, (ap, at, asub, vp, vt, vsub) in enumerate(ROWS):
        for c, (path, title, sub) in enumerate([(ap, at, asub), (vp, vt, vsub)]):
            x, y = c * size, r * (size + cap)
            im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
            canvas.paste(im, (x, y + cap))
            d.text((x + 14, y + 12), title, fill=(217, 160, 91), font=font(15))
            d.text((x + 14, y + 36), sub, fill=(142, 146, 153), font=font(12))
    canvas.save(OUT / "vcol_compare.png", optimize=True)
    print("wrote", OUT / "vcol_compare.png", canvas.size)


def bytes_quality():
    pts = [
        # label, MB, SSIM, LPIPS, color, marker
        ("hippo 150k atlas", 8.71, 0.9798, 0.0151, "#d9a05b", "s"),
        ("hippo 150k vcol8", 3.00, 0.9806, 0.0135, "#5fb3c9", "o"),
        ("hippo 150k vcol16", 3.30, 0.9832, 0.0123, "#5fb3c9", "D"),
        ("hippo 150k xatlas", 8.64, 0.9823, 0.0134, "#b5544a", "s"),
        ("hippo 150k conformal", 5.78, 0.9680, 0.0350, "#5f8f6f", "s"),
        ("hippo 10k atlas", 1.25, 0.9482, 0.0559, "#d9a05b", "s"),
        ("hippo 10k vcol8", 0.20, 0.9480, 0.0590, "#5fb3c9", "o"),
        ("cabinet 150k paintball", 7.47, 0.9879, 0.0150, "#d9a05b", "^"),
        ("cabinet 150k vcol8", 3.00, 0.9875, 0.0132, "#5fb3c9", "^"),
        ("cabinet 150k xatlas", 8.64, 0.9871, 0.0147, "#b5544a", "^"),
    ]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(13, 5), dpi=150)
    for ax in axs:
        ax.set_facecolor(BG)
        ax.set_xscale("log")
        ax.set_xlabel("GLB size  (MB, log)", color=MUTED, fontsize=9)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(color="#1a1c20", lw=0.6)
    for label, mb, ss, lp, c, m in pts:
        axs[0].scatter([mb], [ss], s=90, c=c, marker=m, edgecolors="#1a1a1a", zorder=4)
        axs[1].scatter([mb], [lp], s=90, c=c, marker=m, edgecolors="#1a1a1a", zorder=4)
        if "vcol" in label or "10k" in label:
            axs[0].annotate(label, (mb, ss), textcoords="offset points",
                            xytext=(6, 6), color=c, fontsize=7)
    axs[0].set_ylabel("SSIM", color=MUTED, fontsize=9)
    axs[1].set_ylabel("LPIPS", color=MUTED, fontsize=9)
    axs[0].set_title("SSIM  (higher is better)", loc="left", color=GOLD, fontsize=11, pad=8)
    axs[1].set_title("LPIPS  (lower is better)", loc="left", color=GOLD, fontsize=11, pad=8)
    axs[0].set_xlim(0.1, 12)
    axs[1].set_xlim(0.1, 12)
    fig.suptitle("BYTES VS QUALITY", x=0.03, y=1.0, ha="left", color=GOLD,
                 fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "Left is cheaper; up is better. Squares = atlas, circles = vertex colour.",
             color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "vcol_bytes.png", facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "vcol_bytes.png")


def breakdown():
    comps = ["texture", "UV", "index", "position", "colour"]
    groups = [
        ("150k atlas", [5.15, 0.70, 1.80, 1.05, 0.00]),
        ("150k vertex", [0.00, 0.00, 1.80, 0.90, 0.30]),
        ("10k atlas", [1.00, 0.05, 0.12, 0.08, 0.00]),
        ("10k vertex", [0.00, 0.00, 0.12, 0.06, 0.02]),
    ]
    colors = ["#d9a05b", "#5a7fb5", "#5f8f6f", "#8a6fb5", "#b5544a"]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=150)
    ax.set_facecolor(BG)
    names = [g[0] for g in groups]
    y = np.arange(len(groups))[::-1]
    left = np.zeros(len(groups))
    for i, (c, col) in enumerate(zip(comps, colors)):
        vals = np.array([g[1][i] for g in groups])
        ax.barh(y, vals, left=left, color=col, label=c, height=0.56)
        left += vals
    ax.set_yticks(y); ax.set_yticklabels(names, color=MUTED, fontsize=9)
    ax.set_xlabel("MB", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="x", color="#1a1c20", lw=0.6)
    ax.legend(frameon=False, labelcolor=MUTED, fontsize=8, ncol=5, loc="lower right")
    ax.set_title("WHERE THE BYTES GO", loc="left", color=GOLD, fontsize=14,
                 fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(OUT / "vcol_breakdown.png", facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "vcol_breakdown.png")


if __name__ == "__main__":
    compare()
    bytes_quality()
    breakdown()
