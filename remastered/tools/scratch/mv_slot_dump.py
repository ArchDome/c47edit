"""Probe: dump 47's run animation slots (0xa4 bytes) as dwords / floats / doubles next to their clips' record root motion,
to see what a slot caches besides the clip handle (omni sprint: swapping only the handle kept the stock speed)."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_crouch
path, rel = headless.cached_level("C1_HongKong", test_crouch.build, key=("crouch", 1),
    depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
g = headless.Game(rel.replace(os.sep, "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[])
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    for off in (0x1855, 0x18f9, 0x199d, 0x1a41, 0x1d75, 0x2711):
        b = g.p.read(h + off, 0xa4); rec = struct.unpack_from("<I", b, 0)[0]
        nm = g.p.cstr(rec, 24); rr = g.p.read(rec, 0x84)
        f0, f1, nl, fps = struct.unpack_from("<4I", rr, 0x60); rm = struct.unpack_from("<3f", rr, 0x70)
        print("slot +%#x %s frames %d fps %d root %s" % (off, nm, f1 - f0 + 1, fps, ["%.1f" % x for x in rm]))
        for o in range(4, 0xa4, 4):
            d = struct.unpack_from("<I", b, o)[0]; f = struct.unpack_from("<f", b, o)[0]
            dd = struct.unpack_from("<d", b, o)[0] if o + 8 <= 0xa4 else 0
            if d: print("   +%02x %08x f %-12.4g d %-12.4g" % (o, d, f, dd))
finally:
    g.close()
