"""Ghosted coverage overlay: normal render + never-seen surface in red."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"D:\repos\Novel")
from novel.splat_coverage import orbit_views, pvs_mask
from novel.splat_render import SplatRaster, effective_radius, load_splat

SPLAT = r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_TripoSplat_00001_.ply"
OUT = Path(r"D:\repos\Novel\out\splat\chest")
D = np.load(OUT.parent / "chest60/coverage_mask.npz")
PP, RR, BEFORE, AFTER = D["pp"], D["rr"], D["before"], D["after"]
SIZE = 600


def font(n):
    try:
        return ImageFont.truetype("segoeui.ttf", n)
    except Exception:
        return ImageFont.load_default()


def composite(ghost_path, fail_path, path):
    g = np.asarray(Image.open(ghost_path).convert("RGB"), np.float32) / 255.0
    f = np.asarray(Image.open(fail_path).convert("RGB"), np.float32) / 255.0
    out = g * 0.15
    red = f.max(2) > 0.15
    out[red] = 0.8 * f[red] + 0.2 * out[red]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(path, optimize=True)


def main():
    s = load_splat(SPLAT)
    keep = (s["opacity"] > 0.5) & (s["scale"].max(1) < 0.05)
    pos, col = s["pos"][keep], s["col"][keep]
    pvs = pvs_mask(pos, 0.012)
    pos, col = pos[pvs], col[pvs]
    reff = effective_radius(s["scale"][keep])[pvs]
    visual = SplatRaster(pos, col, (reff * 2).astype(np.float32), size=SIZE)

    fail_col = np.tile([0.95, 0.18, 0.12], (len(PP), 1)).astype(np.float32)
    center = (PP.min(0) + PP.max(0)) / 2
    eye, target = orbit_views(5, [-10, 15, 40], 2.2, center)[1]  # front 3/4 with interior

    normal = OUT / "overlay_normal.png"
    visual.render_rgb(eye, target, normal)
    for name, mask in [("before", BEFORE), ("after", AFTER)]:
        sel = np.flatnonzero(~mask)[::3]
        fail = SplatRaster(PP[sel], fail_col[sel],
                           np.maximum(RR[sel] * 0.8, 0.004).astype(np.float32), size=SIZE)
        fail.render_rgb(eye, target, OUT / f"overlay_fail_{name}.png")

    composite(normal, OUT / "overlay_fail_before.png", OUT / "overlay_before.png")
    composite(normal, OUT / "overlay_fail_after.png", OUT / "overlay_after.png")

    j = json.loads((OUT.parent / "chest60/coverage.json").read_text())
    nviews = 15 + len(j["planned"])
    sheet = Image.new("RGB", (SIZE * 3, SIZE + 44), (10, 11, 13))
    for i, (name, title) in enumerate([
            (normal, "RENDERED"),
            (OUT / "overlay_before.png", "15 VIEWS · RED = NEVER SEEN"),
            (OUT / "overlay_after.png", f"{nviews} VIEWS · RED = NEVER SEEN")]):
        sheet.paste(Image.open(name).convert("RGB"), (i * SIZE, 44))
        ImageDraw.Draw(sheet).text((i * SIZE + 14, 14), title,
                                   fill=(217, 160, 91), font=font(15))
    sheet.save(OUT / "coverage_overlay.png", optimize=True)
    print("wrote", OUT / "coverage_overlay.png")

    # coverage numbers for the caption
    print("initial", j["initial_coverage"], "final", j["final_coverage"],
          "reachable", j["final_coverage"] / j["candidate_union"])


if __name__ == "__main__":
    main()
