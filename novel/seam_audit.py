"""Seam and island audit for a shipped GLB.

Measures the things the centroid ΔE does not: how much of the surface is seam,
how many UV islands there are, whether the seams sit on creases or colour
boundaries, and how much of the atlas the UVs actually use.

Usage:
    python novel/seam_audit.py out/case002/hippo_portfolio_150_4096.glb work/hippo_150000.npz
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import (face_areas, linear_rgb_to_oklab, oklab_delta_e)
from traditional.core import normals_areas, signed_area


def edge_pairs(tri):
    """Every shared 3D edge as (face1, face2, vertex_a, vertex_b).

    Assumes a manifold mesh (each edge has exactly two incident faces).
    """
    F = len(tri)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], 0)
    e.sort(1)
    fid = np.tile(np.arange(F), 3)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    same = (e[1:, 0] == e[:-1, 0]) & (e[1:, 1] == e[:-1, 1])
    idx = np.nonzero(same)[0]
    return fid[idx], fid[idx + 1], e[idx, 0], e[idx, 1]


def load_face_uvs(glb, src_npz):
    """Return per-source-face-corner UVs from a GLB, in the atlas convention.

    The GLB splits vertices and flips V on export.  We map every GLB face to its
    source face by centroid, then match each GLB corner to the source corner by
    position, so face and corner order do not have to be trusted.
    """
    m = trimesh.load(glb, process=False)
    if hasattr(m, "geometry"):
        m = list(m.geometry.values())[0]
    gv = np.asarray(m.vertices, np.float64)
    gf = np.asarray(m.faces, np.int64)
    guv = np.asarray(m.visual.uv, np.float64)
    tex = getattr(getattr(m.visual, "material", None), "image", None)
    atlas = int(tex.size[0]) if tex is not None else 4096

    d = np.load(src_npz)
    pos = d["pos"].astype(np.float64)
    tri = d["tri"].astype(np.int64)
    col = d["col"].astype(np.float64) if "col" in d.files else None

    F = len(tri)
    if gf.shape[0] != F:
        raise ValueError(f"face count differs: glb {gf.shape[0]} vs source {F}")

    _, fmap = cKDTree(pos[tri].mean(1)).query(gv[gf].mean(1), k=1, workers=-1)
    gpos = gv[gf]
    spos = pos[tri[fmap]]
    k = ((gpos[:, :, None, :] - spos[:, None, :, :]) ** 2).sum(-1).argmin(2)
    if not np.all([len(set(row)) == 3 for row in k[:1000]]):
        raise RuntimeError("GLB corners did not map one-to-one onto source corners")

    uvf = np.zeros((F, 3, 2), np.float64)
    gu = guv[gf]
    for j in range(3):
        uvf[fmap, k[:, j]] = gu[:, j]
    uvf[..., 1] = 1.0 - uvf[..., 1]  # glTF export flips V
    return uvf, pos, tri, col, atlas


def island_labels(uvf, tri, tol=1e-6):
    """UV islands from shared edges whose endpoint UVs agree."""
    f1, f2, a, b = edge_pairs(tri)
    k1a = (tri[f1] == a[:, None]).argmax(1)
    k1b = (tri[f1] == b[:, None]).argmax(1)
    k2a = (tri[f2] == a[:, None]).argmax(1)
    k2b = (tri[f2] == b[:, None]).argmax(1)
    match = ((np.abs(uvf[f1, k1a] - uvf[f2, k2a]).max(1) < tol) &
             (np.abs(uvf[f1, k1b] - uvf[f2, k2b]).max(1) < tol))
    F = len(tri)
    A = coo_matrix((np.ones(int(match.sum()), np.int8),
                    (f1[match], f2[match])), shape=(F, F))
    n, lab = connected_components(A, directed=False)
    return lab, np.bincount(lab)


def audit(glb, src_npz, dust_max=16):
    uvf, pos, tri, col, atlas = load_face_uvs(glb, src_npz)
    lab, sizes = island_labels(uvf, tri)
    f1, f2, a, b = edge_pairs(tri)
    cross = lab[f1] != lab[f2]

    L = np.linalg.norm(pos[a] - pos[b], axis=1)
    de = oklab_delta_e(linear_rgb_to_oklab(col[a]), linear_rgb_to_oklab(col[b]))
    n, _ = normals_areas(pos[tri].mean(1), pos, tri)
    ang = np.degrees(np.arccos(np.clip((n[f1] * n[f2]).sum(1), -1, 1)))

    def wavg(x, m):
        w = L[m]
        return float((x[m] * w).sum() / max(w.sum(), 1e-12))

    uv_area = float(np.abs(signed_area(uvf)).sum())
    dust = sizes[lab] <= dust_max
    # dust clusters: connected components of the dust-island graph
    isl = np.unique(lab[dust])
    if len(isl):
        remap = np.full(len(sizes), -1, np.int64)
        remap[isl] = np.arange(len(isl))
        rows, cols = [], []
        for x, y in zip(remap[lab[f1]], remap[lab[f2]]):
            if x >= 0 and y >= 0 and x != y:
                rows.append(x); cols.append(y)
        A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)),
                       shape=(len(isl), len(isl)))
        ncl, _ = connected_components(A, directed=False)
    else:
        ncl = 0

    out = dict(
        glb=str(glb), atlas=atlas, faces=int(len(tri)), vertices=int(len(pos)),
        islands=int(len(sizes)), dust_islands=int((sizes <= dust_max).sum()),
        dust_faces=int(dust.sum()), dust_clusters=int(ncl),
        largest_islands=np.sort(sizes)[::-1][:8].tolist(),
        seam_edges=int(cross.sum()), seam_length_pct=float(100 * L[cross].sum() / L.sum()),
        boundary=dict(de=wavg(de, cross), angle=wavg(ang, cross),
                      de_p95=float(np.percentile(de[cross], 95))),
        interior=dict(de=wavg(de, ~cross), angle=wavg(ang, ~cross),
                      de_p95=float(np.percentile(de[~cross], 95))),
        atlas_uv_pct=float(100 * uv_area),
        atlas_px_used=float(uv_area * atlas * atlas),
        glb_mb=round(Path(glb).stat().st_size / 1e6, 2),
    )
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("src")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = audit(a.glb, a.src)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(f"{Path(a.glb).name}")
        print(f"  islands {r['islands']}  dust {r['dust_islands']} "
              f"({r['dust_faces']} faces, {r['dust_clusters']} clusters)")
        print(f"  seam   {r['seam_length_pct']:.2f}% of edge length")
        print(f"  colour dE  seam {r['boundary']['de']:.4f} vs interior "
              f"{r['interior']['de']:.4f}")
        print(f"  normal    seam {r['boundary']['angle']:.1f}° vs interior "
              f"{r['interior']['angle']:.1f}°")
        print(f"  atlas UV {r['atlas_uv_pct']:.1f}%  glb {r['glb_mb']} MB")
