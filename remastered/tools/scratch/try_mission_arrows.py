"""Scratch: with c47menu (MenuKeys) loaded, arrows must still reach the game in a mission: hold Left -> 47 turns.
python scratch/try_mission_arrows.py [--stock]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[] if "--stock" in sys.argv else [DLL])
try:
    g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
    import numpy as np
    dlc = g.p.modules()["hitmandlc.dlc"]; vt = dlc + 0x1f3ce0
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.cstr(g.p.u32(p + 0x34), 16).startswith("MousePointer"):
                print("mission: MousePointer %x flags %08x shown %s" % (p, g.p.u32(p + 0x3c), bool(g.p.u32(p + 0x3c) & 0x100000)))
        except OSError: pass
    g.press("esc"); g.advance(1.5)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.cstr(g.p.u32(p + 0x34), 16).startswith("MousePointer"):
                print("options over mission: MousePointer %x flags %08x shown %s" % (p, g.p.u32(p + 0x3c), bool(g.p.u32(p + 0x3c) & 0x100000)))
        except OSError: pass
    g.press("esc"); g.advance(1.5)
    y0 = g.hero_yaw(); p0 = g.hero_pos()
    g.hold("arrowleft", 1.0); y1 = g.hero_yaw()
    g.hold("arrowup", 1.0); p1 = g.hero_pos()
    print("yaw %.0f -> %.0f, moved %.0f cm" % (y0, y1, sum((a - b) ** 2 for a, b in zip(p0, p1)) ** 0.5))
finally:
    g.close()
