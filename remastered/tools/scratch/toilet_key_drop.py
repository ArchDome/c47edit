"""Scratch: user's task 'Make toilet key droppable' (C1_3). giveall, take KeyToilet (quick-key slot 4 = key 7, plugin
copy + ini), press drop (G), check: still in hand? (held Item -> mesh name), still in the item menu (row shown)?
Variant --dropsound: a test copy where KeyToilet's DropSound = the guns' (1153)."""
import os, sys, shutil, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless, c47spk as S
from test_quick_items import ASI, menu
headless.Game.KEYS["7"] = (0x37, 0x08)
def held(g, hero):
    it = g.p.u32(hero + 0x4c)
    return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
def run(item, level_rel):
    d = os.path.join(TOOLS, "test-results", "drop_" + item); os.makedirs(d, exist_ok=True); shutil.copy2(ASI, d)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nQuick4Key=55\nQuick4=%s\n" % item)
    g = headless.Game(level_rel, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[os.path.join(d, "c47menu.asi")])
    try:
        g.advance(2); hero = g.hero()
        g.press("7"); end = time.time() + 2.0
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(2.0); before = held(g, hero)
        g.press("drop"); g.advance(2.0); after = held(g, hero)
        g.press("pagedown"); g.step(4); lst, rows = menu(g); owned = item in [n for y, n in rows]
        u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        print("%-24s in hand before drop: %-14s after: %-14s still in item menu: %s" % (item, before, after, owned))
    finally:
        g.close()
if "--dropsound" in sys.argv:
    path, rel = headless.private_level("C1_HongKong")
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_3.zip"))
    o = [o for o in lv.objects if o.name == "KeyToilet" and o.classname == "ZITEMGROUP"][0]
    print("set DropSound:", o.set("DropSound", 1153) if hasattr(o, "set") else "no setter")
    lv.save(path)
    try: run("KeyToilet", rel.replace("\\", "/"))
    finally: os.remove(path)
else:
    for item in ("KeyToilet", "CloseCombatKnifeKitchen", "GunBeretta92"):
        run(item, "C1_HongKong/C1_3.zip")
