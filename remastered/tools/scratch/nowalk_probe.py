"""Scratch (playtest 004: invisible walls stop bodies): what do C1_4's fountain blockers stop, and which property does it?
C1-4_VIPFountain: NoWalk_02_Balcony = an invisible box filling the space beside the catwalk (x -4600..-3730,
y 800..1247, z 1330..2200), NoWalk_01 = one over the fountain (y 100..547); both NoWalk 1, Invisible 1, Shot 0, Bg 1.
Variant (both boxes changed alike, in a private copy of the BUILT C1_4):
  stock | nobg (Background 0) | nonowalk (NoWalk 0) | moved (10 km down, like the hand-made C1_1)
Then: a killed NPC's body is put 1.5 m above the balcony box's middle and left 5 s -> its height (on the box ~1250,
on the fountain box ~550, else the fountain floor); 47 is put 3 cm above the box top for 0.4 s -> his height drop
(stands on it ~0, else falling), then moved back to his start.
usage: python nowalk_probe.py stock|nobg|nonowalk|moved"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy, c47spk as S, c47_handmade_split as H

VAR = sys.argv[1]
NAMES = ("NoWalk_02_Balcony", "NoWalk_01")
TOP = np.array([-4165.0, 1247.0, 1765.0])
DIE = 0xfe009c0

def build(p):
    import shutil
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    lv = S.Level(p); W = testcopy.world_positions(lv)
    for o in lv.objects:
        if o.name in NAMES and "VIPFountain" in "/".join(o.path):
            if VAR == "nobg": o.set("Background", 0)
            elif VAR == "nonowalk": o.set("NoWalk", 0)
            elif VAR == "moved":
                pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(o.hoff)[4])
                H._set_place(lv, o, pos=(pos[0], pos[1] - 1000000.0, pos[2]))
    lv.save(p + ".new.zip"); os.replace(p + ".new.zip", p)

def place(g, obj, pos, like):
    m = g.p.read(like + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=obj)

path, rel = headless.cached_level("C1_HongKong", build, key=("nowalk_probe", VAR),
                                  depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.abspath(__file__)])
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
    try:
        g.advance(2.0)
        h0 = np.array(g.hero_pos())
        name = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        cs = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h0) > 50]
        victim = [t for t in cs if "Guard" in name(t) or "RedDragon" in name(t)][0]
        # alive first (placement works on a live character), THEN killed: the ragdoll simulates from there
        spot = np.array([TOP[0], 1260.0 if os.environ.get("ON_TOP") else 820.0, TOP[2]])
        place(g, victim, spot, g.hero()); g.advance(0.3)
        g.remote.call(g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000), (), this=victim); ys = []
        for _ in range(10): g.advance(0.5); ys.append(round(g.char_pos(victim)[1]))
        print("%s: body (%s) height every 0.5 s after the drop: %s" % (VAR, name(victim), ys))
        place(g, g.hero(), TOP + np.array([0.0, 3.0, 0.0]), g.hero()); y0 = g.hero_pos()[1]
        g.advance(0.4); y1 = g.hero_pos()[1]
        place(g, g.hero(), h0, g.hero()); g.advance(0.5)
        print("%s: 47 put on the box top at y %.0f -> %.0f after 0.4 s (drop %.0f cm)" % (VAR, y0, y1, y0 - y1))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
