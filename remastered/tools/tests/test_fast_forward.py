"""Automated headless test: hold Left Alt to fast-forward time in a mission (c47menu FastForward, part of quick_items'
plugin; playtest 006: fast forward moved from T to Left Alt - T is take clothes).

C1_2 with c47menu. Lockstep: every frame has the same raw time step, so game time per frame shows the speed: with T
held it must be ~4x, after releasing it 1x again, and Left Alt in the in-game console must not change it; T and
Right Alt held: 1x (Alt comes as WM_SYSKEYDOWN with VK_MENU; the right one has the extended bit). The speed
float is read back too (ZSysInterface +0x398d). `--stock`: without the plugin (expected to FAIL).
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS["t"] = (0x54, 0x14)
u32 = headless.u32
def alt(g, down, right=False):
    lp = 1 | (0x38 << 16) | (1 << 29) | ((1 << 24) if right else 0) | (0 if down else (3 << 30))
    u32.PostMessageW(g.hwnd, 0x0104 if down else 0x0105, 0x12, lp)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        si = g.sysinterface()
        def rate(n=60):
            t0 = g.time()
            for _ in range(n): g.step(1)
            return (g.time() - t0) / n
        base = rate()
        alt(g, True); g.step(3)
        held = rate(); spd = struct.unpack("<f", g.p.read(si + 0x398d, 4))[0]
        alt(g, False); g.step(3)
        after = rate()
        g.key_down("t"); g.step(3); t_held = rate(); g.key_up("t"); g.step(3)
        alt(g, True, right=True); g.step(3); ralt = rate(); alt(g, False, right=True); g.step(3)
        g.press("tilde"); g.step(3); alt(g, True); g.step(3)
        console = rate(); alt(g, False); g.step(2); g.press("tilde"); g.step(3)
        print("game s per frame: normal %.4f, Left Alt held %.4f (x%.1f, speed float %.1f), released %.4f, T held %.4f, "
              "Right Alt held %.4f, Left Alt in console %.4f" % (base, held, held / base, spd, after, t_held, ralt, console))
        ok = (3.5 < held / base < 4.5 and abs(after / base - 1) < 0.1 and abs(console / base - 1) < 0.1
              and abs(t_held / base - 1) < 0.1 and abs(ralt / base - 1) < 0.1)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
