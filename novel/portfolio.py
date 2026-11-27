"""Portfolio: per-chart choice between paintball and the best geometric unwrap.

Both methods partition the same faces.  A paintball chart is kept only if its
measured mean ΔE beats the other method on exactly those faces; the rest of the
mesh is backfilled with the other method's charts.  One atlas, one mesh.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import (build_topo, face_areas, linear_rgb_to_oklab,
                         oklab_delta_e, srgb_to_linear)
from isochroma.pipeline import sample_bilinear
from novel.core import finalize
from novel.cross_asset import curvature_split
from novel.paintball import fib_cams, visibility
from novel.repair import repair
from novel.repair_matrix import labels_for
from traditional.core import (ATLAS, PAD, bake_atlas, blender_unwrap, face_adjacency,
                              grow, normals_areas, pack, signed_area)

OUT = ROOT / "out/case002"


def pb_charts(pos, tri, ncam=24, curv=6.0, tag=""):
    cams = fib_cams(ncam)
    vis = visibility(pos, tri, cams)
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    n, _ = normals_areas(cent, pos, tri)
    dots = n @ cams.T
    from novel.cross_asset import gauss_curv
    k = np.abs(gauss_curv(pos, tri))
    kf = np.abs(k[tri].mean(1))
    kf /= max(float(np.percentile(kf, 95)), 1e-9)
    seeds, used = [], set()
    for c in range(ncam):
        order = np.argsort(-np.where(vis[:, c], dots[:, c], -1e9))
        for s in order:
            if int(s) not in used:
                used.add(int(s))
                seeds.append(int(s))
                break

    def cost(f, g, c):
        dg = float(dots[g, c])
        pen = 8.0 if dg <= 0 else 0.0
        if not vis[g, c]:
            pen += 25.0
        return 1.0 + 3.0 * (1.0 - dg) + pen + curv * float(kf[g])

    lab = grow(adj, seeds, cost, ncam)
    return repair(pos, tri, lab, f"portfolio_pb{tag}_c{ncam}_k{int(curv)}", rounds=3, thr=0.004)


def bake_de(charts, tri, col, atlas=ATLAS):
    pack(charts, W=atlas, H=atlas, pad=PAD)
    uv, img = bake_atlas(charts, tri, col, W=atlas, H=atlas)
    lin = srgb_to_linear(img.astype(np.float32) / 255.0)
    fu = uv.mean(1)
    got = sample_bilinear(lin, fu[:, 0], fu[:, 1])
    de = oklab_delta_e(linear_rgb_to_oklab(col[tri].mean(1)), linear_rgb_to_oklab(got))
    return de, float(de.mean()), uv


def run(asset, target=150_000, atlas=4096):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    print("paintball charts...")
    A = pb_charts(pos, tri)
    print("A charts", len(A), f"{time.time()-t0:.1f}s")
    if asset == "cabinet":
        lab = curvature_split(pos, tri, k=12)
        B = blender_unwrap(pos, tri, lab, "portfolio_curv")
        bname = "curvature"
    else:
        lab = labels_for("conformal", pos, tri)
        B = repair(pos, tri, lab, "portfolio_conf", rounds=4, thr=0.004)
        bname = "conformal+repair"
    print("B charts", len(B), bname, f"{time.time()-t0:.1f}s")

    deA, mA, _ = bake_de(A, tri, col, atlas)
    deB, mB, _ = bake_de(B, tri, col, atlas)
    print(f"A {mA:.5f}  B {mB:.5f}")

    taken = np.zeros(len(tri), bool)
    keepA = []
    for c in A:
        fs = c["faces"]
        if deA[fs].mean() <= deB[fs].mean():
            keepA.append(c)
            taken[fs] = True

    # rebuild each backfill subset as its own chart instead of inheriting the
    # parent chart's UVs (which leaves holes where paintball took faces)
    labB = -np.ones(len(tri), np.int64)
    subs = []
    small = []
    nid = 0
    for c in B:
        m = ~taken[c["faces"]]
        fs = c["faces"][m]
        if len(fs) >= 8:
            labB[fs] = nid
            nid += 1
            subs.append(fs)
        elif len(fs):
            small.append((c, fs, m))
    B_new = blender_unwrap(pos, tri, labB, f"portfolio_rewrap_{asset}_{target}")
    if len(B_new) != len(subs):
        raise SystemExit(f"rewrap {len(B_new)} vs {len(subs)} subsets")
    keepB = list(B_new)
    for c, fs, m in small:
        uvf = c["uv_face"][m].copy()
        a3 = float(face_areas(pos, tri[fs]).sum())
        uva = float(np.abs(signed_area(uvf)).sum())
        uvf = uvf * np.sqrt(a3 / max(uva, 1e-12))
        uvf -= uvf.reshape(-1, 2).min(0)
        keepB.append(dict(faces=fs, uv_face=uvf, w=float(uvf[..., 0].max()),
                          h=float(uvf[..., 1].max()), area3d=a3,
                          kind="tiny", flips=int((signed_area(uvf) < 0).sum())))
    print(f"kept A {len(keepA)} / {len(A)}, rewrapped B {len(B_new)}, tiny {len(small)}")

    charts = keepA + keepB
    cov = np.zeros(len(tri), bool)
    for c in charts:
        cov[c["faces"]] = True
    print("coverage", int(cov.sum()), "/", len(tri))

    rep = finalize(f"{asset}_portfolio_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="portfolio", paintball=len(keepA), backfill=len(keepB),
                        b_method=bname, de_a=mA, de_b=mB),
                   atlas=atlas, out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas)
