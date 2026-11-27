"""
Three traditional 5-island unwrappers for the Royal Hippogriff.

Shared pipeline:
  source GLB -> retopo proxy (quadric) -> 5 connected segments ->
  per-segment parameterization -> pack -> bake -> GLB + report.

Methods:
  partkit   : spatial geodesic Voronoi parts, best-fit plane projection
  fiveview  : normal/view clusters, orthographic projection per view
  conformal : normal/curvature feature clusters, Tutte + ARAP flattening
"""
from __future__ import annotations

import heapq
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import fast_simplification
from sklearn.cluster import KMeans

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import (load_glb_mesh, build_topo, face_areas, write_glb,
                         linear_rgb_to_oklab, srgb_to_linear, linear_to_srgb,
                         oklab_to_linear_rgb, oklab_delta_e)
from common.arap import tutte_init, arap_flatten
from isochroma.pipeline import bake_rgba

ROOT = Path(r"D:\repos\Novel")
SRC = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
PROXY250 = ROOT / "work/proxy_raw.npz"
REMESH = ROOT / "work/proxy_remesh.npz"
PROXY = ROOT / "work/proxy150.npz"
OUT = ROOT / "out/traditional"
OUT.mkdir(parents=True, exist_ok=True)

PROXY_FACES = 150_000
ATLAS = 4096
PAD = 10
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.1\blender.EXE"


# --------------------------------------------------------------------------- proxy
def clean_mesh(v, f):
    used = np.unique(f)
    remap = np.full(len(v), -1, np.int64)
    remap[used] = np.arange(len(used))
    return v[used], remap[f]


def build_proxy():
    if PROXY.exists():
        d = np.load(PROXY)
        return d["pos"], d["tri"], d["col"]
    print("building retopo proxy...")
    if REMESH.exists():
        r = np.load(REMESH)
        v, f = r["pos"], r["tri"]
        # Blender saved Z-up; convert back to glTF Y-up: (x, z, -y)
        v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
        # the voxel remesh is one connected surface plus a few stray faces; keep the main one
        import scipy.sparse as sp
        from scipy.sparse.csgraph import connected_components
        adj = face_adjacency(f)
        rows, cols = [], []
        for i, a in enumerate(adj):
            for j in a:
                rows.append(i)
                cols.append(int(j))
        A = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)),
                          shape=(len(f), len(f)))
        _, lab = connected_components(A, directed=False)
        sizes = np.bincount(lab)
        keep_lab = np.nonzero(sizes >= 100)[0]
        keep = np.isin(lab, keep_lab)
        f = f[keep]
        v, f = clean_mesh(v, f)
        src = load_glb_mesh(SRC)
        tree = cKDTree(src["pos"])
        _, nn = tree.query(v, k=1, workers=-1)
        col = src["col"][nn]
        np.savez_compressed(PROXY, pos=v, tri=f, col=col)
        print("proxy (remesh)", v.shape, f.shape)
        return v, f, col
    src = load_glb_mesh(SRC)
    p = np.load(PROXY250)
    v, f = fast_simplification.simplify(
        p["pos"], p["tri"], target_reduction=1.0 - PROXY_FACES / len(p["tri"]))
    v, f = clean_mesh(v, f)
    tree = cKDTree(src["pos"])
    _, nn = tree.query(v, k=1, workers=-1)
    col = src["col"][nn]
    np.savez_compressed(PROXY, pos=v, tri=f, col=col)
    print("proxy", v.shape, f.shape)
    return v, f, col


def normals_areas(cent, pos, tri):
    p = pos[tri]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    a = np.linalg.norm(n, axis=1)
    n = n / np.maximum(a[:, None], 1e-12)
    n[a < 1e-14] = np.array([0.0, 0.0, 1.0])
    return n, a * 0.5


def face_adjacency(tri):
    """Face neighbours across every shared edge, including non-manifold edges."""
    F = len(tri)
    groups = {}
    for f in range(F):
        for k in range(3):
            a, b = int(tri[f, k]), int(tri[f, (k + 1) % 3])
            key = (a, b) if a < b else (b, a)
            groups.setdefault(key, []).append(f)
    adj = [[] for _ in range(F)]
    for fs in groups.values():
        if len(fs) > 1:
            for i in range(len(fs)):
                for j in range(i + 1, len(fs)):
                    adj[fs[i]].append(fs[j])
                    adj[fs[j]].append(fs[i])
    return [np.array(a, np.int32) for a in adj]


def curvature(f2f, normals):
    F = len(normals)
    s = np.zeros(F)
    c = np.zeros(F)
    for k in range(3):
        nb = f2f[:, k]
        ok = nb >= 0
        d = 1.0 - (normals * normals[np.maximum(nb, 0)]).sum(1)
        s[ok] += d[ok]
        c[ok] += 1
    cv = s / np.maximum(c, 1)
    cv /= max(np.percentile(cv, 90), 1e-9)
    return np.clip(cv, 0, 2)


# --------------------------------------------------------------------------- segmentation
def farthest_seeds(cent, k):
    seeds = [int(np.argmax(np.linalg.norm(cent - cent.mean(0), axis=1)))]
    d = np.linalg.norm(cent - cent[seeds[0]], axis=1)
    for _ in range(k - 1):
        s = int(np.argmax(d))
        seeds.append(s)
        d = np.minimum(d, np.linalg.norm(cent - cent[s], axis=1))
    return seeds


def grow(adj, seeds, cost_fn, k):
    F = len(adj)
    chart = np.full(F, -1, np.int32)
    heap = []
    for i, s in enumerate(seeds):
        heapq.heappush(heap, (0.0, int(s), i))
    while heap:
        d, f, c = heapq.heappop(heap)
        if chart[f] >= 0:
            continue
        chart[f] = c
        for g in adj[f]:
            if chart[g] < 0:
                heapq.heappush(heap, (d + cost_fn(f, g, c), int(g), c))
    return chart


def segment_spatial(adj, cent, k=5):
    km = KMeans(n_clusters=k, n_init=5, random_state=0).fit(cent)
    seeds = []
    for c in km.cluster_centers_:
        s = int(np.argmin(np.linalg.norm(cent - c, axis=1)))
        if s not in seeds:
            seeds.append(s)
    while len(seeds) < k:
        s = int(np.argmax(np.min([np.linalg.norm(cent - cent[q], axis=1) for q in seeds], axis=0)))
        if s not in seeds:
            seeds.append(s)
    return grow(adj, seeds, lambda f, g, c: 1.0, k), seeds


def segment_views(adj, normals, cent, k=5):
    km = KMeans(n_clusters=k, n_init=5, random_state=0).fit(normals)
    views = km.cluster_centers_
    views /= np.maximum(np.linalg.norm(views, axis=1, keepdims=True), 1e-9)
    seeds = []
    for v in views:
        order = np.argsort(-(normals @ v))
        for s in order:
            if int(s) not in seeds:
                seeds.append(int(s))
                break
    def cost(f, g, c):
        d = float(normals[f] @ views[c])
        return 1.0 + 2.0 * max(0.0, 1.0 - d) + (30.0 if d < 0 else 0.0)
    return grow(adj, seeds, cost, k), seeds, views


def segment_features(adj, cent, normals, curv, k=5):
    P = (cent - cent.mean(0)) / max(np.ptp(cent, axis=0).max(), 1e-9)
    feat = np.concatenate([normals * 2.0, curv[:, None] * 2.0, P], axis=1)
    feat = (feat - feat.mean(0)) / np.maximum(feat.std(0), 1e-9)
    km = KMeans(n_clusters=k, n_init=5, random_state=0).fit(feat)
    centers = km.cluster_centers_
    d = np.linalg.norm(feat[:, None, :] - centers[None, :, :], axis=2)  # (F,k)
    seeds = []
    for c in range(k):
        order = np.argsort(d[:, c])
        for s in order:
            if int(s) not in seeds:
                seeds.append(int(s))
                break
    def cost(f, g, c):
        return 1.0 + 2.0 * float(d[f, c])
    return grow(adj, seeds, cost, k), seeds


# --------------------------------------------------------------------------- charts
def project_uv(pos, tri, fs, view=None):
    vids = np.unique(tri[fs])
    P = pos[vids].astype(np.float64)
    mu = P.mean(0)
    if view is None:
        C = (P - mu).T @ (P - mu)
        w, V = np.linalg.eigh(C)
        e1, e2 = V[:, -1], V[:, -2]
    else:
        v = np.asarray(view, np.float64)
        v /= max(np.linalg.norm(v), 1e-12)
        up = np.array([0.0, 1.0, 0.0]) if abs(v[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        e1 = np.cross(v, up)
        e1 /= max(np.linalg.norm(e1), 1e-12)
        e2 = np.cross(v, e1)
    # orientation: align the 2D basis with the chart's mean 3D normal
    n3 = np.cross(pos[tri[fs, 1]] - pos[tri[fs, 0]],
                  pos[tri[fs, 2]] - pos[tri[fs, 0]]).sum(0)
    if np.dot(n3, np.cross(e1, e2)) < 0:
        e2 = -e2
    xy = np.stack([(P - mu) @ e1, (P - mu) @ e2], 1)
    ltri = np.searchsorted(vids, tri[fs])
    uv_face = xy[ltri]
    a3 = float(face_areas(pos, tri[fs]).sum())
    uva = float(np.abs(signed_area(uv_face)).sum())
    xy = xy * np.sqrt(a3 / max(uva, 1e-12))
    xy -= xy.min(0)
    w = max(float(xy[:, 0].max()), 1e-9)
    h = max(float(xy[:, 1].max()), 1e-9)
    return dict(faces=fs, vids=vids, ltri=ltri, uv=xy, w=w, h=h,
                area3d=a3, kind="projection", flips=0)


def conformal_uv(pos, tri, fs):
    vids = np.unique(tri[fs])
    ltri = np.searchsorted(vids, tri[fs])
    lp = pos[vids]
    init = tutte_init(lp, ltri)
    uv, flips = arap_flatten(lp, ltri, init=init, iters=12)
    if flips > 0 or not np.isfinite(uv).all():
        ch = project_uv(pos, tri, fs)
        ch["kind"] = "projection-fallback"
        ch["flips"] = int(flips)
        return ch
    uv = uv - uv.min(0)
    w = max(float(uv[:, 0].max()), 1e-9)
    h = max(float(uv[:, 1].max()), 1e-9)
    ch = dict(faces=fs, vids=vids, ltri=ltri, uv=uv, w=w, h=h,
              area3d=float(face_areas(pos, tri[fs]).sum()),
              kind="arap", flips=0)
    return ch


def blender_unwrap(pos, tri, chart, method):
    inp = ROOT / "work" / f"{method}_charts.npz"
    out = ROOT / "work" / f"{method}_uv.npz"
    if not out.exists():
        np.savez_compressed(inp, pos=pos, tri=tri, chart=chart)
        subprocess.run([BLENDER, "-b", "--python",
                        str(ROOT / "traditional/blender_charts.py"), "--",
                        str(inp), str(out)], check=True)
    uvd = np.load(out)["uv"]
    charts = []
    for c in range(int(chart.max()) + 1):
        fs = np.nonzero(chart == c)[0]
        if len(fs) < 8:
            continue
        uvf = uvd[fs]
        if not np.isfinite(uvf).all() or np.abs(signed_area(uvf)).sum() < 1e-12:
            charts.append(project_uv(pos, tri, fs))
            continue
        if signed_area(uvf).sum() < 0:
            uvf = uvf.copy()
            uvf[..., 1] = -uvf[..., 1]
        a3 = float(face_areas(pos, tri[fs]).sum())
        uva = float(np.abs(signed_area(uvf)).sum())
        uvf = uvf * np.sqrt(a3 / max(uva, 1e-12))
        mn = uvf.reshape(-1, 2).min(0)
        uvf = uvf - mn
        w = float(uvf[..., 0].max())
        h = float(uvf[..., 1].max())
        charts.append(dict(faces=fs, uv_face=uvf, w=max(w, 1e-9), h=max(h, 1e-9),
                           area3d=a3, kind="blender",
                           flips=int((signed_area(uvf) < 0).sum())))
    return charts


# --------------------------------------------------------------------------- pack
def pack(charts, W=ATLAS, H=ATLAS, pad=PAD, fill=0.64):
    sum_bb = sum(c["w"] * c["h"] for c in charts)
    s = np.sqrt((W - 2 * pad) * (H - 2 * pad) * fill / max(sum_bb, 1e-12))
    for _ in range(50):
        items = []
        for c in charts:
            pw = max(1.0, c["w"] * s)
            ph = max(1.0, c["h"] * s)
            items.append((pw, ph))
        order = np.argsort([-b for a, b in items])
        x, y, shelf = pad, pad, 0.0
        rects = [None] * len(charts)
        ok = True
        for i in order:
            pw, ph = items[i]
            if x + pw > W - pad:
                x = pad
                y += shelf + pad
                shelf = 0.0
            if y + ph > H - pad:
                ok = False
                break
            rects[i] = (x, y, pw, ph)
            x += pw + pad
            shelf = max(shelf, ph)
        if ok:
            for c, r in zip(charts, rects):
                c["rect"] = r
            return s, True
        s *= 0.88
    return s, False


# --------------------------------------------------------------------------- bake
def bake_atlas(charts, tri, col, W=ATLAS, H=ATLAS):
    uv = np.zeros((len(tri), 3, 2), np.float32)
    for c in charts:
        x0, y0, pw, ph = c["rect"]
        local = c["uv_face"] if "uv_face" in c else c["uv"][c["ltri"]]
        u = (x0 + local[..., 0] / c["w"] * pw) / W
        v = (y0 + local[..., 1] / c["h"] * ph) / H
        uv[c["faces"], :, 0] = u
        uv[c["faces"], :, 1] = v

    # supersample the bake, then downsample. Thin/degenerate UV triangles otherwise
    # leave black pinholes that read as speckles on the model.
    import cv2
    from scipy.ndimage import distance_transform_edt
    SS = 2
    rgba = bake_rgba(uv.reshape(-1, 2), col[tri].reshape(-1, 3), W * SS, H * SS)
    rgb = cv2.resize(rgba[..., :3], (W, H), interpolation=cv2.INTER_AREA)
    alpha = cv2.resize(rgba[..., 3], (W, H), interpolation=cv2.INTER_AREA)
    img = rgb.copy()
    mask = alpha > 16

    # inpaint uncovered texels inside each chart rectangle from the nearest covered texel
    for c in charts:
        x0, y0, pw, ph = c["rect"]
        xa = max(0, int(np.floor(x0)))
        ya = max(0, int(np.floor(y0)))
        xb = min(W, int(np.ceil(x0 + pw)) + 1)
        yb = min(H, int(np.ceil(y0 + ph)) + 1)
        sm = mask[ya:yb, xa:xb]
        if sm.any() and (~sm).any():
            holes = ~sm
            inds = distance_transform_edt(holes, return_distances=False, return_indices=True)
            si = img[ya:yb, xa:xb]
            si[holes] = si[inds[0][holes], inds[1][holes]]
            img[ya:yb, xa:xb] = si
            mask[ya:yb, xa:xb] = True

    # remove small dark overdraw pinholes from UV overlaps inside charts
    med = cv2.medianBlur(img, 5)
    img[mask] = med[mask]

    # a little padding bleed for bilinear filtering
    for _ in range(4):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(img, (dy, dx), axis=(0, 1))
            sm = np.roll(mask, (dy, dx), axis=(0, 1))
            fill = (~mask) & sm
            img[fill] = sh[fill]
            mask |= fill
    return uv, img


# --------------------------------------------------------------------------- eval
def signed_area(a):
    return 0.5 * ((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) -
                  (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1]))


def uv_islands(out_tri, uv_vertex):
    F = len(out_tri)
    parent = np.arange(F)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    edge = {}
    for f in range(F):
        for k in range(3):
            a, b = int(out_tri[f, k]), int(out_tri[f, (k + 1) % 3])
            key = (min(a, b), max(a, b))
            edge.setdefault(key, []).append(f)
    for fs in edge.values():
        if len(fs) == 2:
            f, g = fs
            uva = {int(out_tri[f, k]): uv_vertex[int(out_tri[f, k])] for k in range(3)}
            uvb = {int(out_tri[g, k]): uv_vertex[int(out_tri[g, k])] for k in range(3)}
            common = set(uva) & set(uvb)
            if common and all(np.linalg.norm(uva[v] - uvb[v]) < 1e-6 for v in common):
                union(f, g)
    return len({find(f) for f in range(F)})


def sample_bilinear(img, u, v):
    H, W = img.shape[:2]
    x = np.clip(u, 0, 1) * W - 0.5
    y = np.clip(v, 0, 1) * H - 0.5
    x0 = np.clip(np.floor(x).astype(np.int64), 0, W - 1)
    y0 = np.clip(np.floor(y).astype(np.int64), 0, H - 1)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    x1 = np.clip(x0 + 1, 0, W - 1)
    y1 = np.clip(y0 + 1, 0, H - 1)
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy) +
            img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)


# --------------------------------------------------------------------------- method
def run(method, k=5, suffix=""):
    t0 = time.time()
    print(f"=== {method} · k={k} ===")
    pos, tri, col = build_proxy()
    topo = build_topo(tri, len(pos))
    f2f = topo.f2f
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    nrm, area = normals_areas(cent, pos, tri)
    curv = curvature(f2f, nrm)

    if method == "partkit":
        chart, seeds = segment_spatial(adj, cent, k)
        charts = blender_unwrap(pos, tri, chart, f"partkit_k{k}")
    elif method == "fiveview":
        chart, seeds, views = segment_views(adj, nrm, cent, k)
        charts = []
        for c in range(k):
            fs = np.nonzero(chart == c)[0]
            if len(fs) < 8:
                continue
            charts.append(project_uv(pos, tri, fs, view=views[c]))
    elif method == "conformal":
        chart, seeds = segment_features(adj, cent, nrm, curv, k)
        charts = blender_unwrap(pos, tri, chart, f"conformal_k{k}")
    else:
        raise ValueError(method)

    print("charts", len(charts), [c["kind"] for c in charts],
          "faces", [len(c["faces"]) for c in charts])
    s, ok = pack(charts)
    if not ok:
        raise RuntimeError("packing failed")
    for c in charts:
        x0, y0, pw, ph = c["rect"]
        c["rect"] = (x0, y0, pw, ph)
    print("packed, scale", round(float(s), 3), "used",
          round(sum((c["rect"][2] + PAD) * (c["rect"][3] + PAD) for c in charts) / (ATLAS * ATLAS) * 100, 1), "%")

    uv, img = bake_atlas(charts, tri, col)
    png = OUT / f"{method}{suffix}_atlas.png"
    from PIL import Image
    Image.fromarray(img).save(png, optimize=True)

    # face -> chart
    face_chart = np.full(len(tri), -1, np.int32)
    for i, c in enumerate(charts):
        face_chart[c["faces"]] = i
    assert (face_chart >= 0).all()

    # output mesh, duplicate vertices per chart and per UV seam
    vid = tri.reshape(-1).astype(np.int64)
    cid = np.repeat(face_chart, 3).astype(np.int64)
    uvv = uv.reshape(-1, 2)
    qu = np.round(uvv[:, 0] * 1e6).astype(np.int64)
    qv = np.round(uvv[:, 1] * 1e6).astype(np.int64)
    rows = np.stack([vid, cid, qu, qv], 1)
    uniq, first, inv = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    out_pos = pos[vid[first]]
    out_uv = uvv[first]
    out_tri = inv.reshape(-1, 3).astype(np.uint32)
    glb = OUT / f"{method}{suffix}.glb"
    write_glb(glb, out_pos, out_uv, out_tri, png.read_bytes(), name=method)

    # appearance
    img_lin = srgb_to_linear(img.astype(np.float32) / 255.0)
    face_uv = uv.mean(1)
    face_col = col[tri].mean(1)
    got = linear_rgb_to_oklab(sample_bilinear(img_lin, face_uv[:, 0], face_uv[:, 1]))
    de = oklab_delta_e(linear_rgb_to_oklab(face_col), got)
    mse = np.mean((sample_bilinear(img_lin, face_uv[:, 0], face_uv[:, 1]) - face_col) ** 2)
    psnr = float(10 * np.log10(1.0 / max(mse, 1e-12)))

    # geometry
    uv_area = np.abs(signed_area(uv)) * ATLAS * ATLAS
    ratio = uv_area / np.maximum(area, 1e-12)
    ratio_n = ratio / max(np.median(ratio), 1e-12)
    flips = int((signed_area(uv) < 0).sum())

    def stats(a):
        return dict(mean=float(a.mean()), p5=float(np.percentile(a, 5)),
                    p95=float(np.percentile(a, 95)))

    rep = dict(
        method=method, k=k, proxy_faces=int(len(tri)), atlas=ATLAS,
        charts=len(charts), kinds=[c["kind"] for c in charts],
        chart_faces=[int(len(c["faces"])) for c in charts],
        chart_area3d=[float(c["area3d"]) for c in charts],
        uvl_flips=flips, uv_islands=int(uv_islands(out_tri, out_uv)),
        dE=stats(de), psnr=psnr,
        area_ratio=stats(ratio_n),
        atlas_kb=int(png.stat().st_size / 1024),
        glb_mb=round(glb.stat().st_size / 1e6, 1),
        seconds=round(time.time() - t0, 1),
    )
    with open(OUT / f"{method}{suffix}_report.json", "w") as f:
        json.dump(rep, f, indent=2)
    print(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["partkit", "fiveview", "conformal"])
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--suffix", type=str, default="")
    a = ap.parse_args()
    run(a.method, k=a.k, suffix=a.suffix)
