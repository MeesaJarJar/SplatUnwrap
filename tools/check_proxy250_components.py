import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, r"D:\repos\Novel")
from traditional.core import face_adjacency

d = np.load(r"D:\repos\Novel\work\proxy_raw.npz")
f = d["tri"]
adj = face_adjacency(f)
rows, cols = [], []
for i, a in enumerate(adj):
    for j in a:
        rows.append(i)
        cols.append(int(j))
A = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(f), len(f)))
n, lab = connected_components(A, directed=False)
s = np.bincount(lab)
print("faces", len(f), "components", n, "top", np.sort(s)[-10:][::-1])
print("faces in comps >=100", int(s[s >= 100].sum()))
