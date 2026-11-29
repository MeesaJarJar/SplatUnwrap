"""Figures for the ComfyUI smart-camera comparison."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/splat"
GREEDY = Path(r"D:\ComfyUIPortable\ComfyUI\output\coverage_six")
SMART = Path(r"D:\ComfyUIPortable\ComfyUI\output\coverage_smart3")
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#96999e"; GOLD = "#d9a05b"; CYAN = "#79b4c6"

SCORES = [0.949, 0.947, 0.947, 0.938, 0.951, 0.945, 0.955, 0.953, 0.938, 0.948]


def font(n):
    try:
        return ImageFont.truetype("segoeui.ttf", n)
    except Exception:
        return ImageFont.load_default()


def compare():
    size, cap = 230, 42
    sheet = Image.new("RGB", (size * 6, (size + cap) * 2), (10, 11, 13))
    d = ImageDraw.Draw(sheet)
    for row, (folder, title) in enumerate([
            (GREEDY, "GREEDY · 6 VIEWS · 96.4%"),
            (SMART, "SMART · 6 VIEWS · 10 GROUPS · 95.5%")]):
        for i in range(6):
            im = Image.open(folder / f"view_{i:02d}.png").convert("RGB")
            im = im.resize((size, size), Image.LANCZOS)
            x, y = i * size, row * (size + cap)
            sheet.paste(im, (x, y + cap))
            d.text((x + 8, y + cap + 8), f"{i+1:02d}", fill=(142, 146, 153), font=font(12))
        d.text((10, row * (size + cap) + 12), title,
               fill=(217, 160, 91), font=font(18))
    sheet.save(OUT / "smart_vs_greedy.png", optimize=True)
    print("wrote", OUT / "smart_vs_greedy.png")


def group_chart():
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=150)
    ax.set_facecolor(BG)
    x = np.arange(len(SCORES))
    vals = np.array(SCORES) * 100
    best = int(np.argmax(vals))
    colors = ["#d9a05b" if i == best else "#5a7fb5" for i in x]
    ax.bar(x, vals, color=colors, width=0.62)
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.1f}", ha="center", va="bottom", color=MUTED, fontsize=7)
    ax.axhline(95, color="#b5544a", ls="--", lw=1)
    ax.text(0.1, 95.25, "95% target", color="#c8796a", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels([f"G{i}" for i in x], color=MUTED, fontsize=8)
    ax.set_ylim(92, 96.2)
    ax.set_ylabel("surface coverage (%)", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="y", color="#1a1c20", lw=0.6)
    ax.set_title("SMART MODE · 10 GROUPS OF 6", loc="left", color=GOLD,
                 fontsize=13, fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(OUT / "smart_groups.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.2)
    print("wrote", OUT / "smart_groups.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    compare()
    group_chart()
    json.dump({
        "settings": {"width": 512, "height": 512, "voxel_mm": 12,
                     "max_views": 6, "smart_groups": 10, "seed": 0,
                     "min_camera_distance": 0.7},
        "greedy_coverage": 0.9636,
        "smart_best": 0.9548,
        "smart_group_scores": SCORES,
    }, open(OUT / "smart_results.json", "w"), indent=2)


if __name__ == "__main__":
    main()
