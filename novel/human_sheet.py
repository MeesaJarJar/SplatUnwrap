"""Build the blinded A-D sheet for the human preference protocol."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/case006/human_study"
items = [
    (ROOT / "out/case004/views/maxrect_02.png", "A"),
    (ROOT / "out/case004/views/xatlas_02.png", "B"),
    (ROOT / "out/case002/views/none.png", "C"),
    (ROOT / "out/case004/views/reeb_02.png", "D"),
]
# conformal view 02 lives in the same view set as the hybrid
items[2] = (ROOT / "out/case004/views/conformal_02.png", "C")

size, cap = 640, 54
canvas = Image.new("RGB", (size * 2, (size + cap) * 2), (10, 11, 13))
d = ImageDraw.Draw(canvas)
try:
    f = ImageFont.truetype("segoeui.ttf", 28)
except Exception:
    f = ImageFont.load_default()
for i, (path, label) in enumerate(items):
    r, c = divmod(i, 2)
    x, y = c * size, r * (size + cap)
    im = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    canvas.paste(im, (x, y + cap))
    d.text((x + 18, y + 12), label, fill=(233, 231, 226), font=f)
canvas.save(OUT / "sheet.png", optimize=True)
print("wrote", OUT / "sheet.png", canvas.size)
