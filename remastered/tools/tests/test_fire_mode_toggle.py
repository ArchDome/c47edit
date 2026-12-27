"""Automated headless test: X (the game's ToggleWeaponMode) switches an automatic gun's fire mode EVERY time, also
many times in a row (playtest 042, owner 12:34: "switch auto -> semi, then after a couple of switches it gets jammed").

C1_2, giveall, the UZI in hand (quick key 3, drawn with one click). The mode is the item's field item+0xfe (2 = auto,
1 = semi-auto; tasks/notes/re-weapons.md, read directly from the hero's item in hand +0x4c). Four rounds:
  1. 6 presses with one shot (a click) between them (a shot moves the item's state on: stock works here);
  2. 8 presses of X, 1.0 s apart, no shot in between (stock: the first switches, the rest are dropped);
  3. 8 presses, 0.3 s apart;  4. 4 more, 1.0 s apart.
Per press it prints the item state (+0xcd) and whether the X reached the item (c47menu_fm_calls).
Every press is made with the controls on (hero +0x8a1; C1_2's script locks them at gt ~26-41 s, MSG_CUILOCK, and the
game rightly ignores X then: the test starts at gt 45 and waits out any lock before a press).
PASS: every press flips the mode (2 -> 1 -> 2 ...), printed per press. The fix (firemode.rs, [Menu] FireModeToggleFix):
the game's item state call 0xfdad3e0 dropped an X while the item's state was still 0xb from the previous X.
`--stock`: without c47menu (the game's own handling; prints what it does).   exit 0 = pass
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Menu", "FireModeToggleFix", "0")]   # tests/mutate.py: the stock toggle jams (red)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
for k, v in {"three": (0x33, 0x04), "x": (0x58, 0x2d)}.items(): headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        click = lambda down: headless.u32.PostMessageW(g.hwnd, 0x0201 if down else 0x0202, 1 if down else 0, (240 << 16) | 320)
        def mode():
            it = g.p.u32(g.hero() + 0x4c)
            return g.p.read(it + 0xfe, 1)[0] if it else -1
        def state():
            it = g.p.u32(g.hero() + 0x4c)
            return g.p.u32(it + 0xcd) if it else -1
        gt = lambda: struct.unpack("<d", g.p.read(g.sysinterface() + 0x37c5, 8))[0]
        calls = (lambda: 0) if stock else (lambda: g.plugin_call(ASI, "c47menu_fm_calls"))
        g.press("three")
        end = time.time() + 2.0
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.0); click(True); g.step(2); click(False); g.advance(2.0)       # draw the gun
        while gt() < 45: g.advance(1.0)                                           # past C1_2's controls lock (gt ~26-41 s)
        m0 = mode()
        print("UZI in hand, mode %d" % m0)
        flips = misses = locked_presses = 0
        for name, n, gap, shoot in (("a shot between", 6, 1.0, True), ("1.0 s apart", 8, 1.0, False),
                                    ("0.3 s apart", 8, 0.3, False), ("1.0 s again", 4, 1.0, False)):
            seq = []; sts = []
            for i in range(n):
                for _ in range(80):                                  # the level locks the controls for a while
                    if g.p.read(g.hero() + 0x8a1, 1)[0]: break        # (C1_2: gt ~26-41 s) - X is rightly ignored then
                    g.advance(0.5)
                a = mode(); s0 = state(); c0 = calls()
                g.press("x"); g.advance(gap)
                h = g.hero(); lk = g.p.read(h + 0x8a1, 1)[0]; hs = g.p.u32(h + 0x3034)
                if not lk: locked_presses += 1
                b = mode(); seq.append(b); sts.append("%d>%d%s" % (s0, state(), "" if calls() > c0 else "!"))
                print("   gt %.1f  X: mode %d -> %d, state %d, controls %s, hero state %#x" % (gt(), a, b, state(), "on" if lk else "LOCKED", hs))
                if a in (1, 2) and b == 3 - a: flips += 1
                else: misses += 1
                if shoot: click(True); g.step(2); click(False); g.advance(0.6)
            print("%-15s modes after each X: %s" % (name, " ".join(str(x) for x in seq)))
            print("%-15s item state (+0xcd) before>after each X (! = X never reached the item): %s" % ("", " ".join(sts)))
        print("%d flips, %d presses that did not switch" % (flips, misses))
        if not stock:
            fx = g.plugin_call(ASI, "c47menu_fm_fix")
            print("c47menu_fm_fix: patch %s, %d repeat presses let through (the stock handler drops them)"
                  % ("in" if fx >> 31 else "NOT in", fx & 0x7fffffff))
        ok = m0 == 2 and misses == 0 and flips == 26 and locked_presses == 0
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
