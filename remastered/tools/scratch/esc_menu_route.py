"""Scratch (playtest 004, checkpoint load without the death screen): which buttons does the in-mission Esc menu show
on the REAL route (menu -> level list -> C1_2 -> laptop -> power)? Names of shown ZBUTTONs + their parents, screenshot.
usage: python esc_menu_route.py [level=C1_2]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

def shown(g):
    vt = g.p.modules()["hitmandlc.dlc"] + (0x0feb8be8 - 0x0fcc0000)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    names = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.u32(p + 0x3c) & 0x100000:
                names.append((g.p.cstr(g.p.u32(p + 0x34), 40), g.p.cstr(g.p.u32(g.p.u32(p + 0x44) + 0x34), 30)))
        except OSError: pass
    return names

level = sys.argv[1] if len(sys.argv) > 1 else "C1_2"
out = os.path.join(TOOLS, "test-results", "esc_menu_route"); os.makedirs(out, exist_ok=True)
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True)
try:
    g.capture_log()
    g.menu_start_level(level); g.menu_click(503, 413); g.advance(8)
    print("47 at", [round(v) for v in g.hero_pos()]); g.take_log()
    g.press("esc"); g.advance(1.5)
    print("after Esc:", shown(g)); print([l.rstrip() for l in g.take_log() if "cene" in l])
    g.shot(os.path.join(out, "1_esc.png"))
finally:
    g.close()
