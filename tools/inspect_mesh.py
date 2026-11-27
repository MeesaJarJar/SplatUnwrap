import json, os, struct, sys, time
import numpy as np

GLB = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"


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
    arr = np.ndarray(shape=(a["count"], n), dtype=dtype, buffer=binary,
                     offset=off, strides=(stride, dtype.itemsize))
    return arr, a


t0 = time.time()
g, binary = read_glb(GLB)
prim = g["meshes"][0]["primitives"][0]
print("load+parse %.2fs" % (time.time() - t0))

pos, pa = accessor(g, binary, prim["attributes"]["POSITION"])
col, ca = accessor(g, binary, prim["attributes"]["COLOR_0"])
idx, ia = accessor(g, binary, prim["indices"])
print("POSITION", pos.shape, pos.dtype, "min", pos.min(0), "max", pos.max(0))
print("COLOR_0", col.shape, col.dtype, "normalized", ca.get("normalized"), "min", col.min(0), "max", col.max(0))
print("INDICES", idx.shape, idx.dtype, "min", idx.min(), "max", idx.max(), "max vertex", len(pos) - 1)
print("material:", json.dumps(g["materials"][0])[:300])
print("extensions:", g.get("extensionsUsed"))

tri = idx.reshape(-1, 3).astype(np.int64)
print("tris", tri.shape)

# edge manifold statistics (vectorized, chunked to bound memory)
V = len(pos)
und = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], axis=0), axis=1)
key = und[:, 0].astype(np.int64) * V + und[:, 1]
uniq, counts = np.unique(key, return_counts=True)
print("unique edges", len(uniq), "boundary(count=1)", int((counts == 1).sum()),
      "nonmanifold(count>2)", int((counts > 2).sum()), "max valence", int(counts.max()))

# connected components via union-find on vertex graph (only boundary-free edges matter for manifoldness)
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
rows = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]])
cols = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]])
adj = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(V, V))
adj = adj.tocsr()
print("adjacency built %.2fs" % (time.time() - t0))

ncomp, labels = connected_components(adj, directed=False)
sizes = np.bincount(labels)
print("components", ncomp, "largest", np.sort(sizes)[-5:][::-1], "singleton-ish", int((sizes == 1).sum()))
del adj

# color stats in the dominant component
c = col.astype(np.float32)
if col.dtype == np.uint16:
    c /= 65535.0
elif col.dtype == np.uint8:
    c /= 255.0
print("color float range", c.min(), c.max(), "mean", c.mean(0))
print("first 5 colors", c[:5])

# geometric scale / triangle size
e = pos[tri[:, 0]] - pos[tri[:, 1]]
e2 = pos[tri[:, 1]] - pos[tri[:, 2]]
area = 0.5 * np.linalg.norm(np.cross(e, e2), axis=1)
print("surface area", area.sum(), "tri area median", np.median(area), "mean", area.mean(),
      "min", area.min(), "max", area.max())

# gpu
import torch
print("torch cuda:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
try:
    import moderngl
    ctx = moderngl.create_standalone_context()
    print("moderngl ok:", ctx.info.get("GL_RENDERER"), "|", ctx.info.get("GL_VERSION"))
    ctx.release()
except Exception as ex:
    print("moderngl standalone failed:", repr(ex))

for m in ["fast_simplification", "embreex", "pyembree", "igl", "pymeshlab"]:
    import importlib.util
    print(m, bool(importlib.util.find_spec(m)))
