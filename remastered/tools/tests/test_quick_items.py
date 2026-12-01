"""Automated headless test: quick item keys (feature quick_items, scripts\\c47menu.asi).

Playtest 004 numbering (the later Hitman games) and Half-Life 2 style: 1 melee / fibre wire, 2 pistols, 3 SMGs,
4 shotguns, 5 assault rifles, 6 sniper rifles, 0 everything else. A key opens the item menu with the bar on the next
item of that kind (again = the next one) and does NOT take it: the player clicks.
C1_4 with "giveall" and c47menu loaded (a copy whose ini adds a test-only spare slot: key 7 = an item nobody owns ->
the menu opens, nothing changes, a click puts it away). For each key: 2 s after the press the menu is OPEN, the bar's
row (InventoryList +0xd4 = row y + 4) is the expected item and the hands are unchanged (hero +0x4c); then a click
takes it, the menu closes and no picture is left. Expected: 1 -> CloseCombatPianoWire, 1 -> a knife, 2 ->
GunBeretta92Silenced, 2 -> GunHardBaller, 3 -> SubUzi, 0 -> an item of no weapon kind; the key typed into the console
does nothing. The plugin works in wall-clock time, so the lockstep game is stepped with short real-time pauses.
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
headless.Game.KEYS.update({"1": (0x31, 0x02), "2": (0x32, 0x03), "0": (0x30, 0x0B)})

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

def bar_row(g):
    lst, rows = menu(g)
    bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0] - 4
    return lst, min(rows, key=lambda r: abs(r[0] - bar))[1]

def in_hand(g, hero):
    it = g.p.u32(hero + 0x4c)
    return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"

def click(g):
    u32 = headless.u32
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.step(5)

WEAPON_KINDS = ("closecombat", "shuriken", "gun", "sub", "rifle", "suitcasesniper", "inv")

def main():
    stock = "--stock" in sys.argv
    # the plugin reads the ini next to it: a copy with the default slots plus the test-only spare slot 8 (key 7)
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nQuick8Key=55\nQuick8=NoSuchItem*\n")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [os.path.join(PLUG, "c47menu.asi")])
    results = []; ok = False
    try:
        g.advance(1.5)
        hero = g.hero()
        before = held(g)[0]
        g.press("7"); settle(g, 1.5)
        lst, _ = menu(g)
        opened = bool(g.p.u32(lst + 0x3c) & 0x100000)
        if opened: click(g)
        none_same = held(g)[0] == before
        print("'7' (nothing of that kind owned) -> menu %s, %s in hand %s" % ("open" if opened else "closed",
              before, "unchanged" if none_same else "CHANGED"))
        start = held(g)[0]
        g.press("tilde"); g.step(3); g.press("1"); settle(g, 0.6); g.press("tilde"); g.step(3)
        console = held(g)[0]
        for key in ["1", "1", "2", "2", "3", "0"]:
            hands0 = in_hand(g, hero)
            g.press(key); settle(g, 2.0)
            lst, row = bar_row(g)
            is_open = bool(g.p.u32(lst + 0x3c) & 0x100000)
            hands1 = in_hand(g, hero)
            click(g); g.advance(1.5)
            closed = not g.p.u32(lst + 0x3c) & 0x100000 and not pictures_up(g)
            name, _ = held(g)
            results.append((key, row, is_open and hands1 == hands0, name == row, closed))
            g.shot(os.path.join(TOOLS, "test-results", "quick_%d_%s.png" % (len(results), key)))
        print("start: %s, after '1' in the console: %s" % (start, console))
        for k, row, waited, took, c in results:
            print("key %s -> highlighted %s (menu open, hands unchanged: %s) -> click took it: %s, menu closed: %s" % (
                k, row, waited, took, c))
        rows = [r[1] for r in results]
        ok = (none_same and start == "InvNothing" and console == "InvNothing" and all(r[2] and r[3] and r[4] for r in results)
              and rows[0] == "CloseCombatPianoWire" and rows[1].lower().startswith("closecombatknife")
              and rows[2] == "GunBeretta92Silenced" and rows[3] == "GunHardBaller" and rows[4] == "SubUzi"
              and not rows[5].lower().startswith(WEAPON_KINDS))
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
