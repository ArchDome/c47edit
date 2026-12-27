"""Automated headless test: the console text is bigger at high resolutions (c47gfx focus.rs console_font).

The console is RenderOpenGL's 5x6-pixel MiniFont drawn in real pixels; its device keeps the scale at +0xf3 and the
glyph size at +0x123 / +0x127 (device = [[RenderOpenGL 0xfba7274] + 0x74], real height +0x87). c47gfx sets the
scale to max(1, height / 480). Lockstep, C1_2 at 1920x1080 (expected scale 2: 10 x 12 pixel glyphs) and at
640x480 (stays 1). A screenshot with the console open is saved for the eye (test-results/console_font/).
`--stock`: no plugin (expected to FAIL: 1 at 1080p).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

RUN_ALONE = False
MUTATE = [("ini", "c47gfx", "Window", "ConsoleScale", "1"), ("no_plugin", "c47gfx")]   # ConsoleScale 1 = the stock size (focus.rs; 0 = auto)
OUT = os.path.join(TOOLS, "test-results", "console_font")

def font(g):
    rgl = g.p.modules()["renderopengl.dll"]
    dev = g.p.u32(g.p.u32(rgl + 0x37274) + 0x74)
    s, w, h = (struct.unpack("<f", g.p.read(dev + o, 4))[0] for o in (0xf3, 0x123, 0x127))
    return s, w, h, struct.unpack("<i", g.p.read(dev + 0x87, 4))[0]

def run(res, stock, tag):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, res=res, cmds=["god 1"], plugins=[] if stock else [GFX])
    try:
        g.step(20)
        s, w, h, height = font(g)
        u = headless.u32
        u.PostMessageW(g.hwnd, 0x0100, 0xC0, 1 | (0x29 << 16)); g.step(3)       # console key (scan 0x29)
        u.PostMessageW(g.hwnd, 0x0101, 0xC0, 1 | (0x29 << 16) | (3 << 30)); g.step(3)
        g.cmd("printstatus"); g.step(5)
        os.makedirs(OUT, exist_ok=True); g.shot(os.path.join(OUT, tag + ".png"))
        print("%-10s height %d: font scale %.1f, glyph %.0f x %.0f" % (res, height, s, w, h))
        return s, height
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv; tag = "stock_" if stock else ""
    s_hi, h_hi = run("1920x1080", stock, tag + "1080")
    s_lo, _ = run("640x480", stock, tag + "480")
    ok = h_hi == 1080 and s_hi == 2.0 and s_lo == 1.0
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
