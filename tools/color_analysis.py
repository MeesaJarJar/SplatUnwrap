import sys, time
import numpy as np

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import linear_rgb_to_oklab, load_glb_mesh

GLB = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
OUT = r"D:\repos\Novel\work"

t = time.time()
m = load_glb_mesh(GLB)
col = m["col"]
print("loaded", len(col), "colors %.1fs" % (time.time() - t))

ok = linear_rgb_to_oklab(col)
print("OKLab mean", ok.mean(0).round(4), "std", ok.std(0).round(4))
print("OKLab percentiles L:", np.percentile(ok[:, 0], [0, 1, 5, 25, 50, 75, 95, 99, 100]).round(4))
print("OKLab percentiles a:", np.percentile(ok[:, 1], [0, 1, 5, 50, 95, 99, 100]).round(4))
print("OKLab percentiles b:", np.percentile(ok[:, 2], [0, 1, 5, 50, 95, 99, 100]).round(4))

# PCA / intrinsic dimensionality (area-weighted would be better; vertices are ~uniform)
mu = ok.mean(0)
X = ok - mu
C = (X.T @ X) / len(X)
w, V = np.linalg.eigh(C)
w = w[::-1]
V = V[:, ::-1]
print("PCA eigenvalues (OKLab):", w.round(6), "cumulative:", (np.cumsum(w) / w.sum()).round(4))

for k in [1, 2]:
    proj = X @ V[:, :k] @ V[:, :k].T
    err = np.linalg.norm(X - proj, axis=1)
    print(f"PCA-{k} reconstruction dE: mean {err.mean():.5f} p95 {np.percentile(err,95):.5f} max {err.max():.5f}")

# k-means quantization error at several palette sizes
from sklearn.cluster import MiniBatchKMeans
sub = ok[::7]  # 410k samples
for K in [16, 64, 256, 1024, 4096, 16384]:
    t = time.time()
    km = MiniBatchKMeans(n_clusters=K, batch_size=8192, n_init=3, max_iter=100,
                         random_state=0).fit(sub)
    d = km.transform(sub)
    err = np.sqrt(d[np.arange(len(sub)), km.labels_])
    print(f"kmeans K={K:6d} dE mean {err.mean():.5f} p95 {np.percentile(err,95):.5f} "
          f"p99 {np.percentile(err,99):.5f}  ({time.time()-t:.1f}s)")

# spatial structure of bright regions: connected components of bright faces at proxy res
p = np.load(OUT + r"\proxy_raw.npz")
luma = 0.2126 * p["col"][:, 0] + 0.7152 * p["col"][:, 1] + 0.0722 * p["col"][:, 2]
print("proxy luma p50/p90/p99:", np.percentile(luma, [50, 90, 99]).round(5))
bright = luma > np.percentile(luma, 95)
print("bright vertex count", bright.sum(), "of", len(luma))
