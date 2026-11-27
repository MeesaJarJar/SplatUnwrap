"""Compare preview-mesh UVs/colors against the shipped mesh and source vertex colors."""
import struct
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import (read_glb, _accessor, load_glb_mesh, linear_rgb_to_oklab,
                         srgb_to_linear, oklab_delta_e)

ROOT = Path(r"D:\repos\Novel")
SRC = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
OUTGLB = ROOT / "out/isochroma/hippogriff_isochroma_512_strips.glb"
BIN = ROOT / "out/site/preview_mesh.bin"
ATLAS = ROOT / "out/isochroma/atlas_512_strips.png"

src = load_glb_mesh(SRC)
spos, scol = src["pos"], src["col"]

g, b = read_glb(OUTGLB)
prim = g["meshes"][0]["primitives"][0]
opos = _accessor(g, b, prim["attributes"]["POSITION"]).astype(np.float32)
ouv = _accessor(g, b, prim["attributes"]["TEXCOORD_0"]).astype(np.float32)
otri = _accessor(g, b, prim["indices"]).reshape(-1, 3).astype(np.int64)

data = BIN.read_bytes()
magic, nv, nf = struct.unpack_from("<4sII", data, 0)
mn = np.frombuffer(data, "<f4", 3, 12)
mx = np.frombuffer(data, "<f4", 3, 24)
off = 36
posq = np.frombuffer(data, "<u2", nv * 3, off); off += nv * 6
uvq = np.frombuffer(data, "<u2", nv * 2, off)
ppos = mn + posq.reshape(-1, 3).astype(np.float32) / 65535 * (mx - mn)
puv = uvq.reshape(-1, 2).astype(np.float32) / 65535
print("src", spos.shape, "out", opos.shape, "preview", ppos.shape)

atlas = np.asarray(Image.open(ATLAS).convert("RGB")).astype(np.float32) / 255.0
H, W = atlas.shape[:2]


def sample(uv):
    x = np.clip(uv[:, 0], 0, 1) * W - 0.5
    y = np.clip(uv[:, 1], 0, 1) * H - 0.5
    x0 = np.clip(np.floor(x).astype(int), 0, W - 1)
    y0 = np.clip(np.floor(y).astype(int), 0, H - 1)
    fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    x1 = np.clip(x0 + 1, 0, W - 1); y1 = np.clip(y0 + 1, 0, H - 1)
    c = (atlas[y0, x0] * (1 - fx) * (1 - fy) + atlas[y0, x1] * fx * (1 - fy) +
         atlas[y1, x0] * (1 - fx) * fy + atlas[y1, x1] * fx * fy)
    return linear_rgb_to_oklab(srgb_to_linear(c))


# nearest source color for output and preview vertices
stree = cKDTree(spos)
_, osn = stree.query(opos, k=1, workers=-1)
_, psn = stree.query(ppos, k=1, workers=-1)
sok = linear_rgb_to_oklab(scol)

out_de = oklab_delta_e(sok[osn], sample(ouv))
pre_de = oklab_delta_e(sok[psn], sample(puv))
print("full-res   atlas vs source dE mean %.4f p95 %.4f" % (out_de.mean(), np.percentile(out_de, 95)))
print("preview    atlas vs source dE mean %.4f p95 %.4f" % (pre_de.mean(), np.percentile(pre_de, 95)))

# nearest shipped vertex UV for each preview vertex
otree = cKDTree(opos)
_, pn = otree.query(ppos, k=1, workers=-1)
duv = np.linalg.norm(puv - ouv[pn], axis=1)
print("preview vs nearest shipped UV: mean %.4f p95 %.4f max %.4f" %
      (duv.mean(), np.percentile(duv, 95), duv.max()))

# split by UV region
strip = puv[:, 1] < 0.12
chart = ~strip
print("preview strip n=%d dE %.4f | chart n=%d dE %.4f" %
      (strip.sum(), pre_de[strip].mean(), chart.sum(), pre_de[chart].mean()))
print("UV diff: strip %.4f | chart %.4f" %
      (duv[strip].mean(), duv[chart].mean() if chart.any() else -1))

# body region by position: central volume
body = (np.abs(ppos[:, 0]) < 0.11) & (ppos[:, 2] > -0.18) & (ppos[:, 2] < 0.20) & (ppos[:, 1] > -0.12) & (ppos[:, 1] < 0.30)
print("body-ish preview n=%d  color(src) %s  atlas %s  dE %.4f" %
      (body.sum(), sok[psn[body]].mean(0).round(3), sample(puv[body]).mean(0).round(3),
       pre_de[body].mean()))
print("body UV v mean", puv[body, 1].mean().round(4), "u mean", puv[body, 0].mean().round(4))
print("body nearest shipped UV v mean", ouv[pn[body], 1].mean().round(4),
      "u mean", ouv[pn[body], 0].mean().round(4))
