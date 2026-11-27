"""MaxRects atlas packing with optional 90-degree rotation.

The shelf packer leaves 60-75% of each chart's bounding box empty.  MaxRects
tracks the free rectangles after every placement and tries both orientations,
so the same charts can be scaled up for a denser atlas.
"""
from __future__ import annotations

import numpy as np


def _prune(rects):
    out = []
    for i, a in enumerate(rects):
        contained = False
        for j, b in enumerate(rects):
            if i == j:
                continue
            if (b[0] <= a[0] + 1e-9 and b[1] <= a[1] + 1e-9 and
                    b[0] + b[2] >= a[0] + a[2] - 1e-9 and
                    b[1] + b[3] >= a[1] + a[3] - 1e-9):
                if a != b or i > j:
                    contained = True
                    break
        if not contained:
            out.append(a)
    return out


def _attempt(charts, W, H, pad, scale, rotate):
    free = [(pad, pad, W - 2 * pad, H - 2 * pad)]
    order = sorted(range(len(charts)),
                   key=lambda i: -max(charts[i]["w"], charts[i]["h"]))
    placements = {}
    for idx in order:
        c = charts[idx]
        w = max(1.0, c["w"] * scale)
        h = max(1.0, c["h"] * scale)
        best = None
        for fi, (fx, fy, fw, fh) in enumerate(free):
            for rot, (pw, ph) in enumerate([(w, h), (h, w)] if rotate else [(w, h)]):
                if pw <= fw + 1e-9 and ph <= fh + 1e-9:
                    score = (min(fw - pw, fh - ph), max(fw - pw, fh - ph), fi, rot)
                    if best is None or score < best[0]:
                        best = (score, fi, pw, ph, rot)
        if best is None:
            return None
        _, fi, pw, ph, rot = best
        fx, fy, fw, fh = free[fi]
        rect = (fx, fy, pw, ph)
        placements[idx] = (rect, rot)
        new = []
        for (x, y, ww, hh) in free:
            if (rect[0] >= x + ww - 1e-9 or rect[0] + pw <= x + 1e-9 or
                    rect[1] >= y + hh - 1e-9 or rect[1] + ph <= y + 1e-9):
                new.append((x, y, ww, hh))
                continue
            if rect[0] > x + 1e-9:
                new.append((x, y, rect[0] - x, hh))
            if rect[0] + pw < x + ww - 1e-9:
                new.append((rect[0] + pw, y, x + ww - (rect[0] + pw), hh))
            if rect[1] > y + 1e-9:
                new.append((x, y, ww, rect[1] - y))
            if rect[1] + ph < y + hh - 1e-9:
                new.append((x, rect[1] + ph, ww, y + hh - (rect[1] + ph)))
        free = _prune(new)
    return placements


def pack_maxrects(charts, W, H, pad, rotate=True):
    max_dim = max(max(c["w"], c["h"]) for c in charts)
    lo, hi = 1e-9, (W - 2 * pad) / max(max_dim, 1e-9) * 1.5
    best = None
    for _ in range(32):
        mid = 0.5 * (lo + hi)
        got = _attempt(charts, W, H, pad, mid, rotate)
        if got is not None:
            best = (mid, got)
            lo = mid
        else:
            hi = mid
    if best is None:
        return False
    scale, placements = best
    for i, c in enumerate(charts):
        rect, rot = placements[i]
        if rot:
            u = c["uv_face"]
            c["uv_face"] = np.stack([c["h"] - u[..., 1], u[..., 0]], -1)
            c["w"], c["h"] = c["h"], c["w"]
        c["rect"] = rect
    # report utilisation
    used = sum(r[0][2] * r[0][3] for r in placements.values())
    print(f"maxrects scale {scale:.2f}  rect coverage {used/(W*H)*100:.1f}%")
    return True
