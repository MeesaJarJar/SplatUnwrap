# Splat Unwrap

**MeesaJarJar's UV lab.** Live site: **https://meesajarjar.github.io/SplatUnwrap/** ·
Code: **https://github.com/MeesaJarJar/SplatUnwrap**

An idea lab. The rule is not "does it work" — it is **"is the mechanism actually new?"**
Every candidate gets a prior-art scan before implementation, every method is tested on the
same asset, and a render has to agree with the numbers.

Asset under test: `C:\Users\meesa\Downloads\Royal_hippogriff.glb`

---

## 1. The asset is not what the brief said

| property | value |
|---|---|
| vertices / triangles | **2,872,955 / 5,753,588** |
| UVs | **none** (`TEXCOORD_0` absent) |
| textures / images | **none** |
| appearance | per-vertex `COLOR_0`, float32 linear RGB |
| material | `KHR_materials_unlit`, roughness 1, metallic 0 |
| topology | one component, ~156 genus, 3,534 non-manifold edges |
| color field | 75% of vertices have luma < 0.02; mean RGB ≈ (0.040, 0.027, 0.018) |

So "diffuse texture" here means **baking a 2.87M-sample vertex-color field** into one atlas.
A traditional unwrap would have to represent 5.75M triangles with a single texture; at 4K that
is ~2.9 texels per triangle, and the UV map itself (2 floats/vertex ≈ 23 MB) costs more than a
2K texture.

Measured color structure (OKLab, 2.87M samples):

- PCA-1 explains **99.42%** of the variance; PCA-2 explains 99.85%.
- A **256-entry continuous 1D LUT** reconstructs the colors at mean ΔE **0.0083**, p95 **0.0205**.
- 92.4% of faces fit that curve at ΔE < 0.02; the rest are bright accents (beak, talons, eyes).

That last fact is the whole opening.

---

## 2. The prior-art graveyard

Four ideas were designed, then killed by a literature scan before implementation. They are
recorded here because the lab's value is partly in *not* building them.

| Idea | Mechanism | Killed by |
|---|---|---|
| **Fisher Atlas** | flatten the texture's structure tensor (`JᵀJ`) instead of the geometric metric | Sander et al., *Signal-Specialized Parametrization*, EGSR 2002 — same IMT, same anisotropy, still shipping in Microsoft UVAtlas |
| **Griffith Atlas** | seams as quasi-static brittle cracks with a Griffith/cohesive toughness | Weill-Duflos et al., *Joint optimization of distortion and cut location … Ambrosio–Tortorelli*, GMP 2023 — the AT functional *is* Griffith fracture, applied to UV cuts, with spatially varying toughness |
| **Kohonen Atlas** | UV = 2D SOM coordinate of the vertex color; atlas = codebook | `trimesh.visual.color.color_to_uv` (shipped); NeuQuant (1994); Chang et al. (2006); palette texturing |
| **Self-Portrait Atlas** | unwrap by rendering the mesh and packing selected views | Waechter et al., ECCV 2014; Décoret et al., *Billboard Clouds*, SIGGRAPH 2003; Blender Smart UV Project |

The lesson is uncomfortable but useful: **in UV unwrapping, the obvious mechanisms are
already published or shipped.** What is left is not a new solver — it is a new *encoding*,
chosen for the actual asset.

---

## 3. Method 1 — **Isochroma** (implemented, tested)

**Thesis:** for an unlit, diffuse-only asset, the UV map does not have to be spatial. It can be
an **appearance code**: a coordinate in colour space, plus spatial charts only where the colour
needs them.

The first shipped version used a single 1D curve. It passed the mean and failed the eye: the
gray horse body and the gold eagle head share lightness, so the curve averaged them into brown.
The shipped version replaces the body curve with a 2D map:

- **Body:** PCA-2 of OKLab → **192×192 principal-colour map**. UV = `(PC1, PC2)`; each texel
  stores the mean colour of the vertices that land there.
- **Accents:** full-res 2D charts, ARAP-flattened with a Tutte (boundary-on-circle) initialization.
- **Charts with holes/handles:** fall back to **local 1D curves** — no flattening, no flips.
- **Atlas:** one 192² body map + 21 local accent ramps + 3 charts, 512².

### Result (full 5.75M-tri mesh, 512² atlas)

| metric | value |
|---|---|
| ΔE OKLab, mean | **0.00506** |
| ΔE p50 / p95 / p99 | 0.0035 / 0.0127 / 0.0317 |
| PSNR (linear RGB) | **47.1 dB** |
| atlas PNG | **97 KB** |
| 2D body map | 192², mean ΔE 0.0028 (p95 0.0083) |
| chart coverage | 1.18% of faces (3 2D + 21 local strips) |
| 1D version (retired) | ΔE 0.0095, PSNR 41.8 dB |
| GLB | 126.7 MB (geometry unchanged), 512² texture |

Visual check (same camera, emission-only):

- `out/isochroma/render_original.png` — original vertex colors
- `out/isochroma/render_ship.png` — 1D body only (retired: gray body reads brown)
- `out/isochroma/render_map.png` — 2D body map + local curves (shipped)

The 2D map matters: the 1D curve passes the numeric test but visibly turns the gray body brown.
This is why the lab requires a render, not just ΔE.

### Honest novelty

2D palette / SOM texturing is known (`trimesh.color_to_uv`; NeuQuant 1994; palette workflows).
The 2D principal-colour map is a pragmatic correction to the 1D version and sits close to that
prior art. The remaining claim is the **hybrid**: one 2D body map + local 1D accent curves +
spatial ARAP charts, chosen per region.

It is an **asset-specific encoding**, not a new general-purpose unwrap. It is only valid for
unlit/diffuse-only assets: the local 1D triangles are degenerate, so normal/AO/lightmap baking
is off the table.

---

## 4. Method 2 — **Budget Atlas** (designed, not built)

**Thesis:** the UV map is not the bottleneck — the geometry is. A 126 MB mesh with a 97 KB
texture is an unbalanced asset. The right question is not "what is the best unwrap of 5.75M
triangles" but "what mesh + UV + texture uses the fewest bytes at a target appearance error?"

Objective:

```
minimize   bytes(mesh) + bytes(UV) + bytes(texture)
subject to ΔE(render, original) <= τ
over       face count F, atlas size W, and UV layout
```

Algorithm: appearance-aware decimation → traditional unwrap (xatlas/ARAP) → bake/evaluate →
Pareto search over `(F, W)`. The output is a conventional, non-overlapping UV atlas of a
simplified mesh — the opposite end of the representation spectrum from Isochroma.

Why it is new: appearance-preserving simplification and UV optimization exist separately; a
**joint geometry/UV/texture rate–distortion** search for a UV atlas does not, as far as the
scan found. It is also the honest answer to the 5.75M-triangle elephant.

Risk: it changes topology. Needs sign-off before implementation.

---

## 5. Open issue: the baseline

The first traditional controls are **not usable**:

| baseline | islands | UV area used | ΔE @512² | ΔE @4K |
|---|---|---|---|---|
| Blender Smart UV Project | 41,869 | **0.67%** | 0.124 | 0.060 |
| Blender angle-based unwrap + 60° auto-seams | many | tiny | 0.135 | 0.150 |

Both pack catastrophically (margins dominate), so increasing texture resolution barely helps.
They are packing failures, not fair unwraps. A credible control needs **xatlas** (or PartUV),
which is the standard modern baseline. That requires `pip install xatlas` — a state change, so
it is waiting for approval.

---

## 6. Reproduce

```powershell
# Isochroma, full-res, 512 atlas
python D:\repos\Novel\isochroma\pipeline.py --atlas 512 --tau 0.05 --dilate 2 --min-faces 30

# proxy baseline (Blender Smart UV)
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.EXE" -b --python D:\repos\Novel\baselines\blender_smartuv.py
python D:\repos\Novel\baselines\eval_rd.py --uv D:\repos\Novel\work\proxy_smartuv.npz --tag smart

# render the result
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.EXE" -b --python D:\repos\Novel\tools\render_glb.py -- D:\repos\Novel\out\isochroma\hippogriff_isochroma_512_map.glb D:\repos\Novel\out\isochroma\render_map.png
```

### Layout

```
Novel/
  index.html   self-contained single-page project site + atlas editor
  common/      mesh IO, color spaces, topology, ARAP/Tutte
  isochroma/   method 1
  traditional/ three auto-unwrap prototypes + Blender retopo/unwrap
  novel/       peel / appearance-seam / rigid-net / readable-atlas experiments
  baselines/   Blender Smart UV / auto-seam + rate-distortion eval
  tools/       probes, renderer, preview-mesh builder, site builder
  ideas/       method dossiers
  out/         atlases, GLBs, renders, reports
  out/site/    cropped renders + 220k-triangle WebGL preview mesh
  work/        cached proxy and intermediate UV data
```

## 7. The one-page site

`index.html` is a self-contained project page (≈ 5.2 MB). All renders are embedded as WebP,
the 512² atlas as PNG, and the 220k-triangle preview mesh as a base64 binary. Open it directly;
no server is required.

The page includes a live **atlas editor**: brush / pencil / eraser / fill / picker; **marquee,
lasso and magic-wand selection**; **hue, saturation, lightness, contrast and black / white /
gamma (levels) adjustments**; palette; brush size; undo / redo / reset / download; a UV-coverage
overlay; and a WebGL hippogriff that updates as you paint or grade. The body map is
colour-indexed, so a selection on it recolours a colour range; the circular charts are spatial,
so selecting one recolours that body part.

The 3D view uses a 220k-triangle stand-in (the real asset is 5.75M
triangles); the texture it samples is the real 512² atlas. The preview mesh is built by
decimating each UV island separately, so the shipped seams survive; the accent charts are kept
at full resolution.

Rebuild:

```powershell
python D:\repos\Novel\tools\build_preview_mesh.py   # shipped GLB -> 220k preview
python D:\repos\Novel\tools\build_site.py           # embed renders, atlas, mesh
```

## 8. Traditional auto-unwraps

Three separate unwrappers in `traditional/`, each auto-segmenting and retopologising the source
to a ~300k mesh and baking a single 4K diffuse atlas. The output GLB is the retopo, not the
5.75M original.

| method | islands | ΔE mean | PSNR | flipped UV faces | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|
| **PartKit** (8 spatial parts + ABF) | 8 | **0.0385** | **27.4 dB** | 3,512 | 2.5 MB | 9.3 MB |
| FiveView (5 view projections) | 5 | 0.0602 | 24.6 dB | 101,974 | 2.2 MB | 9.0 MB |
| Conformal (5 feature parts + ABF) | 5 | 0.0528 | 25.4 dB | 2,101 | 2.2 MB | 9.0 MB |

See `traditional/README.md` and the contact sheet `out/traditional/compare.png`.

**Why PartKit ships 8 islands, not 5.** The brief capped the prototypes at 5. At 5 the back of
the hippogriff shared a chart with the wing, the unwrap folded, and the bake produced
salt-and-pepper overdraw. The island sweep made the trade-off explicit:

| PartKit K | ΔE mean | PSNR | flipped faces | verdict |
|---:|---:|---:|---:|---|
| 5 | 0.0330 | 27.9 dB | 9,027 | lower error on paper, visibly speckled back |
| **8** | **0.0385** | **27.4 dB** | **3,512** | **shipped** — clean back, correct wing/body colour |
| 12 | 0.0436 | 27.8 dB | 2,563 | dark smear at a seam, over-split |

K=8 is the visual knee: it trades a little measured error for removing the artefacts that matter.
The lower error at K=5 is not the better render. FiveView and Conformal stay at 5 as comparison
prototypes.

**Honest caveats:** PartKit is the most usable — body, wings, head and legs read correctly and the
back is clean, though seam/junction artifacts remain at chart borders. FiveView shows projection
overlap at silhouettes. Conformal has fewer flipped faces but a tiny 258-face chart and a
distorted body chart. A real cut-to-disk per chart (or xatlas/SLIM) is the next step.

Reproduce:

```powershell
python D:\repos\Novel\traditional\core.py partkit --k 8 --suffix _k8
python D:\repos\Novel\traditional\core.py fiveview
python D:\repos\Novel\traditional\core.py conformal
```

## 9. Unwrap lab tests

Three more unwrappers in `novel/`, run on the same 300k retopo and 4096² atlas. They test the
"slit it and peel it" hypothesis, appearance-aware seams, and exact isometry. ΔE and PSNR are
joined by two geometric measures: UV self-overlap (additive rasterisation, not flipped-face
count) and the fraction of faces within ±5% of the median UV/3D area ratio.

| method | islands | ΔE mean | PSNR | flipped faces | ±5% area | UV overlap | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **RigidNet** (rigid nets) | 9,715 | **0.0063** | **40.1 dB** | **0** | **100%** | 1.1% | 7.1 MB | 17.3 MB |
| PartKit K=8 (shipped) | 8 | 0.0385 | 27.4 dB | 3,512 | 0.9% | 0.8% | 2.6 MB | 9.3 MB |
| SeamHider | 8 | 0.0815 | 25.0 dB | 5,423 | 1.0% | 5.5% | 2.4 MB | 9.1 MB |
| HideTree | 1 | 0.1070 | 24.2 dB | 58,923 | 0.2% | 5.7% | 3.4 MB | 10.1 MB |

- **HideTree** — one branched seam (spine + four legs + two wing roots). The cut really does
  produce a disk: one boundary loop, 1,658 vertices, verified. ABF then folds 58,923 faces; the
  hide wraps through itself. The one-seam idea is topologically right and geometrically
  impossible at this curvature.
- **SeamHider** — geodesic chart growth with a colour-gradient penalty, so seams prefer colour
  boundaries. The cuts look plausible, but the charts go lopsided, texel density collapses and
  ΔE roughly doubles. Balanced charts matter more than pretty seams.
- **RigidNet** — near-planar patches unfolded edge by edge with exact edge lengths, then packed.
  Every UV edge is 0.3129× its 3D length (one global scale), with zero flipped faces. Patches are
  split recursively until their unfold has no self-overlap, which is why the island count is high:
  the average patch is 31 triangles, so injectivity is paid for in seams.

The winner is **RigidNet** on appearance and geometry; **PartKit K=8** remains the practical asset
(8 islands, 9.3 MB). That gap is the honest trade-off: distortion is free if you pay in seams.

Reproduce:

```powershell
python D:\repos\Novel\novel\core.py hidetree
python D:\repos\Novel\novel\core.py seamhider --k 8
python D:\repos\Novel\novel\core.py rigidnet --mode spatial --k 256 --tag _k256r

# renders (Blender)
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.EXE" -b `
  --python D:\repos\Novel\tools\render_glb.py -- `
  D:\repos\Novel\out\novel\rigidnet.glb `
  D:\repos\Novel\out\novel\rigidnet_render.png
```

## 10. Human-readable atlas

The readable variant asks a different question: not "lowest error" but "can an artist name the
islands". The answer is **`out/novel/readable.glb`**: 16 named charts in a character-sheet
layout — torso left/right (split again where ABF folds), chest, rump, head, neck, tail, both
wings, four legs.

How it works (`novel/anatomy.py`):

1. **Anatomical seeds** — nose, six points along the spine, the four feet and both wingtips.
2. **Geodesic growth** — uniform-cost region growing, so each chart is one body part.
3. **ABF per part** — Blender's angle-based unwrap, cached.
4. **Overlap repair** — each chart's UVs are rasterised additively; any chart with more than
   0.4% self-overlap is split in two (geodesic bipartition) and re-unwrapped. Three rounds.

| method | charts | ΔE mean | PSNR | flipped faces | UV overlap | atlas | readable |
|---|---:|---:|---:|---:|---:|---:|---|
| **Readable · ABF + repair** | 16 | **0.0268** | **29.2 dB** | 4,253 | **0.01%** | 2.2 MB | named rows |
| PartKit K=8 (shipped) | 8 | 0.0385 | 27.4 dB | 3,512 | 0.77% | 2.6 MB | unnamed |
| RigidNet (quality ceiling) | 9,715 | 0.0063 | 40.1 dB | 0 | 1.1% | 7.1 MB | unreadable |

Readable beats the shipped PartKit on ΔE, PSNR and UV overlap with twice the charts. RigidNet
still wins on raw image error; it is a 9,715-piece puzzle and not an atlas a person can navigate.

Killed on the way:

- **Pattern** — per-part cylindrical unroll (u = along the part, v = around it). Tidiest
  rectangles of the batch (aspect 1.1), but non-tube parts fold: 31% UV overlap, 76,676 flips.
- **Paper-doll** — cut each part at the sagittal plane and project it from the side. Compact
  rectangles, but silhouettes fold: 42% overlap, 90,914 flips.
- **Rug** — place each chart at its body position so the atlas reads as a flattened animal.
  Relaxation produces a diagonal scatter, not a hippogriff.

Labels are drawn on a preview copy (`out/novel/anatomy3_atlas_labeled.png`); the shipped atlas
is the same layout without text. Files: `out/novel/readable.glb`, `readable_atlas.png`,
`readable_render.png`, `readable_report.json`.

Reproduce:

```powershell
python D:\repos\Novel\novel\anatomy.py anatomy3
```

## 11. Case 002 — the cabinet

A second ComfyUI asset (`D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_00008_.glb`):
5.9M triangles, vertex colour, no UVs. Voxel remesh at `0.0028` → 300k retopo, then the same
seven unwrappers and the same 4096² bake, with no per-asset tuning. Reproduce with
`novel/case002.py`.

| method | charts | ΔE mean | PSNR | flipped faces | UV overlap | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|
| **HideTree** (1 seam) | **1** | **0.0059** | 39.3 dB | 610 | **0.0009%** | 3.8 MB | 10.5 MB |
| PartKit K=8 | 8 | 0.0061 | 39.6 dB | 706 | 0.011% | 4.0 MB | 10.7 MB |
| RigidNet | 7,888 | 0.0074 | 33.9 dB | **0** | 0.0054% | 7.5 MB | 17.6 MB |
| Conformal | 8 | 0.0075 | **40.8 dB** | 613 | 0.0036% | 3.7 MB | 10.4 MB |
| SeamHider | 8 | 0.0082 | 39.1 dB | 744 | 0.0016% | 4.1 MB | 10.9 MB |
| Panels (readable) | 8 | 0.0114 | 34.8 dB | 660 | 0.014% | 3.3 MB | 10.0 MB |
| FiveView | 6 | 0.0408 | 25.0 dB | 69,209 | 8.0% | 3.5 MB | 10.3 MB |

**Hard surfaces invert the ranking.** A cabinet is close to developable, so a single branched
seam opens it almost flat: HideTree wins on ΔE and UV overlap with one island. The identical
method folded 20% of the hippogriff. Conformal takes the PSNR crown, PartKit is within noise of
it, and FiveView still fails at silhouettes. The lesson is not that one unwrapper is best; it is
that the geometry decides which failure mode you can afford.

Contact sheet: `out/case002/compare.png`. Site section: `#case002`.

### Order test — cut first, retopo each part

The same 150k-triangle budget, two orders:

| order | tris | ΔE | PSNR | flips | UV overlap | open boundary | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| whole → split (reference) | 150,000 | 0.0067 | 39.2 dB | 429 | 0.06% | **0** | 3.2 MB | 6.6 MB |
| **split → retopo each · ABF** | 149,991 | **0.0063** | 39.1 dB | 430 | **0.04%** | 25.6 | 3.7 MB | 7.2 MB |
| split → retopo each · box | 149,991 | 0.0169 | 28.2 dB | **0** | 4.30% | 25.6 | 3.6 MB | 7.5 MB |

Cutting first and decimating each part independently is **~6% better on ΔE** at the same
triangle budget, and the independently simplified boundaries still meet within `0.00013` at p95,
so there are no visible cracks in the render. The bill is topological: the merged mesh is no
longer watertight (25.6 units of open boundary) and the files are ~10% larger. A weld pass
restores watertightness; without one, the asset is fine for rendering but not for physics or
boolean export.

**Box unwrap** is the robust fallback: dominant-axis projection per part, six sides, 48 charts,
**zero flips**. But different depths project onto the same side, so the carved mouldings overlap
(4.3% UV overlap) and speckle; ΔE more than doubles. ABF wins on anything with depth variation
behind a flat-facing normal.

The order also constrains the retopo method. **Voxel-remeshing each part fails**: it closes the
cut rim, removes the seam, and ABF shatters the part into hundreds of islands (73,356 in the
first attempt). Per-part retopo must preserve the boundary, so it has to be decimation (or a
boundary-aware remesher), not voxel remesh.

Files: `out/case002/whole150.glb`, `parts150.glb`, `boxparts150.glb`, `*_atlas.png`,
`*_render.png`, `*_report.json`; code: `novel/order_test.py`, `novel/box_parts.py`. Site:
`#case002`, "Order test".

## 12. Splat → poly budget (10k / 150k)

The goal is a traditional, ≤10k, UV-textured mesh. The splat-to-mesh stage is improving quickly,
but none of the current extractors lands at that budget with an atlas — they hand over a dense
mesh, and the budget is decided afterwards.

Verified landscape:

| stage | tool | output | note |
|---|---|---|---|
| splats → mesh | MILo | differentiable mesh, ~10× fewer vertices | SIGGRAPH Asia 2025, code |
| | Gaussian Wrapping | watertight, textured, thin structures | ECCV 2026, code + meshes |
| | MeshSplatting | connected opaque mesh, vertex RGB | CVPR 2026, +0.69 dB over MILo |
| | SuGaR | UV-textured OBJ | older, nvdiffrast bake |
| | splat2mesh | xatlas UV + multi-view bake → USD | Apache-2.0 |
| AI retopo | QuadGPT / QuadLink / PolyFlow | quad / quad-dominant from cloud or mesh | none takes splats directly |
| host | Blender 5.3 | imports PLY / SPZ splats | remesh + bake, no splat export |

Measured 10k budget on the cabinet (9,998-triangle retopo, HideTree unless noted):

| unwrap | atlas | ΔE | PSNR | flips | atlas KB | GLB |
|---|---:|---:|---:|---:|---:|---:|
| HideTree | 4096² | **0.0038** | 40.0 dB | 152 | 2,422 | 2.7 MB |
| Panels | 2048² | 0.0053 | **41.3 dB** | 100 | 1,002 | 1.3 MB |
| **HideTree** | **2048²** | **0.0058** | 38.5 dB | 152 | 860 | **1.1 MB** |
| PartKit K=8 | 2048² | 0.0062 | 43.0 dB | 146 | 970 | 1.2 MB |
| HideTree | 1024² | 0.0092 | 36.6 dB | 152 | 304 | **0.5 MB** |
| Conformal | 2048² | 0.0098 | 38.0 dB | 95 | 1,008 | 1.3 MB |

**2K is the knee.** At 10k triangles, 2048² gives ΔE 0.0058 and a 1.1 MB GLB. 4096² buys
0.002 ΔE for +1.6 MB; 1024² halves the file but visibly softens the carved trim. The mesh, not
the splat extractor, sets the floor.

### Revision: 150k

At 150k the atlas has to move to 4K. At 2K the texel density drops below the 10k/2K result
(ΔE 0.0097 for HideTree), so the budget is a pair, not a triangle count.

| unwrap | charts | ΔE | PSNR | flips | UV overlap | atlas | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|
| RigidNet | 4,650 | **0.0054** | 37.6 dB | **0** | 0.71% | 6.5 MB | 11.7 MB |
| **HideTree** | **1** | 0.0057 | 40.4 dB | 442 | **0.001%** | 3.5 MB | **6.9 MB** |
| PartKit K=8 | 8 | 0.0068 | 39.2 dB | 427 | 0.06% | 3.2 MB | 6.6 MB |
| SeamHider | 8 | 0.0073 | **41.7 dB** | 488 | 0.02% | 3.9 MB | 7.3 MB |
| Conformal | 8 | 0.0093 | 36.0 dB | 393 | 0.07% | 3.4 MB | 6.8 MB |
| Panels | 8 | 0.0097 | 39.0 dB | 305 | 0.02% | 2.9 MB | 6.4 MB |
| FiveView | 6 | 0.0368 | 25.0 dB | 45,886 | 13.3% | 3.5 MB | 6.9 MB |

**150k works for six of seven.** RigidNet wins ΔE at 0.0054 but costs 11.7 MB and 4,650 charts;
HideTree is within 0.0002 for 6.9 MB and one island. FiveView still fails. Colour barely moves
versus 10k/2K (0.0058 at 1.1 MB) — the extra triangles buy silhouette and carved detail, not
texture fidelity.

Unit note: these are 150k **triangles**. 150k quads would be ~300k triangles, which is the
Case 002 300k budget.

### Curvature splitter, cross-asset

A different splitter: grow charts with a cost of |Gaussian curvature|, so seams land on ridges
and corners and the patches stay near-developable. Same 150k / 4K budget.

| asset | unwrap | charts | ΔE | PSNR | flips | UV overlap | GLB |
|---|---|---:|---:|---:|---:|---:|---:|
| cabinet | **Curvature** | 12 | **0.0053** | 40.4 dB | **181** | 0.06% | 7.3 MB |
| cabinet | HideTree | 1 | 0.0057 | 40.4 dB | 442 | 0.001% | 6.9 MB |
| cabinet | PartKit | 8 | 0.0068 | 39.2 dB | 427 | 0.06% | 6.6 MB |
| hippogriff | **Curvature** | 12 | **0.0298** | 26.9 dB | 779 | 6.96% | 5.9 MB |
| hippogriff | PartKit | 8 | 0.0328 | 27.7 dB | 1,884 | 0.78% | 6.3 MB |
| hippogriff | HideTree | 1 | 0.1036 | 24.3 dB | 33,849 | 4.64% | 6.5 MB |

**Curvature is the hard-surface winner, not the universal one.** On the cabinet it beats every
previous method (ΔE 0.0053, 12 charts, 181 flips, 0.06% overlap) and the render is clean. On the
hippogriff it wins the table (0.0298) but 6.96% overlap turns the back into black speckles — the
metric and the render disagree. Curvature for boxes, Readable/PartKit for organics.

### Sweep / rings / stripe (rejected)

Three attempts at the ring diagram: a curve skeleton with a parallel-transported frame,
`(arc length, angle)` as UV; then a surface-conforming version.

| attempt | charts | ΔE | PSNR | flips | UV overlap |
|---|---:|---:|---:|---:|---:|
| spine path on the back surface as axis | 10 | 0.0773 | 24.0 dB | 76,549 | 54.8% |
| approximate medial axis as axis | 10 | 0.0542 | 26.3 dB | 55,901 | 17.3% |
| geodesic `u` + harmonic `v` on the cut disk | 1 | 0.1030 | 23.2 dB | 73,903 | 71.4% |

The first version used the spine path on the back surface, so belly points had no meaningful
angle. Offsetting the skeleton inward halved the damage, but `(s, θ)` is not injective where a
wing sits above the torso. The third version cut the surface to a disk, used geodesic distance
for the loops and a Laplace solve with ±π on the slit for the angular coordinate — but the pair
is not conjugate, so it folds almost everywhere.

A stripe field is a **direction field**, not a parameterization. Turning it into UV means cutting
at every singularity (QuadWild / Instant Meshes), which is a different toolchain. The loops in
the reference are a visualization of that field, not a ready-made UV map.

Files: `out/case002/hippo_sweep_150_4096.glb`, `hippo_stripe_150_4096.glb`;
code: `novel/sweep.py`, `novel/stripe.py`.

## 13. Round 5 — four ideas, one winner

| idea | test | before | after | verdict |
|---|---|---|---:|---|
| **RepairAny** | hippo conformal 150k/4K | ΔE 0.0482 | **ΔE 0.0170** | **win** |
| **RepairAny** | hippo curvature 150k/4K | ΔE 0.0298, 6.96% overlap | ΔE 0.0181, 0.0064% | **win** |
| **RepairAny** | hippo PartKit 150k/4K | ΔE 0.0328 | ΔE 0.0187 | **win** |
| RepairAny | cabinet PartKit 150k/4K | ΔE 0.00676 | ΔE 0.00666 | neutral |
| RepairAny | cabinet conformal 150k/4K | ΔE 0.00925 | ΔE 0.00945 | neutral |
| SplatBake | cabinet 10k/2K | ΔE 0.0058 | ΔE 0.0288 | fail |
| PerceptualAlloc | cabinet 150k/4K | ΔE 0.00532 | ΔE 0.00538 | wash |
| PerceptualAlloc | hippo 150k/4K | ΔE 0.02976 | ΔE 0.02910 | wash |
| ConeCut | cabinet 150k/4K | ΔE 0.00532 | ΔE 0.0523, 4.25% overlap | fail |

**RepairAny is a default for organic, neutral for hard-surface.** It is a generic wrapper around
any chart set: rasterise each chart's UVs, split any chart with >0.4% self-overlap by geodesic
bipartition, re-unwrap, repeat. On the hippogriff every ABF method improved; the best is
**Conformal + RepairAny at ΔE 0.0170, PSNR 31.0 dB, 14 charts, 5.8 MB**, which beats the 300k
Readable (0.0268) at half the triangles. On the cabinet it is a wash (PartKit 0.00676 → 0.00666,
conformal 0.00925 → 0.00945), so curvature raw remains the cabinet best at 0.0053. The honest
default is guarded: run raw, run repair, keep the lower ΔE.

**SplatBake** painted each atlas texel with the nearest source vertex. It crosses thin panels and
picks the wrong side (0.0288 vs 0.0058); a normal-aware closest-surface query is needed, and the
300k proxy bake is already better for smooth colour.

**PerceptualAlloc** weighted chart area by colour variance. ΔE is area-weighted, so moving texels
onto detailed charts does not pay (0.00538 vs 0.00532; hippo 0.02910 vs 0.02976).

**ConeCut** cut a geodesic MST through curvature peaks and ABF'd the disk. Without the flat-cone
metric it just folds (0.0523, 4.25% overlap).

Files: `out/case002/hippo_conformal_repair_150_4096.glb`, `hippo_curv_repair_150_4096.glb`,
`cabinet_partkit_repair4_150_4096.glb`, `cabinet_splatbake_10_2048.glb`,
`cabinet_alloc_150_4096.glb`, `cabinet_conecut_150_4096.glb`; code: `novel/repair.py`,
`novel/repair_matrix.py`, `novel/splatbake.py`, `novel/alloc.py`, `novel/conecut.py`.
Site: `#round5`.

## 14. Round 6 — auction and paintballs, two iterations

Both radical ideas failed on the first pass and became competitive on the second.

| idea | iteration | test | result | verdict |
|---|---|---|---|---|
| Auction | v1 · per-chart bids | cabinet 150k/2K | ΔE 0.00929 vs uniform 0.00832 | fail |
| **Auction** | **v2 · global descent** | cabinet 150k/2K | **ΔE 0.00771** vs 0.00832 | **win** |
| Paintball | v1 · per-face argmax | cabinet 150k/4K | ΔE 0.1077, 1,920 charts, 30% coverage | fail |
| Paintball | v2 · region growing | cabinet 150k/4K | ΔE 0.0248, 24 charts, 4.0% overlap | improved |
| **Paintball** | **v3 · grow + repair** | cabinet 150k/4K | **ΔE 0.00676, PSNR 41.7, 25 charts, 0.008%** | **win** |

**Auction v2** replaces local bids with global coordinate descent: change one chart's weight,
re-pack, re-bake, keep the change only if the measured **total** ΔE improves. Coarse steps
(1.3/0.77) found the allocation split, a fine pass (1.12/0.89) shaved the rest. It is ~50 bakes
slower, but it beats uniform by 7.3% at 2K. At 4K every chart is texel-saturated, so there is
nothing to allocate.

**Paintball v3** keeps the camera-seeded regions from v2 and runs the ABF overlap repair. v1's
per-face argmax fragmented into 1,920 slivers; v2 grew 24 visibility-weighted connected regions
but still overlapped 4%; v3 repairs them to 25 charts and 0.008% overlap. It lands the highest
PSNR on the cabinet (**41.7 dB**) though curvature's 0.0053 still wins on ΔE.

Files: `out/case002/cabinet_paintball3_150_4096.glb`, `cabinet_paintball_150_4096.glb` (v1),
`cabinet_auction2_150_2048.glb`; code: `novel/paintball.py`, `paintball2.py`, `auction.py`,
`auction2.py`. Site: `#round6`.

## 15. Round 7 — rapid iteration

| experiment | result | verdict |
|---|---|---|
| **Paintball v4** · 24 cams + curvature + repair | **ΔE 0.00653, PSNR 42.3 dB, 25 charts** | **new best PSNR** |
| Paintball · 12 cams | ΔE 0.01417, PSNR 34.6 dB, 12 charts | under-fit |
| Paintball · hippogriff 24 cams | ΔE 0.02573, PSNR 30.8 dB, 26 charts | behind conformal+repair 0.0170 |
| Auction v2 · hippogriff 2K | ΔE 0.01977 vs uniform 0.02045 | +3.3% |

**24 cameras is the knee.** At 12 the shell collapses to wide oblique charts (0.0142). At 24, a
curvature penalty in the growth cost keeps seams off the carved ridges and lifts PSNR from 41.7
to **42.3 dB** — the highest on the cabinet, though curvature still wins ΔE at 0.0053.

**On the hippogriff, paintball is good but not the winner:** 0.0257 / 30.8 dB, behind conformal +
RepairAny at 0.0170. The camera hybrid favours faces with a head-on view; the organic torso still
needs ABF + repair. Auction transfers at 2K (+3.3%) and remains a low-texel-budget tool.

Files: `out/case002/cabinet_paintball3_c24_k6_150_4096.glb`,
`hippo_paintball3_c24_k6_150_4096.glb`, `hippo_auction2_150_2048.glb`; code:
`novel/paintball2.py`, `auction2.py`. Site: `#round7`.

## 16. Round 8 — the per-chart portfolio

Run paintball and the best geometric unwrap, measure every chart, keep the winner per region,
backfill the rest, bake one atlas.

| asset | paintball | backfill | portfolio | verdict |
|---|---|---|---|---|
| cabinet | 0.00653, 42.3 dB | curvature 0.00532, 40.4 dB | **0.00421, 44.18 dB** | **best, clean** |
| hippogriff | 0.0571 (this run) | conformal+repair 0.0170, 31.0 dB | 0.01308, 33.1 dB | superseded by hybrid 64 (§19) |

**Cabinet: new overall winner.** 10 paintball charts survived the per-chart comparison; 12
curvature charts filled the rest. ΔE **0.00421**, PSNR **44.18 dB**, 22 charts, 7.1 MB — better
than every single method, and the render is clean.

**Hippogriff: metrics and eye disagree again.** 14 paintball + 14 conformal charts give 0.01308 /
33.1 dB, better than either parent, but subsetting the conformal charts leaves fragmented UV
islands (8,991) and visible speckles at the wing root and leg. Conformal + RepairAny (0.0170)
remains the clean organic deliverable.

Files: `out/case002/cabinet_portfolio_150_4096.glb`, `hippo_portfolio_150_4096.glb`; code:
`novel/portfolio.py`, `novel/portfolio2.py`. Site: `#round8`. Next iteration: boundary fusion at
the partition level — the only remaining way to keep the hippo metric without the fragments.

## 17. Case 003 — a second splat of the same cabinet

`ComfyUI_00009_.glb` is another reconstruction of the same scene: 5.9M triangles, 2.93M
vertices, vertex colour, no UVs, different triangles and a different colour field.

| method | charts | ΔE | PSNR | UV overlap | GLB |
|---|---:|---:|---:|---:|---:|
| **Paintball v4** | 27 | **0.00324** | **45.91 dB** | **0.005%** | 7.5 MB |
| Portfolio | 28 | 0.00353 | 44.12 dB | 0.005% | 7.3 MB |
| Curvature | 12 | 0.00491 | 40.15 dB | 0.111% | 7.5 MB |
| Conformal | 8 | 0.00563 | 42.56 dB | 0.042% | 6.4 MB |

**The winner flips with the reconstruction.** On mesh 00008 the mixed portfolio won (0.00421)
and pure paintball was 0.00653. On mesh 00009 paintball wins outright at **0.00324 / 45.91 dB** —
the best number in the lab — and the portfolio is worse (0.00353) because the curvature backfill
is now the weak method. Same object, different splat extraction, different ranking.

Files: `out/case003/c3_paintball_150_4096.glb`, `c3_portfolio_150_4096.glb`,
`c3_curvature_150_4096.glb`, `c3_conformal_150_4096.glb`; code: `novel/case003.py`.
Site: `#case003`.

The four-panel explainer (`out/case003/paintball_explainer.png`, generated by
`novel/paintball_diagram.py`) shows the method from real run data: 24 cameras firing, per-face
visibility assignment, one grown chart with its camera frustum, and the 27-chart atlas. It is
embedded in the site as section 16, `#paintball`.

A companion figure (`out/case003/hippo_fragmentation.png`, generated by `novel/hippo_diagram.py`)
shows the failure mode with the same 24 cameras on the hippogriff: ownership bands the torso, a
single camera chart cannot cover it, and the mixed portfolio GLB measures **8,991 UV islands**.
Island count is computed from the shipped GLB, not from an intermediate array, so the figure and
the asset cannot drift apart.

Pipeline that lands at either budget:

```
splats  ->  MILo / Gaussian Wrapping / MeshSplatting
        ->  decimate to 150k (4K atlas) or 10k (2K atlas)
        ->  unwrap                     (HideTree for boxy, Readable for organic)
        ->  bake 4096² / 2048²         (from the dense mesh or the splats)
        ->  GLB                        (6.9 MB @150k, 1.1 MB @10k)
```

Caveat: no splat file was available in this workspace, so the splat-to-mesh stage is surveyed,
not executed. The budget half is measured on the dense cabinet mesh as a stand-in for the
extractor output. Reproduce 10k with `python novel/budget10k.py hidetree --atlas 2048`, 150k with
`python novel/budget.py hidetree --target 150000 --atlas 4096`; files are
`out/case002/k10_hidetree_*.glb` and `out/case002/k150_*_4096.glb`. Site: `#splat10k`.

## 18. DustOff — the dust is the price

The hippogriff portfolio's 8,991 UV islands are not random debris: 9,241 faces (6.2%) sit in
seven connected clusters, each attached to one of the 14 large charts. The centroid ΔE likes the
result (0.0131); the seam budget does not (7.79% of edge length, versus 1.19% for conformal).

Two attempts to clean it:

1. **Absorb** (`novel/dustoff.py`) — unfold each dust cluster into the large chart it touches,
   one shared edge at a time, preserving edge lengths. Result: **14 islands, 1.20% seam**, but
   **ΔE 0.0176 / PSNR 30.8** — statistically conformal (0.0170 / 31.0). The paintball quality came
   from the fragments; re-parameterising them into the big charts loses exactly that.
2. **Stitch** (`novel/dustoff_stitch.py`) — rigidly align the fragments back along their shared
   edges with a similarity transform. Result: 21 islands, but **6–43% UV overlap per cluster**.
   The stitched chart is the original self-overlapping paintball chart that repair split. With a
   1% overlap guard, every cluster is rejected and the asset falls back to the original 8,991
   islands (ΔE 0.0132).

**The 0.0131 is a fragmentation-constrained optimum.** The islands are the mechanism, not a bug.
There is no clean version of this atlas at 0.0131 with the current methods: absorb lands on
conformal, stitch recreates the overlap that repair removed.

Tool: `novel/seam_audit.py` measures islands, seam length, seam-vs-interior colour and normal
statistics, and atlas utilisation from a shipped GLB.

```
python novel/seam_audit.py out/case002/hippo_portfolio_150_4096.glb work/hippo_150000.npz
```

It also corrects an earlier counting artifact: the conformal GLB is 14 islands / 1.19% seam, not
164 / 0.34%. Both assets are now measured with the same per-face UV mapping.

Files: `out/case002/hippo_dustoff_150_4096.glb`, `hippo_dustoff_stitch_150_4096.glb`,
`hippo_dustoff_compare.png`. Site: `#dustoff`.

Next target: a paintball that is overlap-free by construction — grow charts in UV space under an
occupancy constraint, so repair never has to split them.

## 19. Injective hybrid — paintball without the dust

The raw 64-camera regions are connected but their projections fold. Split each region under a
UV occupancy constraint: visible faces keep the camera projection (injective by construction),
occluded faces keep the 14-island conformal parameterisation. No repair stage, so no dust.

| method | charts | UV islands | seam | ΔE | PSNR | GLB |
|---|---:|---:|---:|---:|---:|---:|
| Portfolio | 28 | 8,991 | 7.79% | 0.01310 | 33.1 dB | 6.7 MB |
| Conformal + repair | 14 | 14 | **1.19%** | 0.01700 | 31.0 dB | **5.8 MB** |
| **Hybrid 64** | 334 | 1,668 | 5.24% | **0.01037** | **35.56 dB** | 7.3 MB |

**The hybrid dominates the portfolio on ΔE, seam and islands.** It is the new best hippogriff
asset on colour: 0.01037 versus 0.01310, with 1,668 islands instead of 8,991 and 5.24% seam
instead of 7.79%. The cost is chart count: 334 versus conformal's 14. Conformal still owns the
low-seam corner.

Files: `out/case004/hippo_hybrid_c64_d05_150_4096.glb`; code: `novel/hybrid.py`. Site: `#injective`.

## 20. Pareto camera sweep

Sweeping the camera count is the first axis of the colour/seam front. All runs at 150k / 4K:

| cameras | charts | UV islands | seam | ΔE | PSNR |
|---:|---:|---:|---:|---:|---:|
| 16 | 308 | 1,564 | **4.84%** | 0.01402 | 31.6 dB |
| 24 | 343 | 1,710 | 5.05% | 0.01411 | 31.8 dB |
| 32 | 328 | 1,746 | 5.20% | 0.01289 | 33.0 dB |
| 48 | 350 | 1,722 | 5.49% | 0.01124 | **36.9 dB** |
| 64 | 334 | 1,668 | 5.24% | **0.01037** | 35.6 dB |

The 64-camera point is the knee and dominates the portfolio. This is a sweep, not a proof of the
front: the next axis is a seam tax inside the camera growth, which should move boundaries onto
creases without changing the projection.

Code: `novel/pareto_plot.py`; raw data: `out/case004/hybrid_sweep.json`. Site: `#pareto`.

## 21. Multi-view eye test

Centroid ΔE has disagreed with the eye before. Eight turntable views, SSIM and LPIPS against the
source render (`Royal_hippogriff(3).glb`):

| method | SSIM ↑ | LPIPS ↓ | ΔE ↓ | PSNR ↑ |
|---|---:|---:|---:|---:|
| Portfolio | 0.9729 | 0.0303 | 0.01310 | 33.1 dB |
| Conformal + repair | 0.9680 | 0.0350 | 0.01700 | 31.0 dB |
| **Hybrid 64** | **0.9799** | **0.0154** | **0.01037** | **35.6 dB** |
| Hybrid 64 + gutter fill | 0.9774 | 0.0162 | 0.01674 | 35.6 dB |

The hybrid wins both perceptual metrics. It is the first hippogriff asset that wins on ΔE, PSNR,
SSIM, LPIPS, chart count and UV overlap at once.

The render-guided gutter fill is rejected: a brightness threshold treats the dark fur as
background, so the fill lifts ΔE to 0.01674 and lowers SSIM. The next version needs the chart
coverage mask, not a black threshold.

Code: `tools/render_views.py`, `novel/render_eval.py`, `novel/atlas_fill.py`; data:
`out/case004/perceptual.json`. Site: `#eye`.

## 22. Reeb anatomy — topology first

A geodesic field from the tail and a height Reeb profile give nine named parts: tail, nose, hind
L/R, fore L/R, wing L/R, torso. Each part is a geodesic Voronoi region. ABF alone overlaps the
torso by 14.7%; the overlap repair brings it down to 0.087%.

| method | charts | UV islands | seam | ΔE | PSNR | GLB |
|---|---:|---:|---:|---:|---:|---:|
| Conformal + repair | 14 | 14 | 1.19% | **0.01700** | **31.0 dB** | **5.8 MB** |
| Reeb anatomy | 15 | 18 | **1.11%** | 0.01795 | 30.8 dB | 6.4 MB |

**The cleanest and most readable organic atlas.** It beats conformal on seam length by 0.08
points and loses 0.001 ΔE. It is the first atlas whose charts are anatomical parts rather than
camera accidents.

Code: `novel/reeb.py`; asset: `out/case004/hippo_reeb_150_4096.glb`. Site: `#reeb`.

## 23. Summary and next moves

| goal | winner | numbers |
|---|---|---|
| cabinet, 150k | 00009 paintball | ΔE 0.00324 · 45.91 dB · 27 charts · 0.39% seam |
| cabinet, 10k | HideTree 2K | ΔE 0.0058 · 38.5 dB · 1.1 MB |
| hippogriff, 10k | hybrid 64 @2K | ΔE 0.01353 · 33.48 dB · 88 charts · 1.3 MB |
| hippogriff, max colour | **xatlas** | ΔE **0.00307** · 48.38 dB · 2,382 charts · 10.30% seam |
| hippogriff, colour | hybrid + MaxRects | ΔE 0.00963 · 35.71 dB · 334 charts · 8.7 MB |
| hippogriff, compact | hybrid + JPEG90 | ΔE 0.01202 · 35.66 dB · 4.9 MB |
| hippogriff, clean | conformal + repair | 14 charts · 1.19% seam · ΔE 0.0170 · 5.8 MB |
| hippogriff, readable | Reeb anatomy | 15 named charts · 1.11% seam · ΔE 0.01795 |
| 512², tiny | Isochroma | ΔE 0.0051 · 97 KB |

Five lessons: centroid ΔE is blind to seams; fragmentation can be the mechanism that produces the
colour; visibility makes paintball injective by construction; there is no single winner, only a
colour / clean / readable trade-off; **xatlas wins colour outright**, so the lab's value is the
structure/clean/readable trade-off, not the lowest ΔE.

Six moves: **10k hybrid at 2K**, **cabinet eye test**, **chart fusion** (334 → under 100 charts),
**seam tax at 64**, **atlas packing**, **ship** (`choose.py` + `dist/`). The first two close the
original brief; chart fusion is the last structural bet.

Visual summary: site `#summary`. Figures: `novel/summary_figures.py`.

## 24. Development status — 10k, cabinet eye, fusion, ship

**10k hippogriff hybrid.** Decimated proxy `work/hippo_10000.npz`, 10k conformal reference,
then the 64-camera hybrid at 2048².

| method | charts | UV islands | seam | ΔE | PSNR | GLB |
|---|---:|---:|---:|---:|---:|---:|
| 10k conformal | 15 | 15 | — | 0.01559 | 31.64 dB | 0.9 MB |
| **10k hybrid 64** | 88 | 152 | 11.80% | **0.01353** | **33.48 dB** | 1.3 MB |

The hybrid buys 1.8 dB for 0.4 MB. The 11.8% seam is the coarse-mesh perimeter cost, visible
but acceptable at 10k. Files: `out/case005/hippo10_hybrid_c64_2048.glb`; code:
`novel/make_10k_conformal.py`, `novel/hybrid.py`.

**Cabinet eye test.** Eight views per asset against its own reconstruction source.

| asset | SSIM ↑ | LPIPS ↓ | ΔE | PSNR |
|---|---:|---:|---:|---:|
| 00009 paintball | **0.9879** | **0.0150** | 0.00324 | 45.91 dB |
| 00009 curvature | 0.9859 | 0.0207 | 0.00491 | 40.15 dB |
| 00009 conformal | 0.9867 | 0.0184 | 0.00563 | 42.56 dB |
| 00008 portfolio | 0.9847 | 0.0183 | 0.00421 | 44.18 dB |

The eye confirms the winner flip: 00009 paintball wins both perceptual metrics, and the 00008
portfolio is fourth on LPIPS despite 44.18 dB. Code: `novel/render_eval_cabinet.py`; data:
`out/case005/cabinet_perceptual.json`.

**Chart fusion — negative.** Merging adjacent hybrid charts with a similarity transform accepted
980 pairs and reduced 1,668 UV islands to 688, but chained transforms drift and collapse the UVs:
ΔE 0.156, pack scale 0. The overlap guard checks union overlap, not internal scale drift. The
334-chart hybrid remains the structural optimum for this approach. Code: `novel/fusion.py`.

**Seam tax — no effect.** λ = 1, 2, 4 at 64 cameras leaves seam at 5.24–5.29% and ΔE at
0.01036–0.01048. The seams live in the 14-chart conformal backfill, not the camera boundaries, so
a tax on camera growth cannot move them.

**Ship.** `dist/` contains eighteen assets: cabinet 150k/10k, hippogriff
maxcolour/colour/compact/sixchart/clean/readable/10k, the four vertex-colour controls, two 16-bit
barycentric controls and the three packed WebP + Draco assets, plus `manifest.json`, `README.md` and
`validation.json`.
`choose.py --list` prints the decision table; `choose.py --asset hippogriff --budget 150k --goal
colour` returns the path and metrics. `build_dist.py` rebuilds the folder.

Still open: PBR/LOD, animation, the human study, and the splat front-end.

## 25. Round 11 — the audit, measured

**The baseline we never ran.** xatlas on the same meshes, same 4096² bake.

| asset | method | charts | seam | ΔE | PSNR | GLB |
|---|---|---:|---:|---:|---:|---:|
| hippogriff | **xatlas** | 2,382 | 10.30% | **0.00307** | **48.38 dB** | 8.6 MB |
| hippogriff | hybrid + MaxRects | 334 | 5.24% | 0.00963 | 35.71 dB | 8.7 MB |
| cabinet | **xatlas** | 1,986 | — | **0.00266** | **46.17 dB** | 8.4 MB |
| cabinet | paintball v4 | 27 | 0.39% | 0.00324 | 45.91 dB | 7.1 MB |

xatlas wins colour on both. On the cabinet it is a 0.0006 ΔE gain for 73× the charts. The lab's
custom methods are not colour-competitive; their value is structure, seam budget and readability.

**Boundary error.** Near-edge samples (0.7/0.15/0.15 barycentric, per corner) versus centroids:

| method | centroid | near-edge | edge p95 |
|---|---:|---:|---:|
| xatlas | **0.00307** | **0.01044** | **0.03726** |
| hybrid + MaxRects | 0.00963 | 0.01561 | 0.05269 |
| hybrid | 0.01037 | 0.01596 | 0.05436 |
| conformal | 0.01700 | 0.02108 | 0.09095 |
| Reeb | 0.01795 | 0.02241 | 0.11201 |

The ranking is stable at the edges. xatlas's edge/centroid ratio is the highest (3.4×) because its
centroid is so low; conformal/Reeb have smaller ratios but higher absolute error.

**Camera curve.** 8 → 128 cameras at 150k/4K. ΔE bottoms at 96 (0.01019), 128 is worse (0.01122),
and the chart count is flat (~310–360). 64 is the practical knee; 96 is a marginal gain.

**Reeb backfill — trade, not a win.** Replacing the conformal backfill with the Reeb charts moves
seam 5.24 → 4.97% but ΔE 0.01037 → 0.01282.

**Deformation.** A 45° Simple Deform twist on the hybrid and conformal: no visible tearing at this
angle. Not a rigged or animated test.

**Production.** PNG atlas 5.15 MB → JPEG90 1.35 MB (PSNR 45.93 / SSIM 0.9839); the GLB goes 8.7 →
4.9 MB with SSIM 0.9798 → 0.9795 and LPIPS 0.0151 → 0.0152. All eighteen `dist/` GLBs pass the Khronos
validator with 0 errors / 0 warnings. PBR/tangents/LOD/engine import remain open.

**Human study and splat.** A blinded A–D protocol, key and `votes.csv` are in
`out/case006/human_study/`; not run, no human ratings claimed. The splat front-end remains blocked:
no PLY/SPZ or CUDA, so MILo/SuGaR/Gaussian Wrapping/MeshSplatting are surveyed only
(`out/case006/SPLAT.md`).

**The leaderboard changed.** xatlas is max colour; hybrid + MaxRects is balanced; JPEG90 is compact;
conformal is cleanest; Reeb is readable; cabinet paintball is the production compromise. Site:
`#round11`.

## 26. Inside-out panorama — Round 12

A centre inside the mesh, rays in every direction, equirectangular UV. The map is a bijection only
if the surface is **star-shaped** from the centre; the valid centres are the surface's kernel.
Ray-cast first-hit: sphere/box 100%, hippogriff 25.7%, cabinet 30.7%, Reeb parts 1.3–28%.

| variation | charts | UV overlap | ΔE | PSNR | GLB |
|---|---:|---:|---:|---:|---:|
| sphere · single | 1 | **0.16%** | **0.00115** | 46.35 dB | 1.5 MB |
| closed box · single | 1 | 3.04% | **0.000925** | 55.15 dB | 0.2 MB |
| hippogriff · single | 1 | 96.57% | 0.07150 | 24.11 dB | 6.1 MB |
| cabinet · single | 1 | 97.48% | 0.19477 | 13.66 dB | 7.4 MB |
| hippogriff · multi 8 | 16 | 20.51% | 0.03752 | 27.19 dB | 7.8 MB |
| hippogriff · parts 8 | 9 | 41.86% | 0.05496 | 25.53 dB | 5.6 MB |

**A structural specialist, not a replacement.** One centre gives 1 chart, 1 island and under 3%
overlap on a sphere or closed box — the cleanest possible atlas. The hippogriff and cabinet are
not star-shaped: 96–97% overlap and corrupted renders. Multi-centre helps (20.5%) but is not
competitive; part-level is worse (41.9%). Equirectangular also has two poles and a wrap seam; a
cube map removes the poles at the cost of six charts. The next version is a convex decomposition
plus per-part panorama, not more single-centre variants.

Code: `novel/panorama.py`, `novel/panorama_diag.py`, `novel/panorama_figures.py`; assets:
`out/case007/pan_*_4096.glb`. Site: `#panorama`.

## 27. Layered depth panorama — Round 13

The single panorama kept only the first hit. LDP keeps every crossing: each face gets a ray to its
centroid, and the number of surface crossings in front is its **depth rank**. Each rank is a
radial graph over the sphere — one point per direction — so each layer is injective even when the
whole surface is not star-shaped. The hippogriff and cabinet resolve into six ranks; the sphere
and box into one.

| variation | charts | islands | seam | overlap | ΔE | PSNR | GLB |
|---|---:|---:|---:|---:|---:|---:|---:|
| sphere · eq | 1 | — | — | **0.16%** | **0.00115** | 46.35 dB | 1.5 MB |
| box · cube | 6 | — | — | **0.00%** | **0.000925** | 55.15 dB | 0.1 MB |
| hippogriff · LDP eq | **6** | **187** | 3.91% | 3.14% | **0.01620** | 31.46 dB | 6.0 MB |
| hippogriff · LDP cube | 36 | 2,104 | 8.61% | 2.99% | 0.01608 | 32.43 dB | 6.7 MB |
| cabinet · LDP eq | **6** | **71** | **1.69%** | 1.51% | 0.01341 | 28.31 dB | 5.8 MB |
| hippogriff · single | 1 | 27 | — | 96.57% | 0.07150 | 24.11 dB | 6.1 MB |

**The cleanup is the story.** Raw per-face ranks: 7,206 islands, 13.77% seam, ΔE 0.01737. Three
smoothing passes: 1,900 / 7.83% / 0.01673. Connected-component cleanup: **187 / 3.91% / 0.01620**.

**A six-chart organic alternative, not the colour king.** LDP beats conformal on ΔE (0.01620 vs
0.0170) and chart count (6 vs 14), but loses on seam (3.91% vs 1.19%). xatlas remains the colour
winner at 0.00307 / 2,382 charts. On the cabinet, LDP is 6 charts / 1.69% seam / 0.01341; paintball
remains 0.00324 / 0.39% with 27 charts. The cube map is perfect for the box (6 charts, 0% overlap,
0.1 MB) but not better than equirectangular on the hippogriff (36 charts, 8.61% seam).

The six ranks are **depth sets, not concentric shells**; they interleave at thin wings and legs,
and the residual cracks live there. Next: per-vertex UV welding across each rank, or a hybrid
LDP layer + xatlas/ABF colour bake.

Code: `novel/layered.py`, `novel/ldp_figures.py`; assets: `out/case008/ldp_*_4096.glb`. Site:
`#ldp`.

## 28. Review controls - Round 14

The external review claimed the atlas re-encodes the retopo's own vertex colours. The control
confirms it. Eight-view renders, SSIM/LPIPS against the source render, 8-bit `COLOR_0` GLBs with
no UV and no texture:

| asset | atlas | vertex | ratio |
|---|---:|---:|---:|
| hippogriff 150k | 8.71 MB | 3.00 MB | 2.9× |
| hippogriff 150k, 16-bit | 8.71 MB | 3.30 MB | 2.6× |
| hippogriff 10k | 1.25 MB | 0.20 MB | 6.3× |
| cabinet 150k | 7.47 MB | 3.00 MB | 2.5× |

Quality is tied or better: 150k SSIM 0.9798 → 0.9806 and LPIPS 0.0151 → 0.0135; 16-bit reaches
0.9832 / 0.0123. The cabinet ties SSIM at 0.9875 and improves LPIPS 0.0150 → 0.0132. Per-corner
wedge colour costs 9.0 MB, so it is not a compactness option.

The byte audit explains why: `hippo_150k_colour.glb` is 8.71 MB, of which 5.15 MB texture, 0.70 MB
UV, 1.80 MB index and 1.05 MB position. The vertex GLB replaces texture+UV with 0.30 MB colour and
drops 3.0 MB total. At 10k the atlas is already small (1.25 MB) but the vertex control is 0.20 MB.

**The reference chain.** The ΔE above is retopo-relative: atlas at face centroids vs the retopo's
own vertex colours. Measuring the exact closest point on the dense source surface and interpolating
its colour adds the missing term. Transfer is source surface → retopo vertex colour; bake is
retopo → atlas; direct is source → atlas:

| case | transfer | bake | direct | direct PSNR |
|---|---:|---:|---:|---:|
| 150k hybrid | 0.01396 | 0.00963 | 0.01935 | 33.23 dB |
| 150k xatlas | 0.01396 | 0.00307 | 0.01475 | 36.50 dB |
| 150k six-chart | 0.01396 | 0.01620 | 0.02381 | 30.58 dB |
| 10k hybrid | 0.02765 | 0.01353 | 0.03184 | 30.47 dB |

The transfer is the floor, and at 150k it is larger than the best bake. xatlas is almost entirely
transfer error; the hybrid adds 0.0096 of bake. The vertex control has zero bake and the same
transfer, so it is the more source-faithful encoding at 3.0 MB: 0.0165 direct vs 0.0194 for the
hybrid atlas. The atlas is not adding detail beyond the colours it was baked from; it is adding
bake error. This confirms the review's reference criticism and corrects the page's original framing.

**Rebake check.** Re-baking the hybrid through the same UV layout with barycentric colours improves
direct ΔE 0.0226 → 0.0186 and SSIM 0.9798 → 0.9871, but LPIPS stays 0.0160 and the bake still adds
~0.0096. It cannot reach the 16-bit vertex control's 0.0091: the bake is a second lossy step. A 2K
WebP + Draco rebake lands at 0.65 MB / 0.9873 / 0.0161, not 0.9919 / 0.0116. The atlas is a
compressed, paintable approximation; the 16-bit barycentric vertex is the quality ceiling.

**Compression.** The raw comparison was unfair to the atlas. With WebP90 + Draco the packed
atlas is smaller than every vertex control, though not higher quality:

| variant | MB | SSIM | LPIPS |
|---|---:|---:|---:|
| hippo 150k, 4K PNG | 8.71 | 0.9798 | 0.0151 |
| hippo 150k, 2K WebP90 + Draco | **0.64** | 0.9799 | 0.0154 |
| hippo 150k, 1K WebP90 + Draco | 0.49 | 0.9793 | 0.0161 |
| hippo 150k, vertex | 3.00 | 0.9806 | 0.0135 |
| hippo 150k, vertex16 bary | 3.30 | **0.9919** | **0.0116** |
| hippo 10k, 2K PNG | 1.25 | 0.9482 | 0.0559 |
| hippo 10k, 1K WebP90 + Draco | **0.10** | 0.9474 | 0.0553 |
| hippo 10k, vertex | 0.20 | 0.9480 | 0.0590 |
| hippo 10k, vertex16 bary | 0.22 | 0.9539 | 0.0565 |
| cabinet 150k, 4K PNG | 7.47 | 0.9879 | 0.0150 |
| cabinet 150k, 2K WebP90 + Draco | **0.59** | 0.9868 | 0.0161 |
| cabinet 150k, vertex | 3.00 | 0.9875 | 0.0132 |

4K is oversampled: 2K and even 1K are visually tied at 640px. Draco + WebP are standard glTF
extensions, but they need a decoder and WebP support; KTX2/BC7 would avoid CPU-decoded textures
and was not tested (no `toktx`). The packed assets ship as the `packed` goal.

**Conclusion.** The 8-bit vertex is smaller than the raw atlas but encoding-limited; the 16-bit
barycentric vertex is the quality winner at 3.3 MB (direct ΔE 0.0091, SSIM 0.9919). Compressed, the
atlas wins bytes — 0.64 MB vs 3.0 MB at 150k, 0.10 MB vs 0.20 MB at 10k — at SSIM 0.9799, so it
trades quality for bytes. Its error floor is the retopo transfer and it adds bake error rather than
detail. The 5.75M iso-colour GLBs are a different regime: 23 MB of UV against 8.6 MB of colour.

Remaining from the review: SOTA seam baselines, decimator/Isochroma ablations, Method 02 50k/1K,
KTX2/BC7 and mip-aware bake, held-out assets, a data-driven build, and the cabinet's source-relative
chain.

Code: `novel/vcol_glb.py`, `novel/build_vcol.py`, `novel/vcol_eval.py`,
`novel/controls_figures.py`, `novel/byte_audit.py`, `novel/reference_chain.py`,
`novel/compress_eval.py`, `novel/transfer_ablation.py`, `novel/rebake_bary.py`,
`novel/decimator_ablation.py`. Assets: `out/case009/vcol/`, `out/case009/compress/`,
`out/case009/transfer/`, `out/case009/rebake/` and `out/case009/decimate/`, shipped as the
`vertex`, `vertex16` and `packed` goals. Site: `#controls`.

## 29. Project status - closed

Eighteen assets ship in `dist/`, all validated with 0 errors / 0 warnings:

| goal | file | ΔE | PSNR | charts | seam | size |
|---|---|---:|---:|---:|---:|---:|
| cabinet colour | `cabinet_150k.glb` | 0.00324 | 45.91 | 27 | 0.39% | 7.1 MB |
| cabinet game | `cabinet_10k.glb` | 0.0058 | 38.5 | — | — | 1.1 MB |
| cabinet vertex | `cabinet_150k_vertex.glb` | — | — | 0 | 0 | **3.0 MB** |
| cabinet vertex 10k | `cabinet_10k_vertex.glb` | — | — | 0 | 0 | **0.20 MB** |
| cabinet packed | `cabinet_150k_packed.glb` | — | — | 27 | 0.39% | **0.59 MB** |
| hippo max colour | `hippo_150k_maxcolour.glb` | 0.00307 | 48.38 | 2,382 | 10.30% | 8.6 MB |
| hippo colour | `hippo_150k_colour.glb` | 0.00963 | 35.71 | 334 | 5.24% | 8.7 MB |
| hippo compact | `hippo_150k_colour_jpeg.glb` | 0.01202 | 35.66 | 334 | 5.24% | 4.9 MB |
| hippo six-chart | `hippo_150k_sixchart.glb` | 0.01620 | 31.46 | 6 | 3.91% | 6.0 MB |
| hippo vertex | `hippo_150k_vertex.glb` | — | — | 0 | 0 | **3.0 MB** |
| hippo vertex16 | `hippo_150k_vertex16.glb` | — | — | 0 | 0 | **3.3 MB** |
| hippo packed | `hippo_150k_packed.glb` | — | — | 334 | 5.24% | **0.64 MB** |
| hippo clean | `hippo_150k_clean.glb` | 0.0170 | 31.0 | 14 | 1.19% | 5.8 MB |
| hippo readable | `hippo_150k_readable.glb` | 0.01795 | 30.8 | 15 | 1.11% | 6.4 MB |
| hippo game | `hippo_10k.glb` | 0.01353 | 33.48 | 88 | 11.80% | 1.3 MB |
| hippo vertex 10k | `hippo_10k_vertex.glb` | — | — | 0 | 0 | **0.20 MB** |
| hippo vertex16 10k | `hippo_10k_vertex16.glb` | — | — | 0 | 0 | **0.22 MB** |
| hippo packed 10k | `hippo_10k_packed.glb` | — | — | 88 | 11.80% | **0.10 MB** |

**The method search is closed — and the atlas premise is revised.** The contribution is the
measured trade-off, not a universal unwrapper: xatlas owns atlas colour; paintball owns the
cabinet; hybrid + MaxRects is the balanced atlas; LDP is the six-chart structural alternative;
conformal is cleanest; Reeb is readable; JPEG is compact; the 10k hybrid is the game asset.

The new controls change what the atlas is for. At 10k and 150k the retopo already carries colour
in its vertices, and the atlas is baked from those same vertex colours. Encoding that colour as
`COLOR_0` instead is 3–6× smaller and visually tied or better:

| asset | atlas | GLB | atlas SSIM / LPIPS | vertex SSIM / LPIPS |
|---|---|---|---|
| hippogriff 150k, 8-bit NN | 8.71 MB | **3.00 MB** | 0.9798 / 0.0151 | **0.9806 / 0.0135** |
| hippogriff 150k, 16-bit bary | 8.71 MB | **3.30 MB** | 0.9798 / 0.0151 | **0.9919 / 0.0116** |
| hippogriff 10k, 8-bit NN | 1.25 MB | **0.20 MB** | 0.9482 / 0.0559 | 0.9480 / 0.0590 |
| hippogriff 10k, 16-bit bary | 1.25 MB | **0.22 MB** | 0.9482 / 0.0559 | **0.9539 / 0.0565** |
| cabinet 150k, 8-bit NN | 7.47 MB | **3.00 MB** | 0.9879 / 0.0150 | 0.9875 / 0.0132 |

**Transfer vs encoding.** The first control used nearest-vertex transfer and 8-bit *linear*
`COLOR_0`. Both cost quality. Surface-barycentric transfer removes the 0.014 transfer error;
16-bit encoding removes a 0.019 quantization error that PSNR barely sees. Direct ΔE at face
centroids:

| control | MB | direct ΔE | PSNR | SSIM / LPIPS |
|---|---:|---:|---:|---|
| 150k, 8-bit, nearest vertex | 3.00 | 0.0328 | 36.67 | 0.9806 / 0.0135 |
| 150k, 16-bit, nearest vertex | 3.30 | 0.0140 | 36.69 | 0.9832 / 0.0123 |
| 150k, 16-bit, barycentric | 3.30 | **0.0091** | **40.26** | **0.9919 / 0.0116** |
| 10k, 8-bit, nearest vertex | 0.20 | 0.0411 | 31.75 | 0.9480 / 0.0590 |
| 10k, 16-bit, barycentric | 0.22 | **0.0261** | **32.03** | **0.9539 / 0.0565** |

The 8-bit vertex GLB is therefore *not* the quality control it looked like: its direct ΔE is worse
than the atlas's 0.0194, even though its SSIM/LPIPS are slightly better. The corrected 16-bit
barycentric control is the quality ceiling at 3.3 MB.

**Decimator check.** Open3D QEM from the source at 10k reaches the exact budget and improves direct
ΔE 0.0261 → 0.0218 / PSNR 32.0 → 33.2, but worsens SSIM 0.9539 → 0.9271 and LPIPS 0.0565 → 0.0757;
Chamfer is 0.00712 vs 0.00699. The voxel retopo remains the better perceptual base. Blender's
collapse stalls at 13,178 tris on this mesh, and meshoptimizer stalls at 64k, so the exact 10k
budget needs the voxel route or a QEM library.

8-view SSIM/LPIPS against the source render. Byte audit: the 150k atlas spends 5.15 MB texture +
0.70 MB UV; the vertex control spends 0.30 MB colour. Raw, the atlas is therefore a byte loss at
these budgets. Compressed, it is the byte winner again (below) — but it never adds detail beyond
the retopo colours it was baked from. At 5.75M the regime is different: the UVs are 23 MB against
8.6 MB of source colour, so the "97 KB atlas" is not the asset either.

**What is explicitly not solved:** the hybrid's 5.24% seam, LDP's 3.91% seam with rank-boundary
cracks, no animation/PBR/LOD/engine validation, no human ranking, and no splat front-end. The
review's SOTA seam baselines (OptCuts/Autocuts/Seamster/UVAtlas), decimator and Isochroma
ablations, Method 02 50k/1K point, KTX2/BC7, mip-aware bake, and held-out assets/error bars are
also still open. Those are stated limits.

The three unbuilt panorama branches (sphere covering, ellipsoid, equal-area/pole search) are
closed: LDP's depth ranks already cover the surface, the cube map was tested on the box, and the
rest are refinements rather than a new capability. The human study remains a protocol; the splat
front-end remains blocked on data and CUDA.

Reproduce: `python -m pip install -r requirements.txt`, `python build_dist.py`,
`python tools/build_site.py`, `python tests/smoke.py`, `python choose.py --list`. Site: `#status`.
The `#summary` section has a manifest-driven chooser with download links; `choose.py` is the CLI
equivalent.
Final portfolio figure: `out/final/final_portfolio.png`. Repo tag: `v1.7`.

## 30. Splat coverage - Round 16

A multi-view generator only reconstructs surfaces the cameras actually saw. The new coverage tool
answers the missing-information question directly:

1. Collapse the splat to 12 mm surface voxels and keep only voxels that touch outside-connected air.
   On the open chest: 240,399 high-opacity Gaussians -> 174,286 potentially visible points ->
   32,676 voxels.
2. Render every voxel through an ID-buffer splat pass and mark what survives a depth test.
3. Generate exterior orbit, surface-targeted and interior free-space cameras.
4. Greedy set cover: add the camera that sees the most never-seen voxels.

The 15-view turntable covers **57.7%** of the visible surface. Adding 30 planned views reaches
**83.0%**; 53 reaches **87.3%**, which is **95.1% of the candidate-reachable surface**, where the
planner stops. The older orbit/ring candidate set tops out at **91.9%**, so **8.1%** was a
candidate-set limit, not a physical one. The ComfyUI node in
`https://github.com/MeesaJarJar/ComfyUI-MeesaJarJar` (`JarJar: Splat Coverage Views`) adds
surface-normal and free-space cameras and reaches **97.2% overall / 100% of potentially visible
voxels** on the same chest in 17 views. The target is 95%+ of *potentially visible* surface, not
100% of all Gaussians.

The node also has two camera searches over the same arbitrary candidate pool. **Greedy** takes the
highest-gain camera, adds it, and repeats. **Smart** builds `smart_groups` (default 10) randomized
groups of `max_views` cameras — at each slot it samples among the top ten remaining-gain candidates
with probability proportional to gain — scores each group by union coverage, and renders the best.
Chest, `max_views=6`, `min_camera_distance=1.0`, seed 0: greedy **96.1%**; smart best group
**96.5%** (range 94.5–96.5%, group 4, tied with group 6). Uniformly random groups only **73–78%**,
because random cameras duplicate viewpoints instead of closing gaps. Greedy sits inside the smart
spread, so best-of-10 buys +0.4 pt at this budget. Framing is the real constraint: greedy six-view
coverage is 96.4 / 96.1 / 83.7 / 71.9% at `min_camera_distance` 0.7 / 1.0 / 1.6 / 2.2 — the 95%+
sets are macro views, not product shots. Renders and the per-group chart:
`out/splat/smart_vs_greedy.png`, `out/splat/smart_groups.png`, committed numbers in
`splat/chest_smart_results.json`.

The planner writes per-view `eye`/`target` poses to `splat/chest_coverage.json` (and
`out/splat/chest/coverage.json` locally), which can be fed back into the splat renderer and the
multi-view generator. Code: `novel/splat_render.py` (ID-buffer point rasterizer),
`novel/splat_coverage.py` (audit + planner), `novel/splat_coverage_figures.py`; usage in
`splat/README.md`. Site: `#coverage`.

## 31. Paper - full summary

**Splat Unwrap: A Measured Study of Colour-Preserving UV Atlases for Vertex-Coloured Meshes**

**Author:** MeesaJarJar (independent researcher)  
**Date:** 28 November 2026  
**Code:** https://github.com/MeesaJarJar/SplatUnwrap  
**Live site:** https://meesajarjar.github.io/SplatUnwrap/

### Abstract

Texture atlases are usually justified as a compact, paintable representation of appearance. This
report tests that justification on large, untextured, vertex-coloured meshes where a single diffuse
atlas is the only target. The testbed is a 5.75-million-triangle hippogriff with no UVs and no
textures, plus a 5.9-million-triangle cabinet. We compare more than twenty unwrapping and encoding
strategies: colour-aware Isochroma charts, traditional segmentation and flattening, conformal and
Reeb atlases, paintball visibility charts, layered depth panoramas, xatlas, hybrid + MaxRects, JPEG,
WebP + Draco, and 8/16-bit vertex-colour controls. Every result is reported with retopo-relative and
source-relative OKLab ΔE, PSNR, SSIM, LPIPS, seam length, chart count and GLB bytes. The central
result is a correction. At 10k and 150k the atlas is baked from the retopo's own vertex colours, and
the retopo colour transfer (ΔE 0.0140) is larger than the best atlas bake (0.0031). Raw 8-bit vertex
colour is 3–6× smaller, but its linear encoding is lossy; 16-bit barycentric vertex colour is the
quality ceiling (direct ΔE 0.0091, SSIM 0.9919). With standard WebP + Draco compression the atlas
wins bytes again (0.64 MB vs 3.0 MB at 150k, SSIM 0.9799), so the atlas is a compression and
painting choice, not a detail win. Eighteen validated GLBs and the full measurement pipeline are
released.

**Keywords:** UV unwrapping · texture atlases · vertex colour · perceptual metrics · glTF ·
compression · Gaussian splatting

### 1. Introduction

Modern asset pipelines increasingly produce dense meshes whose appearance is carried by per-vertex
colour rather than by a texture. The Royal Hippogriff used here is one example: 5.75 million
triangles, no `TEXCOORD_0`, no images, one unlit `COLOR_0` field. The practical question is whether a
single diffuse atlas is worth building for such an asset, and at what budget.

The lab's original bet was that the atlas is the representation: if the colour field is
low-dimensional, a small atlas should preserve it. That bet produced Isochroma, a colour-curve
method that reaches a 512² / 97 KB atlas at ΔE 0.0051 on the 5.75M source. The later control
experiments changed the conclusion. At the 10k and 150k game budgets the atlas is not the asset; it
is a re-encoding of colours that already live on the retopo's vertices. The interesting question is
therefore not "which unwrap wins" but "which representation wins at a given byte budget, and what
error does each step add".

### 2. Contributions

1. **Isochroma.** A colour-aware atlas method that builds charts from iso-colour structure and packs
   them into a single 512² diffuse map; 97 KB at ΔE 0.0051 on the 5.75M source.
2. **A measured portfolio.** More than twenty unwrapping and encoding strategies on two assets at
   10k and 150k, including xatlas, hybrid + MaxRects, paintball, layered depth panoramas,
   conformal, Reeb and named anatomical charts.
3. **Source-relative decomposition.** A separation of retopo colour transfer, atlas bake and
   encoding error, measured against the dense source surface rather than against the retopo alone.
4. **Vertex-colour controls.** 8-bit and 16-bit `COLOR_0` assets, per-corner wedge colours for hard
   edges, and surface-barycentric transfer instead of nearest-vertex transfer.
5. **A bytes-vs-quality Pareto.** Texture-size and codec sweeps (4K/2K/1K/512, PNG/JPEG/WebP,
   Draco) that identify the packed atlas point: 0.64 MB at 150k, 0.10 MB at 10k, 0.59 MB for the
   cabinet.
6. **Negative and ablation results.** Chart fusion, seam tax, Reeb backfill, and a decimator
   ablation that improves ΔE but worsens SSIM/LPIPS.
7. **Reproducibility.** Eighteen validated GLBs, a machine-readable manifest, a CLI and web chooser,
   validation reports, and tagged releases.

### 3. Method

The pipeline has five stages. (1) Build a retopo at the target triangle budget by voxel remeshing
and quadric decimation. (2) Transfer source colour to the retopo, either by nearest source vertex or
by exact closest-point barycentric interpolation. (3) Segment the surface into charts and flatten
them, using the methods under test. (4) Pack the charts and bake a single diffuse atlas. (5) Encode
the result as a GLB and measure it.

Colour error is reported as mean OKLab ΔE, with a 95th percentile; image quality is reported as
PSNR, SSIM and LPIPS against the source render; structure is reported as chart count, seam length as
a fraction of total edge length, and UV overlap. Bytes are split into texture, UV, index, position
and colour. The source-relative decomposition samples the exact closest point on the
149,859-triangle source surface and interpolates its vertex colours, so transfer, bake and encoding
can be separated rather than conflated.

### 4. Results

xatlas produces the lowest atlas ΔE on both assets, but at a structural cost: 2,382 charts and
10.3% seam on the hippogriff, 1,986 charts on the cabinet. Hybrid + MaxRects is the balanced organic
atlas; paintball is the cabinet production choice; LDP is the six-chart structural alternative;
conformal is the cleanest; Reeb is the most readable.

| method | asset | ΔE | PSNR | charts | seam | size |
|---|---|---:|---:|---:|---:|---:|
| xatlas | hippo 150k | **0.00307** | **48.38** | 2,382 | 10.30% | 8.6 MB |
| hybrid + MaxRects | hippo 150k | 0.00963 | 35.71 | 334 | 5.24% | 8.7 MB |
| JPEG90 | hippo 150k | 0.01202 | 35.66 | 334 | 5.24% | **4.9 MB** |
| layered depth panorama | hippo 150k | 0.01620 | 31.46 | **6** | 3.91% | 6.0 MB |
| conformal + repair | hippo 150k | 0.01700 | 31.0 | 14 | **1.19%** | 5.8 MB |
| Reeb anatomy | hippo 150k | 0.01795 | 30.8 | 15 | **1.11%** | 6.4 MB |
| paintball v4 | cabinet 150k | **0.00324** | **45.91** | 27 | **0.39%** | 7.1 MB |
| hybrid @2K | hippo 10k | 0.01353 | 33.48 | 88 | 11.80% | 1.3 MB |

The vertex and compression controls change the ranking. Raw 8-bit vertex colour is 3–6× smaller
than the uncompressed atlas, but its direct ΔE is worse because 8-bit *linear* `COLOR_0` loses
precision in dark values. 16-bit barycentric vertex colour removes both the transfer error and the
quantization error and becomes the quality ceiling. WebP + Draco restores the atlas on bytes while
leaving its quality below the vertex16 point.

| representation | size | direct ΔE | PSNR | SSIM / LPIPS |
|---|---:|---:|---:|---|
| hippo 150k atlas, 4K PNG | 8.71 MB | 0.0194 | 33.23 | 0.9798 / 0.0151 |
| hippo 150k packed, 2K WebP + Draco | **0.64 MB** | — | — | 0.9799 / 0.0154 |
| hippo 150k vertex, 8-bit nearest | 3.00 MB | 0.0328 | 36.67 | 0.9806 / 0.0135 |
| **hippo 150k vertex16, barycentric** | **3.30 MB** | **0.0091** | **40.26** | **0.9919 / 0.0116** |
| hippo 10k packed, 1K WebP + Draco | **0.10 MB** | — | — | 0.9474 / 0.0553 |
| **hippo 10k vertex16, barycentric** | **0.22 MB** | **0.0261** | **32.03** | **0.9539 / 0.0565** |
| cabinet 150k packed, 2K WebP + Draco | **0.59 MB** | — | — | 0.9868 / 0.0161 |

### 5. Error decomposition

Measuring against the retopo's own vertex colours hides the error that is already in the retopo.
The exact source-surface measurement separates the chain. Transfer is source surface → retopo
vertex colour; bake is retopo → atlas; direct is source → atlas. At 150k the transfer alone
(0.0140) exceeds the hybrid bake (0.0096); xatlas is almost entirely transfer error. Re-baking the
hybrid with barycentric colours improves direct ΔE from 0.0226 to 0.0186 and SSIM from 0.9798 to
0.9871, but the bake adds ~0.0096 and cannot reach the vertex16 control's 0.0091.

| case | transfer | bake | direct | direct PSNR | p95 |
|---|---:|---:|---:|---:|---:|
| 150k hybrid | 0.01396 | 0.00963 | 0.01935 | 33.23 | 0.0717 |
| 150k xatlas | 0.01396 | **0.00307** | **0.01475** | **36.50** | 0.0564 |
| 150k six-chart | 0.01396 | 0.01620 | 0.02381 | 30.58 | 0.0991 |
| 10k hybrid | 0.02765 | 0.01353 | 0.03184 | 30.47 | 0.1257 |

### 6. Discussion and limitations

The practical reading is a two-point frontier. If the constraint is bytes, the packed atlas wins:
0.64 MB at 150k, 0.10 MB at 10k, 0.59 MB for the cabinet, at SSIM 0.9799 / 0.9474 / 0.9868. If the
constraint is fidelity, the 16-bit barycentric vertex control wins: 0.0091 direct ΔE and 0.9919
SSIM at 3.3 MB. The atlas is the right choice when the asset must be painted, mip-mapped, or
imported into a texture-based engine; the vertex control is the right choice for unlit or
vertex-colour pipelines. The uncompressed atlas is not a byte win at these budgets.

The limits are explicit. Only two assets are tested, with one seed and one decimator; there are no
held-out assets or error bars. No human ranking has been run, only a blinded protocol. The SOTA seam
methods (OptCuts, Autocuts, Seamster, UVAtlas, PartUV) are surveyed but not run; xatlas is a
packer/unwrapper, not a seam-SOTA baseline. The assets are diffuse only: no normal, tangent,
roughness or AO maps; no KTX2/BC7; no mip-aware bake or chart-mask dilation; no engine import,
animation or LOD chain. The 5.75M Isochroma atlas is 97 KB, but its UVs are 23 MB, so the atlas is
not the asset at that scale either.

### 7. Conclusion

A single diffuse atlas is a good compression format and a good painting surface, but it is not a
source of detail. On vertex-coloured assets the retopo transfer sets the colour floor; the bake adds
a second loss; 8-bit linear vertex colour adds a third. Fixing the transfer and the encoding makes
the vertex representation the fidelity ceiling, while standard texture and mesh compression makes
the atlas the byte winner. The measured frontier — packed atlas at 0.64 MB, vertex16 at 3.3 MB — is
more useful than a single "best" method, and it is the result this lab publishes.

### Data and code availability

Code, assets and the self-contained site are at
https://github.com/MeesaJarJar/SplatUnwrap. The live page is
https://meesajarjar.github.io/SplatUnwrap. The 18 shipped GLBs, `manifest.json`, `README.md` and
`validation.json` are in `dist/`; `choose.py` is the CLI chooser and `#summary` is the web chooser.
Rebuild with `python build_dist.py`, `python tools/build_site.py` and `python tests/smoke.py`.

### References

1. Khronos Group. *glTF 2.0 Specification*. 2024. https://www.khronos.org/gltf/
2. Young, J. *xatlas: Mesh parameterization / UV unwrapping library*. https://github.com/jpcy/xatlas
3. Castaño, I. *thekla_atlas*. https://github.com/Thekla/thekla_atlas
4. Jylänki, J. (2010). *A Thousand Ways to Pack the Bin – A Practical Approach to Two-Dimensional Rectangle Bin Packing*.
5. Lévy, B., Petitjean, S., Ray, N., & Maillot, J. (2002). Least squares conformal maps for automatic texture atlas generation. *ACM TOG* 21(3), SIGGRAPH.
6. Sheffer, A., & de Sturler, E. (2001). Parameterization of faceted surfaces for meshing using angle-based flattening. *Engineering with Computers* 17.
7. Sheffer, A., Lévy, B., Mogilnitsky, M., & Bogomyakov, A. (2005). ABF++: fast and robust angle based flattening. *ACM TOG* 24(2).
8. Liu, L., Zhang, L., Xu, Y., Gotsman, C., & Gortler, S. J. (2008). A local/global approach to mesh parameterization. *SGP*.
9. Zhou, K., Sýkora, D., & Kavan, L. (2004). Iso-charts: stretch-driven mesh parameterization using spectral analysis. *SGP*.
10. Sheffer, A., & Hart, J. C. (2002). Seamster: inconspicuous low-distortion texture seam layout. *IEEE Visualization*, 291–298.
11. Li, M., Kaufman, D. M., Kim, V. G., Solomon, J., & Sheffer, A. (2018). OptCuts: joint optimization of surface cuts and parameterization. *ACM TOG* 37(6), SIGGRAPH Asia.
12. Poranne, R., Tarini, M., Huber, S., Panozzo, D., & Sorkine-Hornung, O. (2017). Autocuts: simultaneous distortion and cut optimization for UV mapping. *ACM TOG* 36(6), SIGGRAPH Asia.
13. Microsoft. *UVAtlas: Chart-based UV Atlas Generation Library*. https://github.com/microsoft/UVAtlas
14. Wang, Z., Wei, X., Shi, R., Zhang, X., Su, H., & Liu, M. (2025). PartUV: part-based UV unwrapping of 3D meshes. *arXiv:2511.16659*.
15. Zhang, R., Isola, P., Efros, A. A., Shechtman, E., & Wang, O. (2018). The unreasonable effectiveness of deep features as a perceptual metric. *CVPR*.
16. Wang, Z., Bovik, A. C., Sheikh, H. R., & Simoncelli, E. P. (2004). Image quality assessment: from error visibility to structural similarity. *IEEE TIP* 13(4).
17. Ottosson, B. (2020). *A perceptual color space for image processing* (Oklab). https://bottosson.github.io/posts/oklab/
18. Kazhdan, M., & Hoppe, H. (2013). Screened Poisson surface reconstruction. *ACM TOG* 32(3).
19. Zhou, Q.-Y., Park, J., & Koltun, V. (2018). Open3D: a modern library for 3D data processing. *arXiv:1801.09847*.
20. Blender Foundation. *Blender 5.1*. https://www.blender.org
21. Google. *Draco: 3D Graphics Compression*. https://github.com/google/draco
22. Google. *WebP*. https://developers.google.com/speed/webp
23. Kerbl, B., Kopanas, G., Leimkühler, T., & Drettakis, G. (2023). 3D Gaussian splatting for real-time radiance field rendering. *ACM TOG* 42(4).
24. Guédon, A., & Lepetit, V. (2024). SuGaR: surface-aligned Gaussian splatting for efficient 3D mesh reconstruction and high-quality mesh rendering. *CVPR*.
25. Huang, B., Yu, Z., Chen, A., Geiger, A., & Gao, S. (2024). 2D Gaussian splatting for geometrically accurate radiance fields. *SIGGRAPH*.
26. Cignoni, P., Callieri, M., Corsini, M., Dellepiane, M., Ganovelli, F., & Ranzuglia, G. (2008). MeshLab: an open-source mesh processing tool. *Eurographics Italian Chapter*.
27. Khronos Group. *glTF Validator*. https://github.com/KhronosGroup/glTF-Validator
28. MeesaJarJar (2026). *Splat Unwrap: a measured study of colour-preserving UV atlases for vertex-coloured meshes*. https://github.com/MeesaJarJar/SplatUnwrap

### Cite this work

```bibtex
@techreport{meesajarjar2026splatunwrap,
  title  = {Splat Unwrap: A Measured Study of Colour-Preserving UV Atlases for Vertex-Coloured Meshes},
  author = {MeesaJarJar},
  year   = {2026},
  month  = {November},
  note   = {Technical report},
  url    = {https://github.com/MeesaJarJar/SplatUnwrap}
}
```

### ELI5 / TL;DR

Picture a huge 3D model whose colour is stored as millions of tiny coloured dots on its corners,
with no picture wrapped around it. We tried to turn those dots into one normal texture. The texture
is brilliant for making the file small after compression (0.64 MB instead of 3 MB of dots) and for
painting or game engines, but it cannot add detail that was never in the dots; it actually adds a
little error. So use the packed texture when you need a tiny, paintable, engine-friendly file, and
use 16-bit vertex colour when you want the closest possible match to the original.
