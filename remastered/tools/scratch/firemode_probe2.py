"""RE probe 2 (fire mode): which value of [item+0x40]+0x308 / +0x318 is automatic? C1_2, giveall, UZI (quick key 3);
in each mode hold the left button 1.5 s and count 47's shots (c47menu_shots >> 16). Also an M60 / AK if quick key 5
gives one."""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
for k, v in {"three": (0x33, 0x04), "five": (0x35, 0x06), "x": (0x58, 0x2d)}.items(): headless.Game.KEYS.setdefault(k, v)
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
def pick(key):
    g.press(key)
    end = time.time() + 2.0
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.0)
    headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
    headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(2.0)
def shots(): return g.plugin_call(ASI, "c47menu_shots") >> 16
def burst():
    s0 = shots()
    headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.advance(1.5)
    headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.0)
    return shots() - s0
try:
    g.advance(1.5)
    for key in ("three", "five"):
        pick(key)
        it = g.p.u32(g.hero() + 0x4c); w = g.p.u32(it + 0x40)
        rd = lambda: (g.p.u32(w + 0x308), g.p.u32(w + 0x318))
        for _ in range(3):
            m = rd(); n = burst()
            print("%s: item %#x mode fields %s -> %d shots in 1.5 s" % (key, it, m, n))
            g.press("x"); g.advance(1.0)
        g.press("r" if "r" in headless.Game.KEYS else "reload"); g.advance(3.0)
finally:
    g.close()
