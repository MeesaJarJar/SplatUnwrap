"""SplatBake: bake the atlas from the source point cloud, not the retopo proxy.

A position atlas is rendered with the retopo UVs (float framebuffer), then every
covered texel is matched to its nearest source vertex and painted with that colour.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import linear_to_srgb


def bake_positions(uv_face, pos_face, W, H, chunk=750_000):
    import moderngl
    uv = np.ascontiguousarray(uv_face.reshape(-1, 2), np.float32)
    pp = np.ascontiguousarray(pos_face.reshape(-1, 3), np.float32)
    ctx = moderngl.create_standalone_context()
    fbo = ctx.simple_framebuffer((W, H), components=4, dtype="f4")
    fbo.use()
    ctx.clear(0.0, 0.0, 0.0, 0.0)
    prog = ctx.program(
        vertex_shader="""#version 330
in vec2 in_uv; in vec3 in_pos; out vec3 v_pos;
void main(){ v_pos = in_pos; gl_Position = vec4(in_uv.x*2.0-1.0, 1.0-in_uv.y*2.0, 0.0, 1.0); }""",
        fragment_shader="""#version 330
in vec3 v_pos; out vec4 f;
void main(){ f = vec4(v_pos, 1.0); }""")
    for s in range(0, len(uv), chunk):
        u = uv[s:s + chunk]
        p = pp[s:s + chunk]
        vbo = ctx.buffer(np.hstack([u, p]).astype(np.float32).tobytes())
        vao = ctx.vertex_array(prog, [(vbo, "2f 3f", "in_uv", "in_pos")])
        vao.render(moderngl.TRIANGLES, vertices=len(u))
        vbo.release()
        vao.release()
    raw = fbo.read(components=4, dtype="f4")
    arr = np.frombuffer(raw, np.float32).reshape(H, W, 4)[::-1].copy()
    fbo.release()
    ctx.release()
    return arr


def build_uv(charts, tri, W):
    uv = np.zeros((len(tri), 3, 2), np.float32)
    for c in charts:
        x0, y0, pw, ph = c["rect"]
        local = c["uv_face"] if "uv_face" in c else c["uv"][c["ltri"]]
        u = (x0 + local[..., 0] / c["w"] * pw) / W
        v = (y0 + local[..., 1] / c["h"] * ph) / W
        uv[c["faces"], :, 0] = u
        uv[c["faces"], :, 1] = v
    return uv


def splat_bake(charts, tri, col, atlas, pos, src_pos, src_col, cache={}):
    W = H = atlas
    uv = build_uv(charts, tri, W)
    arr = bake_positions(uv, pos[tri].astype(np.float32), W, H)
    mask = arr[..., 3] > 0.5
    pts = arr[..., :3][mask]
    if "tree" not in cache:
        cache["tree"] = cKDTree(src_pos)
    _, nn = cache["tree"].query(pts, k=1, workers=-1)
    img = np.zeros((H, W, 3), np.uint8)
    lin = np.clip(src_col[nn], 0, 1)
    img[mask] = (linear_to_srgb(lin) * 255).astype(np.uint8)

    import cv2
    for c in charts:
        x0, y0, pw, ph = c["rect"]
        xa, ya = max(0, int(x0)), max(0, int(y0))
        xb, yb = min(W, int(x0 + pw) + 1), min(H, int(y0 + ph) + 1)
        sm = mask[ya:yb, xa:xb]
        if sm.any() and (~sm).any():
            holes = ~sm
            inds = distance_transform_edt(holes, return_distances=False, return_indices=True)
            si = img[ya:yb, xa:xb]
            si[holes] = si[inds[0][holes], inds[1][holes]]
            img[ya:yb, xa:xb] = si
            mask[ya:yb, xa:xb] = True
    med = cv2.medianBlur(img, 5)
    img[mask] = med[mask]
    for _ in range(4):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(img, (dy, dx), axis=(0, 1))
            sm = np.roll(mask, (dy, dx), axis=(0, 1))
            fill = (~mask) & sm
            img[fill] = sh[fill]
            mask |= fill
    return uv, img
