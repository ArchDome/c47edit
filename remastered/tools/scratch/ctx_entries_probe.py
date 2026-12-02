"""Probe (review: T opens any context menu): can the context menu's entry texts be read before it opens?
C1_2, test_hold_context's set-up (a body under the crosshair, "Pick up UZI / Take clothes / Cancel"). Dumps the
CrossHairSelection object's dwords that point at text, or at arrays of pointers to text (2 levels), menu closed."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, struct
from test_hold_context import ASI, setup, cs, wall

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
def txt(a):
    try:
        b = g.p.read(a, 24).split(b"\0")[0]
        return b.decode() if len(b) >= 3 and all(32 <= c < 127 for c in b) else None
    except (OSError, ValueError): return None
try:
    wall(g, 1.5); setup(g); g.step(5)
    cui = g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff
    for _ in range(12):
        if cs(g, cui)["count"] > 0: break
        g.turn(0, 120); g.step(4)
    c = g.p.u32(cui + 0xc); print("cs %#x state %s" % (c, cs(g, cui)))
    raw = g.p.read(c, 0x200)
    for off in range(0, 0x1fc):
        v = struct.unpack_from("<I", raw, off)[0]
        if v < 0x10000: continue
        t = txt(v)
        if t: print("  +%#x -> %r" % (off, t)); continue
        try: arr = struct.unpack("<8I", g.p.read(v, 32))
        except OSError: continue
        for i, p in enumerate(arr):
            if p > 0x10000:
                t = txt(p)
                if t: print("  +%#x -> [%d] %r" % (off, i, t))
                else:
                    try:
                        for k in range(0, 0x40, 4):
                            q = g.p.u32(p + k); t2 = txt(q) if q > 0x10000 else None
                            if t2: print("  +%#x -> [%d] +%#x %r" % (off, i, k, t2))
                    except OSError: pass
finally:
    g.close()
