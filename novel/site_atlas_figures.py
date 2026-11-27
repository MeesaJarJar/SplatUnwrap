"""Atlas/UV-map figures for the four new site sections."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"D:\repos\Novel\out\case004")
BG = (10, 11, 13)
TEXT = (233, 231, 226)
MUTED = (142, 146, 153)
GOLD = (217, 160, 91)


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def label(d, xy, text, f, fill=TEXT):
    d.text(xy, text, fill=fill, font=f)


def strip(items, out, size=512, cap=58):
    w, h = size * len(items), size + cap
    canvas = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(canvas)
    f = font(15)
    for i, (path, text) in enumerate(items):
        im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (i * size, cap))
        label(d, (i * size + 14, 20), text, f, MUTED)
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def pair(a, ta, b, tb, out, size=700, cap=58):
    w, h = size * 2, size + cap
    canvas = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(canvas)
    f = font(16)
    for i, (path, text) in enumerate([(a, ta), (b, tb)]):
        im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (i * size, cap))
        label(d, (i * size + 14, 20), text, f, MUTED)
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def single(path, text, out, size=1024, cap=60):
    canvas = Image.new("RGB", (size, size + cap), BG)
    d = ImageDraw.Draw(canvas)
    im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    canvas.paste(im, (0, cap))
    label(d, (16, 20), text, font(18), MUTED)
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def cropped(path, text, out, width=1200, cap=60, margin=10):
    import numpy as np
    im = Image.open(path).convert("RGB")
    a = np.asarray(im)
    mask = a.max(2) > 8
    ys, xs = np.nonzero(mask)
    box = (max(0, xs.min() - margin), max(0, ys.min() - margin),
           min(im.width, xs.max() + margin + 1), min(im.height, ys.max() + margin + 1))
    im = im.crop(box)
    scale = width / im.width
    im = im.resize((width, max(1, int(im.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGB", (width, im.height + cap), BG)
    d = ImageDraw.Draw(canvas)
    canvas.paste(im, (0, cap))
    label(d, (16, 20), text, font(18), MUTED)
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def main():
    strip([
        (OUT / "hippo_hybrid_c16_d05_150_4096_atlas.png", "16 CAMERAS · 1,564 ISLANDS"),
        (OUT / "hippo_hybrid_c24_d05_150_4096_atlas.png", "24 CAMERAS · 1,710 ISLANDS"),
        (OUT / "hippo_hybrid_c32_d05_150_4096_atlas.png", "32 CAMERAS · 1,746 ISLANDS"),
        (OUT / "hippo_hybrid_c48_d05_150_4096_atlas.png", "48 CAMERAS · 1,722 ISLANDS"),
        (OUT / "hippo_hybrid_c64_d05_150_4096_atlas.png", "64 CAMERAS · 1,668 ISLANDS"),
    ], OUT / "pareto_atlases.png", size=512)

    pair(OUT / "hippo_hybrid_c64_d05_150_4096_atlas.png",
         "HYBRID ATLAS · 44.2% COVERED · ΔE 0.01037",
         OUT / "hippo_hybrid_c64_filled_atlas.png",
         "GUTTER FILL · ΔE 0.01674 · SSIM 0.9774",
         OUT / "eye_atlases.png", size=700)

    cropped(OUT / "hippo_reeb_150_4096_atlas.png",
            "REEB UV MAP · 15 CHARTS · 18 ISLANDS · 1.11% SEAM",
            OUT / "reeb_atlas_1024.png", width=1200)

    cropped(OUT / "hippo_hybrid_c64_d05_150_4096_atlas.png",
            "HYBRID 64 UV MAP · 334 CHARTS · 1,668 ISLANDS · 5.24% SEAM",
            OUT / "hybrid_atlas_1024.png", width=1200)

    C2 = Path(r"D:\repos\Novel\out\case002")
    cropped(C2 / "hippo_dustoff_150_4096_atlas.png",
            "DUSTOFF UV MAP · 14 ISLANDS · 1.20% SEAM",
            C2 / "hippo_dustoff_atlas_1024.png", width=1200)


if __name__ == "__main__":
    main()
