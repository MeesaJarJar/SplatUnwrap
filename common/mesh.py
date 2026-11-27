"""Shared mesh / GLB / color / topology utilities for the Novel lab."""
from __future__ import annotations

import json
import struct
from dataclasses import dataclass

import numpy as np

CTYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
         5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


# ----------------------------------------------------------------------------- GLB read
def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError("not a GLB")
    off, js, binary = 12, None, None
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


def _accessor(g, binary, idx):
    a = g["accessors"][idx]
    bv = g["bufferViews"][a["bufferView"]]
    dtype = np.dtype(CTYPE[a["componentType"]])
    n = NCOMP[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or (dtype.itemsize * n)
    arr = np.ndarray(shape=(a["count"], n), dtype=dtype, buffer=binary,
                     offset=off, strides=(stride, dtype.itemsize)).copy()
    if a.get("normalized") and dtype.kind in "iu":
        arr = arr.astype(np.float32) / np.iinfo(dtype).max
    return arr


def load_glb_mesh(path):
    """Return dict(pos float32 (V,3), tri int32 (F,3), col float32 (V,3)|None)."""
    g, binary = read_glb(path)
    pos_all, tri_all, col_all = [], [], []
    vbase = 0
    for mesh in g["meshes"]:
        for prim in mesh["primitives"]:
            attrs = prim["attributes"]
            if "POSITION" not in attrs:
                continue
            pos = _accessor(g, binary, attrs["POSITION"]).astype(np.float32)
            if "indices" in prim:
                tri = _accessor(g, binary, prim["indices"]).reshape(-1, 3).astype(np.int32)
            else:
                tri = np.arange(len(pos), dtype=np.int32).reshape(-1, 3)
            col = None
            if "COLOR_0" in attrs:
                col = _accessor(g, binary, attrs["COLOR_0"]).astype(np.float32)[:, :3]
            pos_all.append(pos)
            tri_all.append(tri + vbase)
            if col is not None:
                col_all.append(col)
            vbase += len(pos)
    pos = np.concatenate(pos_all, 0)
    tri = np.concatenate(tri_all, 0)
    col = np.concatenate(col_all, 0) if len(col_all) == len(pos_all) else None
    return {"pos": pos, "tri": tri, "col": col}


# ----------------------------------------------------------------------------- GLB write
def write_glb(path, pos, uv, tri, png_bytes, name="unwrapped",
              image_mime="image/png"):
    pos = np.ascontiguousarray(pos, np.float32)
    uv = np.ascontiguousarray(uv, np.float32)
    tri = np.ascontiguousarray(tri, np.uint32).reshape(-1)
    if len(pos) >= 2**32:
        raise ValueError("too many vertices for uint32")

    blobs, views = [], []

    def add_view(raw, target=None):
        off = sum(len(b) for b in blobs)
        pad = (-off) % 4
        if pad:
            blobs.append(b"\0" * pad)
            off += pad
        blobs.append(raw)
        v = {"buffer": 0, "byteOffset": off, "byteLength": len(raw)}
        if target is not None:
            v["target"] = target
        views.append(v)
        return len(views) - 1

    v_pos = add_view(pos.tobytes(), 34962)
    v_uv = add_view(uv.tobytes(), 34962)
    v_idx = add_view(tri.tobytes(), 34963)
    v_img = add_view(png_bytes)

    js = {
        "asset": {"version": "2.0", "generator": "Novel lab / Fisher Atlas"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{
            "attributes": {"POSITION": 0, "TEXCOORD_0": 1},
            "indices": 2, "material": 0, "mode": 4}]}],
        "materials": [{
            "name": "baked_diffuse",
            "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0},
                "metallicFactor": 0.0, "roughnessFactor": 1.0},
            "extensions": {"KHR_materials_unlit": {}},
            "doubleSided": True}],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [{"magFilter": 9729, "minFilter": 9987,
                      "wrapS": 33071, "wrapT": 33071}],
        "images": [{"bufferView": v_img, "mimeType": image_mime}],
        "accessors": [
            {"bufferView": v_pos, "componentType": 5126, "count": int(len(pos)),
             "type": "VEC3", "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
            {"bufferView": v_uv, "componentType": 5126, "count": int(len(uv)),
             "type": "VEC2"},
            {"bufferView": v_idx, "componentType": 5125, "count": int(len(tri)),
             "type": "SCALAR"},
        ],
        "bufferViews": views,
        "buffers": [{"byteLength": sum(len(b) for b in blobs)}],
        "extensionsUsed": ["KHR_materials_unlit"],
    }
    js_bytes = json.dumps(js, separators=(",", ":")).encode("utf-8")
    js_pad = (-len(js_bytes)) % 4
    js_bytes += b" " * js_pad
    bin_bytes = b"".join(blobs)
    bin_pad = (-len(bin_bytes)) % 4
    bin_bytes += b"\0" * bin_pad

    total = 12 + 8 + len(js_bytes) + 8 + len(bin_bytes)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js_bytes), 0x4E4F534A))
        f.write(js_bytes)
        f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
        f.write(bin_bytes)


# ----------------------------------------------------------------------------- color
def srgb_to_linear(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, np.float32), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)


def linear_rgb_to_oklab(c):
    c = np.asarray(c, np.float32)
    lms = c @ _M1.T
    lms = np.cbrt(np.maximum(lms, 0.0))
    return lms @ _M2.T


_M1_INV = np.linalg.inv(_M1).astype(np.float32)
_M2_INV = np.linalg.inv(_M2).astype(np.float32)


def oklab_to_linear_rgb(lab):
    lab = np.asarray(lab, np.float32)
    lms_ = lab @ _M2_INV.T
    lms = np.sign(lms_) * np.abs(lms_) ** 3
    rgb = lms @ _M1_INV.T
    return np.clip(rgb, 0.0, 1.0)


def oklab_delta_e(a, b):
    return np.linalg.norm(a - b, axis=-1)


# ----------------------------------------------------------------------------- topology
@dataclass
class Topo:
    f2f: np.ndarray          # (F,3) neighbor across corner edge (v0,v1),(v1,v2),(v2,v0); -1 if none
    edge_count: np.ndarray   # count per unique undirected edge
    boundary_directed: np.ndarray  # (B,2) half-edges that have no twin inside the mesh


def build_topo(tri, nv):
    F = len(tri)
    e = np.stack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], axis=1)  # (F,3,2)
    key = np.minimum(e[..., 0], e[..., 1]).astype(np.int64) * nv + \
        np.maximum(e[..., 0], e[..., 1]).astype(np.int64)
    flat = key.reshape(-1)
    order = np.argsort(flat, kind="stable")
    sf = flat[order]
    uniq, start, count = np.unique(sf, return_index=True, return_counts=True)
    f2f = np.full((F, 3), -1, np.int32)
    two = np.nonzero(count == 2)[0]
    a = order[start[two]]
    b = order[start[two] + 1]
    fa, ca = a // 3, a % 3
    fb, cb = b // 3, b % 3
    f2f[fa, ca] = fb
    f2f[fb, cb] = fa
    bnd = count == 1
    bstart = start[bnd]
    bdir = order[bstart]
    bdir = np.stack([bdir // 3, bdir % 3], axis=1)
    return Topo(f2f=f2f, edge_count=count, boundary_directed=bdir)


def face_centroids(pos, tri):
    return pos[tri].mean(1)


def face_areas(pos, tri):
    p = pos[tri]
    return 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)


def local_frames(pos, tri):
    """Per-face local 2D coords (F,3,2) with p0=(0,0), p1=(|e01|,0)."""
    p = pos[tri].astype(np.float64)
    e1 = p[:, 1] - p[:, 0]
    e2 = p[:, 2] - p[:, 0]
    l1 = np.linalg.norm(e1, axis=1)
    l1 = np.maximum(l1, 1e-12)
    x = (e2 * e1).sum(1) / l1
    y = np.linalg.norm(np.cross(e1, e2), axis=1) / l1
    xy = np.zeros((len(tri), 3, 2))
    xy[:, 1, 0] = l1
    xy[:, 2, 0] = x
    xy[:, 2, 1] = y
    return xy


def boundary_loops(face_set, tri, f2f):
    """Ordered boundary loops (list of vertex-index arrays) of a chart (bool mask or index array)."""
    fs = np.asarray(face_set)
    if fs.dtype == bool:
        inside = fs
        faces = np.nonzero(fs)[0]
    else:
        inside = np.zeros(len(tri), bool)
        inside[fs] = True
        faces = fs
    nxt = {}
    for f in faces:
        for c in range(3):
            if f2f[f, c] < 0 or not inside[f2f[f, c]]:
                a, b = tri[f, c], tri[f, (c + 1) % 3]
                nxt.setdefault(int(a), []).append(int(b))
    loops = []
    used = set()
    for a0 in list(nxt.keys()):
        if a0 in used:
            continue
        loop = [a0]
        cur = a0
        ok = True
        while True:
            cand = nxt.get(cur, [])
            nxtv = None
            for b in cand:
                if (cur, b) not in used:
                    nxtv = b
                    break
            if nxtv is None:
                ok = False
                break
            used.add((cur, nxtv))
            if nxtv == a0:
                break
            loop.append(nxtv)
            cur = nxtv
        if ok and len(loop) >= 3:
            loops.append(np.array(loop, np.int64))
    loops.sort(key=len, reverse=True)
    return loops
