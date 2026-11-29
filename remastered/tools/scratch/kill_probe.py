"""Scratch: save-system spike - kill a chosen NPC at runtime (the scripts' Die native, HitmanDlc 0xfe009c0, thiscall
on the character), then try to move the body (vfunc 0x5a0, as for 47). Screens before / after / moved."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
shots = []
try:
    g.capture_log(); g.advance(1.5)
    h = np.array(g.hero_pos())
    chars = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 60]
    npc = min(chars, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    p0 = np.array(g.char_pos(npc)); print("npc at", [round(v) for v in p0], "dist", round(float(np.linalg.norm(p0 - h))))
    shots.append(g.shot())
    die = g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000)
    g.remote.call(die, (), this=npc)
    g.advance(3.0); p1 = np.array(g.char_pos(npc)); print("3 s after Die:", [round(v) for v in p1], "flag +0x76e =", g.p.u32(npc + 0x76e))
    print("script log:", [l.strip()[-60:] for l in g.take_log() if "dead" in l.lower() or "die" in l.lower()][:5])
    shots.append(g.shot())
    m = g.p.read(npc + 0x8c4, 36); target = p1 + np.array([200.0, 0.0, 0.0])
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *target) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(npc) + 0x5a0), (bm, bp), this=npc)
    g.advance(2.0); print("after moving the body 2 m:", [round(v) for v in g.char_pos(npc)])
    shots.append(g.shot())
finally:
    g.close()
s = Image.new("RGB", (960, 240))
for i, im in enumerate(shots): s.paste(im.resize((320, 240)), (320 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "kill_probe.png"))
