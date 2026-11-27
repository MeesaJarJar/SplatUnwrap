"""Crop the three renders to the subject with one shared box, for the site."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/site"
OUT.mkdir(parents=True, exist_ok=True)

names = ["render_original.png", "render_ship.png", "render_map.png"]
paths = [ROOT / "out/isochroma" / n for n in names]

a = np.asarray(Image.open(paths[0]).convert("RGB")).astype(np.float32)
border = np.concatenate([
    a[:24].reshape(-1, 3), a[-24:].reshape(-1, 3),
    a[:, :24].reshape(-1, 3), a[:, -24:].reshape(-1, 3)])
bg = np.median(border, axis=0)
d = np.linalg.norm(a - bg, axis=2)
mask = d > 14
mask = ndimage.binary_closing(mask, iterations=6)
mask = ndimage.binary_fill_holes(mask)
lab, n = ndimage.label(mask)
if n > 1:
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    keep = np.argmax(sizes) + 1
    mask = lab == keep
ys, xs = np.where(mask)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
print("bg", bg, "bbox", (x0, y0, x1, y1), "subject px", mask.sum())

# square + 7% margin
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
side = max(x1 - x0, y1 - y0) * 1.14
side = min(side, min(a.shape[0], a.shape[1]))
left = int(round(cx - side / 2))
top = int(round(cy - side / 2))
left = max(0, min(left, a.shape[1] - int(side)))
top = max(0, min(top, a.shape[0] - int(side)))
box = (left, top, left + int(side), top + int(side))
print("crop", box)

for p in paths:
    im = Image.open(p).convert("RGB").crop(box).resize((900, 900), Image.LANCZOS)
    q = OUT / p.name
    im.save(q, optimize=True)
    print("wrote", q, q.stat().st_size // 1024, "KB")
