"""Write a vertex-colour GLB: POSITION + COLOR_0 + indices, no UV, no texture."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np


def _pad4(b: bytes, fill: bytes = b"\0") -> bytes:
    return b + fill * ((-len(b)) % 4)


def write_vcol_glb(path, pos, tri, colors, bits=8, rgba=True, name="vcol"):
    pos = np.ascontiguousarray(pos, np.float32)
    tri = np.ascontiguousarray(tri, np.uint32).reshape(-1)
    # glTF vertex attributes must be 4-byte aligned; VEC4 is the safe encoding.
    alpha = np.ones((len(colors), 1), np.float64)
    colors = np.concatenate([colors, alpha], 1)
    if bits == 8:
        c = np.clip(np.round(colors * 255.0), 0, 255).astype(np.uint8)
        ctype = 5121
    elif bits == 16:
        c = np.clip(np.round(colors * 65535.0), 0, 65535).astype(np.uint16)
        ctype = 5123
    else:
        raise ValueError(bits)
    c = np.ascontiguousarray(c)
    vtype = "VEC4"

    raw_pos = _pad4(pos.tobytes())
    raw_col = _pad4(c.tobytes())
    raw_idx = tri.tobytes()
    bv = []
    blobs = []
    off = 0
    for raw, target in [(raw_pos, 34962), (raw_col, 34962), (raw_idx, 34963)]:
        bv.append({"buffer": 0, "byteOffset": off, "byteLength": len(raw),
                   "target": target})
        blobs.append(raw)
        off += len(raw)
    bin_blob = _pad4(b"".join(blobs))
    js = {
        "asset": {"version": "2.0", "generator": "Novel lab / vertex colour"},
        "extensionsUsed": ["KHR_materials_unlit"],
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{
            "attributes": {"POSITION": 0, "COLOR_0": 1},
            "indices": 2, "material": 0, "mode": 4}]}],
        "materials": [{
            "name": "vertex_colour",
            "pbrMetallicRoughness": {
                "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                "metallicFactor": 0.0, "roughnessFactor": 1.0},
            "extensions": {"KHR_materials_unlit": {}},
            "doubleSided": True}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": int(len(pos)),
             "type": "VEC3", "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
            {"bufferView": 1, "componentType": ctype, "count": int(len(c)),
             "type": vtype, "normalized": True},
            {"bufferView": 2, "componentType": 5125, "count": int(len(tri)),
             "type": "SCALAR"},
        ],
        "bufferViews": bv,
        "buffers": [{"byteLength": len(bin_blob)}],
    }
    js_chunk = _pad4(json.dumps(js, separators=(",", ":")).encode("utf-8"), b" ")
    total = 12 + 8 + len(js_chunk) + 8 + len(bin_blob)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js_chunk), 0x4E4F534A))
        f.write(js_chunk)
        f.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        f.write(bin_blob)


def face_wedge(pos, tri, colors):
    p = pos[tri].reshape(-1, 3)
    t = np.arange(len(p), dtype=np.uint32).reshape(-1, 3)
    c = np.repeat(colors[tri].mean(1), 3, axis=0)
    return p, t, c
