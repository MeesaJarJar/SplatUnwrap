# 02 — Budget Atlas: unwrap for the asset, not the mesh

Status: **designed, not implemented. Needs a topology-change sign-off.**
Depends on: a credible traditional unwrapper (`xatlas`) for the simplified mesh.

---

## 1. The number that motivates it

The shipped Isochroma asset:

| component | size |
|---|---|
| geometry (5.75M tris, positions + UVs + indices) | **126.7 MB** |
| diffuse atlas (512²) | **67 KB** |

The texture is 0.05% of the asset. A traditional 4K unwrap would spend 10–50 MB on the texture
and still keep the 126 MB mesh. The UV layout is not the bottleneck; **the geometry is**.

A 5.75M-triangle mesh for a smooth hippogriff is over-tessellated by roughly two orders of
magnitude. Any honest optimization of the *asset* has to be allowed to remove triangles.

## 2. Thesis

The right question is not "what is the best UV unwrap of this mesh?" but:

> What mesh + UV layout + texture uses the fewest bytes while the rendered result stays within
> a perceptual error budget?

That is a joint rate–distortion problem over **geometry, parameterization and texture**. The UV
atlas is the output, but the budget is the objective.

## 3. Objective

```
minimize    B_geom(F) + B_uv(F) + B_tex(W)
subject to  ΔE(render(F, UV, W), original) <= τ
over        F  (face count)
            W  (atlas resolution)
            UV (chart layout / seams / packing)
```

`B_geom` is dominated by positions + indices; `B_uv` by 2 floats/vertex; `B_tex` by the PNG/BC7
size at W. For this asset the derivative is clear: dropping from 5.75M to ~50k faces removes
~120 MB of geometry at an appearance cost that can be measured.

## 4. Algorithm

1. **Appearance-aware decimation.**
   - Quadric simplification on positions (fast_simplification, 11 s for 5.75M → 250k).
   - Transfer colors by nearest surface point, then measure the per-face ΔE introduced by the
     collapse. Weight collapses by geometric error + color error.
   - Target face counts: 5.75M, 1M, 250k, 100k, 50k, 25k.
2. **Unwrap.**
   - Primary: xatlas (robust charting + packing, handles genus/non-manifold).
   - Fallback: Blender angle-based unwrap + pack, or the lab's ARAP/Tutte charts with a
     cut-to-disk step.
3. **Bake + evaluate.**
   - GPU bake at W ∈ {512, 1024, 2048, 4096}.
   - ΔE OKLab at full-res sample points, PSNR, seam metrics.
4. **Pareto search.**
   - For each `F`, find the smallest `W` meeting `ΔE <= τ`.
   - Report total bytes vs ΔE; compare against:
     - Isochroma 512² (126.7 MB, ΔE 0.0095),
     - a traditional 4K unwrap of the full mesh (~180 MB, ΔE ~0.005, once xatlas is available),
     - the original 138 MB GLB.
5. **Deliverable.**
   - A simplified GLB with one conventional UV set and one diffuse texture.
   - A Pareto plot and a table of bytes at τ = 0.01, 0.02, 0.05.

## 5. Why it is new

The prior-art scan found:

- appearance-preserving simplification (quadric + color error) — geometry only;
- UV optimization / signal-specialized parameterization — fixed geometry;
- texture compression and rate–distortion preprocessing — fixed UVs;
- PartUV / xatlas — charting quality, not asset budget.

A **joint geometry + UV + texture rate–distortion search for a diffuse atlas** was not found.
The idea is not a new flattener; it is a new *decision procedure* for what the unwrap is for.

## 6. Test plan

| experiment | measurement |
|---|---|
| Pareto curve | bytes vs ΔE for F × W grid |
| appearance fidelity | ΔE mean/p95, PSNR at full-res samples |
| geometry fidelity | Hausdorff / symmetric Chamfer distance vs original |
| seam quality | seam length, seam-crossing ΔE, visible seams in renders |
| budget win | bytes at ΔE 0.01 / 0.02, vs Isochroma and full-res traditional |

Prediction: at ΔE ≈ 0.01, a 50k-tri mesh with a 1K atlas can be ~2–5 MB — a 25–60× asset
reduction with no visible difference at normal viewing distance.

## 7. Risks / open questions

- **Topology change.** The output is not the original mesh. This must be an explicit choice;
  the user may require geometry preservation.
- **Skinning/animation.** None in this asset, but decimation would break a rigged asset.
- **UV cost.** At 50k faces the UV map is ~0.4 MB, no longer negligible; the objective must
  include it.
- **Baseline dependency.** xatlas is required for a fair comparison; Blender's packers failed
  on the full-res mesh.
- **Metric validity.** ΔE at face samples does not capture seam visibility or silhouette
  changes; the test plan includes Chamfer distance and renders.
