"""Scratch: clean quick-key check (only key presses, frames and memory reads - no plugin_call / extra menu use):
the item in 47's hand = hero +0x4c (held Item object) -> +0x70 (its mesh: PianoWire, Uzi, ...; 0 = nothing), and
how long the item menu was visible per press. python scratch/quick_clean.py [ASI] [level]"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
import numpy as np
asi = sys.argv[1] if len(sys.argv) > 1 else ASI
level = sys.argv[2] if len(sys.argv) > 2 else "C1_HongKong/C1_4.zip"
SEQ = [("3", 3.0), ("3", 3.0), ("3", 0.8), ("3", 3.0), ("4", 3.0), ("4", 3.0), ("6", 3.0), ("holster", 3.0), ("4", 3.0), ("6", 0.8), ("6", 3.0)]
g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
try:
    g.advance(2); g.press("esc"); g.advance(2)
    hero = g.hero(); rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    lst = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.u32(int(p)) == 0x0feb41c8 + rb and g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "InventoryList": lst = int(p)
        except OSError: pass
    def in_hand():
        it = g.p.u32(hero + 0x4c)
        if not it: return "-"
        try: return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40)
        except OSError: return "?"
    out = []
    for key, wait in SEQ:
        g.press(key); t0 = time.time(); vis = 0; frames = 0
        while time.time() - t0 < 1.2:
            g.step(1); time.sleep(0.01); frames += 1
            if g.p.u32(lst + 0x3c) & 0x100000: vis += 1
        g.advance(wait)
        out.append("%s->%s(menu %d/%d frames)" % (key, in_hand(), vis, frames))
    print(os.path.basename(level), " ".join(out))
finally:
    g.close()
