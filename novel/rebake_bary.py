"""Rebake the hybrid atlas with surface-barycentric vertex colours.

Keeps the shipped UV layout, replaces only the colour transfer, and compares:
  old atlas (NN colours)   4K / 2K WebP+Draco
  bary atlas               4K / 2K WebP+Draco
  bary vertex              16-bit
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image
from scipy.ndimage import distance_transform_edt

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import (linear_rgb_to_oklab, load_glb_mesh, oklab_delta_e,
                         srgb_to_linear, write_glb)
from isochroma.pipeline import bake_rgba, sample_bilinear
from novel.reference_chain import align, closest_source_colour
from novel.seam_audit import load_face_uvs

OUT = ROOT / "out/case009/rebake"
OUT.mkdir(parents=True, exist_ok=True)
SRC = Path(r"C:\Users\meesa\Downloads\Royal_hippogriff(3).glb")
GLB = ROOT / "dist/hippo_150k_colour.glb"
NPZ = ROOT / "work/hippo_150000.npz"


def fill_and_save(img, path, size=None):
    rgb = img[..., :3].copy()
    mask = img[..., 3] > 16
    med = cv2.medianBlur(rgb, 5)
    rgb[mask] = med[mask]
    inds = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    rgb[~mask] = rgb[inds[0][~mask], inds[1][~mask]]
    if size is not None and size != rgb.shape[0]:
        rgb = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA)
    Image.fromarray(rgb).save(path, optimize=True)
    return rgb


def direct_de(png, uvf, tri, true_c):
    lin = srgb_to_linear(np.asarray(Image.open(png).convert("RGB"), np.float32) / 255.0)
    got = sample_bilinear(lin, uvf.mean(1)[:, 0], uvf.mean(1)[:, 1])
    de = oklab_delta_e(linear_rgb_to_oklab(true_c), linear_rgb_to_oklab(got))
    mse = float(np.mean((got - true_c) ** 2))
    return float(de.mean()), float(np.percentile(de, 95)), float(10 * np.log10(1 / max(mse, 1e-12)))


def main():
    d = np.load(NPZ)
    pos, tri, old = d["pos"], d["tri"], d["col"]
    uvf, _, _, _, _ = load_face_uvs(GLB, NPZ)

    src = load_glb_mesh(SRC)
    off = align(src["pos"], pos)
    mesh = trimesh.Trimesh(vertices=src["pos"] + off, faces=src["tri"], process=False)
    bary, _ = closest_source_colour(mesh, src["col"], pos)
    true_c, _ = closest_source_colour(mesh, src["col"], pos[tri].mean(1))

    # bake the old and new colours through the same UV layout
    W = 4096
    old_img = bake_rgba(uvf.reshape(-1, 2), old[tri].reshape(-1, 3), W, W)
    bary_img = bake_rgba(uvf.reshape(-1, 2), bary[tri].reshape(-1, 3), W, W)
    old_png = OUT / "hippo150_old_atlas.png"
    bary_png = OUT / "hippo150_bary_atlas.png"
    fill_and_save(old_img, old_png)
    fill_and_save(bary_img, bary_png)

    # split vertices the same way finalize() does
    vid = tri.reshape(-1).astype(np.int64)
    uvf_flat = uvf.reshape(-1, 2)
    rows = np.stack([vid, np.round(uvf_flat[:, 0] * 1e6).astype(np.int64),
                     np.round(uvf_flat[:, 1] * 1e6).astype(np.int64)], 1)
    _, first, inv = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    out_pos = pos[vid[first]]
    out_uv = uvf_flat[first]
    out_tri = inv.reshape(-1, 3).astype(np.uint32)

    glb = OUT / "hippo150_bary_atlas.glb"
    write_glb(glb, out_pos, out_uv, out_tri, bary_png.read_bytes(), name="hippo150_bary_atlas")
    print("wrote", glb, round(glb.stat().st_size / 1e6, 2), "MB")

    rows_out = []
    for name, png in [("old atlas 4K", old_png), ("bary atlas 4K", bary_png)]:
        de, p95, ps = direct_de(png, uvf, tri, true_c)
        rows_out.append(dict(name=name, de=de, p95=p95, psnr=ps,
                             mb=round(png.stat().st_size / 1e6, 2)))
        print(f"{name:16} dE {de:.5f} p95 {p95:.5f} PSNR {ps:.2f} dB")
    json.dump(rows_out, open(OUT / "rebake.json", "w"), indent=2)


if __name__ == "__main__":
    main()
