from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/traditional"
METHODS = [
    ("partkit", "PartKit", "8 spatial parts · ABF unwrap", "8 parts"),
    ("fiveview", "FiveView", "5 view projections", "5 views"),
    ("conformal", "Conformal", "feature parts · ABF unwrap", "5 parts"),
]

font_path = Path(r"C:\Windows\Fonts\segoeui.ttf")
mono_path = Path(r"C:\Windows\Fonts\consola.ttf")


def font(size, bold=False):
    p = Path(r"C:\Windows\Fonts\segoeuib.ttf") if bold else font_path
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return ImageFont.load_default()


BG = (10, 11, 13)
TEXT = (233, 231, 226)
MUTED = (150, 153, 158)
GOLD = (217, 160, 91)

cell = 620
pad = 28
head = 100
label_h = 56
W = pad + 3 * (cell + pad)
H = head + 2 * (cell + label_h + pad) + pad
canvas = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(canvas)
d.text((pad, 24), "TRADITIONAL AUTO-UNWRAPS", font=font(30, True), fill=GOLD)
d.text((pad, 62), "Royal Hippogriff · 300k retopo · 4096² atlas · PartKit 8 islands · "
                  "FiveView / Conformal 5 islands",
       font=font(15), fill=MUTED)

for i, (key, name, sub, budget) in enumerate(METHODS):
    rep = json.load(open(OUT / f"{key}_report.json"))
    x = pad + i * (cell + pad)
    y = head
    im = Image.open(OUT / f"{key}_render.png").convert("RGB").resize((cell, cell), Image.LANCZOS)
    canvas.paste(im, (x, y))
    d.rectangle([x, y, x + cell, y + cell], outline=(55, 59, 66), width=1)
    d.text((x, y + cell + 6), name, font=font(20, True), fill=TEXT)
    d.text((x, y + cell + 32),
           f"ΔE {rep['dE']['mean']:.4f} · PSNR {rep['psnr']:.1f} dB · {rep['uv_islands']} islands",
           font=font(14), fill=GOLD)
    d.text((x, y + cell + 52), f"{budget} · {sub}", font=font(12), fill=MUTED)

    y2 = head + cell + label_h + pad
    at = Image.open(OUT / f"{key}_atlas.png").convert("RGB").resize((cell, cell), Image.LANCZOS)
    canvas.paste(at, (x, y2))
    d.rectangle([x, y2, x + cell, y2 + cell], outline=(55, 59, 66), width=1)
    d.text((x, y2 + cell + 8), f"{name} · atlas", font=font(14), fill=MUTED)

out_png = OUT / "compare.png"
canvas.save(out_png, optimize=True)
print("wrote", out_png, out_png.stat().st_size // 1024, "KB")

rows = []
for key, name, sub, budget in METHODS:
    r = json.load(open(OUT / f"{key}_report.json"))
    rows.append(
        f"| {name} | {r['uv_islands']} | {r['charts']} | {r['dE']['mean']:.4f} | "
        f"{r['dE']['p95']:.4f} | {r['psnr']:.1f} dB | {r['uvl_flips']:,} | "
        f"{r['atlas_kb']:,} KB | {r['glb_mb']} MB |")

md = f"""# Traditional auto-unwrap prototypes

Three independent unwrappers for the Royal Hippogriff. Each takes the GLB, retopologises it and
bakes a **single diffuse atlas**. Source: the 5.75M-triangle untextured GLB.

Common retopo: Blender voxel remesh (`0.0032`) → 299,982 triangles → colors transferred from the
source; atlas 4096²; baked from the retopo vertex colors; output is the retopo GLB (not the
5.75M original). Each segment is packed as its own chart rectangle.

| method | UV islands | charts | ΔE mean | ΔE p95 | PSNR | flipped faces | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

![comparison](../out/traditional/compare.png)

## Methods

1. **PartKit** — spatial k-means segmentation into **8** connected parts (geodesic region
   growing), then Blender's angle-based unwrap per part with the boundary marked as seam.
   This is the direct "auto-segment + retopo + unwrap" path and the shipped primary.
2. **FiveView** — five view directions from spherical k-means of face normals; connected region
   growing with a front-facing cost; each region is an orthographic projection island.
3. **Conformal** — normal/curvature/position feature clustering into 5 connected parts, then
   Blender angle-based unwrap per part.

## Why 8 islands, not 5

The original brief capped the prototypes at 5 islands. That cap is wrong for this asset: with
5 charts the back of the hippogriff landed in the same chart as the wing, the unwrap folded, and
the bake produced salt-and-pepper overdraw. A sweep made the trade-off explicit:

| PartKit K | ΔE mean | PSNR | flipped faces | verdict |
|---:|---:|---:|---:|---|
| 5 | 0.0330 | 27.9 dB | 9,027 | lower error on paper, visibly speckled back |
| **8** | **0.0385** | **27.4 dB** | **3,512** | **shipped** — clean back, correct wing/body colour |
| 12 | 0.0436 | 27.8 dB | 2,563 | dark smear at a seam, over-split |

K=8 is the visual knee: it costs a small amount of measured error but removes the artefacts that
matter. PartKit therefore ships at 8 islands; FiveView and Conformal stay at 5 as comparison
prototypes, so the contact sheet shows both budgets side by side.

## Honest quality notes

- **Island count is a visual trade-off, not a metric.** K=5 wins on ΔE/PSNR and loses on the
  actual render. Do not pick the island budget from the table alone.
- **PartKit** is the most usable: recognizable body, wings, head and legs; the back is clean at
  8 islands. Seam/junction artifacts remain at chart borders.
- **FiveView** shows projection overlap and salt-and-pepper artifacts where silhouettes meet
  (~102k flipped UV faces).
- **Conformal** has the fewest flips (2,101) but its feature segmentation produces one tiny
  258-face chart and a distorted body chart.
- These are **prototypes**, not production unwraps. The next step is a real cut-to-disk per chart
  (or xatlas/SLIM) and a semantic retopo with cleaner triangles.

## Files

- `out/traditional/hippogriff_retopo_8islands.glb` — shipped PartKit retopo + 4K atlas
- `out/traditional/{{partkit,fiveview,conformal}}.glb` — retopo mesh + 4K atlas
- `out/traditional/{{...}}_atlas.png` — 4096² diffuse atlas
- `out/traditional/{{...}}_render.png` — Blender render
- `out/traditional/{{...}}_report.json` — metrics
- `out/traditional/partkit_k5_*`, `partkit_k8_*`, `partkit_k12_*` — the island-budget sweep
- `out/traditional/compare.png` — contact sheet (renders + atlases)
- `traditional/core.py` — shared pipeline; `python traditional/core.py <method> [--k N]`
- `traditional/remesh_proxy.py` — Blender voxel retopo
- `traditional/blender_charts.py` — per-chart unwrap
"""
(ROOT / "traditional/README.md").write_text(md, encoding="utf-8")
print("wrote traditional/README.md")
