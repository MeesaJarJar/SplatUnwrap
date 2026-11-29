# Splat coverage

Visibility audit and next-best-view planner for Gaussian splats.

Given a splat PLY and a set of cameras, this tool answers two questions:

1. Which surface Gaussians were rendered in at least one view?
2. Which new cameras should be added to see the rest?

It collapses the splat to 12 mm surface voxels, keeps only voxels that touch outside-connected air
(so Gaussians buried inside wood are not counted), renders every voxel through an ID-buffer splat
pass, and greedily adds the camera that sees the most never-seen voxels.

## Run

```bash
python novel/splat_coverage.py \
  --input "D:/ComfyUIPortable/ComfyUI/output/3d/ComfyUI_TripoSplat_00001_.ply" \
  --out out/splat/chest --max-new 60
```

The default 15-view turntable is a 5 x 3 orbit. Candidate cameras come from:

- an exterior orbit (24 azimuths x 6 elevations),
- surface-targeted rings around uncovered clusters,
- free-space positions inside the bbox aimed at the nearest uncovered voxel.

## Output

- `coverage.json` — initial/final coverage, candidate ceiling, and every planned view's
  `eye` / `target` pose.
- `coverage_before.ply`, `coverage_after.ply` — red/green surface samples.
- `initial_views.png`, `planned_views.png` — contact sheets.
- `coverage_curve.png`, `camera_positions.png`, `coverage_cutaway.png` — site figures.

`chest_coverage.json` is the result for the open treasure chest used in the lab:

| views | coverage of potentially visible surface |
|---:|---:|
| 15 | 57.7% |
| 45 | 83.0% (90.4% of reachable) |
| 68 | 87.3% (95.1% of reachable) |
| candidate ceiling | 91.9% |
| not seen by any tested candidate | 8.1% |

The planner stops at **95% of the candidate-reachable surface**; on the chest that is 68 total
views. The last 8.1% is buried/back-facing; 100% of *all* Gaussians is not a meaningful target for
a multi-view generator. The useful target is 95%+ of potentially visible **and reachable** surface.

Preview renders use the **area-equivalent Gaussian radius** `sqrt(σ_mid · σ_max)`, not the largest
axis; the audit itself uses 12 mm voxel proxies so a voxel is covered when its surface is visible.
The earlier previews used the largest axis plus a 6.6 mm minimum and looked about 2–3× too fat.

## Files

- `novel/splat_render.py` — point-splat ID-buffer rasterizer.
- `novel/splat_coverage.py` — voxelization, audit, candidate generation, greedy planner.
- `novel/splat_coverage_figures.py` — coverage curve, camera map, cutaway, planned-view sheet.
- `novel/splat_coverage_overlay.py` — 10% ghost overlay with never-seen surface in red.
- `novel/splat_cutaway.py` — rendered cutaway plus red never-seen panels.
