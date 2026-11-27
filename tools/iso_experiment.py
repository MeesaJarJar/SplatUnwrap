import sys, time
import numpy as np

sys.path.insert(0, r"D:\repos\Novel")
from common.mesh import linear_rgb_to_oklab, load_glb_mesh, oklab_delta_e

GLB = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"
PROXY = r"D:\repos\Novel\work\proxy_raw.npz"

t0 = time.time()
m = load_glb_mesh(GLB)
ok = linear_rgb_to_oklab(m["col"])
print("colors", ok.shape, "%.1fs" % (time.time() - t0))

mu = ok.mean(0)
X = ok - mu
# top PCA direction
C = (X.T @ X) / len(X)
w, V = np.linalg.eigh(C)
v1 = V[:, -1]
t = X @ v1
lo, hi = np.percentile(t, [0.05, 99.95])
t = np.clip((t - lo) / (hi - lo), 0.0, 1.0)
print("t range %.4f..%.4f  unique-ish" % (t.min(), t.max()))


def fit_lut(t, ok, K, equal_count=True):
    if equal_count:
        edges = np.quantile(t, np.linspace(0, 1, K + 1))
    else:
        edges = np.linspace(0, 1, K + 1)
    idx = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, K - 1)
    # mean t and color per bin
    cnt = np.bincount(idx, minlength=K).astype(np.float64)
    centers = np.bincount(idx, weights=t, minlength=K) / np.maximum(cnt, 1)
    lut = np.stack([np.bincount(idx, weights=ok[:, c], minlength=K) / np.maximum(cnt, 1)
                    for c in range(3)], axis=1)
    # fill empty bins by interpolation
    good = cnt > 0
    for c in range(3):
        lut[:, c] = np.interp(centers, centers[good], lut[good, c])
    order = np.argsort(centers)
    return centers[order], lut[order]


def recon(t, centers, lut):
    return np.stack([np.interp(t, centers, lut[:, c]) for c in range(3)], axis=1)


best = None
for K in [8, 16, 32, 64, 128, 256, 512, 1024, 2048]:
    t1 = time.time()
    cen, lut = fit_lut(t, ok, K)
    rec = recon(t, cen, lut)
    d = oklab_delta_e(ok, rec)
    frac = {th: float((d < th).mean()) for th in (0.005, 0.01, 0.02, 0.05)}
    print(f"K={K:5d}  dE mean {d.mean():.5f}  p50 {np.percentile(d,50):.5f} "
          f"p95 {np.percentile(d,95):.5f}  p99 {np.percentile(d,99):.5f}  "
          f"frac<0.01 {frac[0.01]:.3f} <0.02 {frac[0.02]:.3f} <0.05 {frac[0.05]:.3f}  "
          f"({time.time()-t1:.1f}s)")
    if K == 256:
        best = (cen, lut, rec, d)

# Where are the residual vertices? Map to proxy vertices and faces.
cen, lut, rec, d = best
p = np.load(PROXY)
from scipy.spatial import cKDTree
tree = cKDTree(m["pos"])
dist, nn = tree.query(p["pos"], k=1, workers=-1)
res = d[nn]
print("\nproxy verts: residual dE mean %.5f p50 %.5f p90 %.5f p95 %.5f p99 %.5f max %.5f" %
      (res.mean(), *np.percentile(res, [50, 90, 95, 99]), res.max()))
for th in (0.01, 0.02, 0.03, 0.05, 0.08):
    print(f"  frac verts < {th:.2f}: {(res < th).mean():.4f}")

# face-level: a face is 1D-valid if all 3 corners are below th
fv = res[p["tri"]]
for th in (0.01, 0.02, 0.03, 0.05):
    okf = (fv < th).all(1)
    print(f"  th={th:.2f}: 1D faces {okf.mean():.4f}, 2D faces {1-okf.mean():.4f}")

# Residual structure: is it low-dimensional too?
R = ok - rec
Cr = (R.T @ R) / len(R)
wr, Vr = np.linalg.eigh(Cr)
wr = wr[::-1]
print("\nresidual PCA eigenvalues:", wr.round(8), "cum:", (np.cumsum(wr) / wr.sum()).round(4))
for k in (1, 2):
    proj = R @ Vr[:, ::-1][:, :k] @ Vr[:, ::-1][:, :k].T
    e = np.linalg.norm(R - proj, axis=1)
    print(f"  residual PCA-{k}: mean {e.mean():.6f} p95 {np.percentile(e,95):.6f}")

# Spatial concentration of 2D faces (proxy): largest connected components
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
fv2 = res[p["tri"]]
bad = ~(fv2 < 0.02).all(1)
print("\n2D proxy faces:", bad.sum(), "of", len(p["tri"]), f"({bad.mean()*100:.2f}%)")
if bad.sum():
    F = len(p["tri"])
    ii = np.nonzero(bad)[0]
    # adjacency among bad faces via shared edges
    tri = p["tri"]
    V = len(p["pos"])
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * V + np.maximum(e[:, 0], e[:, 1])
    order = np.argsort(key, kind="stable")
    sk = key[order]
    # map face-corner -> edge group
    from collections import defaultdict
    groups = defaultdict(list)
    # only for bad faces: use dict of edge -> bad faces
    edgemap = defaultdict(list)
    for f in ii:
        for c in range(3):
            a, b = tri[f, c], tri[f, (c + 1) % 3]
            k = int(min(a, b)) * V + int(max(a, b))
            edgemap[k].append(f)
    rows, cols = [], []
    for fs in edgemap.values():
        for x in range(len(fs)):
            for y in range(x + 1, len(fs)):
                rows.append(fs[x]); cols.append(fs[y])
    if rows:
        A = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(F, F))
        nc, lab = connected_components(A, directed=False)
        print("2D face components:", nc)
        sizes = np.bincount(lab[ii])
        sizes = sizes[sizes > 0]
        print("component sizes top10:", np.sort(sizes)[-10:][::-1], "median", np.median(sizes))

print("\ntotal %.1fs" % (time.time() - t0))
np.savez(r"D:\repos\Novel\work\iso_stats.npz", t=t, ok=ok, lut_c=cen, lut=lut, res=d,
         mu=mu, v1=v1, lo=lo, hi=hi)
print("saved iso_stats.npz")
