"""Novel unwrap experiments for the Royal Hippogriff.

Methods
  seamhider : geodesic chart growth whose cost field is the local colour gradient,
              so chart boundaries (atlas seams) land on colour boundaries.
  hidetree  : ONE branched seam (spine + legs + wing roots), split to a disk,
              free-boundary ARAP.  This is the "slice it and peel the skin" idea.
  rigidnet  : near-planar patches unfolded rigidly (edge lengths exact), packed
              as many islands.  The isometry extreme.

Every method shares retopo, bake, atlas repair, vertex split and metrics with
`traditional/core.py`.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import (build_topo, boundary_loops, face_areas, write_glb,
                         linear_rgb_to_oklab, srgb_to_linear, oklab_delta_e)
from common.arap import tutte_init, arap_flatten
from traditional.core import (ATLAS, PAD, BLENDER, bake_atlas, blender_unwrap, build_proxy,
                              face_adjacency, grow, pack, signed_area, uv_islands)

OUT = ROOT / "out/novel"
OUT.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- geometry
def vertex_graph(pos, tri):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], 0)
    key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * len(pos) + \
        np.maximum(e[:, 0], e[:, 1])
    _, first = np.unique(key, return_index=True)
    e = e[first]
    w = np.linalg.norm(pos[e[:, 0]] - pos[e[:, 1]], axis=1)
    G = coo_matrix((w, (e[:, 0], e[:, 1])), shape=(len(pos), len(pos))).tocsr()
    return G.maximum(G.T)


def path_from_pred(pred, src, dst):
    out = [dst]
    v = dst
    while v != src:
        v = int(pred[v])
        if v < 0:
            return None
        out.append(v)
    return out[::-1]


def nearest_on(pred, dist, targets):
    t = np.asarray(targets)
    return int(t[np.argmin(dist[t])])


def build_cut_tree(pos, tri):
    """One connected seam tree: nose->tail spine plus a branch per limb/wing tip."""
    G = vertex_graph(pos, tri)
    z = pos[:, 2]
    nose, tail = int(np.argmax(z)), int(np.argmin(z))
    dist, pred = dijkstra(G, directed=False, indices=nose,
                          return_predecessors=True)
    spine = path_from_pred(pred, nose, tail)
    if spine is None:
        raise RuntimeError("no spine path")
    spine_set = set(spine)

    y = pos[:, 1]
    ymin, ymax = float(y.min()), float(y.max())
    band = y < ymin + 0.12 * (ymax - ymin)
    tips = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            m = band & (np.sign(pos[:, 0]) == sx) & (np.sign(pos[:, 2]) == sz)
            if m.any():
                idx = np.nonzero(m)[0]
                tips.append(int(idx[np.argmin(y[idx])]))
    x = pos[:, 0]
    tips.append(int(np.argmax(x)))
    tips.append(int(np.argmin(x)))

    paths = [spine]
    for tip in tips:
        if tip in spine_set:
            continue
        d, p = dijkstra(G, directed=False, indices=tip,
                        return_predecessors=True)
        dst = nearest_on(p, d, spine)
        path = path_from_pred(p, tip, dst)
        if path and len(path) > 1:
            # stop the branch the moment it touches the existing tree
            for i, v in enumerate(path):
                if v in spine_set and i > 0:
                    path = path[:i + 1]
                    break
            if len(path) > 1:
                paths.append(path)
    cut = set()
    for p in paths:
        for a, b in zip(p[:-1], p[1:]):
            cut.add((a, b) if a < b else (b, a))
    return paths, cut


def split_by_cut(pos, tri, cut):
    """Duplicate vertices along the cut edges -> a disk with boundary = both sides."""
    F = len(tri)
    emap = defaultdict(list)
    for f in range(F):
        for k in range(3):
            a, b = int(tri[f, k]), int(tri[f, (k + 1) % 3])
            emap[(a, b) if a < b else (b, a)].append(3 * f + k)

    rows, cols = [], []

    def corner_at(f, k, v):
        return 3 * f + k if int(tri[f, k]) == v else 3 * f + (k + 1) % 3

    for (a, b), cs in emap.items():
        if len(cs) != 2 or (a, b) in cut:
            continue
        c0, c1 = cs
        f0, k0 = divmod(c0, 3)
        f1, k1 = divmod(c1, 3)
        rows += [corner_at(f0, k0, a), corner_at(f0, k0, b)]
        cols += [corner_at(f1, k1, a), corner_at(f1, k1, b)]

    n = 3 * F
    A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(n, n))
    _, lab = connected_components(A, directed=False)
    nv = int(lab.max()) + 1
    first = np.full(nv, -1, np.int64)
    first[lab[::-1]] = np.arange(n - 1, -1, -1)
    out_pos = pos[tri.reshape(-1)[first]]
    out_tri = lab.reshape(F, 3)
    src = tri.reshape(-1)[first]
    return out_pos, out_tri, src


def unfold_patch(pos, tri, f2f, faces):
    """Rigidly unfold a connected patch.  Edge lengths are exact in the result."""
    fset = set(int(f) for f in faces)
    start = int(faces[0])
    p = pos[tri[start]]
    e1 = p[1] - p[0]
    l1 = float(np.linalg.norm(e1))
    if l1 < 1e-12:
        return None
    e1 = e1 / l1
    n = np.cross(p[1] - p[0], p[2] - p[0])
    ln = float(np.linalg.norm(n))
    if ln < 1e-12:
        return None
    e2 = np.cross(n / ln, e1)
    uvf = {start: np.array([[0.0, 0.0], [l1, 0.0],
                            [(p[2] - p[0]) @ e1, (p[2] - p[0]) @ e2]])}
    stack = [start]
    while stack:
        f = stack.pop()
        for k in range(3):
            g = int(f2f[f, k])
            if g < 0 or g not in fset or g in uvf:
                continue
            i, j = int(tri[f, k]), int(tri[f, (k + 1) % 3])
            A, B = uvf[f][k], uvf[f][(k + 1) % 3]
            C = uvf[f][(k + 2) % 3]
            gv = tri[g]
            ki = int(np.where(gv == i)[0][0])
            kj = int(np.where(gv == j)[0][0])
            kt = int(np.where((gv != i) & (gv != j))[0][0])
            d = B - A
            L = float(np.linalg.norm(d))
            if L < 1e-12:
                continue
            di = float(np.linalg.norm(pos[gv[kt]] - pos[i]))
            dj = float(np.linalg.norm(pos[gv[kt]] - pos[j]))
            x = (di * di - dj * dj + L * L) / (2 * L)
            h = np.sqrt(max(di * di - x * x, 0.0))
            u = d / L
            perp = np.array([-u[1], u[0]])
            side = np.cross(d, C - A)
            s = 1.0 if side > 0 else -1.0
            P = A + x * u - s * h * perp
            arr = np.zeros((3, 2))
            arr[ki] = A
            arr[kj] = B
            arr[kt] = P
            uvf[g] = arr
            stack.append(g)
    if len(uvf) != len(fset):
        return None
    out = np.zeros((len(faces), 3, 2))
    for n, f in enumerate(faces):
        out[n] = uvf[int(f)]
    return out


def coverage_count(uv, W=2048, H=2048, chunk=750_000):
    """Rasterise a triangle soup additively: returns (overlap fraction, coverage)."""
    import moderngl
    ctx = moderngl.create_standalone_context()
    fbo = ctx.simple_framebuffer((W, H), components=1, dtype="f4")
    fbo.use()
    ctx.clear(0.0, 0.0, 0.0, 0.0)
    ctx.enable(moderngl.BLEND)
    ctx.blend_func = moderngl.ONE, moderngl.ONE
    prog = ctx.program(
        vertex_shader="""#version 330
in vec2 in_uv;
void main(){ gl_Position = vec4(in_uv.x*2.0-1.0, 1.0-in_uv.y*2.0, 0.0, 1.0); }""",
        fragment_shader="""#version 330
out vec4 f;
void main(){ f = vec4(1.0); }""")
    uv = np.ascontiguousarray(uv, np.float32)
    for s in range(0, len(uv), chunk):
        u = uv[s:s + chunk]
        vbo = ctx.buffer(u.tobytes())
        vao = ctx.vertex_array(prog, [(vbo, "2f", "in_uv")])
        vao.render(moderngl.TRIANGLES, vertices=len(u))
        vbo.release()
        vao.release()
    raw = fbo.read(components=1, dtype="f4")
    arr = np.frombuffer(raw, np.float32).reshape(H, W)[::-1]
    fbo.release()
    ctx.release()
    cov = arr > 0.0
    return float((arr > 1.5).sum() / max(cov.sum(), 1)), float(cov.mean())


# --------------------------------------------------------------------------- methods
def color_gradient(col, tri):
    lab = linear_rgb_to_oklab(col)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], 0)
    d = np.linalg.norm(lab[e[:, 0]] - lab[e[:, 1]], axis=1).reshape(3, -1).mean(0)
    return d / max(float(np.percentile(d, 90)), 1e-9)


def seamhider(pos, tri, col, adj, cent, k=8, lam=8.0, tag=""):
    from sklearn.cluster import KMeans
    g = color_gradient(col, tri)
    km = KMeans(n_clusters=k, n_init=5, random_state=0).fit(cent)
    seeds = []
    for c in km.cluster_centers_:
        s = int(np.argmin(np.linalg.norm(cent - c, axis=1)))
        if s not in seeds:
            seeds.append(s)
    while len(seeds) < k:
        s = int(np.argmax(np.min([np.linalg.norm(cent - cent[q], axis=1)
                                  for q in seeds], axis=0)))
        if s not in seeds:
            seeds.append(s)
    chart = grow(adj, seeds, lambda f, gg, c: 1.0 + lam * float(g[gg]), k)
    return blender_unwrap(pos, tri, chart, f"seamhider_k{k}{tag}")


def blender_unwrap_disk(pos, tri, name):
    """ABF unwrap of one disk mesh; returns per-corner UV (F,3,2)."""
    import subprocess
    inp = ROOT / "work" / f"{name}_raw.npz"
    out = ROOT / "work" / f"{name}_raw_uv.npz"
    np.savez_compressed(inp, pos=pos, tri=tri, chart=np.zeros(len(tri), np.int32))
    subprocess.run([BLENDER, "-b", "--python",
                    str(ROOT / "traditional/blender_charts.py"), "--",
                    str(inp), str(out)], check=True)
    return np.load(out)["uv"]


def hidetree(pos, tri, col):
    t0 = time.time()
    paths, cut = build_cut_tree(pos, tri)
    print(f"cut tree: {len(paths)} paths, {len(cut)} edges, {time.time()-t0:.1f}s")
    out_pos, out_tri, _ = split_by_cut(pos, tri, cut)
    print("split:", out_pos.shape, out_tri.shape)
    topo = build_topo(out_tri, len(out_pos))
    loops = boundary_loops(np.arange(len(out_tri)), out_tri, topo.f2f)
    print("boundary loops:", len(loops), [len(x) for x in loops[:4]])
    if len(loops) != 1:
        print("WARNING: cut graph did not produce a disk")
        return None
    uv_face = blender_unwrap_disk(out_pos, out_tri, "hidetree")
    if not np.isfinite(uv_face).all() or np.abs(signed_area(uv_face)).sum() < 1e-12:
        print("ABF failed on the disk")
        return None
    if signed_area(uv_face).sum() < 0:
        uv_face = uv_face.copy()
        uv_face[..., 1] = -uv_face[..., 1]
    a3 = float(face_areas(pos, tri).sum())
    uva = float(np.abs(signed_area(uv_face)).sum())
    uv_face = uv_face * np.sqrt(a3 / max(uva, 1e-12))
    uv_face -= uv_face.reshape(-1, 2).min(0)
    flips = int((signed_area(uv_face) < 0).sum())
    print(f"abf: flips={flips} {time.time()-t0:.1f}s")
    return [dict(faces=np.arange(len(tri)), uv_face=uv_face,
                 w=float(uv_face[..., 0].max()), h=float(uv_face[..., 1].max()),
                 area3d=a3, kind="hidetree", flips=flips)]


class PatchRaster:
    """One shared GPU context for cheap per-patch self-overlap tests."""

    def __init__(self, size=256):
        import moderngl
        self.mgl = moderngl
        self.size = size
        self.ctx = moderngl.create_standalone_context()
        self.fbo = self.ctx.simple_framebuffer((size, size), components=1, dtype="f4")
        self.fbo.use()
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.prog = self.ctx.program(
            vertex_shader="""#version 330
in vec2 in_uv;
void main(){ gl_Position = vec4(in_uv.x*2.0-1.0, 1.0-in_uv.y*2.0, 0.0, 1.0); }""",
            fragment_shader="""#version 330
out vec4 f;
void main(){ f = vec4(1.0); }""")

    def overlap(self, uvf):
        uv = uvf.reshape(-1, 2).astype(np.float32)
        mn = uv.min(0)
        sc = np.maximum(uv.max(0) - mn, 1e-12)
        uv = (uv - mn) / sc * 0.98 + 0.01
        self.ctx.clear(0.0, 0.0, 0.0, 0.0)
        vbo = self.ctx.buffer(np.ascontiguousarray(uv).tobytes())
        vao = self.ctx.vertex_array(self.prog, [(vbo, "2f", "in_uv")])
        vao.render(self.mgl.TRIANGLES, vertices=len(uv))
        vbo.release()
        vao.release()
        raw = self.fbo.read(components=1, dtype="f4")
        arr = np.frombuffer(raw, np.float32).reshape(self.size, self.size)
        cov = arr > 0.0
        return float((arr > 1.5).sum() / max(cov.sum(), 1))


def bipartition(fs, f2f):
    fset = set(int(f) for f in fs)

    def bfs(src):
        seen = {src}
        q = [src]
        order = [src]
        while q:
            f = q.pop(0)
            for k in range(3):
                g = int(f2f[f, k])
                if g in fset and g not in seen:
                    seen.add(g)
                    q.append(g)
                    order.append(g)
        return order

    b = bfs(int(fs[0]))[-1]
    a = bfs(b)[-1]
    lab = {a: 0, b: 1}
    qa, qb = [a], [b]
    while qa or qb:
        if qa:
            f = qa.pop(0)
            for k in range(3):
                g = int(f2f[f, k])
                if g in fset and g not in lab:
                    lab[g] = 0
                    qa.append(g)
        if qb:
            f = qb.pop(0)
            for k in range(3):
                g = int(f2f[f, k])
                if g in fset and g not in lab:
                    lab[g] = 1
                    qb.append(g)
    p0 = np.array([f for f in fs if lab.get(int(f), 0) == 0], np.int64)
    p1 = np.array([f for f in fs if lab.get(int(f), 0) == 1], np.int64)
    return p0, p1


def unfold_net(pos, tri, f2f, fs, raster, depth=0, min_faces=40, max_depth=9):
    """Recursively split a patch until its rigid unfold has no self-overlap."""
    uvf = unfold_patch(pos, tri, f2f, fs)
    if uvf is None:
        return []
    if len(fs) < min_faces or depth >= max_depth:
        return [(fs, uvf, 0.0)]
    over = raster.overlap(uvf)
    if over <= 0.004:
        return [(fs, uvf, over)]
    p0, p1 = bipartition(fs, f2f)
    if len(p0) < 8 or len(p1) < 8:
        return [(fs, uvf, over)]
    left = unfold_net(pos, tri, f2f, p0, raster, depth + 1, min_faces, max_depth)
    right = unfold_net(pos, tri, f2f, p1, raster, depth + 1, min_faces, max_depth)
    return left + right


def rigidnet(pos, tri, f2f, col, target=350, cone_deg=32.0, mode="cone", k=256,
             adj=None, cent=None, repair=True):
    F = len(tri)
    p = pos[tri]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    cos_lim = np.cos(np.deg2rad(cone_deg))
    rng = np.random.default_rng(0)
    if mode == "spatial":
        from traditional.core import segment_spatial
        chart, _ = segment_spatial(adj, cent, k)
        charts = [np.nonzero(chart == c)[0] for c in range(chart.max() + 1)]
    else:
        chart = np.full(F, -1, np.int32)
        charts = []
        order = rng.permutation(F)
        for s in order:
            if chart[s] >= 0:
                continue
            cid = len(charts)
            chart[s] = cid
            stack = [int(s)]
            members = [int(s)]
            while stack and len(members) < target:
                f = stack.pop()
                for kk in range(3):
                    g = int(f2f[f, kk])
                    if g < 0 or chart[g] >= 0:
                        continue
                    if float(n[g] @ n[s]) < cos_lim:
                        continue
                    chart[g] = cid
                    members.append(g)
                    stack.append(g)
            charts.append(np.array(members, np.int64))
    print("patches:", len(charts), "faces", [len(c) for c in charts[:6]],
          "coverage", int((chart >= 0).sum()), "/", F)

    out = []
    raster = PatchRaster() if repair else None
    for fs in charts:
        if len(fs) < 1:
            continue
        if repair:
            leaves = unfold_net(pos, tri, f2f, fs, raster)
        else:
            uvf = unfold_patch(pos, tri, f2f, fs)
            leaves = [] if uvf is None else [(fs, uvf, 0.0)]
        for leaf_fs, uvf, over in leaves:
            if signed_area(uvf).sum() < 0:
                uvf = uvf.copy()
                uvf[..., 1] = -uvf[..., 1]
            uvf -= uvf.reshape(-1, 2).min(0)
            out.append(dict(faces=leaf_fs, uv_face=uvf,
                            w=float(uvf[..., 0].max()), h=float(uvf[..., 1].max()),
                            area3d=float(face_areas(pos, tri[leaf_fs]).sum()),
                            kind="rigid", flips=int((signed_area(uvf) < 0).sum()),
                            patch_overlap=over))
    print("unfolded patches:", len(out))
    return out


# --------------------------------------------------------------------------- finalize
def finalize(method, pos, tri, col, charts, notes=None, pad=PAD, packer=None,
             out_dir=None, atlas=ATLAS, baker=None):
    t0 = time.time()
    out = Path(out_dir) if out_dir is not None else OUT
    out.mkdir(parents=True, exist_ok=True)
    for c in charts:
        c.setdefault("flips", 0)
    if packer is None:
        s, ok = pack(charts, W=atlas, H=atlas, pad=pad, fill=0.64)
    else:
        ok = packer(charts, atlas, atlas, pad)
        s = None
    if not ok:
        raise RuntimeError("packing failed")
    used = sum((c["rect"][2] + pad) * (c["rect"][3] + pad) for c in charts)
    scale = f"{s:.1f}" if s is not None else "custom"
    print(f"packed {len(charts)} charts, scale {scale}, used {used/(atlas*atlas)*100:.1f}%")

    if baker is None:
        uv, img = bake_atlas(charts, tri, col, W=atlas, H=atlas)
    else:
        uv, img = baker(charts, tri, col, atlas)
    from PIL import Image
    png = out / f"{method}_atlas.png"
    Image.fromarray(img).save(png, optimize=True)

    face_chart = np.full(len(tri), -1, np.int32)
    for i, c in enumerate(charts):
        face_chart[c["faces"]] = i
    if not (face_chart >= 0).all():
        missing = int((face_chart < 0).sum())
        print(f"WARNING: {missing} faces unassigned")

    vid = tri.reshape(-1).astype(np.int64)
    cid = np.repeat(face_chart, 3).astype(np.int64)
    uvv = uv.reshape(-1, 2)
    rows = np.stack([vid, cid, np.round(uvv[:, 0] * 1e6).astype(np.int64),
                     np.round(uvv[:, 1] * 1e6).astype(np.int64)], 1)
    _, first, inv = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    out_pos = pos[vid[first]]
    out_uv = uvv[first]
    out_tri = inv.reshape(-1, 3).astype(np.uint32)
    glb = out / f"{method}.glb"
    write_glb(glb, out_pos, out_uv, out_tri, png.read_bytes(), name=method)

    # appearance
    from isochroma.pipeline import sample_bilinear
    img_lin = srgb_to_linear(img.astype(np.float32) / 255.0)
    face_uv = uv.mean(1)
    face_col = col[tri].mean(1)
    got = sample_bilinear(img_lin, face_uv[:, 0], face_uv[:, 1])
    de = oklab_delta_e(linear_rgb_to_oklab(face_col), linear_rgb_to_oklab(got))
    mse = np.mean((got - face_col) ** 2)
    psnr = float(10 * np.log10(1.0 / max(mse, 1e-12)))

    # geometry.  The atlas scale is arbitrary, so normalise by the median ratio:
    # what matters is variation in edge length, not absolute texel density.
    Luv = np.linalg.norm(uv - uv[:, [1, 2, 0]], axis=2)
    L3 = np.linalg.norm(pos[tri] - pos[tri][:, [1, 2, 0]], axis=2)
    ratio = Luv / np.maximum(L3, 1e-12)
    r = ratio / max(float(np.median(ratio)), 1e-12)
    dist = np.abs(r - 1.0)
    over, cov = coverage_count(uv.reshape(-1, 2))
    flips = int((signed_area(uv) < 0).sum())

    # readability: how tile-like the layout is, and how much of each tile is used
    uva_px = np.array([np.abs(signed_area(uv[c["faces"]])).sum() * atlas * atlas
                       for c in charts])
    bbox_px = np.array([c["rect"][2] * c["rect"][3] for c in charts])
    aspect = np.array([max(c["rect"][2], c["rect"][3]) /
                       max(min(c["rect"][2], c["rect"][3]), 1e-9) for c in charts])

    rep = dict(
        method=method, proxy_faces=int(len(tri)), atlas=atlas, charts=len(charts),
        uv_islands=int(uv_islands(out_tri, out_uv)),
        uvl_flips=flips,
        dE=dict(mean=float(de.mean()), p5=float(np.percentile(de, 5)),
                p95=float(np.percentile(de, 95))),
        psnr=psnr,
        edge_dist=dict(p50=float(np.percentile(dist, 50)),
                       p95=float(np.percentile(dist, 95)),
                       p99=float(np.percentile(dist, 99)),
                       over2=float((dist > 0.02).mean()),
                       over5=float((dist > 0.05).mean())),
        readability=dict(aspect_median=float(np.median(aspect)),
                         rect_fill=float(uva_px.sum() / max(bbox_px.sum(), 1e-9)),
                         chart_area_px=float(uva_px.sum()),
                         bbox_px=float(bbox_px.sum())),
        uv_overlap=over, uv_coverage=cov,
        atlas_kb=int(png.stat().st_size / 1024),
        glb_mb=round(glb.stat().st_size / 1e6, 1),
        seconds=round(time.time() - t0, 1),
        notes=notes or {},
    )
    with open(out / f"{method}_report.json", "w") as f:
        json.dump(rep, f, indent=2)
    print(json.dumps(rep, indent=2))
    return rep


def run(method, k=8, mode="cone", tag=""):
    t0 = time.time()
    pos, tri, col = build_proxy()
    topo = build_topo(tri, len(pos))
    cent = pos[tri].mean(1)
    name = f"{method}{tag}"
    print(f"=== {name} ===")
    pad = PAD
    if method == "seamhider":
        adj = face_adjacency(tri)
        charts = seamhider(pos, tri, col, adj, cent, k=k)
        notes = dict(budget=k, cost="1 + 8 * colour-gradient")
    elif method == "hidetree":
        charts = hidetree(pos, tri, col)
        if charts is None:
            raise SystemExit("hidetree produced no disk")
        notes = dict(seams="spine + 4 legs + 2 wing roots", solver="tutte + arap 12")
    elif method == "rigidnet":
        if mode == "spatial":
            adj = face_adjacency(tri)
        else:
            adj = None
        charts = rigidnet(pos, tri, topo.f2f, col, mode=mode, k=k, adj=adj, cent=cent)
        notes = dict(mode=mode, k=k, solver="rigid BFS unfold")
        pad = 6 if len(charts) > 500 else PAD
    else:
        raise ValueError(method)
    print("elapsed", round(time.time() - t0, 1))
    return finalize(name, pos, tri, col, charts, notes, pad=pad)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["seamhider", "hidetree", "rigidnet"])
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--mode", choices=["cone", "spatial"], default="cone")
    ap.add_argument("--tag", type=str, default="")
    a = ap.parse_args()
    run(a.method, k=a.k, mode=a.mode, tag=a.tag)
