"""Export the vertex-colour controls at 8/16-bit RGB and 8-bit RGBA."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.vcol_glb import face_wedge, write_vcol_glb

OUT = ROOT / "out/case009/vcol"
OUT.mkdir(parents=True, exist_ok=True)

CASES = [
    ("hippo10", ROOT / "work/hippo_10000.npz"),
    ("hippo150", ROOT / "work/hippo_150000.npz"),
    ("cabinet10", ROOT / "work/cabinet_10000.npz"),
    ("cabinet150", ROOT / "work/c3_150000.npz"),
]


def main():
    rows = []
    for tag, src in CASES:
        d = np.load(src)
        pos, tri, col = d["pos"], d["tri"], d["col"]
        for bits in (8, 16):
            p = OUT / f"{tag}_vcol{bits}.glb"
            write_vcol_glb(p, pos, tri, col, bits=bits, name=f"{tag}_vcol{bits}")
            rows.append((p.name, p.stat().st_size))
        if tag.startswith("cabinet"):
            wp, wt, wc = face_wedge(pos, tri, col)
            p = OUT / f"{tag}_wedge8.glb"
            write_vcol_glb(p, wp, wt, wc, bits=8, name=f"{tag}_wedge8")
            rows.append((p.name, p.stat().st_size))
    for name, size in rows:
        print(f"{name:28} {size/1e6:6.2f} MB")


if __name__ == "__main__":
    main()
