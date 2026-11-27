import importlib.util, json, os, struct, sys, shutil

GLB = r"C:\Users\meesa\Downloads\Royal_hippogriff.glb"

print("python:", sys.version.split()[0], "|", sys.executable)
print("glb exists:", os.path.exists(GLB), "| bytes:", os.path.getsize(GLB) if os.path.exists(GLB) else None)
print("cwd:", os.getcwd(), "| disk free GB:", round(shutil.disk_usage("D:\\").free / 1e9, 1))

mods = ["numpy", "scipy", "trimesh", "pygltflib", "PIL", "xatlas", "networkx",
        "matplotlib", "sklearn", "torch", "cv2", "open3d", "pyrender", "moderngl", "numba"]
for m in mods:
    try:
        spec = importlib.util.find_spec(m)
    except Exception:
        spec = None
    print(f"  module {m}: {bool(spec)}")

print("blender on PATH:", shutil.which("blender"))
for base in [r"C:\Program Files\Blender Foundation", r"C:\Program Files\Blender"]:
    if os.path.isdir(base):
        print("  blender dir:", base, os.listdir(base)[:5])

if not os.path.exists(GLB):
    sys.exit(0)


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67, hex(magic)
    off = 12
    js, binary = None, None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        off += 8
        chunk = data[off:off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            binary = chunk
    return js, binary, data


g, binary, raw = read_glb(GLB)
print("\n--- GLB ---")
print("generator:", g.get("asset", {}).get("generator"))
print("extensionsUsed:", g.get("extensionsUsed"))
print("scenes:", len(g.get("scenes", [])), "nodes:", len(g.get("nodes", [])),
      "meshes:", len(g.get("meshes", [])), "materials:", len(g.get("materials", [])),
      "images:", len(g.get("images", [])), "textures:", len(g.get("textures", [])),
      "accessors:", len(g.get("accessors", [])))
print("node names:", [n.get("name") for n in g.get("nodes", [])][:10])

total_tris = 0
total_verts = 0
for mi, mesh in enumerate(g.get("meshes", [])):
    print(f"mesh[{mi}] name={mesh.get('name')!r} primitives={len(mesh['primitives'])}")
    for pi, prim in enumerate(mesh["primitives"]):
        attrs = prim["attributes"]
        pos = g["accessors"][attrs["POSITION"]]
        nv = pos["count"]
        if "indices" in prim:
            idx = g["accessors"][prim["indices"]]
            nt = idx["count"] // 3
        else:
            nt = nv // 3
        total_tris += nt
        total_verts += nv
        keys = sorted(attrs.keys())
        mat = prim.get("material")
        print(f"  prim[{pi}] verts={nv} tris={nt} mode={prim.get('mode', 4)} attrs={keys} material={mat}")
        if "min" in pos and "max" in pos:
            print(f"      pos min={[round(v,4) for v in pos['min']]} max={[round(v,4) for v in pos['max']]}")
        if "TEXCOORD_0" in attrs:
            uv_acc = g["accessors"][attrs["TEXCOORD_0"]]
            print(f"      uv0 count={uv_acc['count']} type={uv_acc['type']} componentType={uv_acc['componentType']}")

print("TOTAL verts:", total_verts, "tris:", total_tris)


def png_size(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack_from(">II", b, 16)
        return w, h
    return None


def jpg_size(b):
    i = 2
    while i < len(b) - 9:
        if b[i] != 0xFF:
            i += 1
            continue
        marker = b[i + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3):
            h, w = struct.unpack_from(">HH", b, i + 5)
            return w, h
        if marker in (0xD8, 0xD9):
            i += 2
            continue
        seglen = struct.unpack_from(">H", b, i + 2)[0]
        i += 2 + seglen
    return None


print("\n--- images ---")
for ii, img in enumerate(g.get("images", [])):
    info = {k: img.get(k) for k in ("name", "mimeType", "uri", "bufferView")}
    b = None
    if "bufferView" in img:
        bv = g["bufferViews"][img["bufferView"]]
        off = bv.get("byteOffset", 0)
        b = binary[off:off + bv["byteLength"]]
    dims = png_size(b) if b else None
    if dims is None and b:
        dims = jpg_size(b)
    print(f"  image[{ii}] {info} dims={dims} bytes={len(b) if b else None}")

print("\n--- materials ---")
for mi, mat in enumerate(g.get("materials", [])):
    pbr = mat.get("pbrMetallicRoughness", {})
    print(f"  mat[{mi}] name={mat.get('name')!r} baseColorTexture={pbr.get('baseColorTexture')} "
          f"baseColorFactor={pbr.get('baseColorFactor')} metallic={pbr.get('metallicFactor')} rough={pbr.get('roughnessFactor')} "
          f"ext={list(mat.get('extensions', {}).keys())}")

print("\n--- warnings ---")
print("animations:", len(g.get("animations", [])), "skins:", len(g.get("skins", [])))
print("raw bytes:", len(raw))
