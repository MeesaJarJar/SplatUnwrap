import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, r"D:\repos\Novel")
from traditional.core import face_adjacency, PROXY

d = np.load(PROXY)
f = d["tri"]
adj = face_adjacency(f)
rows = []
cols = []
for i, a in enumerate(adj):
    for j in a:
        rows.append(i)
        cols.append(int(j))
A = sp.coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(f), len(f)))
n, lab = connected_components(A, directed=False)
s = np.bincount(lab)
print("face-edge components", n)
print("sizes top 20", np.sort(s)[-20:][::-1])
print("smallest", np.sort(s)[:10], "faces in comps >= 1000", int(s[s >= 1000].sum()), "of", len(f))
