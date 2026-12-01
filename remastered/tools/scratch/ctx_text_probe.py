"""Probe: where the context menu's entry texts live (CrossHairSelection dump, the highlighted text's pointer)."""
import os, sys, struct
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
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
    raw = g.p.read(c_s, 0x100)
    print("cs %#x" % c_s)
    for o in range(0, 0xfc, 1):
        v = struct.unpack_from("<I", raw, o)[0]
        if 0x10000 < v < 0x7fff0000:
            try:
                s = g.p.cstr(v, 40)
                if s and all(32 <= ord(ch) < 127 for ch in s) and len(s) > 2: print("  +%#x -> %#x %r" % (o, v, s))
            except Exception: pass
    for step in (-1, 1, 1):
        wheel(g, step); t = g.p.u32(c_s + 5); print("highlighted ptr %#x %r" % (t, g.p.cstr(t, 40) if t > 0x10000 else ""))
    t = g.p.u32(c_s + 5)
    if t > 0x10000:
        txt = g.p.cstr(t, 40).encode()
        print("text region around %#x:" % t, g.p.read(t - 64, 160))
        # who points at it? scan ZSysMem objects' table area is large; scan 1 MB around cs
        base = c_s & ~0xfffff
        try:
            blk = g.p.read(base, 0x200000)
            for o in range(0, len(blk) - 4, 4):
                if struct.unpack_from("<I", blk, o)[0] == t: print("  pointer to text at %#x" % (base + o))
        except OSError as e: print("scan", e)
    mods = g.p.modules(); print({k: hex(v) for k, v in mods.items() if "hitman" in k or "system" in k})
finally:
    g.close()
