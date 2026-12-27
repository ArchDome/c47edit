"""Automated headless test: the laptop map screen zooms with the mouse wheel (c47menu.asi, LaptopKeys).

Real menu route to the C1_2 briefing laptop, Enter x3 -> the Location (map) page. The map state object
(StateLocation, vtable 0x0feb7798) keeps its camera distance as a double at +0xa3 (1200..MaxZoomOut [+0xab], 10000 on C1_2; see
plugins/c47menu/src/laptop.rs); the test finds it by scanning the heap for the vtable and reads it:
  1. wheel up x3   -> distance shrinks (zoom in), and the screen changes
  2. wheel down x3 -> distance grows again
`--level C1_4`: another briefing laptop (default C1_2, a hand-made one).
`--stock`: same without the plugin (expected to FAIL: the wheel does nothing on the map).
"""
import ctypes, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
from PIL import Image

RUN_ALONE = True      # menu route by keys and cursor (see HEADLESS.md)
MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]   # lib.rs:377 build_map_zoom (no_plugin would crash in plugin_call)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "map_zoom")
VT_LOCATION = 0x0feb7798
u32 = ctypes.windll.user32


def find_location(g):
    """The live StateLocation object: vtable match + a sane zoom (1000..20000) and MaxZoomOut."""
    vt = g.p.modules()["hitmandlc.dlc"] + (VT_LOCATION - 0x0fcc0000)
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 0x4000000: continue          # private heap memory only
        try: raw = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(raw[: size // 4 * 4], dtype="<u4")
        for i in np.nonzero(a == vt)[0]:
            p = base + int(i) * 4
            try:
                z = struct.unpack("<d", g.p.read(p + 0xa3, 8))[0]
                mx = g.p.u32(p + 0xab)
            except OSError: continue
            if 1000 <= z <= 20000 and 1000 <= mx <= 20000: return p
    return None


def zoom(g, p): return struct.unpack("<d", g.p.read(p + 0xa3, 8))[0]


def wheel(g, notches):
    for _ in range(abs(notches)):
        u32.PostMessageW(g.hwnd, 0x020A, ((120 if notches > 0 else -120) & 0xFFFF) << 16, 0)
        g.step(2)
    g.advance(0.5)


def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
    ok = False
    try:
        g.menu_start_level(level); g.advance(3)
        for _ in range(3): g.press("enter"); g.advance(3)     # Mission -> Target -> Location (map)
        def shot(tag):
            path = os.path.join(OUT, "test_%s.png" % tag); g.shot(path)
            return np.asarray(Image.open(path).convert("L"), dtype=np.int16)
        p = find_location(g)
        assert p is not None, "StateLocation not found (map page not up?)"
        g.advance(1.0); mode = g.p.read(p + 0x46, 1)[0]      # the pan hand is the selected tool by default (mode 1)
        hand = 0 if stock else g.plugin_call(ASI, "c47menu_map_hand")
        print("map tool mode:", mode, "hand state:", hand)
        s0 = shot("start"); z0 = zoom(g, p)
        g.advance(0.5); quiet = float(np.abs(shot("start2") - s0).mean())
        wheel(g, 3); z_in = zoom(g, p); d_in = float(np.abs(shot("wheel_up") - s0).mean())
        s_in = shot("in3")
        wheel(g, -1); wheel(g, 1)                    # one notch out, one back in, mouse not moved: the same view
        z_rt = zoom(g, p); d_rt = float(np.abs(shot("roundtrip") - s_in).mean())
        # two notches in ONE frame must zoom geometrically (0.85 x 0.85), not linearly (the stub applies one notch per call)
        for _ in range(2): u32.PostMessageW(g.hwnd, 0x020A, (120 & 0xFFFF) << 16, 0)
        g.step(3); g.advance(0.3); z_two = zoom(g, p)
        two_ok = abs(z_two - z_rt * 0.85 * 0.85) < z_rt * 0.003
        print("two notches in one frame: %.3f -> %.3f (geometric %.3f)" % (z_rt, z_two, z_rt * 0.7225))
        for _ in range(2): u32.PostMessageW(g.hwnd, 0x020A, ((-120) & 0xFFFF) << 16, 0)
        g.step(3); g.advance(0.3)
        wheel(g, -3); z_out = zoom(g, p)
        print("round trip: distance %.6f -> %.6f, screen change %.2f (idle %.1f); fully out again %.6f vs start %.6f"
              % (z_in, z_rt, d_rt, quiet, z_out, z0))
        rt_ok = abs(z_rt - z_in) < z_in * 1e-6 and d_rt < quiet + 0.5 and abs(z_out - z0) < z0 * 1e-6
        print("map distance: start %.0f -> wheel up x3 %.0f -> wheel down x3 %.0f; screen change %.1f (idle %.1f)"
              % (z0, z_in, z_out, d_in, quiet))
        ok = z_in < z0 * 0.8 and z_out > z_in * 1.2 and d_in > quiet + 2.0 and g.alive() and rt_ok and two_ok and (stock or mode == 1)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
