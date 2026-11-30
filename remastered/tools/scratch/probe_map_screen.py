"""Find the laptop map screen object (StateLocation, vtable 0x0feb7798) on the heap; wheel it; print its zoom fields."""
import ctypes, os, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "map_zoom"); os.makedirs(OUT, exist_ok=True)
u32 = ctypes.windll.user32
stock = "--stock" in sys.argv
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
try:
    g.menu_start_level("C1_2"); g.advance(3)
    for _ in range(3): g.press("enter"); g.advance(3)
    vt = g.p.modules()["hitmandlc.dlc"] + (0x0feb7798 - 0x0fcc0000)
    hits = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000: continue
        try: raw = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(raw[: size // 4 * 4], dtype="<u4")
        hits += [base + int(i) * 4 for i in np.nonzero(a == vt)[0]]
    p = hits[0]
    def st(tag):
        g.shot(os.path.join(OUT, "probe_%s.png" % tag))
        return "zoom %.1f a7 %08x max %d +0xaf %.1f +0xb7 %.1f" % (struct.unpack("<d", g.p.read(p + 0xa3, 8))[0], g.p.u32(p + 0xa7),
            g.p.u32(p + 0xab), struct.unpack("<d", g.p.read(p + 0xaf, 8))[0], struct.unpack("<d", g.p.read(p + 0xb7, 8))[0])
    md = g.plugin_call(ASI, "c47menu_map") & 0xffffffff if not stock else 0
    if md: print("map data", [hex(g.p.u32(md + 4 * i)) for i in range(4)], "now-ish", hex(g.p.u32(md)))
    print("hits", [hex(h) for h in hits], "start", st("0"))
    g.menu_click(121, 117); g.step(5); print("magnifier tool", st("tool"))
    g.menu_drag(380, 200, 380, 260); g.step(5); print("drag down", st("drag"), md and hex(g.p.u32(md)))
    g.key_down("pageup"); g.step(20); print("pageup", st("pageup2"), md and hex(g.p.u32(md))); g.key_up("pageup"); g.step(3)
finally:
    g.close()
