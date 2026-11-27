"""Small, dependency-light ARAP mesh flattener used by the Novel lab methods."""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

import sys
sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import local_frames


def pca_uv(pos):
    pos = np.asarray(pos, np.float64)
    mu = pos.mean(0)
    X = pos - mu
    C = X.T @ X
    w, V = np.linalg.eigh(C)
    return np.stack([X @ V[:, -1], X @ V[:, -2]], 1)


def _signed_areas(uv, tri):
    p = uv[tri]
    return 0.5 * ((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) -
                  (p[:, 2, 0] - p[:, 0, 0]) * (p[:, 1, 1] - p[:, 0, 1]))


def tutte_init(pos, tri):
    """Injective Tutte embedding of a disk chart. Returns None if not a single-boundary disk."""
    import numpy as np
    import scipy.sparse as sp
    from scipy.sparse.linalg import spsolve
    import sys
    sys.path.insert(0, r"D:\repos\Novel")
    from common.mesh import build_topo, boundary_loops

    nv = len(pos)
    topo = build_topo(tri, nv)
    loops = boundary_loops(np.arange(len(tri)), tri, topo.f2f)
    if len(loops) != 1:
        return None
    loop = loops[0]
    p = pos[loop]
    seg = np.linalg.norm(p - np.roll(p, -1, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    if cum[-1] <= 1e-12:
        return None
    ang = 2 * np.pi * cum[:-1] / cum[-1]
    r = cum[-1] / (2 * np.pi)
    uv = np.zeros((nv, 2))
    uv[loop, 0] = r * np.cos(ang)
    uv[loop, 1] = r * np.sin(ang)

    i = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
    j = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
    e = np.unique(np.sort(np.stack([i, j], 1), axis=1), axis=0)
    i, j = e[:, 0], e[:, 1]
    L = sp.coo_matrix((np.concatenate([np.ones(len(i)), np.ones(len(i)),
                                       -np.ones(len(i)), -np.ones(len(i))]),
                       (np.concatenate([i, j, i, j]), np.concatenate([i, j, j, i]))),
                      shape=(nv, nv)).tocsr()

    mask = np.ones(nv, bool)
    mask[loop] = False
    if not mask.any():
        return None
    ii = np.nonzero(mask)[0]
    Lii = L[ii][:, ii]
    Lib = L[ii][:, loop]
    rhs = -(Lib @ uv[loop])
    try:
        sol = spsolve(Lii.tocsc(), rhs)
    except Exception:
        return None
    uv[ii] = np.asarray(sol).reshape(-1, 2)

    p2 = uv[tri]
    a = 0.5 * ((p2[:, 1, 0] - p2[:, 0, 0]) * (p2[:, 2, 1] - p2[:, 0, 1]) -
               (p2[:, 2, 0] - p2[:, 0, 0]) * (p2[:, 1, 1] - p2[:, 0, 1]))
    if not ((a > 0).all() or (a < 0).all()):
        return None
    return uv


def arap_flatten(pos, tri, init=None, iters=20, pin_weight=1e4):
    """Free-boundary ARAP flattening of a chart. Returns (uv, n_flips)."""
    pos = np.asarray(pos, np.float64)
    tri = np.asarray(tri, np.int64)
    V, F = len(pos), len(tri)
    if init is None:
        uv = pca_uv(pos)
    else:
        uv = np.asarray(init, np.float64).copy()

    xy = local_frames(pos, tri)  # (F,3,2)
    # directed edges (0,1), (1,2), (2,0)
    ei = tri[:, [0, 1, 2]]
    ej = tri[:, [1, 2, 0]]
    d = np.stack([xy[:, 0] - xy[:, 1], xy[:, 1] - xy[:, 2], xy[:, 2] - xy[:, 0]], 1)

    rows = np.concatenate([ei.ravel(), ej.ravel(), ei.ravel(), ej.ravel()])
    cols = np.concatenate([ei.ravel(), ej.ravel(), ej.ravel(), ei.ravel()])
    data = np.concatenate([np.ones(F * 3), np.ones(F * 3), -np.ones(F * 3), -np.ones(F * 3)])
    L = sp.coo_matrix((data, (rows, cols)), shape=(V, V)).tocsr()

    # pins: the two farthest-apart vertices in the initial layout
    i0 = int(np.argmax(np.linalg.norm(uv - uv.mean(0), axis=1)))
    i1 = int(np.argmax(np.linalg.norm(uv - uv[i0], axis=1)))
    pins = [i0, i1]
    pin_uv = uv[pins].copy()

    Lp = L.tolil()
    for p in pins:
        Lp[p, p] += pin_weight
    Lp = Lp.tocsr()

    flips = 0
    for it in range(iters):
        # local step: best rotation per triangle
        U = np.stack([uv[ei[:, k]] - uv[ej[:, k]] for k in range(3)], 1)  # (F,3,2)
        S = np.einsum("fkc,fkd->fcd", d, U)  # sum d_ij outer u_ij
        a = S[:, 0, 0] + S[:, 1, 1]
        b = S[:, 0, 1] - S[:, 1, 0]
        n = np.sqrt(a * a + b * b)
        n = np.maximum(n, 1e-12)
        ca, sa = a / n, b / n
        R = np.zeros((F, 2, 2))
        R[:, 0, 0] = ca
        R[:, 0, 1] = -sa
        R[:, 1, 0] = sa
        R[:, 1, 1] = ca

        Rd = np.einsum("fcd,fkd->fkc", R, d)  # (F,3,2)
        rhs = np.zeros((V, 2))
        for k in range(3):
            np.add.at(rhs, ei[:, k], Rd[:, k])
            np.add.at(rhs, ej[:, k], -Rd[:, k])
        for p, q in zip(pins, pin_uv):
            rhs[p] += pin_weight * q

        u_new = spsolve(Lp, rhs[:, 0])
        v_new = spsolve(Lp, rhs[:, 1])
        cand = np.stack([u_new, v_new], 1)

        # damp if any triangle flipped
        step = 1.0
        for _ in range(8):
            trial = uv + step * (cand - uv)
            if (_signed_areas(trial, tri) > 0).all():
                uv = trial
                break
            step *= 0.5
        else:
            uv = 0.5 * uv + 0.5 * cand
            step = 0.5

    flips = int((_signed_areas(uv, tri) <= 0).sum())
    return uv, flips
