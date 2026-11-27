import numpy as np

D = np.load(r"D:\repos\Novel\out\isochroma\debug_512_dbg.npz")
uv, fid, cid, de, de1 = D["uv"], D["fid"], D["cid"], D["de"], D["de1"]
face_uv, face_ok, got_ok = D["face_uv"], D["face_ok"], D["got_ok"]
tri2, pos2, col2 = D["tri2"], D["pos2"], D["col2"]
puv, ptri, ppos = D["puv"], D["ptri"], D["ppos"]

print("n 2D faces", len(de))
print("de: mean %.4f p50 %.4f p90 %.4f p95 %.4f p99 %.4f max %.3f" %
      (de.mean(), *np.percentile(de, [50, 90, 95, 99]), de.max()))
print("de1: mean %.4f p95 %.4f" % (de1.mean(), np.percentile(de1, 95)))
print("2D worse than 1D: %.3f" % (de > de1).mean())

def uv_area(a):
    return 0.5 * ((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) -
                  (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1]))

fa = uv_area(uv)
print("\nfull-res 2D UV area: neg %d (%.2f%%)  zero<1e-9 %d  median %.3e" %
      ((fa < 0).sum(), (fa < 0).mean() * 100, (np.abs(fa) < 1e-9).sum(), np.median(np.abs(fa))))

pa = uv_area(puv)
print("proxy corner UV area: neg %d of %d" % ((pa < 0).sum(), len(pa)))
pf = fid
print("proxy face of 2D face flipped: %.2f%%" % (pa[pf] < 0).mean())

# sampled color black?
lum = 0.2126 * got_ok[:, 0] + 0.7152 * got_ok[:, 1] + 0.0722 * got_ok[:, 2]
print("sampled OKLab L: p1 %.4f p5 %.4f median %.4f" % tuple(np.percentile(got_ok[:, 0], [1, 5, 50])))
print("sampled L < 0.005:", (got_ok[:, 0] < 0.005).mean(), " < 0.02:", (got_ok[:, 0] < 0.02).mean())
print("original L median %.4f" % np.median(face_ok[:, 0]))

# relation to flips / black
for name, mask in [("flipped proxy", pa[pf] < 0), ("sampled black", got_ok[:, 0] < 0.005)]:
    if mask.sum():
        print(f"{name}: n={mask.sum()} de mean {de[mask].mean():.4f} p95 {np.percentile(de[mask],95):.3f} "
              f"(vs rest {de[~mask].mean():.4f})")

# UV outside the proxy face's puv bbox?
puvf = puv[pf]  # (n,3,2)
mn = puvf.min(1); mx = puvf.max(1)
outside = ((face_uv < mn - 1e-6) | (face_uv > mx + 1e-6)).any(1)
print("\nface_uv outside proxy-corner bbox: %.2f%%  de mean %.4f (inside %.4f)" %
      (outside.mean()*100, de[outside].mean() if outside.any() else 0, de[~outside].mean()))

# distance from full-res face centroid to assigned proxy face centroid
cent = pos2.mean(1)
pcent = ppos[ptri[pf]].mean(1)
dist = np.linalg.norm(cent - pcent, axis=1)
print("centroid dist: median %.5f p95 %.5f max %.5f" % (np.median(dist), *np.percentile(dist, [95, 100])))
for th in (0.001, 0.002, 0.004, 0.008):
    m = dist > th
    print(f"  dist>{th}: {m.mean()*100:.1f}%  de mean {de[m].mean():.4f}  p95 {np.percentile(de[m],95):.3f}" if m.any() else "")

# worst examples
idx = np.argsort(-de)[:12]
print("\nworst faces:")
for i in idx:
    print(f"  de {de[i]:.3f} de1 {de1[i]:.3f} L {face_ok[i,0]:.3f}->{got_ok[i,0]:.3f} "
          f"uv ({face_uv[i,0]:.4f},{face_uv[i,1]:.4f}) fid {fid[i]} cid {cid[i]} "
          f"area {fa[i]:.2e} pa {pa[fid[i]]:.2e} dist {dist[i]:.5f}")

# how much of the error is from black samples?
black = got_ok[:, 0] < 0.005
print("\nblack sample share:", black.mean(), "contributes %.1f%% of total de mass" %
      (100 * de[black].sum() / de.sum() if black.any() else 0))
