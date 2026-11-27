"""Repack an existing GLB's UV islands with MaxRects and re-bake."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import face_areas
from novel.core import finalize
from novel.pack_maxrects import pack_maxrects
from novel.seam_audit import island_labels, load_face_uvs
from traditional.core import signed_area

GLB = ROOT / "out/case004/hippo_hybrid_c64_d05_150_4096.glb"
SRC = ROOT / "work/hippo_150000.npz"
OUT = ROOT / "out/case004"


def main(atlas=4096):
    uvf, pos, tri, col, _ = load_face_uvs(GLB, SRC)
    lab, sizes = island_labels(uvf, tri)
    print("islands", len(sizes))
    charts = []
    for l in np.unique(lab):
        fs = np.nonzero(lab == l)[0]
        uv = uvf[fs]
        if float(signed_area(uv).sum()) < 0:
            uv = uv.copy()
            uv[..., 1] = -uv[..., 1]
        mn = uv.reshape(-1, 2).min(0)
        uv = uv - mn
        charts.append(dict(faces=fs, uv_face=uv,
                           w=max(float(uv[..., 0].max()), 1e-6),
                           h=max(float(uv[..., 1].max()), 1e-6),
                           area3d=float(face_areas(pos, tri[fs]).sum()),
                           kind="maxrects",
                           flips=int((signed_area(uv) < 0).sum())))
    return finalize("hippo_hybrid_maxrects_4096", pos, tri, col, charts,
                    dict(method="maxrects", source=GLB.name, charts=len(charts)),
                    packer=pack_maxrects, atlas=atlas, out_dir=OUT)


if __name__ == "__main__":
    main()
