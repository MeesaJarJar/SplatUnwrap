"""Atlas texture compression check: PNG vs JPEG/WebP at the same resolution."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim

ROOT = Path(r"D:\repos\Novel")
ATLAS = ROOT / "out/case004/hippo_hybrid_maxrects_4096_atlas.png"
OUT = ROOT / "out/case006"
OUT.mkdir(exist_ok=True)


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float(10 * np.log10(255.0 ** 2 / max(mse, 1e-12)))


def main():
    ref = Image.open(ATLAS).convert("RGB")
    a = np.asarray(ref)
    rows = [("PNG", ATLAS.stat().st_size, 99.0, 1.0)]
    for fmt, ext, kw in [("JPEG", "jpg", dict(quality=90)),
                         ("JPEG", "jpg", dict(quality=80)),
                         ("WEBP", "webp", dict(quality=90))]:
        p = OUT / f"atlas_{fmt.lower()}{kw.get('quality', 90)}.{ext}"
        ref.save(p, fmt, **kw)
        b = np.asarray(Image.open(p).convert("RGB"))
        rows.append((p.name, p.stat().st_size, psnr(a, b),
                     float(ssim(a, b, channel_axis=2, data_range=255))))
    for name, size, ps, ss in rows:
        print(f"{name:20} {size/1e6:6.2f} MB  PSNR {ps:5.2f}  SSIM {ss:.4f}")


if __name__ == "__main__":
    main()
