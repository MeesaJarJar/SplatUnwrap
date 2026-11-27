"""Contact sheet for Case 002: render + UV atlas for every method."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
SRC = ROOT / "out/case002"
METHODS = [("hidetree", "HideTree"), ("conformal", "Conformal"), ("partkit", "PartKit"),
           ("rigidnet", "RigidNet"), ("seamhider", "SeamHider"), ("panels", "Panels"),
           ("fiveview", "FiveView")]
CELL, PAD, HEAD, LAB = 300, 18, 78, 40
COLS = 4
ROWS = 2
W = PAD + COLS * (CELL + PAD)
H = HEAD + ROWS * (CELL + CELL + LAB + PAD) + PAD
BG, TEXT, MUTED, GOLD = (10, 11, 13), (233, 231, 226), (150, 153, 158), (217, 160, 91)


def font(size, bold=False):
    p = r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"
    try:
        return ImageFont.truetype(p, size)
    except Exception:
        return ImageFont.load_default()


canvas = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(canvas)
d.text((PAD, 20), "CASE 002 · SEVEN UNWRAPPERS ON ONE CABINET", font=font(24, True), fill=GOLD)
d.text((PAD, 52), "5.9M-triangle source → 300k retopo → 4096² atlas · every render is the shipped GLB",
       font=font(13), fill=MUTED)

cells = [("source", "Source", "no UVs")] + [(m, n, "") for m, n in METHODS]
for i, (key, name, extra) in enumerate(cells):
    r, c = divmod(i, COLS)
    x = PAD + c * (CELL + PAD)
    y = HEAD + r * (CELL + CELL + LAB + PAD)
    im = Image.open(SRC / (f"{key}_render.png" if key != "source" else "source_render.png"))
    canvas.paste(im.convert("RGB").resize((CELL, CELL), Image.LANCZOS), (x, y))
    d.rectangle([x, y, x + CELL, y + CELL], outline=(55, 59, 66), width=1)
    if key != "source":
        at = Image.open(SRC / f"{key}_atlas.png").convert("RGB").resize((CELL, CELL), Image.LANCZOS)
        canvas.paste(at, (x, y + CELL))
        d.rectangle([x, y + CELL, x + CELL, y + CELL * 2], outline=(55, 59, 66), width=1)
    else:
        d.rectangle([x, y + CELL, x + CELL, y + CELL * 2], outline=(55, 59, 66), width=1)
        d.text((x + 20, y + CELL + 120), "no UVs", font=font(22, True), fill=(70, 74, 80))
    ly = y + CELL * 2 + 8
    if key == "source":
        d.text((x, ly), "Source · 5.9M tris", font=font(15, True), fill=TEXT)
    else:
        rep = json.loads((SRC / f"{key}_report.json").read_text())
        d.text((x, ly), name, font=font(15, True), fill=TEXT)
        d.text((x, ly + 19),
               f"{rep['charts']:,} charts · ΔE {rep['dE']['mean']:.4f} · {rep['psnr']:.1f} dB",
               font=font(11), fill=GOLD if key == "hidetree" else MUTED)

out = SRC / "compare.png"
canvas.save(out, optimize=True)
print("wrote", out, out.stat().st_size // 1024, "KB")
