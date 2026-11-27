"""Recompute distortion + overlap from a shipped GLB so the table is apples-to-apples."""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))
from novel.core import coverage_count


def measure(path):
    scene = trimesh.load(str(path), process=False)
    mesh = list(scene.geometry.values())[0] if hasattr(scene, "geometry") else scene
    v = np.asarray(mesh.vertices, np.float64)
    f = np.asarray(mesh.faces, np.int64)
    uv = np.asarray(mesh.visual.uv, np.float64)
    uvf = uv[f]
    a = 0.5 * ((uvf[:, 1, 0] - uvf[:, 0, 0]) * (uvf[:, 2, 1] - uvf[:, 0, 1]) -
               (uvf[:, 2, 0] - uvf[:, 0, 0]) * (uvf[:, 1, 1] - uvf[:, 0, 1]))
    p = v[f]
    a3 = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    r = np.abs(a) / np.maximum(a3, 1e-12)
    r = r / max(float(np.median(r)), 1e-12)
    dist = np.abs(r - 1.0)
    over, cov = coverage_count(uvf.reshape(-1, 2))
    return dict(verts=int(len(v)), tris=int(len(f)),
                area_p95=float(np.percentile(dist, 95)),
                area_over5=float((dist > 0.05).mean()),
                uv_overlap=over, uv_coverage=cov)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        r = measure(p)
        print(Path(p).name, json.dumps(r))
