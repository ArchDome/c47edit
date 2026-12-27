"""Automated headless test: the mouse wheel cycles items (c47menu WheelItems, part of feature quick_items).

C1_4, "giveall", c47menu loaded. Two wheel notches down from the holster: the item menu opens on the item in hand and
steps two rows. Playtest 003: the wheel must NOT take an item by itself - after 2 s without a click the menu is still
open and 47's hands are unchanged; a left click then takes the item two rows down (which one depends on the
installed gun choice, 9c99a39: the Beretta 92SD or the Hardballer). One notch up + click: the row above, another item. The item in hand is read from memory only
(hero +0x4c -> held Item -> +0x70 mesh name; no plugin_call between inputs - it loses posted input in lockstep).
After each click the menu must be closed and no menu picture left on screen.
Playtest 005: a number key still works with the menu open after a scroll (one notch, then 3 + click = the Uzi) and
with the menu opened by PageDown (2 + click = a pistol, not the Uzi in hand).
`--stock`: without the plugin (expected to FAIL: the game ignores the wheel).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import ASI, menu, pictures_up

RUN_ALONE = "timing"  # wall-clock plugin timing
MUTATE = [("ini", "c47menu", "Menu", "WheelItems", "0"), ("no_plugin", "c47menu")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False; out = []
    try:
        g.advance(1.5)
        hero = g.hero(); lst, _ = menu(g)
        u32 = headless.u32
        def held():
            it = g.p.u32(hero + 0x4c)
            return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
        def is_open(): return bool(g.p.u32(lst + 0x3c) & 0x100000)
        def wheel(notches):
            before = held()
            for _ in range(abs(notches)):
                d = -120 if notches > 0 else 120
                u32.PostMessageW(g.hwnd, 0x020A, (d & 0xffff) << 16, (240 << 16) | 320)
                g.step(2); time.sleep(0.03)
            end = time.time() + 2.0                          # wall clock: well past the old 0.7 s auto-take
            while time.time() < end: g.step(1); time.sleep(0.01)
            g.advance(1.0)
            waited = (held(), is_open())                     # must be: same item, menu still open
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
            g.advance(2.5)                                   # 47 swaps items
            no_auto = waited[0] == before and waited[1]
            return held(), no_auto, (not is_open()) and not pictures_up(g), waited
        out.append(("2 notches down",) + wheel(2))
        out.append(("1 notch up",) + wheel(-1))
        # playtest 005: a number key after a scroll (the menu still open) / with the menu opened by PageDown
        def key_then_click(opener, key):
            before = held(); opener()
            end = time.time() + 1.0
            while time.time() < end: g.step(1); time.sleep(0.01)
            g.press(key)
            end = time.time() + 1.5
            while time.time() < end: g.step(1); time.sleep(0.01)
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
            g.advance(2.5)
            return held(), before
        def notch():
            u32.PostMessageW(g.hwnd, 0x020A, (120 & 0xffff) << 16, (240 << 16) | 320); g.step(2)
        def pgdn(): g.press("pagedown")
        keys = [("wheel, then 3",) + key_then_click(notch, "3"), ("PageDown, then 2",) + key_then_click(pgdn, "2")]
        for t, n, b in keys: print("%-17s -> %s (was %s)" % (t, n, b))
        for t, n, na, c, w in out:
            print("%-15s -> after 2 s: %s, menu %s (%s) | after click: %s (%s)" % (
                t, w[0], "open" if w[1] else "closed", "no auto-take" if na else "TOOK BY ITSELF / NOT OPEN",
                n, "menu closed" if c else "MENU OPEN or picture left"))
        ok = (out[0][1] != "-" and out[1][1] != out[0][1]            # the rows depend on the gun choice (9c99a39)
              and keys[0][1] == "Uzi" and keys[1][1] not in ("Uzi", "-")     # the key's item, not the wheel's row
              and all(o[2] and o[3] for o in out))
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
