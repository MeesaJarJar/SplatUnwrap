"""Figures for the ComfyUI greedy vs smart camera comparison."""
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
GREEDY = Path(r"D:\ComfyUIPortable\ComfyUI\output\coverage_greedy_d1")
SMART = Path(r"D:\ComfyUIPortable\ComfyUI\output\coverage_smart_d1")
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#96999e"; GOLD = "#d9a05b"; BLUE = "#5a7fb5"

GREEDY_COV = 0.9614
SMART_COV = 0.9652
SMART_GROUP = 4
SCORES = [0.9541, 0.9590, 0.9452, 0.9472, 0.9652, 0.9548, 0.9652, 0.9469, 0.9516, 0.9554]


def font(n):
    try:
        return ImageFont.truetype("segoeui.ttf", n)
    except Exception:
        return ImageFont.load_default()


def compare():
    size, cap = 230, 42
    sheet = Image.new("RGB", (size * 6 + 7, (size + cap) * 2 + 1), (34, 36, 42))
    d = ImageDraw.Draw(sheet)
    for row, (folder, title) in enumerate([
            (GREEDY, f"GREEDY · 6 VIEWS · {GREEDY_COV * 100:.1f}%"),
            (SMART, f"SMART · 6 VIEWS · 10 GROUPS · {SMART_COV * 100:.1f}%")]):
        y0 = row * (size + cap + 1)
        d.text((10, y0 + 12), title, fill=(217, 160, 91), font=font(18))
        for i in range(6):
            im = Image.open(folder / f"view_{i:02d}.png").convert("RGB")
            im = im.resize((size, size), Image.LANCZOS)
            x, y = i * (size + 1), y0 + cap
            sheet.paste(im, (x, y))
            d.text((x + 8, y + 8), f"{i+1:02d}", fill=(150, 154, 161), font=font(12))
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
    colors = [GOLD if v >= vals.max() - 1e-9 else BLUE for v in vals]
    ax.bar(x, vals, color=colors, width=0.62)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.04, f"{v:.1f}", ha="center", va="bottom", color=MUTED, fontsize=7)
    g = ax.axhline(GREEDY_COV * 100, color="#b5544a", ls="--", lw=1,
                   label=f"greedy  {GREEDY_COV * 100:.1f}%")
    t = ax.axhline(95, color="#7c8087", ls=":", lw=1, label="95% target")
    ax.legend(handles=[g, t], loc="upper left", frameon=False, fontsize=7,
              labelcolor=MUTED, handlelength=1.8, borderaxespad=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels([f"G{i}" for i in x], color=MUTED, fontsize=8)
    ax.set_ylim(93.6, 97.2)
    ax.set_ylabel("surface coverage (%)", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="y", color="#1a1c20", lw=0.6)
    ax.set_title("SMART MODE · 10 GROUPS OF 6 · DIST 1.0", loc="left", color=GOLD,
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
                     "min_camera_distance": 1.0, "splat_scale": 1.0, "sharpen": 2.0},
        "greedy_coverage": GREEDY_COV,
        "smart_best": SMART_COV,
        "smart_best_group": SMART_GROUP,
        "smart_group_scores": SCORES,
        "framing_tradeoff_greedy": {"0.7": 0.9636, "1.0": 0.9614, "1.6": 0.8368, "2.2": 0.7190},
    }, open(OUT / "smart_results.json", "w"), indent=2)


if __name__ == "__main__":
    main()
