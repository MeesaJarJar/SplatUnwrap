"""Final portfolio contact sheet and status figure."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/final"
OUT.mkdir(parents=True, exist_ok=True)

PANELS = [
    (ROOT / "out/case003/c3_paintball_render.png", "CABINET · PAINTBALL",
     "ΔE 0.00324 · 45.91 dB · 27 charts"),
    (ROOT / "out/case006/hippo_xatlas_render.png", "HIPPO · XATLAS",
     "ΔE 0.00307 · 48.38 dB · 2,382 charts"),
    (ROOT / "out/case004/maxrect_render.png", "HIPPO · HYBRID + MAXRECTS",
     "ΔE 0.00963 · 35.71 dB · 334 charts"),
    (ROOT / "out/case008/ldp_hippo_eq_c1_render.png", "HIPPO · LDP 6",
     "ΔE 0.01620 · 31.46 dB · 6 charts"),
    (ROOT / "out/case002/hippo_conformal_render2.png", "HIPPO · CONFORMAL",
     "ΔE 0.0170 · 31.0 dB · 14 charts"),
    (ROOT / "out/case004/reeb_render.png", "HIPPO · REEB",
     "ΔE 0.01795 · 30.8 dB · 15 named charts"),
]


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def main():
    size, cap = 620, 66
    canvas = Image.new("RGB", (size * 2, (size + cap) * 3), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    for i, (path, title, sub) in enumerate(PANELS):
        r, c = divmod(i, 2)
        x, y = c * size, r * (size + cap)
        im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (x, y + cap))
        d.text((x + 14, y + 12), title, fill=(217, 160, 91), font=font(16))
        d.text((x + 14, y + 36), sub, fill=(142, 146, 153), font=font(12))
    canvas.save(OUT / "final_portfolio.png", optimize=True)
    print("wrote", OUT / "final_portfolio.png", canvas.size)


if __name__ == "__main__":
    main()
