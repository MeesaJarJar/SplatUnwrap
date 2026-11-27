"""Pareto front: colour error vs seam budget for the hybrid camera sweep."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/case004"
BG = "#0a0b0d"
TEXT = "#e9e7e2"
MUTED = "#8e9299"
GOLD = "#d9a05b"
RED = "#b5544a"


def main():
    rows = json.load(open(OUT / "hybrid_sweep.json"))
    rows.sort(key=lambda r: r["ncam"])
    x = np.array([r["seam"] for r in rows])
    y = np.array([r["de"] for r in rows])
    refs = [("portfolio", 7.79, 0.01310, RED, "o"),
            ("conformal", 1.19, 0.01700, "#5f8f6f", "s"),
            ("DustOff", 1.20, 0.01760, "#6d6d78", "D")]

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(11, 7.2), dpi=150)
    ax.set_facecolor(BG)

    best = rows[int(np.argmin(y))]
    ax.axvspan(0, best["seam"], color=GOLD, alpha=0.035)
    ax.axhspan(0, best["de"], color=GOLD, alpha=0.035)

    ax.plot(x, y, color=GOLD, lw=1.4, alpha=0.7, zorder=2)
    ax.scatter(x, y, s=110, c=GOLD, edgecolors="#1a1a1a", linewidths=1.0, zorder=4)
    offs = {16: (-38, 8), 24: (8, -14), 32: (9, 8), 48: (9, 8), 64: (9, 8)}
    for r in rows:
        ax.annotate(f"{r['ncam']} cam", (r["seam"], r["de"]),
                    textcoords="offset points", xytext=offs.get(r["ncam"], (9, 8)),
                    color=TEXT, fontsize=9)

    for name, sx, sy, c, m in refs:
        ax.scatter([sx], [sy], s=120, c=c, marker=m, edgecolors="#1a1a1a",
                   linewidths=1.0, zorder=5)
        ax.annotate(name, (sx, sy), textcoords="offset points", xytext=(9, -13),
                    color=c, fontsize=9)

    ax.annotate("dominates the portfolio\non ΔE, seam and islands",
                (best["seam"], best["de"]), xytext=(2.2, 0.0117),
                color=GOLD, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=GOLD, lw=0.8))

    ax.set_xlabel("seam length  (% of 3D edge length)", color=MUTED, fontsize=10)
    ax.set_ylabel("ΔE  (lower is better)", color=MUTED, fontsize=10)
    ax.set_xlim(0.5, 9.0)
    ax.set_ylim(0.0095, 0.0182)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(color="#1a1c20", lw=0.6)
    ax.set_title("THE COLOUR / SEAM FRONT", loc="left", color=GOLD,
                 fontsize=18, fontweight="bold", pad=34)
    ax.text(0.0, 1.015, "Hybrid injective paintball · hippogriff 150k / 4K · sweep over camera count",
            transform=ax.transAxes, color=MUTED, fontsize=9)

    fig.tight_layout()
    p = OUT / "pareto.png"
    fig.savefig(p, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", p, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
