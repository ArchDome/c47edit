"""Automated headless test: the mouse wheel cycles items (c47menu WheelItems, part of feature quick_items).

C1_4, "giveall", c47menu loaded. Two wheel notches down from the holster: the item menu opens on the item in hand,
steps two rows (Loud Silverballer, Silverballer) and takes the silenced Silverballer 0.7 s after the last notch.
Then one notch up: the loud Silverballer (GunHardBaller). The item in hand is read from memory only (hero +0x4c ->
held Item -> +0x70 mesh name; no plugin_call between inputs - it loses posted input in lockstep). After each pick the
menu must be closed and no menu picture left on screen. `--stock`: without the plugin (expected to FAIL).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import ASI, menu, pictures_up

RUN_ALONE = True        # wall-clock plugin timing

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False; out = []
    try:
        g.advance(1.5)
        hero = g.hero(); lst, _ = menu(g)
        u32 = headless.u32
        def wheel(notches):
            for _ in range(abs(notches)):
                d = -120 if notches > 0 else 120
                u32.PostMessageW(g.hwnd, 0x020A, (d & 0xffff) << 16, (240 << 16) | 320)
                g.step(2); time.sleep(0.03)
            end = time.time() + 2.0                          # wall clock: steps + the 0.7 s quiet time
            while time.time() < end: g.step(1); time.sleep(0.01)
            g.advance(2.5)                                   # 47 swaps items
            it = g.p.u32(hero + 0x4c)
            name = g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
            closed = not g.p.u32(lst + 0x3c) & 0x100000
            return name, closed and not pictures_up(g)
        out.append(("2 notches down",) + wheel(2))
        out.append(("1 notch up",) + wheel(-1))
        for t, n, c in out: print("%-15s -> %s (%s)" % (t, n, "menu closed" if c else "MENU OPEN or picture left"))
        ok = out[0][1] == "Beretta92Silenced" and out[1][1].startswith("Hardballer") and all(o[2] for o in out)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
