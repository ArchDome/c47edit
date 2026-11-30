"""Scratch: C4_1 tribe chief - crown visible from one side only, square earrings. His mesh (Characters/Tribe_Chief/Ground,
628 textured faces, ONE texture atlas id 13) - so faces are picked by geometry: TOP = faces whose vertices are all in
the top TOP_CM of the mesh (the crown). In a private copy OR the face flags with MASK (c47edit FTXFlag: 0x200 opac =
alpha-tested, 0x800 mirror, ...), then photograph him from 8 directions (chief_look's routine).
python scratch/chief_flags.py MASK_HEX [TOP_CM=25] [tag]       MASK 0 = stock look"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, c47spk as S, c47mesh as M
import numpy as np
from PIL import Image
MASK = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0
TOP = float(sys.argv[2]) if len(sys.argv) > 2 else 25.0
TAG = sys.argv[3] if len(sys.argv) > 3 else "%x_%d" % (MASK, TOP)
src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")

def chief(lv): return [o for o in lv.objects if o.name == "Ground" and o.path == ["Characters", "Tribe_Chief"]][0]

def patch(path):
    lv = S.Level(path); o = chief(lv); p = lv.header(o.hoff); m = M.mesh_raw(lv, o)
    v = np.frombuffer(m["verts"], np.float32).reshape(-1, 3)
    quads = np.frombuffer(m["quads"], np.uint16).reshape(-1, 4) // 3 if m["quads"] else np.zeros((0, 4), int)
    tris = np.frombuffer(m["tris"], np.uint16).reshape(-1, 3) // 3 if m["tris"] else np.zeros((0, 3), int)
    up = int(np.argmax(v.max(0) - v.min(0)))                      # the tallest axis is "up"
    top = v[:, up].max()
    faces = [q for q in quads] + [t for t in tris]                 # FTX order: quads first, then triangles
    pick = [i for i, f in enumerate(faces) if (v[list(f), up] > top - TOP).all()]
    x = bytearray(lv.root.find("XTFP").maindata); ftxo = p[9]
    if ftxo & 0x80000000: ftxo = struct.unpack_from("<I", lv.root.find("TADP").maindata, ftxo & 0x7FFFFFFF)[0]
    base = ftxo - 1 + 12
    for i in pick:
        f0 = struct.unpack_from("<H", x, base + i * 12)[0]
        struct.pack_into("<H", x, base + i * 12, f0 | MASK)
    lv.root.find("XTFP").maindata = bytes(x)
    lv.dirty.add(lv.objects[0]); tmp = path + ".t.zip"; lv.save(tmp); shutil.move(tmp, path)
    print("up axis %d, mesh height %.0f, %d of %d faces in the top %.0f cm get |%#x" % (up, v[:, up].ptp(), len(pick), len(faces), TOP, MASK))

lv0 = S.Level(src); cp = testcopy.world_positions(lv0)[chief(lv0).id][3, :3]
path, rel = headless.private_level("C4_ColombianRainForest")
shutil.copy2(src, path)
if MASK: patch(path)
tiles = []
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
    try:
        g.advance(2); g.press("esc"); g.advance(2)
        h = g.hero(); m = g.p.read(h + 0x8c4, 36)
        bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(cp + np.array([150.0, 20.0, 0.0]))) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.advance(1.0)
        g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.0)
        for k in range(8):
            headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            g.turn(1300, 0); g.step(15)
            tiles.append(g.shot().resize((320, 240)))
    finally:
        g.close()
finally:
    os.remove(path)
s = Image.new("RGB", (1280, 480))
for i, im in enumerate(tiles): s.paste(im, (320 * (i % 4), 240 * (i // 4)))
s.save(os.path.join(TOOLS, "test-results", "chief_%s.png" % TAG))
print("saved test-results/chief_%s.png" % TAG)
