"""Automated headless test: quick item keys (feature quick_items, scripts\\c47menu.asi).

C1_4 with "giveall" and c47menu loaded (a copy whose ini adds a test-only slot: key 7 = an item nobody owns -> the menu
must open and close with nothing changed) (no ini next to the test copy = defaults: 3 = fibre wire / knives, 4 = pistols,
silenced first, 6 = SMGs / rifles / shotguns). Each key press must leave the item menu closed with the expected item
in hand, read independently: PageDown opens the item menu with its highlight bar (InventoryList +0xd4, = row y + 4)
on the item in hand; that row's button name is the item; a click closes the menu again (taking the same item).
Expected: 3 -> CloseCombatPianoWire, 3 -> the next melee item (a knife), 4 -> GunBeretta92Silenced, 4 -> GunHardBaller,
6 -> SubUzi; the keys typed into the console do nothing. The plugin works in wall-clock time (one bar step per
~60 ms), so the lockstep game is stepped with short real-time pauses while it works.
`--stock`: without the plugin (expected to FAIL).
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
VT_BUTTON, VT_INVLIST = 0x0feb8be8, 0x0feb41c8
PLUG = os.path.join(TOOLS, "test-results", "quick_plugin")
RUN_ALONE = True        # wall-clock plugin timing: keep it out of the parallel batch

def settle(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.015)

def menu(g):
    """(InventoryList object, rows [(y, name)])."""
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try: objs[p] = (g.p.u32(p), g.p.cstr(g.p.u32(p + 0x34), 40), g.p.u32(p + 0x44), g.p.u32(p + 0x3c))
        except OSError: pass
    # HitmanDlc is not always at its preferred base (C2_1, C5_1): relocate the vtables
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    lst = [p for p, v in objs.items() if v[0] == VT_INVLIST + rb and v[1] == "InventoryList"][0]
    rows = sorted((struct.unpack("<f", g.p.read(p + 0xc, 4))[0], v[1]) for p, v in objs.items()
                  if v[0] == VT_BUTTON + rb and v[2] == lst and v[3] & 0x100000)
    return lst, rows

def pictures_up(g):
    """Shown objects among MonitorPics and its children (the item menu's picture panel)."""
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); objs = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try: objs[p] = (g.p.cstr(g.p.u32(p + 0x34), 40), g.p.u32(p + 0x44), g.p.u32(p + 0x3c))
        except OSError: pass
    mp = [p for p, v in objs.items() if v[0] == "MonitorPics"]
    return [v[0] for p, v in objs.items() if (p in mp or v[1] in mp) and v[2] & 0x100000]

def held(g):
    """The item in hand: open the menu, read the bar's row, click to close (same item)."""
    g.press("pagedown"); g.step(3)
    lst, rows = menu(g)
    bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0] - 4
    name = min(rows, key=lambda r: abs(r[0] - bar))[1]
    u32 = headless.u32
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.step(5)
    is_open = bool(g.p.u32(lst + 0x3c) & 0x100000)
    return name, is_open

def main():
    stock = "--stock" in sys.argv
    # the plugin reads the ini next to it: a copy with the default slots plus a test-only slot 4 (key 7)
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nQuick4Key=55\nQuick4=NoSuchItem*\n")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [os.path.join(PLUG, "c47menu.asi")])
    results = []; ok = False
    try:
        g.advance(1.5)
        # key 7 = a test-only slot that matches nothing owned: the menu opens and closes, nothing changes
        before = held(g)[0]
        g.press("7"); settle(g, 1.5)
        lst, rows = menu(g)
        none_closed = not g.p.u32(lst + 0x3c) & 0x100000
        none_same = held(g)[0] == before
        print("'7' (nothing of that kind owned) -> menu %s, %s in hand %s" % ("closed" if none_closed else "STILL OPEN",
              before, "unchanged" if none_same else "CHANGED"))
        start = held(g)[0]
        # typed into the console: nothing happens
        g.press("tilde"); g.step(3); g.press("3"); settle(g, 0.6); g.press("tilde"); g.step(3)
        console = held(g)[0]
        for key in ["3", "3", "4", "4", "6"]:
            g.press(key); settle(g, 2.0)
            lst, _ = menu(g)
            closed = not g.p.u32(lst + 0x3c) & 0x100000
            # no item-menu picture left on screen (the monitor picture under the weapon box): a pick that set the
            # selection without the game's own highlight calls left the opening row's picture up
            g.advance(1.5)
            closed = closed and not pictures_up(g)
            name, _ = held(g)
            results.append((key, name, closed))
            g.shot(os.path.join(TOOLS, "test-results", "quick_%d_%s.png" % (len(results), key)))
        print("start: %s, after '3' in the console: %s" % (start, console))
        for k, n, c in results: print("key %s -> %s (menu %s)" % (k, n, "closed, no picture left" if c else "STILL OPEN or picture left"))
        names = [r[1] for r in results]
        ok = (none_closed and none_same and start == "InvNothing" and console == "InvNothing" and all(r[2] for r in results)
              and names[0] == "CloseCombatPianoWire" and names[1].lower().startswith("closecombatknife")
              and names[2] == "GunBeretta92Silenced" and names[3] == "GunHardBaller" and names[4] == "SubUzi")
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
