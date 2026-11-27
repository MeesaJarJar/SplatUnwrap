"""Human-readable atlas experiments.

anatomy : semantic part segmentation (head / neck / chest / torso / rump / tail,
          both wings, four legs), each part unwrapped with ABF, then packed into
          labelled rows like a character sheet.
rug     : the same parts, but each chart is placed where that part sits on the
          animal (z, y projection) and relaxed until the rectangles stop
          overlapping.  The atlas reads as a flattened hippogriff.

Both write a labelled preview (`*_atlas_labeled.png`) with chart names and borders.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.sparse.csgraph import dijkstra

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import (OUT, PatchRaster, bipartition, build_proxy, finalize,
                        path_from_pred, vertex_graph)
from common.mesh import face_areas
from traditional.core import (ATLAS, PAD, blender_unwrap, build_topo, face_adjacency,
                              grow, signed_area)

ROWS = [
    ["torso", "chest", "rump"],
    ["head", "neck", "tail"],
    ["wing.L", "wing.R"],
    ["foreleg.L", "foreleg.R", "hindleg.L", "hindleg.R"],
]
SYMBOL = {
    "torso": "#d9a05b", "chest": "#c98d4f", "rump": "#b97f45",
    "head": "#8fd0c8", "neck": "#79b8b0", "tail": "#63a099",
    "wing.L": "#9db7e8", "wing.R": "#7f9bd0",
    "foreleg.L": "#d89b9b", "foreleg.R": "#c48383",
    "hindleg.L": "#b76f6f", "hindleg.R": "#a35f5f",
}


def anatomy_seeds(pos, tri, cent):
    G = vertex_graph(pos, tri)
    z, y = pos[:, 2], pos[:, 1]
    nose, tail = int(np.argmax(z)), int(np.argmin(z))
    _, pred = dijkstra(G, directed=False, indices=nose, return_predecessors=True)
    spine = path_from_pred(pred, nose, tail)
    if spine is None:
        raise RuntimeError("no spine path")

    used = set()

    def face_at(v):
        d = np.linalg.norm(cent - pos[v], axis=1)
        for f in np.argsort(d):
            if int(f) not in used:
                used.add(int(f))
                return int(f)
        raise RuntimeError("out of faces")

    seeds, names = [], []
    for name, frac in (("head", 0.0), ("neck", 0.10), ("chest", 0.28),
                       ("torso", 0.50), ("rump", 0.74), ("tail", 1.0)):
        v = spine[min(len(spine) - 1, int(round(frac * (len(spine) - 1))))]
        names.append(name)
        seeds.append(face_at(v))

    ymin, ymax = float(y.min()), float(y.max())
    band = y < ymin + 0.12 * (ymax - ymin)
    mid = 0.5 * (float(z.min()) + float(z.max()))
    for sx, side in ((-1, "R"), (1, "L")):
        for fore in (True, False):
            m = band & (np.sign(pos[:, 0]) == sx) & \
                ((z > mid) if fore else (z < mid))
            idx = np.nonzero(m)[0]
            if not len(idx):
                continue
            v = int(idx[np.argmin(y[idx])])
            names.append(f"{'fore' if fore else 'hind'}leg.{side}")
            seeds.append(face_at(v))

    for sx, side in ((1, "L"), (-1, "R")):
        v = int(np.argmax(sx * pos[:, 0]))
        names.append(f"wing.{side}")
        seeds.append(face_at(v))
    return seeds, names


def cyl_chart(pos, tri, fs):
    """Unroll a body part around its principal axis: u = along, v = around.

    The angle is cut at the back of the part (one seam), and the chart is
    area-normalised so every part shares one texel density.
    """
    vids = np.unique(tri[fs])
    P = pos[vids].astype(np.float64)
    Q = P - P.mean(0)
    C = Q.T @ Q
    w, V = np.linalg.eigh(C)
    e1 = V[:, -1]
    up = np.array([0.0, 1.0, 0.0]) if abs(e1[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e2 = np.cross(e1, up)
    e2 /= max(np.linalg.norm(e2), 1e-12)
    e3 = np.cross(e1, e2)
    t = Q @ e1
    a = np.arctan2(Q @ e3, Q @ e2)
    r = np.linalg.norm(Q - np.outer(t, e1), axis=1)
    rmed = max(float(np.median(r)), 1e-9)
    uv = np.stack([t, a * rmed], 1)

    ltri = np.searchsorted(vids, tri[fs])
    uvf = uv[ltri]
    span = uvf[..., 1].max(1) - uvf[..., 1].min(1)
    wrap = span > np.pi * rmed
    for i in np.nonzero(wrap)[0]:
        v = uvf[i, :, 1]
        uvf[i, v < 0, 1] += 2.0 * np.pi * rmed

    a3 = float(face_areas(pos, tri[fs]).sum())
    uva = float(np.abs(signed_area(uvf)).sum())
    uvf = uvf * np.sqrt(a3 / max(uva, 1e-12))
    if signed_area(uvf).sum() < 0:
        uvf[..., 1] = -uvf[..., 1]
    uvf -= uvf.reshape(-1, 2).min(0)
    return dict(faces=fs, uv_face=uvf,
                w=float(uvf[..., 0].max()), h=float(uvf[..., 1].max()),
                area3d=a3, kind="cyl",
                flips=int((signed_area(uvf) < 0).sum()))


PAPER_ROWS = [
    ["torso.L", "torso.R", "chest.L", "chest.R", "rump.L", "rump.R"],
    ["head.L", "head.R", "neck.L", "neck.R", "tail.L", "tail.R"],
    ["wing.L", "wing.R"],
    ["foreleg.L", "foreleg.R", "hindleg.L", "hindleg.R"],
]


def paper_doll(pos, tri, labels, names, cent):
    charts = []
    for cid, n in enumerate(names):
        fs = np.nonzero(labels == cid)[0]
        if len(fs) < 8:
            continue
        for side, sgn in (("L", 1.0), ("R", -1.0)):
            sub = fs[cent[fs, 0] * sgn >= 0]
            if len(sub) < 8:
                continue
            name = f"{n}.{side}" if not n.endswith((".L", ".R")) else n
            if name in (c.get("name") for c in charts):
                continue
            from traditional.core import project_uv
            ch = project_uv(pos, tri, sub, view=np.array([sgn, 0.0, 0.0]))
            ch["name"] = name
            ch["target3"] = cent[sub].mean(0)
            charts.append(ch)
    return charts


ROWS2 = [
    ["torso.L", "torso.R", "chest", "rump"],
    ["head", "neck", "tail"],
    ["wing.L", "wing.R"],
    ["foreleg.L", "foreleg.R", "hindleg.L", "hindleg.R"],
]


CYCLE = ["torso", "chest", "rump", "head", "neck", "tail", "wing",
         "foreleg", "hindleg"]


def rows_from_names(names):
    groups = {k: [] for k in CYCLE}
    for n in sorted(names):
        for k in CYCLE:
            if n.startswith(k):
                groups[k].append(n)
                break

    def chunk(seq, n=4):
        return [seq[i:i + n] for i in range(0, len(seq), n)] if seq else []

    rows = [groups["torso"] + groups["chest"] + groups["rump"],
            groups["head"] + groups["neck"] + groups["tail"],
            groups["wing"],
            groups["foreleg"] + groups["hindleg"]]
    return [r for r in rows if r]


def pack_rows(charts, W, H, pad, rows=None):
    if rows is None:
        rows = rows_from_names([c.get("name", "x") for c in charts])
    by = {c.get("name"): c for c in charts}
    rows = [[by[n] for n in row if n in by] for row in rows]
    rows = [r for r in rows if r]

    def place(s):
        rects = {}
        y = pad
        for row in rows:
            hmax = max(c["h"] * s for c in row)
            wsum = sum(c["w"] * s for c in row) + pad * (len(row) - 1)
            if wsum > W - 2 * pad or y + hmax > H - pad:
                return None
            x = (W - wsum) * 0.5
            for c in row:
                pw, ph = c["w"] * s, c["h"] * s
                rects[id(c)] = (x, y + (hmax - ph) * 0.5, pw, ph)
                x += pw + pad
            y += hmax + pad
        return rects

    lo, hi, best = 0.0, 6000.0, None
    for _ in range(54):
        mid = 0.5 * (lo + hi)
        r = place(mid)
        if r is None:
            hi = mid
        else:
            best, lo = r, mid
    if best is None:
        raise RuntimeError("row layout failed")
    for c in charts:
        c["rect"] = best[id(c)]
    return True


def pack_rug(charts, W, H, pad, fill=0.44):
    total = sum(c["w"] * c["h"] for c in charts)
    s = float(np.sqrt(fill * W * H / max(total, 1e-12)))
    pts = np.array([c["target3"][[2, 1]] for c in charts], float)
    mn, mx = pts.min(0), np.maximum(pts.max(0), pts.min(0) + 1e-9)
    norm = (pts - mn) / (mx - mn)

    for attempt in range(7):
        sz = s * (0.9 ** attempt)
        box = []
        for i, c in enumerate(charts):
            w, h = c["w"] * sz, c["h"] * sz
            cx = pad + norm[i, 0] * (W - 2 * pad)
            cy = pad + (1.0 - norm[i, 1]) * (H - 2 * pad)
            box.append([cx - w * 0.5, cy - h * 0.5,
                        cx + w * 0.5, cy + h * 0.5])
        box = np.array(box)
        for _ in range(4000):
            moved = False
            for i in range(len(box)):
                for j in range(i + 1, len(box)):
                    ox = min(box[i, 2], box[j, 2]) - max(box[i, 0], box[j, 0])
                    oy = min(box[i, 3], box[j, 3]) - max(box[i, 1], box[j, 1])
                    if ox <= 0 or oy <= 0:
                        continue
                    moved = True
                    if ox < oy:
                        d = (ox + 0.5) * 0.5
                        if (box[i, 0] + box[i, 2]) < (box[j, 0] + box[j, 2]):
                            box[i, 0] -= d; box[i, 2] -= d
                            box[j, 0] += d; box[j, 2] += d
                        else:
                            box[i, 0] += d; box[i, 2] += d
                            box[j, 0] -= d; box[j, 2] -= d
                    else:
                        d = (oy + 0.5) * 0.5
                        if (box[i, 1] + box[i, 3]) < (box[j, 1] + box[j, 3]):
                            box[i, 1] -= d; box[i, 3] -= d
                            box[j, 1] += d; box[j, 3] += d
                        else:
                            box[i, 1] += d; box[i, 3] += d
                            box[j, 1] -= d; box[j, 3] -= d
            np.clip(box[:, 0], pad, None, out=box[:, 0])
            np.clip(box[:, 1], pad, None, out=box[:, 1])
            np.clip(box[:, 2], None, W - pad, out=box[:, 2])
            np.clip(box[:, 3], None, H - pad, out=box[:, 3])
            if not moved:
                break
        # final overlap test
        bad = False
        for i in range(len(box)):
            for j in range(i + 1, len(box)):
                if (min(box[i, 2], box[j, 2]) - max(box[i, 0], box[j, 0]) > 0 and
                        min(box[i, 3], box[j, 3]) - max(box[i, 1], box[j, 1]) > 0):
                    bad = True
        if not bad:
            for c, b in zip(charts, box):
                c["rect"] = (b[0], b[1], b[2] - b[0], b[3] - b[1])
            return True
    return False


def write_labeled(method, charts):
    src = OUT / f"{method}_atlas.png"
    im = Image.open(src).convert("RGB")
    d = ImageDraw.Draw(im)
    font_path = r"C:\Windows\Fonts\segoeuib.ttf"
    for c in charts:
        x0, y0, pw, ph = c["rect"]
        name = c.get("name", "chart")
        col = SYMBOL.get(name, "#d9a05b")
        rgb = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
        d.rectangle([x0, y0, x0 + pw, y0 + ph], outline=rgb, width=6)
        size = int(max(28, min(pw, ph) * 0.17))
        try:
            font = ImageFont.truetype(font_path, size)
        except Exception:
            font = ImageFont.load_default()
        tw = d.textbbox((0, 0), name, font=font)[2]
        d.rectangle([x0 + 8, y0 + 8, x0 + 8 + tw + 12, y0 + 8 + size + 10],
                    fill=(0, 0, 0))
        d.text((x0 + 14, y0 + 12), name, font=font, fill=rgb)
    full = OUT / f"{method}_atlas_labeled.png"
    im.save(full, optimize=True)
    im.resize((2048, 2048), Image.LANCZOS).save(
        OUT / f"{method}_atlas_labeled_2048.png", optimize=True)
    small = Image.new("RGB", (1024, 1024))
    small.paste(im.resize((1024, 1024), Image.LANCZOS))
    small.save(OUT / f"{method}_atlas_labeled_1024.png", optimize=True)
    print("wrote", full)


def run(method):
    t0 = time.time()
    pos, tri, col = build_proxy()
    topo = build_topo(tri, len(pos))
    adj = face_adjacency(tri)
    cent = pos[tri].mean(1)
    name = method
    print(f"=== {name} ===")
    seeds, names = anatomy_seeds(pos, tri, cent)
    labels = grow(adj, seeds, lambda f, g, c: 1.0, len(seeds))
    sizes = np.bincount(labels, minlength=len(seeds))
    print("parts:", {n: int(s) for n, s in zip(names, sizes)})
    if method == "paperdoll":
        charts = paper_doll(pos, tri, labels, names, cent)
        print("charts", len(charts), "flips", sum(c["flips"] for c in charts))
        from functools import partial
        rep = finalize(name, pos, tri, col, charts, dict(method=method),
                       packer=partial(pack_rows, rows=PAPER_ROWS))
        write_labeled(name, charts)
        with open(OUT / f"{name}_labels.json", "w") as f:
            json.dump([dict(name=c["name"], rect=[float(x) for x in c["rect"]])
                       for c in charts], f, indent=2)
        print("elapsed", round(time.time() - t0, 1))
        return rep

    if method == "anatomy2":
        t = names.index("torso")
        newid = len(names)
        labels = labels.copy()
        fs = np.nonzero(labels == t)[0]
        labels[fs[cent[fs, 0] < 0]] = newid
        names = names[:t] + ["torso.L"] + names[t + 1:] + ["torso.R"]
        charts = blender_unwrap(pos, tri, labels, "anatomy2")
        if len(charts) != len(names):
            raise SystemExit(f"expected {len(names)} charts, got {len(charts)}")
        for c, n in zip(charts, names):
            c["name"] = n
            c["target3"] = cent[c["faces"]].mean(0)
        from functools import partial
        rep = finalize(name, pos, tri, col, charts, dict(method=method),
                       packer=partial(pack_rows, rows=ROWS2))
        write_labeled(name, charts)
        with open(OUT / f"{name}_labels.json", "w") as f:
            json.dump([dict(name=c["name"], rect=[float(x) for x in c["rect"]])
                       for c in charts], f, indent=2)
        print("elapsed", round(time.time() - t0, 1))
        return rep

    if method == "anatomy3":
        raster = PatchRaster(256)
        f2f = topo.f2f
        ids = {i: n for i, n in enumerate(names)}
        work = labels.astype(np.int64).copy()
        t = names.index("torso")
        newid = max(ids) + 1
        fs = np.nonzero(work == t)[0]
        work[fs[cent[fs, 0] < 0]] = newid
        ids[t] = "torso.L"
        ids[newid] = "torso.R"
        for it in range(3):
            charts = blender_unwrap(pos, tri, work, f"anatomy3_r{it}")
            if len(charts) != len(ids):
                raise SystemExit(f"chart count drift: {len(charts)} vs {len(ids)}")
            for c, cid in zip(charts, sorted(ids)):
                c["name"] = ids[cid]
            bad = [c for c in charts if raster.overlap(c["uv_face"]) > 0.004
                   and len(c["faces"]) > 300]
            print(f"round {it}: {len(charts)} charts, {len(bad)} need a split")
            if not bad:
                break
            for c in bad:
                p0, p1 = bipartition(c["faces"], f2f)
                if len(p0) < 8 or len(p1) < 8:
                    continue
                import re
                base = re.sub(r"\.\d+$", "", c["name"])
                used = set(ids.values())
                idx = 1
                while f"{base}.{idx}" in used:
                    idx += 1
                cid = next(k for k, v in ids.items() if v == c["name"])
                new_id = max(ids) + 1
                work[p1] = new_id
                ids[cid] = f"{base}.{idx}"
                used.add(f"{base}.{idx}")
                idx += 1
                while f"{base}.{idx}" in used:
                    idx += 1
                ids[new_id] = f"{base}.{idx}"
        charts = blender_unwrap(pos, tri, work, f"anatomy3_r{len(ids)}")
        for c, cid in zip(charts, sorted(ids)):
            c["name"] = ids[cid]
            c["target3"] = cent[c["faces"]].mean(0)
        rep = finalize(name, pos, tri, col, charts, dict(method=method),
                       packer=pack_rows)
        write_labeled(name, charts)
        with open(OUT / f"{name}_labels.json", "w") as f:
            json.dump([dict(name=c["name"], rect=[float(x) for x in c["rect"]])
                       for c in charts], f, indent=2)
        print("elapsed", round(time.time() - t0, 1))
        return rep

    charts = []
    for cid, n in enumerate(names):
        fs = np.nonzero(labels == cid)[0]
        if len(fs) < 8:
            continue
        ch = cyl_chart(pos, tri, fs)
        ch["name"] = n
        ch["target3"] = cent[fs].mean(0)
        charts.append(ch)
    print("charts", len(charts), "flips", sum(c["flips"] for c in charts))

    if method in ("anatomy", "pattern"):
        rep = finalize(name, pos, tri, col, charts, dict(method=method),
                       packer=pack_rows)
    elif method == "rug":
        rep = finalize(name, pos, tri, col, charts, dict(method="rug"),
                       packer=pack_rug)
    else:
        raise ValueError(method)
    write_labeled(name, charts)
    with open(OUT / f"{name}_labels.json", "w") as f:
        json.dump([dict(name=c["name"], rect=[float(x) for x in c["rect"]])
                   for c in charts], f, indent=2)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["pattern", "rug", "paperdoll", "anatomy",
                                       "anatomy2", "anatomy3"])
    a = ap.parse_args()
    run(a.method)
