"""Render the selected camera views with the original Gaussian sizes."""
import json
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"D:\repos\Novel")
from novel.splat_render import SplatRaster, load_splat

SPLAT = r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_TripoSplat_00001_.ply"
OUT = r"D:\repos\Novel\out\splat\chest60"
s = load_splat(SPLAT)
keep = (s["opacity"] > 0.5) & (s["scale"].max(1) < 0.05)
r = SplatRaster(s["pos"][keep], s["col"][keep],
                s["scale"][keep].max(1) * 2.0, size=512)
j = json.load(open(OUT + r"\coverage.json"))
imgs = []
for i, p in enumerate(j["planned"][:12]):
    fn = OUT + rf"\plan_splat_{i:02d}.png"
    r.render_rgb(p["eye"], p["target"], fn)
    imgs.append(fn)

size = 300; cols = 4; rows = 3
sheet = Image.new("RGB", (cols * size, rows * size), (10, 11, 13))
dr = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("segoeui.ttf", 12)
except Exception:
    f = ImageFont.load_default()
for i, fn in enumerate(imgs):
    im = Image.open(fn).convert("RGB").resize((size, size), Image.LANCZOS)
    x, y = (i % cols) * size, (i // cols) * size
    sheet.paste(im, (x, y))
    label = "P%02d  +%d" % (i + 1, j["planned"][i]["gain"])
    dr.text((x + 8, y + 6), label, fill=(230, 227, 220), font=f)
sheet.save(OUT + r"\planned_interior_splat.png")
print("wrote", OUT + r"\planned_interior_splat.png")
