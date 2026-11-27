"""Build dist/: the six shippable assets plus a machine-readable manifest."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"D:\repos\Novel")
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)

ASSETS = {
    "cabinet_150k.glb": dict(
        src=ROOT / "out/case003/c3_paintball_150_4096.glb",
        asset="cabinet", budget="150k", goal="colour",
        method="paintball v4", de=0.00324, psnr=45.91,
        charts=27, seam=0.39, overlap=0.005, mb=7.1,
        note="best cabinet; perceptual winner (SSIM 0.9879 / LPIPS 0.0150)"),
    "cabinet_10k.glb": dict(
        src=ROOT / "out/case002/k10_hidetree_2048.glb",
        asset="cabinet", budget="10k", goal="game",
        method="HideTree 2K", de=0.0058, psnr=38.5,
        charts=None, seam=None, overlap=None, mb=1.1,
        note="game prop; 2K atlas"),
    "hippo_150k_colour.glb": dict(
        src=ROOT / "out/case004/hippo_hybrid_maxrects_4096.glb",
        asset="hippogriff", budget="150k", goal="colour",
        method="hybrid 64 + MaxRects", de=0.00963, psnr=35.71,
        charts=334, seam=5.24, overlap=0.037, mb=8.7,
        note="best balanced colour; 46.6% UV coverage; SSIM 0.9798 / LPIPS 0.0151"),
    "hippo_150k_maxcolour.glb": dict(
        src=ROOT / "out/case006/hippo_xatlas_4096.glb",
        asset="hippogriff", budget="150k", goal="maxcolour",
        method="xatlas", de=0.00307, psnr=48.38,
        charts=2382, seam=10.30, overlap=0.0002, mb=8.6,
        note="maximum colour; 2,382 charts; SSIM 0.9823 / LPIPS 0.0134"),
    "hippo_150k_sixchart.glb": dict(
        src=ROOT / "out/case008/ldp_hippo_eq_s3_c1_4096.glb",
        asset="hippogriff", budget="150k", goal="sixchart",
        method="layered depth panorama", de=0.01620, psnr=31.46,
        charts=6, seam=3.91, overlap=3.14, mb=6.0,
        note="6 charts / 187 islands; clean structural alternative"),
    "hippo_150k_colour_jpeg.glb": dict(
        src=ROOT / "out/case006/hippo_150k_colour_jpeg.glb",
        asset="hippogriff", budget="150k", goal="compact",
        method="hybrid 64 + MaxRects + JPEG90", de=0.01202, psnr=35.66,
        charts=334, seam=5.24, overlap=0.037, mb=4.9,
        note="44% smaller; SSIM 0.9795 / LPIPS 0.0152"),
    "hippo_150k_clean.glb": dict(
        src=ROOT / "out/case002/hippo_conformal_repair_150_4096.glb",
        asset="hippogriff", budget="150k", goal="clean",
        method="conformal + repair", de=0.0170, psnr=31.0,
        charts=14, seam=1.19, overlap=0.008, mb=5.8,
        note="cleanest and smallest; 14 charts"),
    "hippo_150k_readable.glb": dict(
        src=ROOT / "out/case004/hippo_reeb_150_4096.glb",
        asset="hippogriff", budget="150k", goal="readable",
        method="Reeb anatomy", de=0.01795, psnr=30.8,
        charts=15, seam=1.11, overlap=0.087, mb=6.4,
        note="named anatomical charts; cleanest seam"),
    "hippo_10k.glb": dict(
        src=ROOT / "out/case005/hippo10_hybrid_c64_2048.glb",
        asset="hippogriff", budget="10k", goal="game",
        method="hybrid 64 @2K", de=0.01353, psnr=33.48,
        charts=88, seam=11.80, overlap=0.19, mb=1.3,
        note="10k game asset; 88 charts"),
    "hippo_150k_vertex.glb": dict(
        src=ROOT / "out/case009/vcol/hippo150_vcol8.glb",
        asset="hippogriff", budget="150k", goal="vertex",
        method="vertex colour 8-bit", de=None, psnr=None,
        charts=0, seam=0, overlap=0, mb=3.0,
        note="3.0 MB no UV/texture; SSIM 0.9806 / LPIPS 0.0135"),
    "hippo_10k_vertex.glb": dict(
        src=ROOT / "out/case009/vcol/hippo10_vcol8.glb",
        asset="hippogriff", budget="10k", goal="vertex",
        method="vertex colour 8-bit", de=None, psnr=None,
        charts=0, seam=0, overlap=0, mb=0.2,
        note="0.20 MB no UV/texture; SSIM 0.9480 / LPIPS 0.0590"),
    "hippo_150k_vertex16.glb": dict(
        src=ROOT / "out/case009/transfer/hippo150_bary16.glb",
        asset="hippogriff", budget="150k", goal="vertex16",
        method="surface barycentric, 16-bit", de=None, psnr=None,
        charts=0, seam=0, overlap=0, mb=3.3,
        note="3.3 MB; SSIM 0.9919 / LPIPS 0.0116; direct dE 0.0091"),
    "hippo_10k_vertex16.glb": dict(
        src=ROOT / "out/case009/transfer/hippo10_bary16.glb",
        asset="hippogriff", budget="10k", goal="vertex16",
        method="surface barycentric, 16-bit", de=None, psnr=None,
        charts=0, seam=0, overlap=0, mb=0.22,
        note="0.22 MB; SSIM 0.9539 / LPIPS 0.0565; direct dE 0.0261"),
    "cabinet_150k_vertex.glb": dict(
        src=ROOT / "out/case009/vcol/cabinet150_vcol8.glb",
        asset="cabinet", budget="150k", goal="vertex",
        method="vertex colour 8-bit", de=None, psnr=None,
        charts=0, seam=0, overlap=0, mb=3.0,
        note="3.0 MB no UV/texture; SSIM 0.9875 / LPIPS 0.0132"),
    "cabinet_10k_vertex.glb": dict(
        src=ROOT / "out/case009/vcol/cabinet10_vcol8.glb",
        asset="cabinet", budget="10k", goal="vertex",
        method="vertex colour 8-bit", de=None, psnr=None,
        charts=0, seam=0, overlap=0, mb=0.2,
        note="0.20 MB no UV/texture"),
    "hippo_150k_packed.glb": dict(
        src=ROOT / "out/case009/compress/hippo150_2k_webp_draco.glb",
        asset="hippogriff", budget="150k", goal="packed",
        method="hybrid + WebP90 + Draco @2K", de=None, psnr=None,
        charts=334, seam=5.24, overlap=0.037, mb=0.64,
        note="0.64 MB; SSIM 0.9799 / LPIPS 0.0154; needs Draco + WebP"),
    "hippo_10k_packed.glb": dict(
        src=ROOT / "out/case009/compress/hippo10_1k_webp_draco.glb",
        asset="hippogriff", budget="10k", goal="packed",
        method="hybrid + WebP90 + Draco @1K", de=None, psnr=None,
        charts=88, seam=11.80, overlap=0.19, mb=0.10,
        note="0.10 MB; SSIM 0.9474 / LPIPS 0.0553; needs Draco + WebP"),
    "cabinet_150k_packed.glb": dict(
        src=ROOT / "out/case009/compress/cabinet150_2k_webp_draco.glb",
        asset="cabinet", budget="150k", goal="packed",
        method="paintball + WebP90 + Draco @2K", de=None, psnr=None,
        charts=27, seam=0.39, overlap=0.005, mb=0.59,
        note="0.59 MB; SSIM 0.9868 / LPIPS 0.0161; needs Draco + WebP"),
}


def main():
    for stale in DIST.glob("*.glb"):
        if stale.name not in ASSETS:
            stale.unlink()
            print("removed stale", stale.name)
    manifest = {}
    for name, meta in ASSETS.items():
        src = meta["src"]
        if not src.exists():
            print("MISSING", src)
            continue
        dst = DIST / name
        shutil.copy2(src, dst)
        item = {k: v for k, v in meta.items() if k != "src"}
        item["file"] = name
        item["mb"] = round(dst.stat().st_size / 1e6, 2)
        manifest[name] = item
        print("copied", name, item["mb"], "MB")

    (DIST / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print("wrote", DIST / "manifest.json")


if __name__ == "__main__":
    main()
