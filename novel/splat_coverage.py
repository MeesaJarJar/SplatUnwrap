"""Surface-coverage audit + next-best-view planner for a Gaussian splat.

1. Collapse the splat surface into voxel representatives.
2. Render a 15-view turntable with a unique ID per representative.
3. Mark every voxel that survives at least one depth test.
4. Generate exterior, cluster-targeted and interior candidate cameras.
5. Greedy set cover: add the camera that sees the most unseen voxels.
6. Save coverage clouds, contact sheets and a camera JSON.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN

sys.path.insert(0, r"D:\repos\Novel")
from novel.splat_render import SplatRaster, effective_radius, load_splat

ROOT = Path(r"D:\repos\Novel")
DEFAULT = Path(r"D:\ComfyUIPortable\ComfyUI\output\3d\ComfyUI_TripoSplat_00001_.ply")
OUT = ROOT / "out/splat/chest"


def voxelize(pos, col, rad, pitch):
    idx = np.floor((pos - pos.min(0)) / pitch).astype(np.int64)
    uid, inv = np.unique(idx, axis=0, return_inverse=True)
    n = len(uid)
    cnt = np.bincount(inv)
    pp = np.zeros((n, 3)); np.add.at(pp, inv, pos); pp /= cnt[:, None]
    cc = np.zeros((n, 3)); np.add.at(cc, inv, col); cc /= cnt[:, None]
    rr = np.zeros(n); np.maximum.at(rr, inv, rad)
    rr = np.maximum(rr, pitch * 0.55)
    return pp, cc, rr, n


def pvs_mask(pos, pitch):
    """Potentially visible surface: surface shell of a sealed occupancy grid."""
    mn = pos.min(0) - 6 * pitch
    idx = np.floor((pos - mn) / pitch).astype(np.int64)
    shape = idx.max(0) + 7
    occ = np.zeros(shape, bool)
    occ[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    st = ndimage.generate_binary_structure(3, 1)
    occ = ndimage.binary_closing(occ, st, iterations=1)
    lab, _ = ndimage.label(~occ, structure=np.ones((3, 3, 3)))
    boundary = np.unique(np.concatenate([
        lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(),
        lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))
    boundary = boundary[boundary > 0]
    outside = np.isin(lab, boundary)
    near = ndimage.binary_dilation(outside, structure=st) & occ
    return near[idx[:, 0], idx[:, 1], idx[:, 2]]


def orbit_views(n_az, elevs, radius, target=(0, 0, 0)):
    views = []
    for e in elevs:
        el = np.deg2rad(e)
        for i in range(n_az):
            az = 2 * np.pi * i / n_az
            eye = np.array([radius * np.cos(el) * np.sin(az),
                            radius * np.sin(el),
                            radius * np.cos(el) * np.cos(az)])
            views.append((eye, np.array(target, float)))
    return views


def fib_dirs(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(theta) * np.sin(phi),
                     np.cos(phi),
                     np.sin(theta) * np.sin(phi)], 1)


def contact_sheet(images, path, cols, size=320, labels=None):
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * size, rows * size), (10, 11, 13))
    try:
        font = ImageFont.truetype("segoeui.ttf", 13)
    except Exception:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(images):
        im = Image.open(im).convert("RGB").resize((size, size), Image.LANCZOS)
        x, y = (i % cols) * size, (i // cols) * size
        sheet.paste(im, (x, y))
        if labels:
            d.text((x + 8, y + 6), labels[i], fill=(230, 227, 220), font=font)
    sheet.save(path, optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(DEFAULT))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--pitch", type=float, default=0.012)
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--target", type=float, default=0.985)
    ap.add_argument("--reachable-target", type=float, default=0.95)
    ap.add_argument("--max-new", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    s = load_splat(a.input)
    keep = (s["opacity"] > 0.5) & (s["scale"].max(1) < 0.05)
    pos, col = s["pos"][keep], s["col"][keep]
    rad = s["scale"][keep].max(1) * 2.0
    pvs = pvs_mask(pos, a.pitch)
    pos, col, rad = pos[pvs], col[pvs], rad[pvs]
    reff = effective_radius(s["scale"][keep])[pvs]
    print(f"potentially visible {pvs.sum()} of {keep.sum()} surface points")
    pp, cc, rr, nv = voxelize(pos, col, rad, a.pitch)
    print(f"surface {len(pos)} pts -> {nv} voxels @ {a.pitch*1000:.0f} mm "
          f"({time.time()-t0:.1f}s)")

    visual = SplatRaster(pos, col, (reff * 2.0).astype(np.float32), size=a.size)
    raster = SplatRaster(pp, cc, rr, size=a.size)
    kd = cKDTree(pos)
    center = (pp.min(0) + pp.max(0)) / 2
    bmin, bmax = pp.min(0), pp.max(0)

    # baseline: 5 x 3 turntable, matching the 15-view contact sheet
    initial = orbit_views(5, [-10, 15, 40], 2.2, center)
    covered = np.zeros(nv, bool)
    cover_paths = []
    for i, (eye, target) in enumerate(initial):
        ids = raster.render_ids(eye, target)
        u = np.unique(ids); u = u[u > 0] - 1
        covered[u] = True
        p = out / f"initial_{i:02d}.png"
        visual.render_rgb(eye, target, p)
        cover_paths.append(p)
    cov0 = float(covered.mean())
    print(f"initial 15 views: {cov0*100:.1f}% of surface voxels")
    contact_sheet(cover_paths, out / "initial_views.png", 5, 300,
                  [f"{i+1:02d}" for i in range(len(cover_paths))])

    # uncovered clusters: keep surface points, not the empty centroid
    unc = np.flatnonzero(~covered)
    labels = DBSCAN(eps=0.07, min_samples=6).fit_predict(pp[unc])
    clusters = []
    for lab in set(labels):
        if lab < 0:
            continue
        ids = unc[labels == lab]
        clusters.append((len(ids), ids))
    clusters.sort(key=lambda x: -x[0])
    clusters = clusters[:8]
    print("uncovered clusters", [(c[0], np.round(pp[c[1]].mean(0), 2).tolist())
                                  for c in clusters])

    # candidate cameras
    cand = []
    for eye, target in orbit_views(24, [-20, 0, 20, 40, 60, 80], 2.2, center):
        cand.append((np.array(eye), np.array(target)))
    dirs = fib_dirs(18)
    for _, ids in clusters:
        pts = pp[ids]
        # farthest-point sample a handful of real surface targets
        reps = [pts[0]]
        for _ in range(min(6, len(pts) - 1)):
            d = np.min(np.linalg.norm(pts[:, None, :] - np.array(reps)[None], axis=2), axis=1)
            reps.append(pts[int(np.argmax(d))])
        for target in reps:
            for r in (0.5, 0.8, 1.15):
                for d in dirs:
                    eye = target + d * r
                    if np.any(eye < bmin - 0.1) or np.any(eye > bmax + 0.1):
                        continue
                    if kd.query(eye)[0] < 0.025 or np.linalg.norm(eye - target) < 0.12:
                        continue
                    cand.append((eye, target.copy()))
    # free-space interior cameras aimed at the nearest real uncovered surface point
    step = 0.03
    grid = np.stack(np.meshgrid(
        np.arange(bmin[0] + 0.08, bmax[0] - 0.08, step),
        np.arange(bmin[1] + 0.08, bmax[1] - 0.08, step),
        np.arange(bmin[2] + 0.08, bmax[2] - 0.08, step), indexing="ij"), -1).reshape(-1, 3)
    gd, _ = kd.query(grid, workers=-1)
    free = grid[gd > 0.025]
    free = free[(np.abs(free[:, 0]) < 0.31) & (np.abs(free[:, 2]) < 0.36)
                & (free[:, 1] > -0.36) & (free[:, 1] < 0.24)]
    print("free interior candidates", len(free))
    unc_tree = cKDTree(pp[unc])
    for eye in free[::max(1, len(free) // 240)]:
        dist, j = unc_tree.query(eye)
        if dist < 0.12:
            continue
        cand.append((eye, pp[unc[j]].copy()))

    # deduplicate near-identical cameras
    seen = set(); uniq = []
    for eye, target in cand:
        key = (tuple(np.round(eye, 2)), tuple(np.round(target, 2)))
        if key in seen:
            continue
        seen.add(key); uniq.append((eye, target))
    cand = uniq
    print("candidate cameras", len(cand))

    # render every candidate once, score new voxels
    vis_list = []
    for i, (eye, target) in enumerate(cand):
        ids = raster.render_ids(eye, target)
        u = np.unique(ids); u = u[u > 0] - 1
        vis = np.zeros(nv, bool); vis[u] = True
        vis_list.append(vis)
        if i and i % 300 == 0:
            print("  scored", i, f"{time.time()-t0:.1f}s")
    union = np.zeros(nv, bool)
    for v in vis_list:
        union |= v
    print(f"candidate union: {union.mean()*100:.1f}% of surface voxels")

    planned = []
    covered_before = covered.copy()
    for step in range(a.max_new):
        gains = [int(np.count_nonzero(v & ~covered)) for v in vis_list]
        best = int(np.argmax(gains)); gain = gains[best]
        if gain < 12:
            break
        eye, target = cand[best]
        covered |= vis_list[best]
        planned.append(dict(eye=eye.tolist(), target=target.tolist(),
                            gain=gain, coverage=float(covered.mean()),
                            reachable=float(covered.mean() / max(union.mean(), 1e-9))))
        print(f"add {step+1:02d}: +{gain} voxels -> {covered.mean()*100:.1f}% "
              f"({covered.mean()/max(union.mean(),1e-9)*100:.1f}% reachable) "
              f"eye {np.round(eye,2).tolist()}")
        if covered.mean() / max(union.mean(), 1e-9) >= a.reachable_target:
            break
        if covered.mean() >= a.target:
            break

    # outputs
    def cloud(mask, path):
        rgb = np.zeros((nv, 4), np.uint8)
        rgb[:, :3] = np.where(mask[:, None], [46, 178, 90], [220, 70, 55])
        rgb[:, 3] = 255
        trimesh.PointCloud(pp, colors=rgb).export(path)

    cloud(covered_before, out / "coverage_before.ply")
    cloud(covered, out / "coverage_after.ply")
    np.savez_compressed(out / "coverage_mask.npz", pp=pp, rr=rr,
                        before=covered_before, after=covered)

    def render_cov(mask, path):
        rgb = np.where(mask[:, None], [46, 178, 90], [220, 70, 55]).astype(np.float32) / 255.0
        cr = SplatRaster(pp, rgb, rr, size=a.size)
        cr.render_rgb([0, 0.9, -1.9], center, path)

    render_cov(covered_before, out / "coverage_before.png")
    render_cov(covered, out / "coverage_after.png")

    planned_imgs, planned_labels = [], []
    for i, p in enumerate(planned):
        eye, target = np.array(p["eye"]), np.array(p["target"])
        fn = out / f"planned_{i:02d}.png"
        visual.render_rgb(eye, target, fn)
        planned_imgs.append(fn)
        planned_labels.append(f"P{i+1:02d}  +{p['gain']}")
    if planned_imgs:
        contact_sheet(planned_imgs, out / "planned_views.png", min(4, len(planned_imgs)),
                      300, planned_labels)

    report = dict(
        input=a.input, pitch_mm=a.pitch * 1000, surface_points=int(len(pos)),
        voxels=int(nv), initial_views=len(initial), initial_coverage=cov0,
        planned=planned, final_coverage=float(covered.mean()),
        candidate_union=float(union.mean()),
        reachable_coverage=float(covered.mean() / max(union.mean(), 1e-9)),
        reachable_target=float(a.reachable_target),
        uncovered_clusters=[dict(voxels=int(c[0]), centroid=pp[c[1]].mean(0).tolist())
                            for c in clusters],
        seconds=round(time.time() - t0, 1))
    (out / "coverage.json").write_text(json.dumps(report, indent=2))
    print(f"final {covered.mean()*100:.1f}% in {time.time()-t0:.1f}s -> {out}")


if __name__ == "__main__":
    main()
