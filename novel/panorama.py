"""Inside-out panorama unwraps.

centre -> direction -> equirectangular (u,v).  Valid only for star-shaped
surfaces; the multi-centre variant assigns each face to the interior centre that
sees it first, so non-star-shaped meshes can still be covered.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import trimesh
from sklearn.cluster import KMeans

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize
from traditional.core import signed_area

OUT = ROOT / "out/case007"
OUT.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------ synthetic
def sphere_asset():
    m = trimesh.creation.uv_sphere(radius=1.0, count=[48, 96])
    f = m.faces
    cent = m.triangles_center
    lon = np.arctan2(cent[:, 2], cent[:, 0])
    lat = np.arcsin(np.clip(cent[:, 1], -1, 1))
    cell = (np.floor((lon + np.pi) / (np.pi / 6)).astype(int) +
            np.floor((lat + np.pi / 2) / (np.pi / 6)).astype(int)) % 2
    colf = np.where(cell[:, None] == 0, [0.82, 0.42, 0.18], [0.10, 0.28, 0.62])
    pos = m.triangles.reshape(-1, 3)
    tri = np.arange(len(pos)).reshape(-1, 3)
    col = np.repeat(colf, 3, axis=0)
    return pos, tri, col


def box_asset():
    m = trimesh.creation.box(extents=(1, 1, 1))
    for _ in range(3):
        m = m.subdivide()
    f = m.faces
    cent = m.triangles_center
    n = m.face_normals
    axis = np.argmax(np.abs(n), 1)
    sign = (n[np.arange(len(n)), axis] > 0).astype(int)
    palette = np.array([
        [0.82, 0.42, 0.18], [0.10, 0.28, 0.62],
        [0.20, 0.60, 0.35], [0.75, 0.70, 0.25],
        [0.55, 0.30, 0.65], [0.30, 0.65, 0.70],
    ])
    colf = palette[axis * 2 + sign]
    pos = m.triangles.reshape(-1, 3)
    tri = np.arange(len(pos)).reshape(-1, 3)
    col = np.repeat(colf, 3, axis=0)
    return pos, tri, col


# ------------------------------------------------------------------ panorama
def directions(pos, center):
    d = pos - center
    r = np.linalg.norm(d, axis=1)
    u = np.arctan2(d[:, 2], d[:, 0]) / (2 * np.pi) + 0.5
    v = np.arccos(np.clip(d[:, 1] / np.maximum(r, 1e-12), -1, 1)) / np.pi
    return u, v, r


def face_uv(pos, tri, faces, center):
    fs = np.asarray(faces, np.int64)
    p = pos[tri[fs]]  # (n,3,3)
    d = p - center
    r = np.linalg.norm(d, axis=2)
    u = np.arctan2(d[..., 2], d[..., 0]) / (2 * np.pi) + 0.5
    v = np.arccos(np.clip(d[..., 1] / np.maximum(r, 1e-12), -1, 1)) / np.pi
    # make each face contiguous in longitude
    for k in range(1, 3):
        u[:, k] = u[:, 0] + ((u[:, k] - u[:, 0] + 0.5) % 1.0 - 0.5)
    # pole vertices: borrow the mean longitude so the fan does not collapse
    for k in range(3):
        pole = (v[:, k] < 1e-4) | (v[:, k] > 1 - 1e-4)
        if pole.any():
            other = [j for j in range(3) if j != k]
            u[pole, k] = u[pole][:, other].mean(1)
    uv = np.stack([u, v], -1)
    return uv


def chart_for(faces, pos, tri, center, tag):
    fs = np.asarray(faces, np.int64)
    uv = face_uv(pos, tri, fs, center)
    if float(signed_area(uv).sum()) < 0:
        uv[..., 0] = -uv[..., 0]
    mn = uv.reshape(-1, 2).min(0)
    uv = uv - mn
    return dict(faces=fs, uv_face=uv,
                w=max(float(uv[..., 0].max()), 1e-6),
                h=max(float(uv[..., 1].max()), 1e-6),
                area3d=float(face_areas(pos, tri[fs]).sum()),
                kind=tag, flips=int((signed_area(uv) < 0).sum()))


def run_single(asset, atlas=4096):
    if asset == "sphere":
        pos, tri, col = sphere_asset()
        m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
        center = np.zeros(3)
    elif asset == "box":
        pos, tri, col = box_asset()
        m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
        center = np.zeros(3)
    else:
        d = np.load(ROOT / ("work/hippo_150000.npz" if asset == "hippo" else "work/c3_150000.npz"))
        pos, tri, col = d["pos"], d["tri"], d["col"]
        m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
        center = m.centroid
    charts = [chart_for(np.arange(len(tri)), pos, tri, center, "panorama")]
    return finalize(f"pan_{asset}_single_{atlas}", pos, tri, col, charts,
                    dict(method="panorama_single", asset=asset,
                         center=center.tolist()), atlas=atlas, out_dir=OUT)


def inside_centers(m, n=8, pitch=0.02, seed=0):
    vox = m.voxelized(pitch=pitch).fill()
    pts = np.asarray(vox.points, np.float64)
    print("inside voxels", len(pts))
    if len(pts) < n:
        pts = np.vstack([pts, m.centroid[None]])
    km = KMeans(n_clusters=n, n_init=10, random_state=0).fit(pts)
    return km.cluster_centers_


def run_multi(asset, ncenters=8, atlas=4096, res=(128, 64), chunk=512,
              assign="face"):
    d = np.load(ROOT / ("work/hippo_150000.npz" if asset == "hippo" else "work/c3_150000.npz"))
    pos, tri, col = d["pos"], d["tri"], d["col"]
    m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
    centers = inside_centers(m, ncenters)
    W, H = res
    u = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi
    v = (np.arange(H) + 0.5) / H * np.pi - np.pi / 2
    U, V = np.meshgrid(u, v)
    dirs = np.stack([np.cos(V) * np.cos(U), np.sin(V),
                     np.cos(V) * np.sin(U)], -1).reshape(-1, 3)
    hits = np.zeros((len(centers), len(tri)), np.int32)
    for ci, c in enumerate(centers):
        for s in range(0, len(dirs), chunk):
            d = dirs[s:s + chunk]
            loc, ir, it = m.ray.intersects_location(
                ray_origins=np.tile(c, (len(d), 1)), ray_directions=d,
                multiple_hits=False)
            np.add.at(hits[ci], it, 1)
        print(f"center {ci}: {int((hits[ci] > 0).sum())} faces hit")
    if assign == "part" and asset == "hippo":
        r = np.load(ROOT / "out/case004/reeb_data.npz")
        flab = r["flab"]
        charts = []
        for l in np.unique(flab):
            fs = np.nonzero(flab == l)[0]
            ci = int(np.argmax(hits[:, fs].sum(1)))
            charts.append(chart_for(fs, pos, tri, centers[ci],
                                    f"panorama_part{int(l)}"))
        print("part charts", len(charts))
        return finalize(f"pan_{asset}_parts{ncenters}_{atlas}", pos, tri, col, charts,
                        dict(method="panorama_parts", asset=asset,
                             centers=ncenters, parts=len(charts)),
                        atlas=atlas, out_dir=OUT)

    best = hits.argmax(0)
    covered = hits.sum(0) > 0
    print("covered faces", int(covered.sum()), "/", len(tri))
    charts = []
    for ci, c in enumerate(centers):
        fs = np.nonzero((best == ci) & covered)[0]
        if len(fs) == 0:
            continue
        charts.append(chart_for(fs, pos, tri, c, f"panorama_c{ci}"))
    rest = np.nonzero(~covered)[0]
    if len(rest):
        cent = pos[tri[rest]].mean(1)
        near = ((cent[:, None, :] - centers[None]) ** 2).sum(-1).argmin(1)
        for ci, c in enumerate(centers):
            fs = rest[near == ci]
            if len(fs):
                charts.append(chart_for(fs, pos, tri, c, f"panorama_fallback{ci}"))
    print("charts", len(charts))
    return finalize(f"pan_{asset}_multi{ncenters}_{atlas}", pos, tri, col, charts,
                    dict(method="panorama_multi", asset=asset,
                         centers=ncenters, covered=int(covered.sum())),
                    atlas=atlas, out_dir=OUT)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["sphere", "box", "hippo", "cabinet"])
    ap.add_argument("--mode", choices=["single", "multi"], default="single")
    ap.add_argument("--centers", type=int, default=8)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--assign", choices=["face", "part"], default="face")
    a = ap.parse_args()
    if a.mode == "single":
        run_single(a.asset, a.atlas)
    else:
        run_multi(a.asset, a.centers, a.atlas, assign=a.assign)
