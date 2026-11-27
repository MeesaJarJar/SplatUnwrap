"""Independent check of a shipped GLB: tri/vert counts, atlas size, UV islands."""
import sys
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

path = sys.argv[1]
scene = trimesh.load(path, process=False)
mesh = list(scene.geometry.values())[0] if hasattr(scene, "geometry") else scene
v, f = mesh.vertices, mesh.faces
uv = np.asarray(mesh.visual.uv, np.float64)
print("glb          ", path)
print("verts/tris   ", len(v), len(f))
print("uv           ", uv.shape, "range", uv.min().round(6), uv.max().round(6))
tex = None
mat = getattr(mesh.visual, "material", None)
if mat is not None and getattr(mat, "image", None) is not None:
    tex = mat.image.size
print("texture      ", tex)

# group corners by (vertex, uv), then connect faces sharing an edge with matching uv
corner_uv = uv[f] if len(uv) == len(v) else None
corner = np.stack([f.reshape(-1),
                   np.round(corner_uv.reshape(-1, 2)[:, 0], 7),
                   np.round(corner_uv.reshape(-1, 2)[:, 1], 7)], 1)
uniq, inv = np.unique(corner, axis=0, return_inverse=True)
cf = inv.reshape(-1, 3)
edges = {}
for i in range(len(cf)):
    for k in range(3):
        a, b = cf[i, k], cf[i, (k + 1) % 3]
        edges.setdefault((min(a, b), max(a, b)), []).append(i)
rows, cols = [], []
for fs in edges.values():
    for j in range(1, len(fs)):
        rows.append(fs[0]); cols.append(fs[j])
        cols.append(fs[0]); rows.append(fs[j])
A = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(f), len(f)))
n, lab = connected_components(A, directed=False)
sizes = np.bincount(lab)
print("uv islands   ", n, "faces/island", np.sort(sizes)[::-1].tolist())
