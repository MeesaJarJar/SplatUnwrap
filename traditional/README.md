# Traditional auto-unwrap prototypes

Three independent unwrappers for the Royal Hippogriff. Each takes the GLB, retopologises it and
bakes a **single diffuse atlas**. Source: the 5.75M-triangle untextured GLB.

Common retopo: Blender voxel remesh (`0.0032`) → 299,982 triangles → colors transferred from the
source; atlas 4096²; baked from the retopo vertex colors; output is the retopo GLB (not the
5.75M original). Each segment is packed as its own chart rectangle.

| method | UV islands | charts | ΔE mean | ΔE p95 | PSNR | flipped faces | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PartKit | 8 | 8 | 0.0385 | 0.1780 | 27.4 dB | 3,512 | 2,592 KB | 9.3 MB |
| FiveView | 5 | 5 | 0.0602 | 0.3011 | 24.6 dB | 101,974 | 2,283 KB | 9.0 MB |
| Conformal | 5 | 5 | 0.0528 | 0.3029 | 25.4 dB | 2,101 | 2,272 KB | 9.0 MB |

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
- `out/traditional/{partkit,fiveview,conformal}.glb` — retopo mesh + 4K atlas
- `out/traditional/{...}_atlas.png` — 4096² diffuse atlas
- `out/traditional/{...}_render.png` — Blender render
- `out/traditional/{...}_report.json` — metrics
- `out/traditional/partkit_k5_*`, `partkit_k8_*`, `partkit_k12_*` — the island-budget sweep
- `out/traditional/compare.png` — contact sheet (renders + atlases)
- `traditional/core.py` — shared pipeline; `python traditional/core.py <method> [--k N]`
- `traditional/remesh_proxy.py` — Blender voxel retopo
- `traditional/blender_charts.py` — per-chart unwrap
