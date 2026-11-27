import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, r"D:\repos\Novel")
p = np.load(r"D:\repos\Novel\work\proxy150.npz")
v, f = p["pos"], p["tri"]


def comps(v, f, tag):
    # vertex graph
    r = np.concatenate([f[:, 0], f[:, 1], f[:, 2]])
    c = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(len(r), np.int8), (r, c)), shape=(len(v), len(v))).tocsr()
    n, lab = connected_components(A, directed=False)
    sizes = np.bincount(lab)
    print(tag, "verts", len(v), "faces", len(f), "components", n,
          "top", np.sort(sizes)[-8:][::-1], "faces in largest", int((lab[f[:, 0]] == np.argmax(sizes)).sum()))


comps(v, f, "raw")

# weld by rounded position
key = np.round(v, 7)
uv, inv = np.unique(key, axis=0, return_inverse=True)
fv = inv[f]
keep = (fv[:, 0] != fv[:, 1]) & (fv[:, 1] != fv[:, 2]) & (fv[:, 2] != fv[:, 0])
fv = fv[keep]
comps(uv, fv, "welded")
print("dup verts", len(v) - len(uv), "dropped faces", len(f) - len(fv))
