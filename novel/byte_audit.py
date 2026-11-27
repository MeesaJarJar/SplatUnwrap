"""Byte audit of a GLB: texture, UV, index, position, color, other."""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(r"D:\repos\Novel")
COMP = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def audit(path):
    raw = Path(path).read_bytes()
    _, _, length = struct.unpack_from("<III", raw, 0)
    off = 12
    clen, ctype = struct.unpack_from("<II", raw, off)
    js = json.loads(raw[off + 8:off + 8 + clen])
    views = js.get("bufferViews", [])
    acc = js.get("accessors", [])
    sizes = {"texture": 0, "uv": 0, "index": 0, "position": 0, "normal": 0,
             "color": 0, "tangent": 0, "other": 0}
    for img in js.get("images", []):
        if "bufferView" in img:
            sizes["texture"] += views[img["bufferView"]]["byteLength"]
    for mesh in js.get("meshes", []):
        for prim in mesh.get("primitives", []):
            for name, ai in prim.get("attributes", {}).items():
                a = acc[ai]
                n = a["count"] * NCOMP[a["type"]] * COMP[a["componentType"]]
                key = ("uv" if name.startswith("TEXCOORD") else
                       "color" if name.startswith("COLOR") else
                       "position" if name == "POSITION" else
                       "normal" if name == "NORMAL" else
                       "tangent" if name == "TANGENT" else "other")
                sizes[key] += n
            if "indices" in prim:
                a = acc[prim["indices"]]
                sizes["index"] += a["count"] * COMP[a["componentType"]]
    total = len(raw)
    used = sum(sizes.values())
    sizes["other"] += max(0, total - used)
    return total, sizes, js


def main():
    files = sys.argv[1:]
    if not files:
        files = [str(p) for p in (ROOT / "dist").glob("*.glb")]
    for f in files:
        total, s, js = audit(f)
        print(f"{Path(f).name:34} total {total/1e6:6.2f} MB  "
              f"tex {s['texture']/1e6:5.2f}  uv {s['uv']/1e6:5.2f}  "
              f"idx {s['index']/1e6:5.2f}  pos {s['position']/1e6:5.2f}  "
              f"col {s['color']/1e6:5.2f}  other {s['other']/1e6:5.2f}")


if __name__ == "__main__":
    main()
