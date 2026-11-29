"""Figures for the splat coverage section."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"D:\repos\Novel")
from novel.splat_render import SplatRaster

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/splat/chest"
OUT60 = ROOT / "out/splat/chest60"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#96999e"; GOLD = "#d9a05b"; CYAN = "#79b4c6"


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def red_cut(mask, path, eye=(0, 1.6, -1.5), target=(0, -0.12, 0)):
    d = np.load(OUT60 / "coverage_mask.npz")
    pp, rr = d["pp"], d["rr"]
    sel = (pp[:, 1] < 0.08) & ~mask
    r = SplatRaster(pp[sel].astype(np.float32),
                    np.tile([0.92, 0.22, 0.16], (sel.sum(), 1)).astype(np.float32),
                    np.maximum(rr[sel], 0.006).astype(np.float32), size=600)
    r.render_rgb(eye, target, path)


def main():
    d = np.load(OUT60 / "coverage_mask.npz")
    before, after = d["before"], d["after"]
    red_cut(before, OUT / "redcut_before.png")
    red_cut(after, OUT / "redcut_after.png")

    a = Image.open(OUT / "redcut_before.png").convert("RGB")
    b = Image.open(OUT / "redcut_after.png").convert("RGB")
    s = 600
    j30 = json.loads((OUT / "coverage.json").read_text())
    j60 = json.loads((OUT60 / "coverage.json").read_text())
    nviews = 15 + len(j60["planned"])
    final = j60["final_coverage"] * 100
    sheet = Image.new("RGB", (s * 2, s + 44), (10, 11, 13))
    sheet.paste(a, (0, 44)); sheet.paste(b, (s, 44))
    dr = ImageDraw.Draw(sheet)
    dr.text((16, 14), "15 VIEWS · 57.7% COVERED", fill=(217, 160, 91), font=font(16))
    dr.text((s + 16, 14), f"{nviews} VIEWS · {final:.1f}% COVERED",
            fill=(217, 160, 91), font=font(16))
    sheet.save(OUT / "coverage_cutaway.png", optimize=True)
    print("wrote", OUT / "coverage_cutaway.png")

    xs = [15]; ys = [j60["initial_coverage"]]
    for i, p in enumerate(j60["planned"]):
        xs.append(15 + i + 1); ys.append(p["coverage"])
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(9.5, 4.4), dpi=150)
    ax.set_facecolor(BG)
    ax.plot(xs, np.array(ys) * 100, color=GOLD, lw=2)
    ax.scatter([15], [j60["initial_coverage"] * 100], s=55, color=GOLD, zorder=4)
    ax.scatter([45], [j30["final_coverage"] * 100], s=45, color="#5fb3c9", zorder=4)
    final_x = 15 + len(j60["planned"])
    ax.scatter([final_x], [j60["final_coverage"] * 100], s=45, color="#5fb3c9", zorder=4)
    ax.axhline(j60["candidate_union"] * 100, color="#b5544a", ls="--", lw=1)
    ax.text(17, j60["candidate_union"] * 100 + 1.2,
            f"candidate ceiling {j60['candidate_union']*100:.1f}%",
            color="#c8796a", fontsize=8)
    for x, y, label in [(15, j60["initial_coverage"] * 100, "15 views · 57.7%"),
                        (45, j30["final_coverage"] * 100, "+30 · 83.0%"),
                        (final_x, j60["final_coverage"] * 100,
                         f"+{len(j60['planned'])} · {j60['final_coverage']*100:.1f}%")]:
        ax.annotate(label, (x, y), textcoords="offset points", xytext=(6, 8),
                    color=MUTED, fontsize=8)
    ax.set_xlabel("rendered views", color=MUTED, fontsize=9)
    ax.set_ylabel("surface voxels covered (%)", color=MUTED, fontsize=9)
    ax.set_ylim(50, 100); ax.set_xlim(10, final_x + 7)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(color="#1a1c20", lw=0.6)
    ax.set_title("COVERAGE VS VIEWS", loc="left", color=GOLD,
                 fontsize=14, fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(OUT / "coverage_curve.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.2)
    print("wrote", OUT / "coverage_curve.png")

    # camera positions, top view
    r = 2.2
    init = []
    for e in [-10, 15, 40]:
        for i in range(5):
            az = 2 * np.pi * i / 5; el = np.deg2rad(e)
            init.append([r * np.cos(el) * np.sin(az), r * np.sin(el),
                         r * np.cos(el) * np.cos(az)])
    init = np.array(init)
    planned = np.array([p["eye"] for p in j60["planned"]])
    fig, ax = plt.subplots(figsize=(6.2, 5.4), dpi=150)
    ax.set_facecolor(BG)
    ax.scatter(init[:, 0], init[:, 2], s=40, c=GOLD, label="15 initial views", zorder=3)
    ax.scatter(planned[:, 0], planned[:, 2], s=26, c="#5fb3c9",
               label=f"{len(planned)} planned views", zorder=4)
    mn, mx = d["pp"].min(0), d["pp"].max(0)
    ax.plot([mn[0], mx[0], mx[0], mn[0], mn[0]],
            [mn[2], mn[2], mx[2], mx[2], mn[2]], color="#6f747a", lw=1)
    ax.set_aspect("equal")
    ax.set_xlabel("X", color=MUTED, fontsize=9)
    ax.set_ylabel("Z", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(color="#1a1c20", lw=0.5)
    ax.legend(frameon=False, labelcolor=MUTED, fontsize=8, loc="upper right")
    ax.set_title("WHERE THE CAMERAS GO", loc="left", color=GOLD, fontsize=13,
                 fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(OUT / "camera_positions.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.2)
    print("wrote", OUT / "camera_positions.png")

    # first 12 planned views: interior close-ups
    imgs = [OUT60 / f"planned_{i:02d}.png" for i in range(12)]
    size = 300; cols = 4; rows = 3
    sheet = Image.new("RGB", (cols * size, rows * size), (10, 11, 13))
    dr = ImageDraw.Draw(sheet)
    for i, p in enumerate(imgs):
        im = Image.open(p).convert("RGB").resize((size, size), Image.LANCZOS)
        x, y = (i % cols) * size, (i // cols) * size
        sheet.paste(im, (x, y))
        gain = j60["planned"][i]["gain"]
        dr.text((x + 8, y + 6), f"P{i+1:02d}  +{gain}", fill=(230, 227, 220), font=font(12))
    sheet.save(OUT / "planned_interior.png", optimize=True)
    print("wrote", OUT / "planned_interior.png")


if __name__ == "__main__":
    main()
