"""Scratch (playtest 004 follow-up: remove the invisible walls by water): what happens to 47 in the water once the
walls are gone? A private copy of the BUILT level with every invisible walk blocker (ZSTDOBJ NoWalk 1 + Invisible 1,
not elevator doors) under the given parent groups moved 10 km down; then for each spot 47 is put there, left to fall
3 s (height every 0.25 s, health), then walks forward 3 s (is he stuck?).
usage: python water_probe.py <chapter> <level.zip> <stock|open> <groups,comma,sep> x,y,z [x,y,z ...]"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, c47spk as S, c47_handmade_split as H

CH, LVZ, VAR, GROUPS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
SPOTS = [tuple(float(v) for v in a.split(",")) for a in sys.argv[5:]]
SRC = os.path.join(headless.GAME, CH, LVZ)

def build(p):
    import shutil
    shutil.copy2(SRC, p)
    if VAR == "open":
        lv = S.Level(p); n = 0
        for o in lv.objects:
            full = "/".join(o.path + [o.name])
            if o.classname != "ZSTDOBJ" or "Door" in full or "Dooor" in full or not any(g in o.path for g in GROUPS): continue
            pr = {k: v for k, t, v in o.props()}
            if pr.get("NoWalk") == 1 and pr.get("Invisible") == 1:
                pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(o.hoff)[4])
                H._set_place(lv, o, pos=(pos[0], pos[1] - 1000000.0, pos[2])); n += 1
        for o in lv.objects:            # BG0=name,name: water planes that are a floor (Background 1) made see-through
            if o.classname == "ZSTDOBJ" and o.name in os.environ.get("BG0", "").split(",") and o.get("Background") == 1:
                o.set("Background", 0); n += 1000
        print("moved %d blockers (+1000 per floor opened)" % n)
        lv.save(p + ".new.zip"); os.replace(p + ".new.zip", p)

def place(g, obj, pos):
    m = g.p.read(obj + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=obj)

path, rel = headless.cached_level(CH, build, key=("water_probe", LVZ, VAR, tuple(GROUPS), os.environ.get("BG0", "")), depends=[SRC, os.path.abspath(__file__)])
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1"])
    try:
        g.advance(float(os.environ.get("WAIT", "2"))); h = g.hero(); print("47 starts at", [round(v) for v in g.hero_pos()])
        hp = lambda: struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        for s in SPOTS:
            place(g, h, s); ys = []
            for _ in range(12): g.advance(0.25); ys.append(round(g.hero_pos()[1]))
            p0 = np.array(g.hero_pos()); g.hold("forward", 3.0); p1 = np.array(g.hero_pos())
            print("%s %s: put at %s -> heights %s, health %d; walked 3 s: moved %.0f cm to %s" % (
                VAR, LVZ, [round(v) for v in s], ys, hp(), np.linalg.norm((p1 - p0)[[0, 2]]), [round(float(v)) for v in p1]))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
