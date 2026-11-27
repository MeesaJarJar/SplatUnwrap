"""Paintball Atlas: fixed cameras, visibility ID buffers, projection charts.

Every face is assigned to the camera that sees it most head-on.  Charts are the
camera's image plane, so there is no stretch inside a chart; seams are the
visibility boundaries.  This is the 'paintball' idea without gradient training:
the first pass is emitter placement + visibility assignment.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from novel.core import finalize
from traditional.core import project_uv

OUT = ROOT / "out/case002"


def fib_cams(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(theta) * np.sin(phi),
                     np.sin(theta) * np.sin(phi),
                     np.cos(phi)], 1)


def visibility(pos, tri, cams, S=1024):
    import moderngl
    F = len(tri)
    ctx = moderngl.create_standalone_context()
    color = ctx.texture((S, S), 4, dtype="f4")
    depth = ctx.depth_texture((S, S))
    fbo = ctx.framebuffer(color_attachments=[color], depth_attachment=depth)
    fbo.use()
    ctx.enable(moderngl.DEPTH_TEST)
    ctx.depth_func = "<"
    pc = np.ascontiguousarray(pos[tri].reshape(-1, 3), np.float32)
    ids = np.repeat(np.arange(F, dtype=np.float32), 3)
    vbo_p = ctx.buffer(pc.tobytes())
    vbo_i = ctx.buffer(ids.tobytes())
    prog = ctx.program(
        vertex_shader="""#version 330
in vec3 in_pos; in float in_id; out float v_id;
uniform vec3 right, up, view; uniform float ext, R;
void main(){
  v_id = in_id;
  float z = (dot(in_pos, view) + R) / (2.0 * R);
  gl_Position = vec4(dot(in_pos, right)/ext, dot(in_pos, up)/ext, z*2.0-1.0, 1.0);
}""",
        fragment_shader="""#version 330
in float v_id; out vec4 f;
void main(){ f = vec4(v_id, 0.0, 0.0, 1.0); }""")
    vao = ctx.vertex_array(prog, [(vbo_p, "3f", "in_pos"), (vbo_i, "f", "in_id")])
    cen = pos[tri].mean(1)
    R = float(np.linalg.norm(pos, axis=1).max()) * 1.05
    vis = np.zeros((F, len(cams)), bool)
    for ci, c in enumerate(cams):
        view = -c
        up0 = np.array([0.0, 1.0, 0.0]) if abs(view[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        right = np.cross(view, up0)
        right /= np.linalg.norm(right)
        up = np.cross(right, view)
        ext = max(float(np.abs(pos @ right).max()), float(np.abs(pos @ up).max())) * 1.05
        prog["right"].value = tuple(float(x) for x in right)
        prog["up"].value = tuple(float(x) for x in up)
        prog["view"].value = tuple(float(x) for x in view)
        prog["ext"].value = ext
        prog["R"].value = R
        ctx.clear(-1.0, -1.0, -1.0, 0.0, depth=1.0)
        vao.render(moderngl.TRIANGLES, vertices=len(pc))
        raw = fbo.read(components=4, dtype="f4")
        arr = np.frombuffer(raw, np.float32).reshape(S, S, 4)[::-1]
        pix_id = arr[..., 0]
        u = (cen @ right) / ext
        v = (cen @ up) / ext
        px = np.clip(((u + 1) * 0.5 * (S - 1)).astype(int), 0, S - 1)
        py = np.clip(((1 - v) * 0.5 * (S - 1)).astype(int), 0, S - 1)
        hit = np.abs(pix_id[py, px] - np.arange(F)) < 0.5
        vis[:, ci] = hit
    vao.release()
    vbo_p.release()
    vbo_i.release()
    fbo.release()
    color.release()
    depth.release()
    ctx.release()
    return vis


def run(asset, target=150_000, atlas=4096, ncam=64):
    t0 = time.time()
    d = np.load(ROOT / f"work/{asset}_{target}.npz")
    pos, tri, col = d["pos"], d["tri"], d["col"]
    cams = fib_cams(ncam)
    print("visibility...")
    vis = visibility(pos, tri, cams)
    print("visible faces", int(vis.any(1).sum()), "/", len(tri),
          "avg cams", float(vis.sum(1).mean()), f"{time.time()-t0:.1f}s")

    p = pos[tri]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    dots = n @ cams.T
    score = np.where(vis, dots, -1e9)
    best = np.argmax(score, axis=1)
    fallback = np.argmax(dots, axis=1)
    nohit = ~vis.any(1)
    best[nohit] = fallback[nohit]
    print("charts used", len(np.unique(best)), "no-hit", int(nohit.sum()))

    charts = []
    from common.mesh import build_topo
    f2f = build_topo(tri, len(pos)).f2f
    for ci in np.unique(best):
        fs = np.nonzero(best == ci)[0]
        if len(fs) < 8:
            continue
        fset = set(int(x) for x in fs)
        seen = set()
        for s in fs:
            if int(s) in seen:
                continue
            q = [int(s)]
            seen.add(int(s))
            comp = []
            while q:
                f = q.pop()
                comp.append(f)
                for k in range(3):
                    g = int(f2f[f, k])
                    if g >= 0 and g in fset and g not in seen:
                        seen.add(g)
                        q.append(g)
            if len(comp) >= 8:
                charts.append(project_uv(pos, tri, np.array(comp), view=cams[ci]))
    print("charts", len(charts), f"{time.time()-t0:.1f}s")

    rep = finalize(f"{asset}_paintball_{target // 1000}_{atlas}", pos, tri, col, charts,
                   dict(method="paintball", cameras=int(ncam), charts=len(charts)),
                   atlas=atlas, out_dir=OUT, pad=4)
    print("elapsed", round(time.time() - t0, 1))
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", choices=["cabinet", "hippo"])
    ap.add_argument("--target", type=int, default=150_000)
    ap.add_argument("--atlas", type=int, default=4096)
    ap.add_argument("--cameras", type=int, default=64)
    a = ap.parse_args()
    run(a.asset, a.target, a.atlas, a.cameras)
