"""10k hippogriff conformal reference, used as the hybrid's occluded backfill."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import finalize
from novel.repair import repair
from novel.repair_matrix import labels_for

OUT = ROOT / "out/case005"
OUT.mkdir(parents=True, exist_ok=True)


def main(atlas=2048):
    d = np.load(ROOT / "work/hippo_10000.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    lab = labels_for("conformal", pos, tri)
    print("labels", np.bincount(lab).tolist())
    charts = repair(pos, tri, lab, "hippo10_conformal", rounds=4, thr=0.004)
    print("charts", len(charts))
    return finalize(f"hippo10_conformal_{atlas}", pos, tri, col, charts,
                    dict(method="conformal", target=10_000),
                    atlas=atlas, out_dir=OUT)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas", type=int, default=2048)
    a = ap.parse_args()
    main(a.atlas)
