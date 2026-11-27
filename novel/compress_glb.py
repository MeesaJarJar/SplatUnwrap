"""Re-export a GLB with a JPEG atlas instead of PNG."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import write_glb

GLB = ROOT / "out/case004/hippo_hybrid_maxrects_4096.glb"
JPG = ROOT / "out/case006/atlas_jpeg90.jpg"
OUT = ROOT / "out/case006/hippo_150k_colour_jpeg.glb"


def main():
    m = trimesh.load(GLB, process=False)
    if hasattr(m, "geometry"):
        m = list(m.geometry.values())[0]
    uv = np.asarray(m.visual.uv, np.float64).copy()
    uv[:, 1] = 1.0 - uv[:, 1]  # trimesh flips V on import
    write_glb(OUT, np.asarray(m.vertices, np.float64), uv,
              np.asarray(m.faces, np.uint32), JPG.read_bytes(),
              name="hippo_150k_colour_jpeg", image_mime="image/jpeg")
    print("wrote", OUT, round(OUT.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
