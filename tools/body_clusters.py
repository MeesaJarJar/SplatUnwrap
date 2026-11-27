import sys
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import load_glb_mesh, linear_rgb_to_oklab, oklab_to_linear_rgb, linear_to_srgb

m = load_glb_mesh(r"C:\Users\meesa\Downloads\Royal_hippogriff.glb")
ok = linear_rgb_to_oklab(m["col"])
print("colors", ok.shape)

# emphasise chroma so gray vs brown separates
X = np.stack([ok[:, 0] * 0.6, ok[:, 1] * 5.0, ok[:, 2] * 5.0], 1)
sc = StandardScaler().fit(X[::7])
Xs = sc.transform(X)

for K in (4, 6, 8):
    km = MiniBatchKMeans(n_clusters=K, batch_size=16384, n_init=5, max_iter=120,
                         random_state=0).fit(X[::5])
    lab = km.predict(X[::10])
    sub = Xs[::10]
    print(f"\nK={K}")
    for c in range(K):
        mask = lab == c
        if not mask.any():
            continue
        mean_ok = ok[::10][mask].mean(0)
        rgb = linear_to_srgb(oklab_to_linear_rgb(mean_ok[None, :]))[0]
        # 1D LUT error per cluster
        o = ok[::10][mask]
        mu = o.mean(0); Xc = o - mu
        C = (Xc.T @ Xc) / len(Xc)
        w, V = np.linalg.eigh(C)
        v1 = V[:, -1]
        t = Xc @ v1
        lo, hi = np.percentile(t, [0.5, 99.5])
        t = np.clip((t - lo) / max(hi - lo, 1e-9), 0, 1)
        edges = np.quantile(t, np.linspace(0, 1, 65))
        idx = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, 63)
        cnt = np.bincount(idx, minlength=64).astype(float)
        cen = np.bincount(idx, weights=t, minlength=64) / np.maximum(cnt, 1)
        lut = np.stack([np.bincount(idx, weights=o[:, k], minlength=64) / np.maximum(cnt, 1)
                        for k in range(3)], 1)
        good = cnt > 0
        for k in range(3):
            lut[:, k] = np.interp(cen, cen[good], lut[good, k])
        rec = np.stack([np.interp(t, cen, lut[:, k]) for k in range(3)], 1)
        de = np.linalg.norm(o - rec, axis=1)
        print(f"  cluster {c}: {mask.sum():6d}  mean OKLab {mean_ok.round(3)}  "
              f"sRGB {(rgb*255).astype(int)}  1D dE mean {de.mean():.4f} p95 {np.percentile(de,95):.4f}")
