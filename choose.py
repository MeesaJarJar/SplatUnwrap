"""Pick a shippable asset from dist/ by asset, budget and goal.

    python choose.py --list
    python choose.py --asset hippogriff --budget 150k --goal colour
    python choose.py --asset cabinet --budget 10k --copy selected.glb
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
MANIFEST = json.loads((DIST / "manifest.json").read_text())


def pick(asset, budget, goal=None):
    candidates = [m for m in MANIFEST.values()
                  if m["asset"] == asset and m["budget"] == budget]
    if not candidates:
        raise SystemExit(f"no asset for {asset} / {budget}")
    if goal:
        exact = [m for m in candidates if m["goal"] == goal]
        if exact:
            return exact[0]
    return candidates[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--asset", default=None)
    ap.add_argument("--budget", default=None, choices=["10k", "150k"])
    ap.add_argument("--goal", default=None, choices=["colour", "maxcolour", "compact", "packed", "sixchart", "clean", "readable", "game", "vertex", "vertex16"])
    ap.add_argument("--copy", default=None)
    a = ap.parse_args()

    if a.list or not a.asset:
        print(f"{'file':32} {'asset':12} {'budget':7} {'goal':9} {'dE':>8} {'PSNR':>7}")
        for name, m in sorted(MANIFEST.items()):
            de = f"{m['de']:8.5f}" if m.get("de") is not None else "     n/a"
            ps = f"{m['psnr']:7.2f}" if m.get("psnr") is not None else "    n/a"
            print(f"{name:32} {m['asset']:12} {m['budget']:7} {m['goal']:9} "
                  f"{de} {ps}")
        return

    m = pick(a.asset, a.budget, a.goal)
    path = DIST / m["file"]
    print(f"{path}")
    de = f"{m['de']:.5f}" if m.get("de") is not None else "n/a"
    ps = f"{m['psnr']:.2f} dB" if m.get("psnr") is not None else "n/a"
    print(f"  {m['method']} | dE {de} | {ps} | {m['mb']:.1f} MB")
    print(f"  {m['note']}")
    if a.copy:
        shutil.copy2(path, a.copy)
        print("copied to", a.copy)


if __name__ == "__main__":
    main()
