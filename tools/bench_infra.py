import json, os, struct, sys, time
import numpy as np

GLB = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
OUT = r"D:\repos\Novel\work"
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, r"D:\repos\Novel\tools")

t0 = time.time()


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    off = 12
    js, binary = None, None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        off += 8
        chunk = data[off:off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            binary = chunk
    return js, binary


CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
      5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def accessor(g, binary, idx):
    a = g["accessors"][idx]
    bv = g["bufferViews"][a["bufferView"]]
    dtype = np.dtype(CT[a["componentType"]])
    n = NC[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or (dtype.itemsize * n)
    return np.ndarray(shape=(a["count"], n), dtype=dtype, buffer=binary,
                      offset=off, strides=(stride, dtype.itemsize))


g, binary = read_glb(GLB)
prim = g["meshes"][0]["primitives"][0]
pos = accessor(g, binary, prim["attributes"]["POSITION"]).astype(np.float32)
col = accessor(g, binary, prim["attributes"]["COLOR_0"]).astype(np.float32)
tri = accessor(g, binary, prim["indices"]).reshape(-1, 3).astype(np.int32)
print("loaded %.1fs  V=%d F=%d" % (time.time() - t0, len(pos), len(tri)))
print("color percentiles (luma):")
luma = 0.2126 * col[:, 0] + 0.7152 * col[:, 1] + 0.0722 * col[:, 2]
print(np.percentile(luma, [0, 1, 5, 25, 50, 75, 95, 99, 100]).round(5))

# ---- decimate with fast_simplification ----
import fast_simplification
TARGET = 250_000
t = time.time()
v2, f2 = fast_simplification.simplify(pos, tri, target_reduction=1.0 - TARGET / len(tri))
print("simplify %.1fs  V=%d F=%d" % (time.time() - t, len(v2), len(f2)))

# ---- transfer colors by nearest vertex ----
from scipy.spatial import cKDTree
t = time.time()
tree = cKDTree(pos)
dist, nn = tree.query(v2, k=1, workers=-1)
pcol = col[nn]
print("color-kdtree %.1fs  max dist %.6f  mean %.6f" % (time.time() - t, dist.max(), dist.mean()))
print("proxy color luma median", np.median(0.2126 * pcol[:, 0] + 0.7152 * pcol[:, 1] + 0.0722 * pcol[:, 2]))

np.savez_compressed(os.path.join(OUT, "proxy_raw.npz"), pos=v2, tri=f2, col=pcol,
                    src_pos=pos[:1], src_tri=tri[:1])
print("saved proxy_raw.npz")

# ---- closest point from full-res face centroids to proxy (Open3D) ----
import open3d as o3d
t = time.time()
scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(o3d.t.geometry.TriangleMesh(
    o3d.core.Tensor(v2.astype(np.float32)), o3d.core.Tensor(f2.astype(np.uint32))))
print("rt scene %.1fs" % (time.time() - t))

N = 5_753_588
cent = pos[tri].mean(1).astype(np.float32)
t = time.time()
ans = scene.compute_closest_points(o3d.core.Tensor(cent))
q = ans["points"].numpy()
fid = ans["primitive_ids"].numpy()
print("closest points %.1fs  faces %s  sample fid %s" % (time.time() - t, fid.shape, fid[:5]))
print("mean dist to proxy %.6f" % np.linalg.norm(q - cent, axis=1).mean())

# ---- moderngl 4K bake throughput ----
import moderngl
t = time.time()
ctx = moderngl.create_standalone_context()
fbo = ctx.simple_framebuffer((4096, 4096), components=4)
fbo.use()
ctx.clear(0, 0, 0, 0)
prog = ctx.program(
    vertex_shader="""
#version 330
in vec2 in_uv; in vec3 in_col; out vec3 v_col;
void main(){ v_col = in_col; gl_Position = vec4(in_uv*2.0-1.0, 0.0, 1.0); }
""",
    fragment_shader="""
#version 330
in vec3 v_col; out vec4 f;
void main(){ f = vec4(v_col, 1.0); }
""")
print("gl setup %.1fs" % (time.time() - t))

CH = 1_000_000
rng = np.random.default_rng(0)
t = time.time()
for s in range(0, len(tri), CH):
    ft = tri[s:s + CH]
    n = len(ft) * 3
    vv = pos[ft].reshape(-1, 3)
    uv = rng.random((n, 2), dtype=np.float32)
    cc = col[ft].reshape(-1, 3)
    vbo = ctx.buffer(np.hstack([uv, cc]).astype(np.float32).tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "2f 3f", "in_uv", "in_col")])
    vao.render(moderngl.TRIANGLES, vertices=n)
    vbo.release(); vao.release()
print("bake 4K chunks %.1fs" % (time.time() - t))
buf = fbo.read(components=3)
print("readback bytes", len(buf))
fbo.release(); ctx.release()
print("TOTAL %.1fs" % (time.time() - t0))
