"""Decompose the colour error chain: dense source -> retopo -> UV bake -> GLB.

The lab's reported dE is retopo-relative: baked atlas sampled at face
centroids vs the retopo's own vertex colours.  This script adds the missing
source-relative term by finding the exact closest point on the dense source
surface and interpolating its vertex colours, then measuring:

    transfer  dE(source surface, retopo vertex colour)
    bake      dE(retopo face colour, atlas sample)
    direct    dE(source surface, atlas sample)

Run: python novel/reference_chain.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from PIL import Image

ROOT = Path(r"D:\repos\Novel")
sys.path.insert(0, str(ROOT))

from common.mesh import (linear_rgb_to_oklab, load_glb_mesh, oklab_delta_e,
                         srgb_to_linear)
from isochroma.pipeline import sample_bilinear
from novel.seam_audit import load_face_uvs

OUT = ROOT / "out/case009"
SRC = Path(r"C:\Users\meesa\Downloads\Royal_hippogriff(3).glb")

CASES = [
    ("hippo 150k hybrid", "hippo_150k_colour.glb", "work/hippo_150000.npz"),
    ("hippo 150k xatlas", "hippo_150k_maxcolour.glb", "work/hippo_150000.npz"),
    ("hippo 150k sixchart", "hippo_150k_sixchart.glb", "work/hippo_150000.npz"),
    ("hippo 10k hybrid", "hippo_10k.glb", "work/hippo_10000.npz"),
]

BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"


def align(src_pos, dst_pos):
    """Translation that maps the source bbox centre onto the retopo's."""
    return ((dst_pos.min(0) + dst_pos.max(0)) / 2
            - (src_pos.min(0) + src_pos.max(0)) / 2).astype(np.float32)


def closest_source_colour(mesh, src_col, pts):
    """Exact closest point on the source surface + barycentric vertex colour."""
    cp, dist, fid = trimesh.proximity.closest_point(mesh, pts)
    v0 = mesh.vertices[mesh.faces[fid, 0]]
    v1 = mesh.vertices[mesh.faces[fid, 1]]
    v2 = mesh.vertices[mesh.faces[fid, 2]]
    e0, e1, e2 = v1 - v0, v2 - v0, cp - v0
    d00 = (e0 * e0).sum(1); d01 = (e0 * e1).sum(1); d11 = (e1 * e1).sum(1)
    d20 = (e2 * e0).sum(1); d21 = (e2 * e1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-20)
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    b0 = 1.0 - b1 - b2
    w = np.stack([b0, b1, b2], 1)
    # degenerate source triangles can produce out-of-range weights; project back
    w = np.clip(w, 0.0, None)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-20)
    w = w[:, :, None]
    cols = (src_col[mesh.faces[fid]] * w).sum(1)
    return cols.astype(np.float32), dist


def atlas_colour(glb, npz):
    uvf, pos, tri, col, px = load_face_uvs(glb, npz)
    m = trimesh.load(str(glb), process=False)
    if hasattr(m, "geometry"):
        m = list(m.geometry.values())[0]
    img = getattr(m.visual.material, "baseColorTexture", None)
    if img is None:
        img = getattr(m.visual.material, "image", None)
    if img is None:
        raise RuntimeError(f"no texture in {glb}")
    arr = np.asarray(img.convert("RGB"), np.float32) / 255.0
    lin = srgb_to_linear(arr)
    face_uv = uvf.mean(1)
    return sample_bilinear(lin, face_uv[:, 0], face_uv[:, 1]), uvf, pos, tri, col


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 10.0 * np.log10(1.0 / max(mse, 1e-12))


def main():
    src = load_glb_mesh(SRC)
    sp, sc = src["pos"], src["col"]
    print("source", sp.shape, "tris", src["tri"].shape)

    rows = []
    cache = {}
    for label, glb_name, npz_name in CASES:
        glb = ROOT / "dist" / glb_name
        npz = ROOT / npz_name
        if npz_name not in cache:
            d = np.load(npz)
            cache[npz_name] = (d["pos"], d["tri"], d["col"])
        dpos, dtri, dcol = cache[npz_name]

        if "mesh" not in cache:
            off = align(sp, dpos)
            cache["off"] = off
            cache["mesh"] = trimesh.Trimesh(vertices=sp + off, faces=src["tri"],
                                            process=False)
            cache["sc"] = sc
        off, mesh = cache["off"], cache["mesh"]

        # source surface at retopo vertices and face centroids
        vcol, vdist = closest_source_colour(mesh, cache["sc"], dpos)
        cent = dpos[dtri].mean(1)
        ccol, cdist = closest_source_colour(mesh, cache["sc"], cent)

        # atlas sample at the same face centroids
        acol, uvf, apos, atri, acolref = atlas_colour(glb, npz)
        face_col = dcol[dtri].mean(1)

        transfer_v = oklab_delta_e(linear_rgb_to_oklab(vcol),
                                   linear_rgb_to_oklab(dcol))
        transfer_f = oklab_delta_e(linear_rgb_to_oklab(ccol),
                                   linear_rgb_to_oklab(face_col))
        bake = oklab_delta_e(linear_rgb_to_oklab(face_col),
                             linear_rgb_to_oklab(acol))
        direct = oklab_delta_e(linear_rgb_to_oklab(ccol),
                               linear_rgb_to_oklab(acol))
        rows.append(dict(
            case=label, glb=glb_name, npz=npz_name,
            transfer_vertex=float(transfer_v.mean()),
            transfer_vertex_p95=float(np.percentile(transfer_v, 95)),
            transfer_face=float(transfer_f.mean()),
            bake=float(bake.mean()), bake_p95=float(np.percentile(bake, 95)),
            direct=float(direct.mean()),
            source_dist_v=float(np.median(vdist)),
            source_dist_f=float(np.median(cdist)),
            de_p95=float(np.percentile(direct, 95)),
            psnr_bake=psnr(face_col, acol),
            psnr_direct=psnr(ccol, acol),
            psnr_transfer=psnr(ccol, face_col),
        ))
        print(f"{label:22} transfer_v {transfer_v.mean():.5f} "
              f"transfer_f {transfer_f.mean():.5f} bake {bake.mean():.5f} "
              f"direct {direct.mean():.5f} p95 {np.percentile(direct, 95):.5f} "
              f"PSNR {psnr(ccol, acol):.2f} dB")

    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(OUT / "reference_chain.json", "w"), indent=2)

    labels = [r["case"] for r in rows]
    transfer = [r["transfer_face"] for r in rows]
    bake = [r["bake"] for r in rows]
    direct = [r["direct"] for r in rows]

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(10.5, 5.1), dpi=150)
    ax.set_facecolor(BG)
    y = np.arange(len(rows))[::-1]
    h = 0.26
    ax.barh(y + h, transfer, height=h, color="#5a7fb5", label="transfer  source → retopo")
    ax.barh(y, bake, height=h, color=GOLD, label="bake  retopo → atlas")
    ax.barh(y - h, direct, height=h, color="#b5544a", label="direct  source → atlas")
    for yy, t, b, d in zip(y, transfer, bake, direct):
        ax.text(t, yy + h, f" {t:.4f}", va="center", color=MUTED, fontsize=7)
        ax.text(b, yy, f" {b:.4f}", va="center", color=MUTED, fontsize=7)
        ax.text(d, yy - h, f" {d:.4f}", va="center", color=MUTED, fontsize=7)
    ax.set_yticks(y); ax.set_yticklabels(labels, color=TEXT, fontsize=8)
    ax.set_xlabel("mean ΔE (Oklab, lower is better)", color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="x", color="#1a1c20", lw=0.6)
    ax.set_xlim(0, max(direct) * 1.10)
    ax.legend(frameon=False, labelcolor=MUTED, fontsize=8, ncol=3,
              loc="upper center", bbox_to_anchor=(0.5, -0.17))
    fig.suptitle("SOURCE → RETOPO → ATLAS", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=15, fontweight="bold")
    fig.text(0.03, 0.925,
             "Exact closest-point source colour; atlas sampled at the same face centroids.",
             color=MUTED, fontsize=8)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(OUT / "reference_chain.png", facecolor=BG,
                bbox_inches="tight", pad_inches=0.25)
    print("wrote", OUT / "reference_chain.png")


if __name__ == "__main__":
    main()
