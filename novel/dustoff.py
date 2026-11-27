"""DustOff: absorb tiny UV islands into their neighbouring charts.

The hippogriff portfolio is 94% clean chart and 6% 'dust' — 8,977 one-to-four
face UV islands in 7 connected clusters.  The centroid ΔE cannot see them; the
seam budget can.  This pass unfolds each dust cluster into the UV frame of the
large chart it touches, one shared edge at a time, preserving edge lengths.
The large chart's parameterisation is not re-solved.
"""
from __future__ import annotations

import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas, write_glb
from novel.core import finalize
from novel.seam_audit import edge_pairs, island_labels, load_face_uvs
from traditional.core import signed_area

GLB = ROOT / "out/case002/hippo_portfolio_150_4096.glb"
SRC = ROOT / "work/hippo_150000.npz"
OUT = ROOT / "out/case002"
DUST_MAX = 16


def corner(tri, f, v):
    return int(np.where(tri[f] == v)[0][0])


def place_candidates(A_uv, B_uv, C_uv, A3, B3, C3, scale):
    """Place the third vertex of an adjacent triangle in UV, both sides.

    ``scale`` is the target chart's median UV-per-3D edge length.  Using the
    seed edge's own ratio is unsafe: a boundary edge can be nearly degenerate
    and would collapse the whole patch to a point.
    """
    d = B_uv - A_uv
    L = float(np.linalg.norm(d))
    d3 = B3 - A3
    L3 = float(np.linalg.norm(d3))
    if L < 1e-12 or L3 < 1e-12:
        return None
    x3 = float(np.dot(C3 - A3, d3) / L3)
    h3 = float(np.sqrt(max(np.dot(C3 - A3, C3 - A3) - x3 * x3, 0.0)))
    u = d / L
    perp = np.array([-u[1], u[0]])
    side = float(d[0] * (C_uv - A_uv)[1] - d[1] * (C_uv - A_uv)[0])
    sgn = 1.0 if side >= 0 else -1.0
    P_opp = A_uv + scale * (x3 * u - sgn * h3 * perp)
    P_same = A_uv + scale * (x3 * u + sgn * h3 * perp)
    return P_opp, P_same


def unfold_into(uvf, pos, tri, f, g, a, b, scale):
    """Unfold face g across shared edge (a,b) of already-placed face f."""
    A_uv = uvf[f, corner(tri, f, a)]
    B_uv = uvf[f, corner(tri, f, b)]
    cf = int(tri[f][(np.where((tri[f] != a) & (tri[f] != b))[0][0])])
    cg = int(tri[g][(np.where((tri[g] != a) & (tri[g] != b))[0][0])])
    C_uv = uvf[f, corner(tri, f, cf)]
    cand = place_candidates(A_uv, B_uv, C_uv, pos[a], pos[b], pos[cg], scale)
    if cand is None:
        return False
    P_opp, P_same = cand
    ka, kb, kc = corner(tri, g, a), corner(tri, g, b), corner(tri, g, cg)
    base = uvf[g].copy()
    sa_f = float(signed_area(uvf[f][None])[0])
    best = None
    for P in (P_opp, P_same):
        trial = base.copy()
        trial[ka], trial[kb], trial[kc] = A_uv, B_uv, P
        sa = float(signed_area(trial[None])[0])
        if abs(sa) < 1e-14:
            continue
        score = 0 if (sa > 0) == (sa_f > 0) else 1
        if best is None or score < best[0]:
            best = (score, P)
    if best is None:
        return False
    # prefer the candidate that preserves the neighbour's orientation
    uvf[g, ka], uvf[g, kb], uvf[g, kc] = A_uv, B_uv, best[1]
    return True


def main():
    t0 = time.time()
    uvf, pos, tri, col, atlas = load_face_uvs(GLB, SRC)
    lab, sizes = island_labels(uvf, tri)
    large = sizes > DUST_MAX
    dust = sizes[lab] <= DUST_MAX
    print(f"islands {len(sizes)}  dust {int((sizes <= DUST_MAX).sum())} "
          f"({int(dust.sum())} faces)")

    f1, f2, a, b = edge_pairs(tri)

    # dust clusters (islands connected through dust-dust edges)
    isl = np.unique(lab[dust])
    remap = np.full(len(sizes), -1, np.int64)
    remap[isl] = np.arange(len(isl))
    rows, cols = [], []
    for x, y in zip(remap[lab[f1]], remap[lab[f2]]):
        if x >= 0 and y >= 0 and x != y:
            rows.append(x); cols.append(y)
    A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)),
                   shape=(len(isl), len(isl)))
    ncl, cl = connected_components(A, directed=False)
    cl_of_island = np.full(len(sizes), -1, np.int64)
    cl_of_island[isl] = cl
    cl_of_face = cl_of_island[lab]

    # one target large chart per cluster: most shared edges
    votes = defaultdict(lambda: defaultdict(int))
    seeds = {}
    for x, y, va, vb in zip(f1, f2, a, b):
        if dust[x] and not dust[y]:
            c = int(cl_of_face[x]); t = int(lab[y])
            if c >= 0:
                votes[c][t] += 1
                seeds.setdefault((c, t), (int(x), int(y), int(va), int(vb)))
        elif dust[y] and not dust[x]:
            c = int(cl_of_face[y]); t = int(lab[x])
            if c >= 0:
                votes[c][t] += 1
                seeds.setdefault((c, t), (int(y), int(x), int(va), int(vb)))

    new_lab = lab.copy()
    folded = 0
    folded_set = set()

    def chart_scale(l):
        fs = np.nonzero(lab == l)[0]
        uv = uvf[fs]
        p3 = pos[tri[fs]]
        e_uv = np.linalg.norm(uv - uv[:, [1, 2, 0]], axis=2)
        e_3 = np.linalg.norm(p3 - p3[:, [1, 2, 0]], axis=2)
        r = e_uv / np.maximum(e_3, 1e-12)
        return float(np.median(r))
    for c in range(ncl):
        if not votes[c]:
            continue
        target, _ = max(votes[c].items(), key=lambda kv: kv[1])
        df, tf, va, vb = seeds[(c, target)]
        scale = chart_scale(target)
        ok = unfold_into(uvf, pos, tri, tf, df, va, vb, scale)
        if not ok:
            continue
        # BFS through the rest of the cluster
        done = {df}
        stack = [df]
        # adjacency inside the cluster
        cadj = defaultdict(list)
        for x, y, u, v in zip(f1, f2, a, b):
            if dust[x] and dust[y] and cl_of_face[x] == c:
                cadj[int(x)].append((int(y), int(u), int(v)))
                cadj[int(y)].append((int(x), int(u), int(v)))
        while stack:
            f = stack.pop()
            for g, u, v in cadj[f]:
                if g in done:
                    continue
                if unfold_into(uvf, pos, tri, f, g, u, v, scale):
                    done.add(g)
                    stack.append(g)
        members = np.nonzero(cl_of_face == c)[0]
        # any dust face reached by the unfold becomes part of the target chart;
        # unreached faces stay their own charts rather than being dragged across
        new_lab[list(done)] = target
        folded += len(done)
        folded_set.update(done)
        print(f"  cluster {c}: {len(done)}/{len(members)} faces -> chart {target}")

    # rebuild charts from the merged labels
    charts = []
    for l in np.unique(new_lab):
        fs = np.nonzero(new_lab == l)[0]
        uv = uvf[fs]
        mn = uv.reshape(-1, 2).min(0)
        mx = uv.reshape(-1, 2).max(0)
        uv_face = uv - mn
        w = max(float(mx[0] - mn[0]), 1e-6)
        h = max(float(mx[1] - mn[1]), 1e-6)
        charts.append(dict(faces=fs, uv_face=uv_face, w=w, h=h,
                           area3d=float(face_areas(pos, tri[fs]).sum()),
                           kind="dustoff",
                           flips=int((signed_area(uv_face) < 0).sum())))
    print(f"charts after merge {len(charts)}  folded faces {folded}")
    np.savez_compressed(OUT / "hippo_dustoff_labels.npz", lab=lab, new_lab=new_lab,
                        dust=dust, folded=np.isin(np.arange(len(tri)),
                                                  np.fromiter(folded_set, np.int64)))
    print("elapsed", round(time.time() - t0, 1))
    rep = finalize("hippo_dustoff_150_4096", pos, tri, col, charts,
                   dict(method="dustoff", source="hippo_portfolio_150_4096",
                        folded_faces=int(folded), clusters=int(ncl)),
                   atlas=atlas, out_dir=OUT)
    print("elapsed total", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    main()
