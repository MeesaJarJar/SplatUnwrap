"""Closing summary visuals: winners, trade-off map, six-move roadmap."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/summary"
OUT.mkdir(parents=True, exist_ok=True)
BG = "#0a0b0d"
TEXT = "#e9e7e2"
MUTED = "#8e9299"
GOLD = "#d9a05b"


def pil_font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def winners():
    panels = [
        (ROOT / "out/case003/c3_paintball_render.png", "CABINET · 00009 PAINTBALL",
         "ΔE 0.00324 · 45.91 dB · 27 charts · 0.39% seam"),
        (ROOT / "out/case004/maxrect_render.png", "HIPPOGRIFF · HYBRID 64 + MAXRECTS",
         "ΔE 0.00963 · 35.71 dB · 334 charts · 46.6% UV"),
        (ROOT / "out/case002/hippo_conformal_render2.png", "HIPPOGRIFF · CONFORMAL",
         "ΔE 0.0170 · 14 charts · 1.19% seam · 5.8 MB"),
        (ROOT / "out/case004/reeb_render.png", "HIPPOGRIFF · REEB",
         "ΔE 0.01795 · 15 named charts · 1.11% seam"),
    ]
    size, cap = 700, 88
    canvas = Image.new("RGB", (size * 2, (size + cap) * 2), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    f = pil_font(20)
    f2 = pil_font(15)
    for i, (path, title, metrics) in enumerate(panels):
        r, c = divmod(i, 2)
        x, y = c * size, r * (size + cap)
        im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (x, y + cap))
        d.text((x + 16, y + 16), title, fill=(217, 160, 91), font=f)
        d.text((x + 16, y + 44), metrics, fill=(142, 146, 153), font=f2)
    canvas.save(OUT / "winners.png", optimize=True)
    print("wrote", OUT / "winners.png", canvas.size)


def tradeoff():
    pts = [
        ("cabinet 00009", 0.39, 0.00324, 27, "#d9a05b", "o", (12, 8)),
        ("xatlas", 10.30, 0.00307, 2382, "#5fb3c9", "o", (10, -18)),
        ("hybrid 64", 5.24, 0.00963, 334, "#d9a05b", "o", (12, 8)),
        ("LDP 6", 3.91, 0.01620, 6, "#8a6fb5", "o", (10, 8)),
        ("portfolio", 7.79, 0.01310, 8991, "#b5544a", "o", (12, 8)),
        ("conformal", 1.19, 0.01700, 14, "#5f8f6f", "s", (10, 8)),
        ("Reeb", 1.11, 0.01795, 15, "#5a7fb5", "D", (-52, 8)),
        ("DustOff", 1.20, 0.01760, 14, "#6d6d78", "x", (10, -16)),
    ]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(11, 7), dpi=150)
    ax.set_facecolor(BG)
    for name, x, y, n, c, m, off in pts:
        s = 70 + 30 * np.log10(n + 1)
        ax.scatter([x], [y], s=s, c=c, marker=m, edgecolors="#1a1a1a",
                   linewidths=1.0, zorder=4)
        ax.annotate(name, (x, y), textcoords="offset points", xytext=off,
                    color=c, fontsize=9)
    ax.annotate("colour corner", (0.39, 0.00324), xytext=(1.4, 0.0050),
                color=MUTED, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.7))
    ax.annotate("organic knee", (5.24, 0.00963), xytext=(3.1, 0.0082),
                color=MUTED, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.7))
    ax.annotate("max colour", (10.30, 0.00307), xytext=(7.5, 0.0052),
                color=MUTED, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.7))
    ax.annotate("clean corner", (1.19, 0.0170), xytext=(2.2, 0.0167),
                color=MUTED, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.7))
    ax.annotate("fragmented", (7.79, 0.0131), xytext=(6.2, 0.0143),
                color=MUTED, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.7))
    ax.set_xlabel("seam length  (% of 3D edge length)", color=MUTED, fontsize=10)
    ax.set_ylabel("ΔE  (lower is better)", color=MUTED, fontsize=10)
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0.002, 0.019)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(color="#1a1c20", lw=0.6)
    ax.set_title("THE MAP", loc="left", color=GOLD, fontsize=18,
                 fontweight="bold", pad=28)
    ax.text(0.0, 1.015, "bubble area = chart count · lower-left is better",
            transform=ax.transAxes, color=MUTED, fontsize=9)
    fig.tight_layout()
    p = OUT / "tradeoff.png"
    fig.savefig(p, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", p)


def roadmap():
    rows = [
        ("10k hybrid at 2K", "The missing budget; target ~1.5 MB and ΔE < 0.012.", "cheap"),
        ("Cabinet eye test", "Eight views of 00009 paintball vs 00008 portfolio.", "cheap"),
        ("Chart fusion", "334 → under 100 charts, holding ΔE ≤ 0.011.", "method gamble"),
        ("Seam tax at 64", "Move 5.24% toward 3–4% without losing colour.", "polish"),
        ("Atlas packing", "The atlas is ~27% UV area; 1.2–1.4× density available.", "polish"),
        ("Ship", "choose.py + dist/: colour, clean, readable, 10k.", "ship"),
    ]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(12, 7.2), dpi=150)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.axis("off")
    ax.plot([0.045, 0.045], [0, len(rows) - 1], color="#2a2d33", lw=1.2, zorder=1)
    for i, (title, desc, tag) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.scatter([0.045], [y], s=280, c=GOLD, edgecolors=BG, linewidths=2, zorder=3)
        ax.text(0.045, y, str(i + 1), ha="center", va="center", color=BG,
                fontsize=10, fontweight="bold", zorder=4)
        ax.text(0.085, y + 0.08, title, color=TEXT, fontsize=12, va="center")
        ax.text(0.085, y - 0.18, desc, color=MUTED, fontsize=9, va="center")
        ax.text(0.86, y, tag, color=GOLD if tag in ("method gamble", "ship") else MUTED,
                fontsize=9, va="center", ha="left")
    ax.text(0.0, 1.02, "SIX MOVES", color=GOLD, fontsize=18,
            fontweight="bold", transform=ax.transAxes)
    ax.text(0.0, 0.965, "What is worth doing next — and what is not.",
            color=MUTED, fontsize=9, transform=ax.transAxes)
    fig.tight_layout()
    p = OUT / "roadmap.png"
    fig.savefig(p, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", p)


if __name__ == "__main__":
    winners()
    tradeoff()
    roadmap()
