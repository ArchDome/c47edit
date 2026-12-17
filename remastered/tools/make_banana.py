"""Make mod/assets/models/Banana.glb: a low-poly banana in the Beretta 92's frame, for the banana cheat (owner idea
2026-12-12, tasks/FIXES.md 'Ideas inbox sorted 2026-12-12'). No arguments.

The game's pistols lie along +z (Beretta92 mesh: x -5.5..8.8, y -0.2..3.2, z 4.9..26.7 cm; the hand at the low-z end);
c47_glb negates z (glTF right-handed -> the game's left-handed), so the banana is written along -z here. Five ridges
(a pentagon cross-section, flat-shaded like the game's own props), 16 rings, tapered to a stem at the hand end and a
dark tip; a 32x64 texture (yellow, green near the stem, brown ends, darker ridge lines). Low-poly on purpose: the
800x600 look (tasks memory: graphics style direction).
"""
import io, json, math, os, struct
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "mod", "assets", "models", "Banana.glb")
SIDES, RINGS = 5, 16
Z0, Z1 = 6.0, 26.0          # game cm: stem at the hand, tip forward
X0, Y0, BOW = 3.5, 1.5, 3.0  # centreline height / depth, curve upward in the middle

def texture():
    w, h = 32, 64
    a = np.zeros((h, w, 4), np.uint8); a[..., 3] = 255
    for j in range(h):
        v = (j + 0.5) / h                              # 0 = stem end, 1 = tip
        yellow = np.array([236, 204, 48]); green = np.array([150, 170, 40]); brown = np.array([90, 60, 25])
        c = yellow * 1.0
        if v < 0.25: c = green + (yellow - green) * (v / 0.25)
        if v < 0.07 or v > 0.95: c = brown
        a[j, :, :3] = c
    for k in range(SIDES):                             # ridge lines at the pentagon's edges
        x = int(round(k / SIDES * w)) % w
        a[:, x, :3] = (a[:, x, :3] * 0.72).astype(np.uint8)
    rng = np.random.default_rng(47)                    # a few brown freckles
    for _ in range(14):
        i, j = rng.integers(0, w), rng.integers(10, h - 6)
        a[j, i, :3] = (120, 90, 40)
    return Image.fromarray(a, "RGBA")

def geometry():
    pos, uv, tri = [], [], []
    for r in range(RINGS + 1):
        s = r / RINGS
        z = Z0 + (Z1 - Z0) * s
        cx = X0 + BOW * math.sin(math.pi * s)
        rad = 0.35 if s < 0.06 else 1.85 * math.sin(math.pi * min(0.97, 0.06 + 0.94 * s)) ** 0.55 + 0.2
        if s > 0.97: rad = 0.25
        for k in range(SIDES + 1):                     # +1: the texture seam
            a = 2 * math.pi * k / SIDES
            pos.append((cx + rad * math.cos(a), Y0 + rad * math.sin(a), -z))   # glTF z = -game z
            uv.append((k / SIDES, s))
    n = SIDES + 1
    for r in range(RINGS):
        for k in range(SIDES):
            a, b, c, d = r * n + k, r * n + k + 1, (r + 1) * n + k, (r + 1) * n + k + 1
            tri += [(a, b, c), (b, d, c)]
    for r, (zs, vv) in ((0, (Z0, 0.0)), (RINGS, (Z1, 1.0))):   # end caps
        cx = X0 + BOW * math.sin(math.pi * (r / RINGS))
        ci = len(pos); pos.append((cx, Y0, -zs)); uv.append((0.5, vv))
        for k in range(SIDES):
            i, j = r * n + k, r * n + k + 1
            tri.append((ci, j, i) if r == 0 else (ci, i, j))
    return np.array(pos, np.float32), np.array(uv, np.float32), np.array(tri, np.uint16)

def write_glb(path, pos, uv, tri, img):
    png = io.BytesIO(); img.save(png, "PNG"); png = png.getvalue()
    blobs = [pos.tobytes(), uv.tobytes(), tri.tobytes(), png]
    views, off, binc = [], 0, b""
    for b in blobs:
        views.append({"buffer": 0, "byteOffset": off, "byteLength": len(b)})
        pad = (-len(b)) % 4; binc += b + b"\0" * pad; off += len(b) + pad
    js = {"asset": {"version": "2.0", "generator": "C47 make_banana.py"},
          "buffers": [{"byteLength": len(binc)}], "bufferViews": views,
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
                         "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
                        {"bufferView": 1, "componentType": 5126, "count": len(uv), "type": "VEC2"},
                        {"bufferView": 2, "componentType": 5123, "count": tri.size, "type": "SCALAR"}],
          "images": [{"bufferView": 3, "mimeType": "image/png", "name": "RR_Banana"}],
          "textures": [{"source": 0}],
          "materials": [{"name": "RR_Banana", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
          "meshes": [{"name": "Banana", "primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2, "material": 0}]}],
          "nodes": [{"mesh": 0, "name": "Banana"}], "scenes": [{"nodes": [0]}], "scene": 0}
    j = json.dumps(js, separators=(",", ":")).encode(); j += b" " * ((-len(j)) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(binc))
    out += struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(binc), 0x004E4942) + binc
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(out)

if __name__ == "__main__":
    pos, uv, tri = geometry()
    write_glb(OUT, pos, uv, tri, texture())
    print("%s: %d vertices, %d triangles" % (OUT, len(pos), len(tri)))
