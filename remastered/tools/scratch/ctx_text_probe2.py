"""Probe 2: every copy of the context menu's texts in memory and every pointer to them."""
import os, sys, struct, re
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, mem
from test_hold_context import ASI, setup, cs, wall, wheel
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
try:
    setup(g); g.step(5)
    cui = g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff
    for _ in range(12):
        if cs(g, cui)["count"] > 0: break
        g.turn(0, 120); g.step(4)
    c = (240 << 16) | 320
    u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
    c_s = g.p.u32(cui + 0xc)
    seen = {}
    for st in (-1, 1):
        wheel(g, st); t = g.p.u32(c_s + 5); seen[g.p.cstr(t, 40)] = t
    print("highlighted:", {k: hex(v) for k, v in seen.items()})
    blobs = []
    for base, size, typ in mem.regions(g.p):
        if size > 0x4000000: continue
        try: blobs.append((base, g.p.read(base, size), typ))
        except OSError: pass
    mods = g.p.modules()
    def where(a):
        for n, b in mods.items():
            if b <= a < b + 0x400000: return "%s+%#x" % (n, a - b)
        return "heap"
    for pat in (rb"Take clothes\x00", rb"Drag[ -~]{0,20}\x00", rb"Pick up[ -~]{0,4}\x00", rb"Cancel\x00"):
        hits = [(b + m.start(), m.group()) for b, blob, _ in blobs for m in re.finditer(pat, blob)]
        print(pat, len(hits))
        for a, s in hits[:12]:
            ptrs = [b + o for b, blob, _ in blobs for o in [m.start() for m in re.finditer(re.escape(struct.pack("<I", a)), blob)] if o % 4 == 0 or True]
            print("   %#x %-10s %r  hdr %s  ptrs %s" % (a, where(a), s, g.p.read(a - 12, 12).hex(), [hex(p) + "(" + where(p) + ")" for p in ptrs[:6]]))
finally:
    g.close()
