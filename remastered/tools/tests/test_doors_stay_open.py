"""Automated headless test: open doors stay open (owner, playtest 023: "can we make it so open doors don't
automatically close after a period of time?"; c47menu DoorsStayOpen, plugins/c47menu/src/doors.rs).

C1_4 (and C1_2 with `--level C1_2`): find every door object (heap scan for the three Doors.cpp vtables), open the
closed, unlocked ones whose auto-close byte (+0x1c) is set with the door's own open call (vfunc 0x30, as 47 or a
guard does), check they are open, wait 40 s of game time (the engine's deadline is a few seconds; blocked doors
retry every 5 s), and read their status again (+0x7d: 0/1 opening/open, 2/3 closing/closed). Then close one of them
with the door's close call (vfunc 0x34) and check it really closes (a door can still be shut on purpose).
  fixed (c47menu.asi loaded): every opened door still open after 40 s; the closed-on-purpose one closes; PASS.
  `--stock` (no plugin, expected FAIL): the doors close by themselves.
Muted, no mouse. python tests/test_doors_stay_open.py [--stock] [--level C1_2]
"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "scratch")); sys.path.insert(0, TOOLS)
import headless
from clip_scan_regions import regions

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
VTS = (0x0feb0320, 0x0feb0370, 0x0feb0450)
LEVELS = {"C1_4": "C1_HongKong/C1_4.zip", "C1_2": "C1_HongKong/C1_2.zip"}
WAIT = 40.0
MUTATE = [("ini", "c47menu", "Menu", "DoorsStayOpen", "0")]   # lib.rs on(): a [Menu] key, not [Doors]

def doors(g):
    p = g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    want = np.array([v + rb for v in VTS], dtype="<u4"); out = []
    for base, size in regions(p.h):
        try: b = p.read(base, size)
        except OSError: continue
        a = np.frombuffer(b[: len(b) // 4 * 4], dtype="<u4")
        for i in np.nonzero(np.isin(a, want))[0]:
            d = base + 4 * int(i)
            try:
                st = p.u32(d + 0x7d); geo = p.u32(d + 0x91); nm = p.cstr(p.u32(geo + 0x34), 48)
            except OSError: continue
            if st <= 3: out.append((d, nm))
    return out

def state(g, d):
    p = g.p
    return p.u32(d + 0x7d), p.read(d + 0x1c, 1)[0], p.read(d + 0x1d, 1)[0]

def main():
    stock = "--stock" in sys.argv
    lv = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_4"
    g = headless.Game(LEVELS[lv], lock=True, timeout=300, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        g.advance(4.0)
        if not stock:
            st = g.plugin_call(ASI, "c47menu_doors", (0,))
            print("c47menu_doors =", st, "(1 = patched)")
            if st != 1: print("FAIL: DoorsStayOpen not active"); sys.exit(1)
        ds = doors(g); hero = g.hero()
        picked = []
        for d, nm in ds:
            s, auto, locked = state(g, d)
            if s == 3 and auto and not locked: picked.append((d, nm))
        print("%d doors, %d closed + unlocked + auto close:" % (len(ds), len(picked)), ", ".join(n for _, n in picked[:12]))
        if not picked: print("FAIL: no door to test"); sys.exit(1)
        picked = picked[:8]
        for d, nm in picked:
            g.remote.call(g.p.u32(g.p.u32(d) + 0x30), (g.p.u32(d + 0x91),), this=d)
        g.advance(2.0)
        opened = [(d, nm) for d, nm in picked if state(g, d)[0] in (0, 1)]
        print("opened:", len(opened), "of", len(picked))
        if not opened: print("FAIL: the open call opened nothing"); sys.exit(1)
        g.advance(WAIT)
        still = [(d, nm) for d, nm in opened if state(g, d)[0] in (0, 1)]
        for d, nm in opened: print("  %-34s status after %.0f s: %d" % (nm, WAIT, state(g, d)[0]))
        shut_ok = True
        if still:                                   # a door can still be closed on purpose
            d, nm = still[0]
            g.remote.call(g.p.u32(g.p.u32(d) + 0x34), (g.p.u32(d + 0x91),), this=d)
            g.advance(6.0)
            shut_ok = state(g, d)[0] in (2, 3)
            print("  closed on purpose: %s -> status %d" % (nm, state(g, d)[0]))
        ok = len(still) == len(opened) and shut_ok
        print("%s (%s, %s): %d of %d opened doors still open after %.0f s%s"
              % ("PASS" if ok else "FAIL", "stock" if stock else "fixed", lv, len(still), len(opened), WAIT,
                 "" if shut_ok else "; a closed-on-purpose door did not close"))
        sys.exit(0 if ok else 1)
    finally:
        g.close()

if __name__ == "__main__":
    main()
