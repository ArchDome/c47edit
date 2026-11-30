"""Probe: where does the laptop map zoom head? (playtest 003: in widescreen it zooms into a corner).

StateLocation zoom 0x0fd37d40 re-centres on the point (double [this+0xaf], double [this+0xb7]) using the screen size
(sysinterface +0x19 / +0x1d) and constants 0x0feb6d38/40/48/50. Prints those, wheels in 3 notches with the cursor
posted at the window centre and saves screenshots. Run with and without C47_WIDE=1.
usage: python tools/scratch/probe_map_anchor.py [tag]
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_map_zoom import find_location, ASI, u32

OUT = os.path.join(TOOLS, "test-results", "map_anchor")

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else ("wide" if os.environ.get("C47_WIDE") else "43")
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[ASI])
    try:
        g.menu_start_level("C1_2"); g.advance(3)
        for _ in range(3): g.press("enter"); g.advance(3)
        p = find_location(g); assert p
        dlc = g.p.modules()["hitmandlc.dlc"]
        d = lambda va: struct.unpack("<d", g.p.read(dlc + va - 0x0fcc0000, 8))[0]
        si = g.sysinterface()
        print("sysi w/h +0x19/+0x1d:", g.p.u32(si + 0x19), g.p.u32(si + 0x1d), " render +0x21/+0x25:", g.p.u32(si + 0x21), g.p.u32(si + 0x25))
        print("consts 6d38 %.3f 6d40 %.3f 6d48 %.3f 6d50 %.3f" % (d(0x0feb6d38), d(0x0feb6d40), d(0x0feb6d48), d(0x0feb6d50)))
        rd = lambda: (struct.unpack("<d", g.p.read(p + 0xaf, 8))[0], struct.unpack("<d", g.p.read(p + 0xb7, 8))[0])
        print("anchor at open:", rd(), "zoom", struct.unpack("<d", g.p.read(p + 0xa3, 8))[0])
        print("mouse sysi +0xa95/+0xa99:", struct.unpack("<f", g.p.read(si + 0xa95, 4))[0], struct.unpack("<f", g.p.read(si + 0xa99, 4))[0])
        g.shot(os.path.join(OUT, tag + "_0.png"))
        r = (ctypes_rect(g.hwnd))
        c = ((r[1] // 2) << 16) | (r[0] // 2)
        u32.PostMessageW(g.hwnd, 0x0200, 0, c); g.step(3)
        for _ in range(3):
            u32.PostMessageW(g.hwnd, 0x020A, (120 & 0xFFFF) << 16, c); g.step(2)
        g.advance(0.5)
        print("anchor after wheel:", rd(), "zoom", struct.unpack("<d", g.p.read(p + 0xa3, 8))[0])
        print("mouse sysi +0xa95/+0xa99:", struct.unpack("<f", g.p.read(si + 0xa95, 4))[0], struct.unpack("<f", g.p.read(si + 0xa99, 4))[0])
        g.shot(os.path.join(OUT, tag + "_in3.png"))
    finally:
        g.close()

def ctypes_rect(h):
    import ctypes
    r = (ctypes.c_long * 4)(); ctypes.windll.user32.GetClientRect(h, r); return r[2], r[3]

if __name__ == "__main__":
    main()
