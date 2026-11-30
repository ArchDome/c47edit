"""Probe: does the mouse still turn 47 after a fall? Lift 47 HEIGHT cm into the air (position +0x8e8), let him land,
then mouse / key turns. Prints state word bits per phase. argv: height (cm), --stock (no plugins)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

def wrap(a): return (a + 180) % 360 - 180
H = float(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else 300.0
stock = "--stock" in sys.argv
LEVEL = os.environ.get("LEVEL", "C1_HongKong/C1_2.zip")
g = headless.Game(LEVEL, lock=True, cmds=["god 1"], sound=not stock)
try:
    g.advance(2)
    hero = g.hero()
    st = lambda: g.p.u32(hero + 0x3034)
    r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    cx, cy = r.right // 2, r.bottom // 2
    headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
    def mouse(tag, dx=8, frames=30):
        h0 = g.hero_yaw()
        for _ in range(frames):
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + dx) & 0xffff)); g.step(1)
        g.step(5)
        print("%-22s mouse %+4d px -> 47 %+6.1f deg  state %08x  8a1=%d 8a6=%d 900=%d" % (
            tag, dx * frames, wrap(g.hero_yaw() - h0), st(), g.p.read(hero + 0x8a1, 1)[0], g.p.u32(hero + 0x8a6),
            g.p.read(hero + 0x900, 1)[0]))
    def key(tag, name):
        h0 = g.hero_yaw(); g.hold(name, 1.0); g.step(5)
        print("%-22s key %s -> 47 %+6.1f deg  state %08x" % (tag, name, wrap(g.hero_yaw() - h0), st()))
    mouse("before")
    key("before", "turnleft")
    p = list(g.hero_pos()); print("pos", ["%.0f" % v for v in p])
    m = g.p.read(hero + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p[0], p[1] + H, p[2]) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero)
    seen = 0; frames = 0
    MODE = os.environ.get("MODE", "")
    if "walk" in MODE: g.key_down("forward")
    for i in range(150):
        if "mouse" in MODE and i < 60: headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + 15) & 0xffff))
        if "walk" in MODE and i == 60: g.key_up("forward")
        g.step(1); s = st(); seen |= s
        if i % 10 == 0: print("  f%3d y %.0f state %08x" % (i, g.hero_pos()[1], s))
    print("bits seen during the fall %08x" % seen)
    for k in range(4):
        mouse("after %d" % k)
    key("after", "turnleft")
    mouse("after keys")
    g.hold("forward", 0.5); mouse("after walking")
finally:
    g.close()
