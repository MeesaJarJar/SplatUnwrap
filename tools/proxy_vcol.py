import sys
import numpy as np
import trimesh

sys.path.insert(0, r"D:\repos\Novel")
d = np.load(r"D:\repos\Novel\work\proxy150.npz")
col = d["col"]
if col.max() <= 1.0:
    col = np.clip(col, 0, 1)
    # linear -> sRGB for display bytes
    col = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(col, 1 / 2.4) - 0.055)
col8 = (np.clip(col, 0, 1) * 255).astype(np.uint8)
col8 = np.concatenate([col8, np.full((len(col8), 1), 255, np.uint8)], axis=1)
m = trimesh.Trimesh(vertices=d["pos"], faces=d["tri"], process=False,
                    vertex_colors=col8)
m.export(r"D:\repos\Novel\work\proxy_vcol.glb")
print("wrote", m.vertices.shape, m.faces.shape)
