"""Box unwrap of each per-part retopo: dominant-axis projection, up to six sides."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize
from traditional.core import project_uv

WORK = ROOT / "work"
OUT = ROOT / "out/case002"
AX = "XYZ"


def main():
    t0 = time.time()
    base = np.load(WORK / "c2_proxy.npz")
    rp, rc = base["pos"], base["col"]

    vs, fs = [], []
    off = 0
    for c in range(8):
        d = np.load(WORK / f"c2_order_p{c}.npz")
        vs.append(d["pos"])
        fs.append(d["tri"] + off)
        off += len(d["pos"])
    pos = np.concatenate(vs).astype(np.float32)
    tri = np.concatenate(fs).astype(np.int32)
    _, nn = cKDTree(rp).query(pos, k=1, workers=-1)
    col = rc[nn]
    print("merged", pos.shape, tri.shape)

    p = pos[tri]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    ax = np.argmax(np.abs(n), axis=1)
    sg = np.sign(n[np.arange(len(tri)), ax]).astype(np.int32)
    sg[sg == 0] = 1
    print("axis counts", np.bincount(ax, minlength=3).tolist())

    # per-part face ranges
    starts = np.cumsum([0] + [len(x) for x in fs])
    charts = []
    for c in range(8):
        lo, hi = starts[c], starts[c + 1]
        for a in range(3):
            for s in (1, -1):
                fs_sel = np.nonzero((ax[lo:hi] == a) & (sg[lo:hi] == s))[0] + lo
                if len(fs_sel) < 8:
                    continue
                view = np.zeros(3)
                view[a] = s
                ch = project_uv(pos, tri, fs_sel, view=view)
                ch["name"] = f"p{c}.{'+' if s > 0 else '-'}{AX[a]}"
                charts.append(ch)
    print("charts", len(charts), [c["name"] for c in charts])
    rep = finalize("boxparts150", pos, tri, col, charts,
                   dict(order="split -> retopo each -> box unwrap",
                        tris=int(len(tri))), out_dir=OUT)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    main()
