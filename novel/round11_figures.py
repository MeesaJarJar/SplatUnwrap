"""Round 11 figures: xatlas baseline, camera curve, deformation pair."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/case006"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def sheet(panels, out, size=680, cap=64):
    rows = (len(panels) + 1) // 2
    canvas = Image.new("RGB", (size * 2, (size + cap) * rows), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    f = font(16)
    for i, (path, title, sub) in enumerate(panels):
        r, c = divmod(i, 2)
        x, y = c * size, r * (size + cap)
        im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (x, y + cap))
        d.text((x + 14, y + 12), title, fill=(217, 160, 91), font=f)
        d.text((x + 14, y + 36), sub, fill=(142, 146, 153), font=font(13))
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def camera_curve():
    data = [
        (8, 0.01394, 314, 1343),
        (16, 0.01402, 308, 1564),
        (24, 0.01411, 343, 1710),
        (32, 0.01289, 328, 1746),
        (48, 0.01124, 350, 1722),
        (64, 0.01037, 334, 1668),
        (96, 0.01019, 316, 1597),
        (128, 0.01122, 359, 1545),
    ]
    n = np.array([d[0] for d in data])
    de = np.array([d[1] for d in data])
    ch = np.array([d[2] for d in data])
    isl = np.array([d[3] for d in data])

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)
    for ax in axs:
        ax.set_facecolor(BG)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(color="#1a1c20", lw=0.6)
        ax.set_xscale("log", base=2)
        ax.set_xticks(n)
        ax.set_xticklabels([str(x) for x in n], color=MUTED, fontsize=8)

    axs[0].plot(n, de, color=GOLD, lw=1.4, marker="o")
    for x, y in zip(n, de):
        if x in (64, 96, 128):
            axs[0].annotate(str(x), (x, y), textcoords="offset points",
                            xytext=(5, 7), color=TEXT, fontsize=8)
    axs[0].set_ylabel("ΔE", color=MUTED, fontsize=9)
    axs[0].set_title("COLOUR VS CAMERAS", loc="left", color=GOLD,
                     fontsize=11, pad=8)

    axs[1].plot(n, ch, color="#5a7fb5", lw=1.4, marker="s", label="charts")
    axs[1].plot(n, isl, color="#5f8f6f", lw=1.4, marker="D", label="UV islands")
    axs[1].set_title("STRUCTURE VS CAMERAS", loc="left", color=GOLD,
                     fontsize=11, pad=8)
    axs[1].legend(frameon=False, labelcolor=MUTED, fontsize=8)
    axs[1].set_ylim(0, 2000)
    fig.suptitle("THE CAMERA CURVE", x=0.03, y=1.0, ha="left", color=GOLD,
                 fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "8–128 cameras · 150k / 4K · the chart count is flat, "
             "ΔE bottoms out near 96", color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "camera_curve.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "camera_curve.png")


def main():
    sheet([
        (OUT / "hippo_xatlas_render.png", "HIPPOGRIFF · XATLAS",
         "ΔE 0.00307 · 48.38 dB · 2,382 charts · 10.30% seam"),
        (OUT / "cabinet_xatlas_render.png", "CABINET · XATLAS",
         "ΔE 0.00266 · 46.17 dB · 1,986 charts"),
        (OUT / "hippo_xatlas_4096_atlas.png", "HIPPOGRIFF · XATLAS UV",
         "32.1% UV coverage · 8.6 MB"),
        (OUT / "cabinet_xatlas_4096_atlas.png", "CABINET · XATLAS UV",
         "36.9% UV coverage · 8.4 MB"),
    ], OUT / "xatlas_compare.png", size=680)

    sheet([
        (ROOT / "out/case004/maxrect_render.png", "HYBRID · REST",
         "ΔE 0.00963 · 334 charts"),
        (OUT / "deform_maxrect.png", "HYBRID · 45° TWIST",
         "No visible tearing at this angle"),
        (ROOT / "out/case002/hippo_conformal_render2.png", "CONFORMAL · REST",
         "ΔE 0.0170 · 14 charts"),
        (OUT / "deform_conformal.png", "CONFORMAL · 45° TWIST",
         "No visible tearing at this angle"),
    ], OUT / "deform_compare.png", size=650)

    camera_curve()


if __name__ == "__main__":
    main()
