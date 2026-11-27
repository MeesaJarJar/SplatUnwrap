"""Contact sheet for the multi-view eye test."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"D:\repos\Novel\out\case004")
rows = json.load(open(OUT / "perceptual.json"))
items = [("portfolio", "PORTFOLIO"), ("conformal", "CONFORMAL"), ("hybrid", "HYBRID 64")]
ims = [Image.open(OUT / "views" / f"{k}_00.png").convert("RGB") for k, _ in items]
w, h = ims[0].size
out = Image.new("RGB", (w * 3, h + 64), (10, 11, 13))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype("segoeui.ttf", 19)
except Exception:
    f = ImageFont.load_default()
for i, (im, (k, label)) in enumerate(zip(ims, items)):
    out.paste(im, (i * w, 64))
    text = "{}   SSIM {:.3f}   LPIPS {:.3f}".format(label, rows[k]["ssim"], rows[k]["lpips"])
    d.text((i * w + 16, 14), text, fill=(233, 231, 226), font=f)
out.save(OUT / "eye_contact.png", optimize=True)
print("wrote", out.size)
