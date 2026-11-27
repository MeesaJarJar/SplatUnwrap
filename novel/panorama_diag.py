"""How star-shaped are the assets from an interior centre? Ray-cast diagnostic."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(r"D:\repos\Novel")


def visible_fraction(pos, tri, center, n=5000, seed=0):
    m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
    rng = np.random.default_rng(seed)
    faces = rng.choice(len(tri), min(n, len(tri)), replace=False)
    targets = pos[tri[faces]].mean(1)
    d = targets - center
    dist = np.linalg.norm(d, axis=1)
    ok = dist > 1e-9
    faces, targets, d, dist = faces[ok], targets[ok], d[ok], dist[ok]
    d = d / dist[:, None]
    loc, ir, it = m.ray.intersects_location(
        ray_origins=np.tile(center, (len(faces), 1)), ray_directions=d,
        multiple_hits=True)
    if len(ir) == 0:
        return 0.0, 0.0
    dd = np.linalg.norm(loc - center, axis=1)
    order = np.lexsort((dd, ir))
    ir, it = ir[order], it[order]
    first = {}
    for r, t in zip(ir, it):
        first.setdefault(int(r), int(t))
    hits = np.array([first.get(i, -1) for i in range(len(faces))])
    vis = hits == faces
    # first hit distance close to the target distance (adjacent-face tolerance)
    return float(vis.mean()), float((hits >= 0).mean())


def main():
    d = np.load(ROOT / "work/hippo_150000.npz")
    pos, tri = d["pos"], d["tri"]
    m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
    c = m.centroid
    print("hippo watertight", m.is_watertight, "centroid", np.round(c, 3))
    f, h = visible_fraction(pos, tri, c)
    print(f"hippo single centre: first-hit=target {100*f:.1f}%  any hit {100*h:.1f}%")

    r = np.load(ROOT / "out/case004/reeb_data.npz")
    flab = r["flab"]
    print("per Reeb part:")
    for l in np.unique(flab):
        fs = np.nonzero(flab == l)[0]
        if len(fs) < 200:
            continue
        cc = pos[np.unique(tri[fs])].mean(0)
        f, h = visible_fraction(pos, tri, cc, n=min(700, len(fs)))
        print(f"  part {int(l):2d} faces {len(fs):6d}  first-hit {100*f:5.1f}%  any {100*h:5.1f}%")

    d = np.load(ROOT / "work/c3_150000.npz")
    pos, tri = d["pos"], d["tri"]
    m = trimesh.Trimesh(vertices=pos, faces=tri, process=False)
    c = m.centroid
    f, h = visible_fraction(pos, tri, c)
    print(f"cabinet single centre: first-hit=target {100*f:.1f}%  any hit {100*h:.1f}%")


if __name__ == "__main__":
    main()
