"""Probe (007): the in-mission Esc menu -> Options. C1_4 with c47menu + c47hud; Esc, screenshot + the shown buttons.
Shots: tools/test-results/ingame_options_probe_{esc,opt}.png."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import gfx_common as G

OUT = os.path.join(TOOLS, "test-results")
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[G.MENU])
def name(p):
    try:
        a = g.p.u32(p + 0x34)
        b = g.p.read(a, 48).split(b"\0")[0] if a > 0x10000 else b""
        return b.decode("latin1") if all(32 <= c < 127 for c in b) else ""
    except OSError: return ""
def buttons():
    dlc = g.p.modules()["hitmandlc.dlc"]; vb = dlc + (0x0feb8be8 - 0x0fcc0000)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); out = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) != vb or not g.p.u32(p + 0x3c) & 0x100000: continue
            x, y = struct.unpack("<2f", g.p.read(p + 8, 8)); hw, hh = struct.unpack("<2f", g.p.read(p + 0x20, 8))
            q = p; path = [name(p)]
            for _ in range(10):
                par = g.p.u32(q + 0x44)
                if not par or g.p.u32(par) == dlc + (0x0feb86e8 - 0x0fcc0000): break
                px, py = struct.unpack("<2f", g.p.read(par + 8, 8)); x += px; y += py; path.append(name(par)); q = par
            out.append(("/".join(reversed(path)), int(x + hw), int(y + hh)))
        except OSError: pass
    return sorted(out)
try:
    g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
    g.press("esc"); g.advance(1.5); g.shot(os.path.join(OUT, "ingame_options_probe_esc.png"))
    for b in buttons(): print("esc:", b)
    opt = [b for b in buttons() if b[1] > 0]
    import re
    for path, x, y in opt: pass
    if len(sys.argv) > 2: g.menu_click(int(sys.argv[1]), int(sys.argv[2])); g.advance(1.5); g.shot(os.path.join(OUT, "ingame_options_probe_opt.png")); [print("opt:", b) for b in buttons()]
finally:
    g.close()
