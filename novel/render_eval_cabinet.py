"""Cabinet multi-view eye test, each asset against its own reconstruction source."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from skimage.metrics import structural_similarity as ssim

ROOT = Path(r"D:\repos\Novel")
VIEWS = ROOT / "out/case005/views"
OUT = ROOT / "out/case005"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"

CANDS = [
    ("00009 paintball", "cab_pb9", "cab_gt9"),
    ("00009 curvature", "cab_curv9", "cab_gt9"),
    ("00009 conformal", "cab_conf9", "cab_gt9"),
    ("00008 portfolio", "cab_pf8", "cab_gt8"),
    ("00009 xatlas", "cab_xatlas9", "cab_gt9"),
]


def load(p, size=512):
    im = Image.open(p).convert("RGB").resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0


def main():
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    import lpips
    net = lpips.LPIPS(net="alex").to(dev).eval()
    rows = {}
    for label, cand, gt in CANDS:
        ss, lp = [], []
        for i in range(8):
            a = load(VIEWS / f"{gt}_{i:02d}.png")
            b = load(VIEWS / f"{cand}_{i:02d}.png")
            ss.append(ssim(a, b, channel_axis=2, data_range=1.0))
            ta = torch.from_numpy(a).permute(2, 0, 1)[None].to(dev) * 2 - 1
            tb = torch.from_numpy(b).permute(2, 0, 1)[None].to(dev) * 2 - 1
            with torch.no_grad():
                lp.append(float(net(ta, tb).item()))
        rows[label] = dict(ssim=float(np.mean(ss)), lpips=float(np.mean(lp)))
        print(label, {k: round(v, 4) for k, v in rows[label].items()})

    json.dump(rows, open(OUT / "cabinet_perceptual.json", "w"), indent=2)

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    for ax, key, title in [(axs[0], "ssim", "SSIM  (higher is better)"),
                           (axs[1], "lpips", "LPIPS  (lower is better)")]:
        ax.set_facecolor(BG)
        vals = [rows[l][key] for l, _, _ in CANDS]
        cols = [GOLD if l == "00009 paintball" else "#5b6068" for l, _, _ in CANDS]
        ax.bar(range(len(CANDS)), vals, color=cols, width=0.62)
        ax.set_xticks(range(len(CANDS)))
        ax.set_xticklabels([l for l, _, _ in CANDS], rotation=18, ha="right",
                           color=MUTED, fontsize=8)
        ax.set_title(title, loc="left", color=GOLD, fontsize=11, pad=8)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", color=TEXT, fontsize=7)
    fig.suptitle("CABINET EYE TEST", x=0.03, y=1.0, ha="left", color=GOLD,
                 fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "8 views · each asset against its own reconstruction source",
             color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "cabinet_perceptual.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "cabinet_perceptual.png")

    # contact sheet: source/candidate per reconstruction
    panels = [
        ("cab_gt9_02.png", "00009 SOURCE"),
        ("cab_pb9_02.png", "00009 PAINTBALL   SSIM {:.3f}   LPIPS {:.3f}".format(
            rows["00009 paintball"]["ssim"], rows["00009 paintball"]["lpips"])),
        ("cab_gt8_02.png", "00008 SOURCE"),
        ("cab_pf8_02.png", "00008 PORTFOLIO   SSIM {:.3f}   LPIPS {:.3f}".format(
            rows["00008 portfolio"]["ssim"], rows["00008 portfolio"]["lpips"])),
    ]
    size, cap = 620, 52
    canvas = Image.new("RGB", (size * 2, (size + cap) * 2), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype("segoeui.ttf", 17)
    for i, (name, caption) in enumerate(panels):
        r, c = divmod(i, 2)
        x, y = c * size, r * (size + cap)
        im = Image.open(VIEWS / name).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (x, y + cap))
        d.text((x + 14, y + 16), caption, fill=(233, 231, 226), font=f)
    canvas.save(OUT / "cabinet_eye_contact.png", optimize=True)
    print("wrote", OUT / "cabinet_eye_contact.png", canvas.size)


if __name__ == "__main__":
    main()
