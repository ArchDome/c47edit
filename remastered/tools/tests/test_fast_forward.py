"""Automated headless test: hold T to fast-forward time in a mission (c47menu FastForward, part of quick_items' plugin).

C1_2 with c47menu. Lockstep: every frame has the same raw time step, so game time per frame shows the speed: with T
held it must be ~4x, after releasing it 1x again, and T typed into the in-game console must not change it. The speed
float is read back too (ZSysInterface +0x398d). `--stock`: without the plugin (expected to FAIL).
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS["t"] = (0x54, 0x14)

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
        g.key_down("t"); g.step(3)
        held = rate(); spd = struct.unpack("<f", g.p.read(si + 0x398d, 4))[0]
        g.key_up("t"); g.step(3)
        after = rate()
        g.press("tilde"); g.step(3); g.key_down("t"); g.step(3)
        console = rate(); g.key_up("t"); g.step(2); g.press("tilde"); g.step(3)
        print("game s per frame: normal %.4f, T held %.4f (x%.1f, speed float %.1f), released %.4f, T in console %.4f"
              % (base, held, held / base, spd, after, console))
        ok = 3.5 < held / base < 4.5 and abs(after / base - 1) < 0.1 and abs(console / base - 1) < 0.1
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
