"""Three-panel cutaway: rendered view, then never-seen samples before/after."""
from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"D:\repos\Novel")
from novel.splat_coverage import pvs_mask
from novel.splat_render import SplatRaster, effective_radius, load_splat

SPLAT = r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_TripoSplat_00001_.ply"
OUT = r"D:\repos\Novel\out\splat\chest"
NPZ = r"D:\repos\Novel\out\splat\chest60\coverage_mask.npz"
JSON = r"D:\repos\Novel\out\splat\chest60\coverage.json"
SIZE = 600


def font(n):
    try:
        return ImageFont.truetype("segoeui.ttf", n)
    except Exception:
        return ImageFont.load_default()


def main():
    d = np.load(NPZ)
    pp, rr, before, after = d["pp"], d["rr"], d["before"], d["after"]
    s = load_splat(SPLAT)
    keep = (s["opacity"] > 0.5) & (s["scale"].max(1) < 0.05)
    pos, col = s["pos"][keep], s["col"][keep]
    pvs = pvs_mask(pos, 0.012)
    pos, col = pos[pvs], col[pvs]
    reff = effective_radius(s["scale"][keep])[pvs]
    center = pp.mean(0)

    eye = np.array([0.0, 1.6, -1.5])
    target = np.array([0.0, -0.12, 0.0])
    view = target - eye
    view /= np.linalg.norm(view)

    # keep the far half, so the cut reveals the interior rather than the cut face
    keep_p = ((pos - center) @ view) < 0
    keep_r = ((pp - center) @ view) < 0

    normal = OUT + r"\cut_normal.png"
    SplatRaster(pos[keep_p], col[keep_p], (reff[keep_p] * 2).astype(np.float32),
                size=SIZE).render_rgb(eye, target, normal)

    for name, mask in [("before", before), ("after", after)]:
        sel = keep_r & ~mask
        SplatRaster(pp[sel], np.tile([0.92, 0.22, 0.16], (sel.sum(), 1)).astype(np.float32),
                    np.maximum(rr[sel], 0.004).astype(np.float32),
                    size=SIZE).render_rgb(eye, target, OUT + rf"\cut_red_{name}.png")

    j = json.loads(open(JSON, encoding="utf-8").read())
    nviews = 15 + len(j["planned"])
    sheet = Image.new("RGB", (SIZE * 3, SIZE + 44), (10, 11, 13))
    for i, (path, title) in enumerate([
            (normal, "RENDERED CUT"),
            (OUT + r"\cut_red_before.png", "15 VIEWS · RED = NEVER SEEN"),
            (OUT + r"\cut_red_after.png", f"{nviews} VIEWS · RED = NEVER SEEN")]):
        sheet.paste(Image.open(path).convert("RGB"), (i * SIZE, 44))
        ImageDraw.Draw(sheet).text((i * SIZE + 14, 14), title,
                                   fill=(217, 160, 91), font=font(15))
    sheet.save(OUT + r"\coverage_cutaway.png", optimize=True)
    print("wrote", OUT + r"\coverage_cutaway.png")


if __name__ == "__main__":
    main()
