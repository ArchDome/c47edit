"""Probe (007 options entries): the Options hub and its sub-screens - shown named UI widgets (name, vtable, absolute
position, half size) and a screenshot of each. Main menu -> Options, then each hub button found by name.
Shots: tools/test-results/options_probe_<screen>.png. argv: none."""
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
        if a < 0x10000: return ""
        b = g.p.read(a, 48).split(b"\0")[0]
        return b.decode("latin1") if all(32 <= c < 127 for c in b) else ""
    except OSError:
        return ""
def shown():
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            vt = g.p.u32(p); fl = g.p.u32(p + 0x3c)
        except OSError: continue
        if not (dlc + 0x1f0000 <= vt < dlc + 0x200000) or not fl & 0x100000: continue
        x, y = struct.unpack("<2f", g.p.read(p + 8, 8)); hw, hh = struct.unpack("<2f", g.p.read(p + 0x20, 8))
        q = p; path = [name(p)]
        for _ in range(12):
            par = g.p.u32(q + 0x44)
            if not par: break
            try: px, py = struct.unpack("<2f", g.p.read(par + 8, 8))
            except OSError: break
            if g.p.u32(par) == dlc + (0x0feb86e8 - 0x0fcc0000): break
            x += px; y += py; path.append(name(par)); q = par
        out.append((p, vt - dlc + 0x0fcc0000, "/".join(reversed(path)), x, y, hw, hh))
    return out
def dump(tag):
    g.advance(1.0); g.shot(os.path.join(OUT, "options_probe_%s.png" % tag))
    rows = shown(); print("==", tag, len(rows))
    for p, vt, path, x, y, hw, hh in sorted(rows, key=lambda r: r[2]):
        print("  %#x vt %#x %-60s at %.0f,%.0f  half %.0f,%.0f" % (p, vt, path, x, y, hw, hh))
    return rows
try:
    G.boot(g)
    for tag, xy in (("sound", (191, 168)), ("graphics", G.GRAPHICS), ("keys", (207, 250))):
        g.menu_click(*G.OPTIONS); g.advance(1.5)
        g.menu_click(*xy); g.advance(1.5)
        rows = dump(tag)
        if not any("Config" in r[2] or "Slider" in r[2] for r in rows):
            g.menu_click(*xy); g.advance(1.5); dump(tag + "2")
        g.press("esc"); g.advance(1.5); g.press("esc"); g.advance(1.5)
        dump(tag + "_back")
finally:
    g.close()
