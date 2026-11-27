"""
Isochroma: a 1D color-curve unwrap with 2D residual charts.

The surface's diffuse appearance is decomposed into
  * a continuous 1D appearance curve (the "isochroma"), used by most faces, and
  * spatial 2D projection charts, used only where the color leaves that curve.

The atlas is a 256-texel gradient strip plus the packed 2D charts.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import (linear_rgb_to_oklab, oklab_to_linear_rgb, linear_to_srgb,
                         srgb_to_linear, load_glb_mesh, write_glb, build_topo,
                         face_areas, oklab_delta_e)

GLB = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
PROXY = r"D:\repos\Novel\work\proxy_raw.npz"
OUT = r"D:\repos\Novel\out\isochroma"


# --------------------------------------------------------------------------- LUT
def fit_isochroma(ok, K=256):
    mu = ok.mean(0)
    X = ok - mu
    C = (X.T @ X) / len(X)
    w, V = np.linalg.eigh(C)
    v1 = V[:, -1]
    t = X @ v1
    lo, hi = np.percentile(t, [0.05, 99.95])
    t = np.clip((t - lo) / (hi - lo), 0.0, 1.0)

    # equal-count bins -> smooth 1D curve
    edges = np.quantile(t, np.linspace(0, 1, K + 1))
    idx = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, K - 1)
    cnt = np.bincount(idx, minlength=K).astype(np.float64)
    cen = np.bincount(idx, weights=t, minlength=K) / np.maximum(cnt, 1)
    lut = np.stack([np.bincount(idx, weights=ok[:, c], minlength=K) /
                    np.maximum(cnt, 1) for c in range(3)], axis=1)
    good = cnt > 0
    for c in range(3):
        lut[:, c] = np.interp(cen, cen[good], lut[good, c])
    order = np.argsort(cen)
    cen, lut = cen[order], lut[order]

    # resample onto a uniform t grid so UV.u = t is exact
    tu = np.linspace(0.0, 1.0, K)
    lut_u = np.stack([np.interp(tu, cen, lut[:, c]) for c in range(3)], axis=1)
    rec = np.stack([np.interp(t, tu, lut_u[:, c]) for c in range(3)], axis=1)
    res = oklab_delta_e(ok, rec)
    return dict(mu=mu, v1=v1, lo=lo, hi=hi, t=t, lut=lut_u, rec=rec, res=res, K=K)


def fit_body_map(ok_body, M=192):
    """2D principal-color map of the body: UV = (PC1, PC2), texel = mean colour."""
    mu = ok_body.mean(0)
    X = ok_body - mu
    C = (X.T @ X) / len(X)
    w, V = np.linalg.eigh(C)
    v1, v2 = V[:, -1], V[:, -2]
    p1 = X @ v1
    p2 = X @ v2
    lo1, hi1 = np.percentile(p1, [0.2, 99.8])
    lo2, hi2 = np.percentile(p2, [0.2, 99.8])
    u = np.clip((p1 - lo1) / max(hi1 - lo1, 1e-9), 0, 1)
    v = np.clip((p2 - lo2) / max(hi2 - lo2, 1e-9), 0, 1)
    ix = np.minimum((u * (M - 1)).astype(np.int64), M - 1)
    iy = np.minimum((v * (M - 1)).astype(np.int64), M - 1)
    key = iy * M + ix
    cnt = np.bincount(key, minlength=M * M).astype(np.float64)
    lut = np.stack([np.bincount(key, weights=ok_body[:, c], minlength=M * M) /
                    np.maximum(cnt, 1) for c in range(3)], 1).reshape(M, M, 3)
    empty = (cnt == 0).reshape(M, M)
    if empty.any():
        from scipy import ndimage
        inds = ndimage.distance_transform_edt(empty, return_distances=False,
                                              return_indices=True)
        lut = lut[inds[0], inds[1]]
    rec = lut.reshape(-1, 3)[key]
    res = oklab_delta_e(ok_body, rec)
    return dict(mu=mu, v1=v1, v2=v2, lo1=lo1, hi1=hi1, lo2=lo2, hi2=hi2,
                M=M, map=lut, res=res)


# --------------------------------------------------------------------------- charts
def select_charts(tri, f2f, res_face, tau, dilate, min_faces):
    bad = res_face > tau
    for _ in range(dilate):
        nb = f2f >= 0
        grown = np.zeros_like(bad)
        grown |= np.where(nb, bad[np.maximum(f2f, 0)], False).any(1)
        bad = bad | grown

    fs = np.nonzero(bad)[0]
    g = f2f[fs]
    valid = g >= 0
    rows = np.repeat(fs, 3)[valid.ravel()]
    cols = g.ravel()[valid.ravel()]
    keep = bad[cols]
    rows, cols = rows[keep], cols[keep]
    A = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(tri), len(tri)))
    ncomp, lab = connected_components(A, directed=False)

    sizes = np.bincount(lab[fs], minlength=ncomp)
    good_lab = np.nonzero(sizes >= min_faces)[0]
    remap = np.full(ncomp, -1, np.int32)
    remap[good_lab] = np.arange(len(good_lab), dtype=np.int32)
    chart = np.full(len(tri), -1, np.int32)
    chart[fs] = remap[lab[fs]]
    dropped = (chart[fs] < 0)
    return chart, int(len(good_lab)), dict(
        bad_before=float((res_face > tau).mean()), bad_after=float((chart >= 0).mean()),
        dropped_faces=int(dropped.sum()),
        dropped_res_mean=float(res_face[fs[dropped]].mean()) if dropped.any() else 0.0,
        comps=int(ncomp))


def build_full_charts(pos, tri, col, cid, n_charts, min_faces=30, iters=20):
    """Flatten 2D regions where possible; fall back to local 1D appearance strips."""
    from common.arap import arap_flatten, tutte_init
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    charts = []
    n_tutte = n_fallback = n_strip = n_drop = 0
    for c in range(n_charts):
        f2 = np.nonzero(cid == c)[0]
        if len(f2) < min_faces:
            cid[f2] = -1
            continue
        vids = np.unique(tri[f2])
        ltri = np.searchsorted(vids, tri[f2])
        # split disconnected pieces
        rows = np.concatenate([ltri[:, 0], ltri[:, 1], ltri[:, 2]])
        cols = np.concatenate([ltri[:, 1], ltri[:, 2], ltri[:, 0]])
        A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)),
                       shape=(len(vids), len(vids)))
        nc, lab = connected_components(A, directed=False)
        pieces = [f2] if nc == 1 else [f2[lab[ltri[:, 0]] == k] for k in range(nc)]
        for piece in pieces:
            if len(piece) < min_faces:
                cid[piece] = -1
                continue
            vv = np.unique(tri[piece])
            lt = np.searchsorted(vv, tri[piece])
            init = tutte_init(pos[vv], lt)
            if init is not None:
                n_tutte += 1
            uv, flips = arap_flatten(pos[vv], lt, init=init, iters=iters)
            if init is not None and flips > 0:
                uv = init
                flips = 0
                n_fallback += 1
                ok2d = True
            elif init is None and flips > 0:
                ok2d = False
            else:
                ok2d = True

            if ok2d:
                charts.append(dict(kind="2d", faces=piece, vids=vv, ltri=lt, uv=uv,
                                   flips=flips,
                                   xmin=float(uv[:, 0].min()), xmax=float(uv[:, 0].max()),
                                   ymin=float(uv[:, 1].min()), ymax=float(uv[:, 1].max()),
                                   area3d=float(face_areas(pos, tri[piece]).sum()),
                                   nfaces=len(piece)))
            else:
                okc = linear_rgb_to_oklab(col[vv])
                li = fit_isochroma(okc, K=64)
                charts.append(dict(kind="1d", faces=piece, vids=vv, ltri=lt,
                                   t=li["t"], lut=li["lut"], K=64,
                                   res=float(li["res"].mean()), flips=0,
                                   area3d=float(face_areas(pos, tri[piece]).sum()),
                                   nfaces=len(piece)))
                n_strip += 1
    print(f"    chart solve: tutte {n_tutte}, arap->tutte {n_fallback}, "
          f"local 1D strips {n_strip}, dropped {n_drop}")
    return charts


def pack_charts(charts, W, H, strip_h, pad, fill=0.62):
    avail_w = W - 2 * pad
    avail_h = H - strip_h - 2 * pad
    sum_bb = sum(max(c["xmax"] - c["xmin"], 1e-12) * max(c["ymax"] - c["ymin"], 1e-12)
                 for c in charts)
    s = np.sqrt(avail_w * avail_h * fill / max(sum_bb, 1e-12))
    for _ in range(40):
        rects = []
        for c in charts:
            w = max(1.0, (c["xmax"] - c["xmin"]) * s)
            h = max(1.0, (c["ymax"] - c["ymin"]) * s)
            rects.append([w, h])
        order = np.argsort([-r[1] for r in rects])
        x, y, shelf = pad, strip_h + pad, 0.0
        placed = [None] * len(charts)
        ok = True
        for i in order:
            w, h = rects[i]
            if x + w > W - pad:
                x = pad
                y += shelf + pad
                shelf = 0.0
            if y + h > H - pad:
                ok = False
                break
            placed[i] = (x, y, w, h)
            x += w + pad
            shelf = max(shelf, h)
        if ok:
            for c, r in zip(charts, placed):
                c["rect"] = r
            return s, True
        s *= 0.85
    return s, False


def pack_mixed(charts, W, H, global_strip_h, pad, local_h=16):
    """Pack local 1D strips in rows, then pack 2D charts in the remaining area."""
    strips = [c for c in charts if c["kind"] == "1d"]
    twos = [c for c in charts if c["kind"] == "2d"]
    x, y, shelf = pad, global_strip_h + pad, 0
    for c in strips:
        w, h = c["K"], local_h
        if x + w > W - pad:
            x = pad
            y += shelf + pad
            shelf = 0
        if y + h > H - pad:
            return 0, False
        c["rect"] = (x, y, w, h)
        x += w + pad
        shelf = max(shelf, h)
    end = (y + shelf + pad) if strips else (global_strip_h + pad)
    if twos:
        s, ok = pack_charts(twos, W, H, strip_h=end, pad=pad)
        if not ok:
            return 0, False
    return end, True


# --------------------------------------------------------------------------- bake
def bake_rgba(uv, col, W, H, chunk=750_000):
    import moderngl
    ctx = moderngl.create_standalone_context()
    fbo = ctx.simple_framebuffer((W, H), components=4)
    fbo.use()
    ctx.clear(0.0, 0.0, 0.0, 0.0)
    prog = ctx.program(
        vertex_shader="""
#version 330
in vec2 in_uv; in vec3 in_col; out vec3 v_col;
void main(){ v_col = in_col; gl_Position = vec4(in_uv.x*2.0-1.0, 1.0-in_uv.y*2.0, 0.0, 1.0); }
""",
        fragment_shader="""
#version 330
in vec3 v_col; out vec4 f;
vec3 srgb(vec3 c){
    c = clamp(c, 0.0, 1.0);
    return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4))-0.055, step(vec3(0.0031308), c));
}
void main(){ f = vec4(srgb(v_col), 1.0); }
""")
    uv = np.ascontiguousarray(uv, np.float32)
    col = np.ascontiguousarray(col, np.float32)
    for s in range(0, len(uv), chunk):
        u = uv[s:s + chunk]
        c = col[s:s + chunk]
        vbo = ctx.buffer(np.hstack([u, c]).astype(np.float32).tobytes())
        vao = ctx.vertex_array(prog, [(vbo, "2f 3f", "in_uv", "in_col")])
        vao.render(moderngl.TRIANGLES, vertices=len(u))
        vbo.release()
        vao.release()
    raw = fbo.read(components=4)
    img = np.frombuffer(raw, np.uint8).reshape(H, W, 4)[::-1].copy()
    fbo.release()
    ctx.release()
    return img


def _bary(A, q):
    """Barycentric coords of q (n,3) on triangles A (n,3,3); clamped to the triangle."""
    v0 = A[:, 1] - A[:, 0]
    v1 = A[:, 2] - A[:, 0]
    v2 = q - A[:, 0]
    d00 = (v0 * v0).sum(1)
    d01 = (v0 * v1).sum(1)
    d11 = (v1 * v1).sum(1)
    d20 = (v2 * v0).sum(1)
    d21 = (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-20)
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    b = np.stack([1.0 - b1 - b2, b1, b2], 1)
    b = np.clip(b, 0.0, 1.0)
    b /= np.maximum(b.sum(1, keepdims=True), 1e-9)
    return b


def sample_bilinear(img, u, v):
    H, W = img.shape[:2]
    x = np.clip(u, 0.0, 1.0) * W - 0.5
    y = np.clip(v, 0.0, 1.0) * H - 0.5
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    x0 = np.clip(x0, 0, W - 1)
    y0 = np.clip(y0, 0, H - 1)
    x1 = np.clip(x0 + 1, 0, W - 1)
    y1 = np.clip(y0 + 1, 0, H - 1)
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return (c00 * (1 - fx) * (1 - fy) + c10 * fx * (1 - fy) +
            c01 * (1 - fx) * fy + c11 * fx * fy)


# --------------------------------------------------------------------------- main
def run(atlas=512, K=256, tau=0.03, dilate=2, min_faces=30, strip_h=48, pad=4,
        write=True, tag="", debug=False):
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()

    print("[1] load + isochroma fit")
    m = load_glb_mesh(GLB)
    pos, tri, col = m["pos"], m["tri"], m["col"]
    ok = linear_rgb_to_oklab(col)
    iso = fit_isochroma(ok, K)
    print(f"    full mesh V={len(pos)} F={len(tri)}  LUT dE mean {iso['res'].mean():.5f} "
          f"p95 {np.percentile(iso['res'], 95):.5f}  ({time.time()-t0:.1f}s)")

    p = np.load(PROXY)
    ppos, ptri, pcol = p["pos"], p["tri"], p["col"]
    print(f"    proxy V={len(ppos)} F={len(ptri)}")

    tree = cKDTree(pos)
    _, nn = tree.query(ppos, k=1, workers=-1)
    res_proxy = iso["res"][nn]
    res_face = res_proxy[ptri].max(1)

    topo = build_topo(ptri, len(ppos))
    chart, n_charts, sel = select_charts(ptri, topo.f2f, res_face, tau, dilate, min_faces)
    print(f"[2] charts: {n_charts} kept, 2D faces {sel['bad_after']*100:.2f}% "
          f"(raw {sel['bad_before']*100:.2f}%), dropped {sel['dropped_faces']} "
          f"(mean dE {sel['dropped_res_mean']:.4f})  ({time.time()-t0:.1f}s)")

    # ---- full-res assignment (proxy chart labels -> full-res faces)
    print("[3] full-res assignment")
    import open3d as o3d
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh(
        o3d.core.Tensor(ppos.astype(np.float32)), o3d.core.Tensor(ptri.astype(np.uint32))))
    fid = scene.compute_closest_points(
        o3d.core.Tensor(pos[tri].mean(1).astype(np.float32)))["primitive_ids"].numpy()
    cid = chart[fid]

    # The body gets a 2D principal-colour map: the single 1D curve averages
    # gray body and gold head at the same lightness and loses the hue.
    body_faces = cid < 0
    body_vids = np.unique(tri[body_faces])
    BM = 192
    body_map = fit_body_map(ok[body_vids], BM)
    q1 = (ok - body_map["mu"]) @ body_map["v1"]
    q2 = (ok - body_map["mu"]) @ body_map["v2"]
    u_body = np.clip((q1 - body_map["lo1"]) / max(body_map["hi1"] - body_map["lo1"], 1e-9), 0, 1)
    v_body = np.clip((q2 - body_map["lo2"]) / max(body_map["hi2"] - body_map["lo2"], 1e-9), 0, 1)
    print(f"    body map: {len(body_vids)} verts, {BM}x{BM}, dE mean "
          f"{body_map['res'].mean():.5f} p95 {np.percentile(body_map['res'], 95):.5f}  "
          f"({time.time()-t0:.1f}s)")

    charts = build_full_charts(pos, tri, col, cid, n_charts, min_faces=min_faces)
    is2d = cid >= 0
    n_2d = sum(1 for c in charts if c["kind"] == "2d")
    n_1d = sum(1 for c in charts if c["kind"] == "1d")
    print(f"    full-res chart faces {is2d.mean()*100:.2f}% ({is2d.sum()}), "
          f"{len(charts)} charts ({n_2d} 2D, {n_1d} local strips)  ({time.time()-t0:.1f}s)")

    s, packed = pack_mixed(charts, atlas, atlas, BM, pad)
    if not packed:
        raise RuntimeError("packing failed")
    used = BM * BM + sum((c["rect"][2] + pad) * (c["rect"][3] + pad) for c in charts)
    print(f"[4] packed {len(charts)} charts, scale {s:.5f}, used area {used/(atlas*atlas)*100:.1f}% "
          f"({time.time()-t0:.1f}s)")

    W = H = atlas
    uv = np.zeros((len(tri), 3, 2), np.float32)
    uv[..., 0] = ((u_body[tri] * (BM - 1) + 0.5) / W).astype(np.float32)
    uv[..., 1] = ((v_body[tri] * (BM - 1) + 0.5) / H).astype(np.float32)

    for ch in charts:
        x0, y0, w, h = ch["rect"]
        if ch["kind"] == "2d":
            u = ch["uv"][ch["ltri"]].copy()
            u[..., 0] = (x0 + (u[..., 0] - ch["xmin"]) /
                         max(ch["xmax"] - ch["xmin"], 1e-9) * w) / W
            u[..., 1] = (y0 + (u[..., 1] - ch["ymin"]) /
                         max(ch["ymax"] - ch["ymin"], 1e-9) * h) / H
        else:
            tl = ch["t"][ch["ltri"]]
            u = np.empty((len(ch["faces"]), 3, 2), np.float32)
            u[..., 0] = (x0 + tl * (ch["K"] - 1) + 0.5) / W
            u[..., 1] = (y0 + h * 0.5) / H
        uv[ch["faces"]] = u.astype(np.float32)

    # ---- texture
    print("[5] bake atlas")
    img = np.zeros((H, W, 3), np.uint8)
    map_srgb = (linear_to_srgb(oklab_to_linear_rgb(body_map["map"])) * 255.0 + 0.5).astype(np.uint8)
    img[:BM, :BM] = map_srgb
    for ch in charts:
        if ch["kind"] == "1d":
            x0, y0, w, h = ch["rect"]
            s = (linear_to_srgb(oklab_to_linear_rgb(ch["lut"])) * 255.0 + 0.5).astype(np.uint8)
            img[y0:y0 + h, x0:x0 + w] = s[None, :, :]

    face_lists = [ch["faces"] for ch in charts if ch["kind"] == "2d"]
    faces2 = np.concatenate(face_lists) if face_lists else np.array([], np.int64)
    if len(faces2):
        uv2 = uv[faces2].reshape(-1, 2)
        col2 = col[tri[faces2]].reshape(-1, 3)
        rgba = bake_rgba(uv2, col2, W, H)
        mask = rgba[..., 3] > 0
        img[mask] = rgba[..., :3][mask]
        # nearest-neighbour dilation outside the body map and local strips
        strip_mask = np.zeros((H, W), bool)
        strip_mask[:BM + pad, :BM + pad] = True
        for ch in charts:
            if ch["kind"] == "1d":
                x0, y0, w, h = ch["rect"]
                strip_mask[max(0, y0 - pad):y0 + h + pad,
                           max(0, x0 - pad):x0 + w + pad] = True
        for _ in range(6):
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sh = np.roll(img, (dy, dx), axis=(0, 1))
                sm = np.roll(mask, (dy, dx), axis=(0, 1))
                fill = (~mask) & sm & ~strip_mask
                img[fill] = sh[fill]
                mask |= fill
    png_path = os.path.join(OUT, f"atlas_{atlas}{tag}.png")
    from PIL import Image
    Image.fromarray(img).save(png_path, optimize=True)
    print(f"    atlas {png_path} ({os.path.getsize(png_path)/1e6:.2f} MB)")

    # ---- evaluate
    print("[6] evaluate")
    img_lin = srgb_to_linear(img.astype(np.float32) / 255.0)
    face_uv = uv.mean(1)
    face_col = col[tri].mean(1)
    face_ok = linear_rgb_to_oklab(face_col)
    got = linear_rgb_to_oklab(sample_bilinear(img_lin, face_uv[:, 0], face_uv[:, 1]))
    de = oklab_delta_e(face_ok, got)
    mse = np.mean((sample_bilinear(img_lin, face_uv[:, 0], face_uv[:, 1]) - face_col) ** 2)
    psnr = float(10 * np.log10(1.0 / max(mse, 1e-12)))

    # ablation: force every face through the body map, ignoring accent charts
    u_face = u_body[tri].mean(1)
    v_face = v_body[tri].mean(1)
    uv1 = np.stack([(u_face * (BM - 1) + 0.5) / W, (v_face * (BM - 1) + 0.5) / H], 1)
    got1 = linear_rgb_to_oklab(sample_bilinear(img_lin, uv1[:, 0], uv1[:, 1]))
    de1 = oklab_delta_e(face_ok, got1)

    def stats(d):
        return dict(mean=float(d.mean()), p50=float(np.percentile(d, 50)),
                    p95=float(np.percentile(d, 95)), p99=float(np.percentile(d, 99)),
                    max=float(d.max()))

    if debug:
        dbg = dict(uv=uv[is2d], fid=fid[is2d], cid=cid[is2d], de=de[is2d],
                   de1=de1[is2d], face_uv=face_uv[is2d], face_ok=face_ok[is2d],
                   got_ok=got[is2d], tri2=tri[is2d], pos2=pos[tri[is2d]],
                   col2=col[tri[is2d]])
        np.savez(os.path.join(OUT, f"debug_{atlas}{tag}.npz"), **dbg)
        print("    debug saved")

    local_area = sum(c["rect"][2] * c["rect"][3] for c in charts if c["kind"] == "1d")
    rep = dict(
        atlas=atlas, K=K, tau=tau, dilate=dilate, min_faces=min_faces,
        n_charts=len(charts), n_2d=n_2d, n_1d=n_1d,
        chart_area_frac=float(used / (atlas * atlas)),
        chart_face_frac=float(is2d.mean()),
        strip_frac=float((BM * BM + local_area) / (atlas * atlas)),
        lut_stats=stats(body_map["res"]),
        all=stats(de), one_d=stats(de[~is2d]) if (~is2d).any() else None,
        two_d=stats(de[is2d]) if is2d.any() else None,
        ablation_1d=stats(de1),
        ablation_1d_on_2d=stats(de1[is2d]) if is2d.any() else None,
        psnr=psnr, png_bytes=int(os.path.getsize(png_path)),
    )
    print("    dE all      mean %.5f  p95 %.5f  p99 %.5f  max %.4f" %
          (rep["all"]["mean"], rep["all"]["p95"], rep["all"]["p99"], rep["all"]["max"]))
    print("    dE 1D faces mean %.5f  p95 %.5f" %
          (rep["one_d"]["mean"], rep["one_d"]["p95"]))
    if rep["two_d"]:
        print("    dE chart faces mean %.5f  p95 %.5f  p99 %.5f" %
              (rep["two_d"]["mean"], rep["two_d"]["p95"], rep["two_d"]["p99"]))
    print("    1D-only ablation mean %.5f  p95 %.5f" %
          (rep["ablation_1d"]["mean"], rep["ablation_1d"]["p95"]))
    if rep["ablation_1d_on_2d"]:
        print("    1D-only on 2D faces mean %.5f  p95 %.5f" %
              (rep["ablation_1d_on_2d"]["mean"], rep["ablation_1d_on_2d"]["p95"]))
    print("    PSNR %.2f dB   PNG %.2f MB" % (psnr, rep["png_bytes"] / 1e6))

    rep_path = os.path.join(OUT, f"report_{atlas}{tag}.json")
    with open(rep_path, "w") as f:
        json.dump(rep, f, indent=2)
    print(f"    report {rep_path}")

    if write:
        print("[7] write GLB")
        vid = tri.reshape(-1).astype(np.int64)
        group = np.where(cid >= 0, cid, n_charts).astype(np.int64)
        groupk = np.repeat(group, 3)
        key = vid * (n_charts + 1) + groupk
        uniq, inv = np.unique(key, return_inverse=True)
        first = np.empty(len(uniq), np.int64)
        first[inv] = np.arange(len(vid))
        out_pos = pos[vid[first]]
        out_uv = uv.reshape(-1, 2)[first]
        out_tri = inv.reshape(-1, 3).astype(np.uint32)
        glb_path = os.path.join(OUT, f"hippogriff_isochroma_{atlas}{tag}.glb")
        with open(png_path, "rb") as f:
            png_bytes = f.read()
        write_glb(glb_path, out_pos, out_uv, out_tri, png_bytes, name="isochroma")
        print(f"    GLB {glb_path} ({os.path.getsize(glb_path)/1e6:.1f} MB)  "
              f"V={len(out_pos)} F={len(out_tri)}")
        rep["glb_bytes"] = int(os.path.getsize(glb_path))
        with open(rep_path, "w") as f:
            json.dump(rep, f, indent=2)

    print(f"total {time.time()-t0:.1f}s")
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas", type=int, default=512)
    ap.add_argument("--tau", type=float, default=0.03)
    ap.add_argument("--dilate", type=int, default=2)
    ap.add_argument("--min-faces", type=int, default=30)
    ap.add_argument("--no-glb", action="store_true")
    ap.add_argument("--tag", type=str, default="")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    run(atlas=a.atlas, tau=a.tau, dilate=a.dilate, min_faces=a.min_faces,
        write=not a.no_glb, tag=a.tag, debug=a.debug)
