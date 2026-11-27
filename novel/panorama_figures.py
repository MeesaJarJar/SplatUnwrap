"""Panorama galleries and quality chart."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/case007"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"

PANELS = [
    ("pan_sphere_render.png", "SPHERE · 1 CHART",
     "ΔE 0.00115 · 0.16% overlap", "pan_sphere_atlas_1024.png"),
    ("pan_box_render.png", "CLOSED BOX · 1 CHART",
     "ΔE 0.000925 · 3.04% overlap", "pan_box_atlas_1024.png"),
    ("pan_hippo_single_render.png", "HIPPOGRIFF · SINGLE",
     "ΔE 0.0715 · 96.6% overlap", "pan_hippo_single_4096_atlas_1024.png"),
    ("pan_cabinet_single_render.png", "CABINET · SINGLE",
     "ΔE 0.1948 · 97.5% overlap", "pan_cabinet_single_4096_atlas_1024.png"),
    ("pan_hippo_multi8_render.png", "HIPPOGRIFF · MULTI 8",
     "16 charts · ΔE 0.0375 · 20.5% overlap", "pan_hippo_multi8_4096_atlas_1024.png"),
    ("pan_hippo_parts8_render.png", "HIPPOGRIFF · PARTS 8",
     "9 charts · ΔE 0.0550 · 41.9% overlap", "pan_hippo_parts8_4096_atlas_1024.png"),
]


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def sheet(paths, out, size=600, cap=64):
    canvas = Image.new("RGB", (size * 2, (size + cap) * 3), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    for i, (path, title, sub) in enumerate(paths):
        r, c = divmod(i, 2)
        x, y = c * size, r * (size + cap)
        im = Image.open(OUT / path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (x, y + cap))
        d.text((x + 14, y + 12), title, fill=(217, 160, 91), font=font(16))
        d.text((x + 14, y + 36), sub, fill=(142, 146, 153), font=font(12))
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def quality():
    names = ["sphere", "box", "hippo\nsingle", "cabinet\nsingle",
             "hippo\nmulti 8", "hippo\nparts 8"]
    overlap = [0.16, 3.04, 96.57, 97.48, 20.51, 41.86]
    de = [0.00115, 0.000925, 0.07150, 0.19477, 0.03752, 0.05496]
    cols = [GOLD, GOLD, "#b5544a", "#b5544a", "#5a7fb5", "#b5544a"]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    for ax in axs:
        ax.set_facecolor(BG)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
    axs[0].bar(range(6), overlap, color=cols, width=0.62)
    axs[0].set_title("UV OVERLAP  (lower is better)", loc="left", color=GOLD,
                     fontsize=11, pad=8)
    axs[0].set_ylabel("%", color=MUTED, fontsize=9)
    axs[1].bar(range(6), de, color=cols, width=0.62)
    axs[1].set_title("ΔE  (lower is better)", loc="left", color=GOLD,
                     fontsize=11, pad=8)
    for ax, vals in [(axs[0], overlap), (axs[1], de)]:
        ax.set_xticks(range(6)); ax.set_xticklabels(names, color=MUTED, fontsize=8)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.2f}" if ax is axs[0] else f"{v:.4f}",
                    ha="center", va="bottom", color=TEXT, fontsize=7)
    fig.suptitle("PANORAMA QUALITY", x=0.03, y=1.0, ha="left", color=GOLD,
                 fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "Star-shaped assets are clean; limbed/open assets fold.",
             color=MUTED, fontsize=8)
    fig.tight_layout()
    out = OUT / "panorama_quality.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out)


def main():
    renders = [(p, t, s) for p, t, s, _ in PANELS]
    atlases = [(a, t, s) for _, t, s, a in PANELS]
    sheet(renders, OUT / "panorama_renders.png")
    sheet(atlases, OUT / "panorama_atlases.png")
    quality()


if __name__ == "__main__":
    main()
