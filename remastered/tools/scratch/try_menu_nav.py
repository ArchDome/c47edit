"""Scratch: c47menu MenuKeys - arrows + Enter in the menus. Prints the menu pointer position and scene log after each key.
python scratch/try_menu_nav.py KEY[,KEY...] [--from main|levels|options]   (keys: arrowleft/right/up/down, enter, esc, wN)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
keys = sys.argv[1].split(","); start = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else "main"
OUT = os.path.join(TOOLS, "test-results", "menu_nav"); os.makedirs(OUT, exist_ok=True)
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[] if "--stock" in sys.argv else [DLL])
def pointer():
    dlc = g.p.modules()["hitmandlc.dlc"]; vt = dlc + 0x1f3ce0
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.u32(p + 0x3c) & 0x100000 and g.p.cstr(g.p.u32(p + 0x34), 16).startswith("MousePointer"):
                return tuple(round(v, 1) for v in struct.unpack("<2f", g.p.read(p + 8, 8)))
        except OSError: pass
try:
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    if start == "levels":
        for s in "enter,w4,enter,w4".split(","):
            g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    g.capture_log()
    print("start: pointer", pointer())
    for i, k in enumerate(keys):
        if k.startswith("w"): g.advance(float(k[1:])); continue
        g.press(k); g.advance(0.5)
        sc = [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l]
        g.shot(os.path.join(OUT, "%02d_%s.png" % (i, k)))
        print("%-10s pointer %s  %s" % (k, pointer(), sc))
finally:
    g.close()
