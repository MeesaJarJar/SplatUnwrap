"""Decode the web preview binary into a GLB so Blender can render it for comparison."""
from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import write_glb

ROOT = Path(r"D:\repos\Novel")
BIN = ROOT / "out/site/preview_mesh.bin"
ATLAS = ROOT / "out/isochroma/atlas_512_map.png"
OUT = ROOT / "work/preview_mesh.glb"

data = BIN.read_bytes()
magic, nv, nf = struct.unpack_from("<4sII", data, 0)
assert magic == b"NVP1"
mn = np.frombuffer(data, "<f4", 3, 12)
mx = np.frombuffer(data, "<f4", 3, 24)
off = 36
posq = np.frombuffer(data, "<u2", nv * 3, off); off += nv * 6
uvq = np.frombuffer(data, "<u2", nv * 2, off); off += nv * 4
off = (off + 3) & ~3
idx = np.frombuffer(data, "<u4", nf * 3, off).reshape(-1, 3)

pos = mn + posq.reshape(-1, 3).astype(np.float32) / 65535.0 * (mx - mn)
uv = uvq.reshape(-1, 2).astype(np.float32) / 65535.0
print("preview", pos.shape, uv.shape, idx.shape, "uv range", uv.min(0), uv.max(0))

write_glb(OUT, pos, uv, idx.astype(np.uint32),
          ATLAS.read_bytes(), name="preview")
print("wrote", OUT, OUT.stat().st_size / 1e6, "MB")
