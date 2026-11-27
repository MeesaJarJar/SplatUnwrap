"""Render-guided atlas gutter fill.

The baked atlas is 57% black.  At render time, linear filtering and mipmaps pull
black into chart edges, which the centroid ΔE never sees.  Fill every uncovered
texel with its nearest covered colour and re-export the same mesh/UVs; the render
audit decides whether it helped.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from scipy.ndimage import distance_transform_edt

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import write_glb

GLB = ROOT / "out/case004/hippo_hybrid_c64_d05_150_4096.glb"
ATLAS = ROOT / "out/case004/hippo_hybrid_c64_d05_150_4096_atlas.png"
OUT_GLB = ROOT / "out/case004/hippo_hybrid_c64_filled.glb"
OUT_ATLAS = ROOT / "out/case004/hippo_hybrid_c64_filled_atlas.png"


def main():
    m = trimesh.load(GLB, process=False)
    if hasattr(m, "geometry"):
        m = list(m.geometry.values())[0]
    img = np.asarray(Image.open(ATLAS).convert("RGB"))
    mask = img.max(2) > 8
    print("covered texels", f"{100*mask.mean():.1f}%")
    _, inds = distance_transform_edt(~mask, return_indices=True)
    filled = img[inds[0], inds[1]]
    Image.fromarray(filled).save(OUT_ATLAS, optimize=True)
    uv = np.asarray(m.visual.uv, np.float64).copy()
    uv[:, 1] = 1.0 - uv[:, 1]  # trimesh's imported UVs are flipped vs the atlas
    write_glb(OUT_GLB, np.asarray(m.vertices, np.float64),
              uv, np.asarray(m.faces, np.uint32),
              OUT_ATLAS.read_bytes(), name="hippo_hybrid_c64_filled")
    print("wrote", OUT_GLB, OUT_GLB.stat().st_size // 1024, "KB",
          "atlas", OUT_ATLAS.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
