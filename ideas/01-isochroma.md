# 01 — Isochroma: UVs as an appearance code

Status: **implemented, tested on the full 5.75M-tri asset.**
Files: `isochroma/pipeline.py`, `common/arap.py`, `common/mesh.py`.
Artifacts: `out/isochroma/atlas_512_map.png`, `hippogriff_isochroma_512_map.glb`,
`render_map.png`, `report_512_map.json`.

---

## 1. Problem

The asset has no UVs and no texture. Its entire diffuse appearance is a per-vertex color
field on 5.75M triangles. A conventional unwrap + bake must choose a spatial chart layout and
spend texels uniformly per unit area. On this asset that is the wrong allocation:

- 75% of vertices have luma < 0.02 (near-black body);
- the distinctive appearance is concentrated in a few bright accents;
- a single 4K atlas has ~2.9 texels per triangle, so most of the texture budget is spent on
  nearly flat black.

## 2. Observation

In OKLab, the 2.87M vertex colors are almost one-dimensional:

- PCA-1: **99.42%** of variance; PCA-2: 99.85%.
- A 256-entry **continuous** 1D LUT: mean ΔE **0.0083**, p95 **0.0205**.
- 92.4% of faces are below ΔE 0.02; the residual is the bright accents.

This is not an assumption about the method; it is measured on the asset. The rest of the
method follows from it.

## 3. Method

### 3.1 The 1D attempt, and the 2D body map

The first version used PCA-1 of OKLab: `t = (c - μ) · v₁`, normalized, fitted to a 256-entry
continuous LUT, with UV `(t, strip_v)`. It scored mean ΔE 0.0083 and looked plausible on the
numbers — but the render exposed the failure: the gray horse body and the gold eagle head
share lightness, so the 1D curve averaged them into brown. A body-only refit (ΔE 0.0079) did
not fix it; the hue is the residual the first axis cannot carry.

The shipped version replaces the body curve with a **2D principal-colour map**:

1. Convert `COLOR_0` (linear RGB) to OKLab.
2. PCA-2 on the body vertices: `(u, v) = (PC1(c), PC2(c))`, each normalized by the
   0.2/99.8 percentiles.
3. Bin into a **192×192** map; each texel stores the mean OKLab colour of the vertices that
   land there; empty texels are filled from the nearest occupied texel.
4. Body UV = the binned/continuous `(u, v)`; the map reconstructs the body at mean ΔE **0.0028**
   (p95 0.0083).

The accent charts keep their own 1D curves because those accents are genuinely 1D ramps; the
body is not.

Why a 2D map, not a palette: the map is a continuous colour-space image sampled bilinearly.
A discrete palette blends unrelated cells; the principal map's neighbouring texels are
perceptually neighbouring colours.

### 3.2 Residual charts

1. Build a 250k-face proxy (quadric decimation, color transferred by nearest vertex).
2. Face residual = max of its 3 vertex residuals.
3. Select faces with residual > τ (τ = 0.05), dilate 2 rings for coherent charts, keep
   connected components ≥ 30 faces.
4. Map the proxy chart labels to the full-resolution faces by nearest proxy face.

### 3.3 Flattening, or the next-best encoding

For each full-res chart:

- **Tutte initialization**: extract the boundary loop, map it to a circle by arc length, solve
  the uniform Laplacian for the interior. Injective for a topological disk.
- **ARAP refinement** with two pins; if any triangle flips, fall back to the Tutte map.
- If the chart has holes / multiple boundary loops, Tutte is unavailable and ARAP may flip.
  Instead of dropping the accent, fit a **local 1D curve** to that chart's colors (64 entries)
  and allocate a small local strip. No flattening, no flips.

This is the method's real structure: **choose the lowest-dimensional encoding that is valid
for each region** — 2D body map, local 1D, or 2D chart.

### 3.4 Atlas and bake

- Body map: 192 × 192 px at the top-left.
- Local ramps: 21 strips, 64 × 16 px each.
- 2D charts: ARAP UVs packed into the remaining area; baked from full-res vertex colors on the
  GPU (moderngl, sRGB framebuffer).
- The body map and local ramps are written analytically from their bins/LUTs; dilation is
  restricted so it never bleeds into them.

## 4. Results

512² atlas, full 5.75M-tri mesh:

| metric | value |
|---|---|
| ΔE mean | **0.00506** |
| ΔE p50 / p95 / p99 / max | 0.0035 / 0.0127 / 0.0317 / 0.2696 |
| PSNR (linear RGB) | **47.08 dB** |
| atlas PNG | **97 KB** |
| body map | 192², ΔE 0.0028 (p95 0.0083) |
| chart coverage | 1.18% of faces |
| charts | 1 × body map, 3 × 2D, 21 × local 1D |
| 1D version (retired) | ΔE 0.0095, PSNR 41.8 dB |
| GLB | 126.7 MB (geometry unchanged) |

The 1D version has a similar *mean* but fails visually: the gray body reads brown and the gold
head loses its hue. The 2D body map restores the body; the local strips keep the accents. This
is the clearest argument for the hybrid: **the mean hides the hue; the render does not.**

## 5. Novelty, honestly

Known pieces:

- 1D and 2D palette/SOM texturing (Sheng Xu, 2014; `trimesh.color_to_uv`; NeuQuant, 1994;
  palette workflows).
- ARAP/Tutte flattening.
- Principal-component colour maps.

New pieces:

- A **hybrid per-region encoding**: one 2D principal-colour map for the body, local 1D curves
  for the accents, and spatial ARAP charts for the genuinely 2D detail — chosen by injectivity
  and residual.
- The measured structure of this asset class (AI-generated, unlit, vertex-coloured) as a design
  principle: 99.4% of the variance is 1D, but the remaining 0.6% is hue and must be carried by
  a second axis.
- The honest negative result: the 1D-only version passed the mean and failed the render.

The 2D body map is close to prior palette work; the hybrid is the remaining claim. This is not
a general-purpose unwrap. It is valid only for unlit/diffuse-only assets. The local 1D UV
triangles are degenerate; normal, AO and lightmap baking require a different method.

## 6. Limitations / next experiments

1. **No credible traditional baseline yet.** Blender Smart UV and auto-seam both pack
   catastrophically (41,869 islands; 0.67% UV area at 512²). Need xatlas for a fair
   rate–distortion control.
2. **Accent charts still use 1D/local curves.** The chart faces average ΔE 0.016 versus 0.005
   for the body map. A cut-to-disk flattener (instead of dropping to a local curve) or a local
   2D map would improve the accents.
3. **UV map cost.** The output still stores 2 floats per vertex for 2.87M vertices (~23 MB).
   The body UV is two principal coordinates; the local curves are 1D. A compact/quantized UV
   representation is a natural follow-up.
4. **The body map is a colour code, not a spatial map.** It is 192², and the charts cover 1.18%
   of faces. That is the point, but it means the "2D unwrap" story is secondary.
