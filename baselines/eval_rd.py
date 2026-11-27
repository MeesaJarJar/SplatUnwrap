"""Rate-distortion comparison: Isochroma 1D code vs Blender Smart UV Project.
Both evaluated on the same 250k proxy, same texel budgets."""
import json, os, sys
import numpy as np
import cv2

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import (linear_rgb_to_oklab, oklab_delta_e, srgb_to_linear,
                         linear_to_srgb, oklab_to_linear_rgb)
from isochroma.pipeline import fit_isochroma, bake_rgba, sample_bilinear

P = r"D:\repos\Novel\work\proxy_smartuv.npz"
OUT = r"D:\repos\Novel\out\baseline"
os.makedirs(OUT, exist_ok=True)

import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--uv", default=P)
ap.add_argument("--tag", default="smart")
args = ap.parse_args()
P = args.uv
TAG = args.tag

d = np.load(P)
pos, tri, col, uv = d["pos"], d["tri"], d["col"], d["uv"]
ok = linear_rgb_to_oklab(col)
iso = fit_isochroma(ok, K=256)
t, lut = iso["t"], iso["lut"]
face_col = col[tri].mean(1)
face_ok = linear_rgb_to_oklab(face_col)
face_uv = uv.mean(1)
t_face = t[tri].mean(1)

print("proxy faces", len(tri), "LUT dE", iso["res"].mean(), np.percentile(iso["res"], 95))


def psnr(a, b):
    return float(10 * np.log10(1.0 / max(np.mean((a - b) ** 2), 1e-12)))


def evaluate(img_lin, u, v):
    got = linear_rgb_to_oklab(sample_bilinear(img_lin, u, v))
    de = oklab_delta_e(face_ok, got)
    mse = np.mean((sample_bilinear(img_lin, u, v) - face_col) ** 2)
    return dict(de_mean=float(de.mean()), de_p50=float(np.percentile(de, 50)),
                de_p95=float(np.percentile(de, 95)), de_max=float(de.max()),
                psnr=float(10 * np.log10(1 / max(mse, 1e-12))))


def strip_image(W, H, strip_w=512, strip_h=48):
    strip_w = min(W, strip_w)
    strip_h = min(H, strip_h)
    lin = oklab_to_linear_rgb(lut)
    s = (linear_to_srgb(lin) * 255 + 0.5).astype(np.uint8)
    vis = np.stack([np.interp(np.linspace(0, 1, strip_w),
                              np.linspace(0, 1, len(s)), s[:, c]) for c in range(3)], 1).astype(np.uint8)
    img = np.zeros((H, W, 3), np.uint8)
    img[:strip_h, :strip_w] = vis[None, :, :]
    return srgb_to_linear(img.astype(np.float32) / 255), strip_w, strip_h


rows = []
for W in (256, 512, 1024, 2048, 4096):
    ss = 4 if W <= 1024 else (2 if W == 2048 else 1)
    rgba = bake_rgba(uv.reshape(-1, 2), col[tri].reshape(-1, 3), W * ss, W * ss)
    rgb = cv2.resize(rgba[..., :3], (W, W), interpolation=cv2.INTER_AREA)
    img_smart = srgb_to_linear(rgb.astype(np.float32) / 255)
    rs = evaluate(img_smart, face_uv[:, 0], face_uv[:, 1])

    img_iso, sw, sh = strip_image(W, W)
    ui = (t_face * (sw - 1) + 0.5) / W
    vi = (sh * 0.5) / W
    ri = evaluate(img_iso, ui, np.full_like(ui, vi))

    # direct LUT lookup (no texture, lower bound)
    lut_lookup = oklab_to_linear_rgb(lut)
    # nearest-bin reconstruction at face t
    idx = np.clip((t_face * (len(lut) - 1) + 0.5).astype(int), 0, len(lut) - 1)
    direct = lut_lookup[idx]
    rd = dict(de_mean=float(oklab_delta_e(face_ok, linear_rgb_to_oklab(direct)).mean()),
              psnr=psnr(direct, face_col))

    rows.append(dict(size=W, smart=rs, iso=ri, direct=rd))
    print(f"{W:5d}  SMART dE {rs['de_mean']:.5f} p95 {rs['de_p95']:.5f} PSNR {rs['psnr']:.2f} | "
          f"ISO dE {ri['de_mean']:.5f} p95 {ri['de_p95']:.5f} PSNR {ri['psnr']:.2f} | "
          f"direct dE {rd['de_mean']:.5f} PSNR {rd['psnr']:.2f}")

with open(os.path.join(OUT, f"rd_{TAG}.json"), "w") as f:
    json.dump(rows, f, indent=2)
print("saved", os.path.join(OUT, f"rd_{TAG}.json"))
