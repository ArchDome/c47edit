"""Scratch spike, end to end through the REAL shop: a separate "GunSilverballer" item bought in C1_2's briefing laptop
shows up in the C1_2 mission.  Temporarily patches the TEST install (all restored afterwards, verified):
  HitmanDlc.dlc  table slot 7 -> pistols bit 0x80, name "GunSilverballer" (try_silverballer_shop.patch_dll)
  C1_2_Laptop.zip  GunHardBaller item group cloned as GunSilverballer (LocaleID renamed), pistol mask |= 0x80
  C1_2.zip         same clone (whole subtree) in the mission's clip Items group
Then: menu -> C1_2 -> laptop -> Equipment (screenshot: find the new row) -> click its checkbox (y from argv) ->
Enter -> mission -> item menu screenshot.  Hitman.sav is restored too.  Screens: test-results/sb_e2e_*.png"""
import os, sys, shutil, copy
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, c47spk as S
from try_silverballer_shop import patch_dll
from test_menu_click import TO_LEVEL_LIST, ROW_Y

OUT = os.path.join(TOOLS, "test-results")
G = headless.GAME
FILES = [os.path.join(G, "HitmanDlc.dlc"), os.path.join(G, "C1_HongKong", "C1_2_Laptop.zip"),
         os.path.join(G, "C1_HongKong", "C1_2.zip"), os.path.join(G, "Hitman.sav")]

def rename_locale(dbl):
    n = 0
    for e in dbl.entries:
        if isinstance(e[2], str) and e[2] == "GunHardBaller": e[2] = "GunSilverballer"; n += 1
    return n

def build_laptop(src, dst):
    lv = S.Level(src)
    g = [o for o in lv.objects if o.name == "GunHardBaller" and o.classname == "ZITEMGROUPWEAPON"][0]
    dbl = copy.deepcopy(g.dbl); rename_locale(dbl)
    parent = [o for o in lv.objects if any(sc is g.chunk for sc in o.chunk.subchunks)][0]
    lv.insert_object(parent, "GunSilverballer", list(lv.header(g.hoff)), dbl, (0.0, 0.0, 0.0), bytes(16))
    o = [x for x in lv.objects if x.name == "StateEquipment"][0]
    props = o.props(); names = [e[0] for e in (props.items() if isinstance(props, dict) else props)]
    end = names.index("<end ZWINGROUP_StateEquipment>")
    o.dbl.entries[end + 1 + 4][2] |= 0x80; lv.dirty.add(o)
    lv.save(dst)

def build_mission(src, dst):
    lv = S.Level(src)
    g = [o for o in lv.objects if o.name == "GunHardBaller" and o.classname == "ZITEMGROUPWEAPON"][0]
    new = lv.clone_subtree(g, "GunSilverballer"); rename_locale(new.dbl); lv.dirty.add(new)
    lv.dirty.add(lv.objects[0]); lv.save(dst)

def main():
    y_click = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    baks = [f + ".rre2e" for f in FILES]
    for f, b in zip(FILES, baks): shutil.copy2(f, b)
    try:
        data = patch_dll(FILES[0]); open(FILES[0], "wb").write(data)
        build_laptop(baks[1], FILES[1]); build_mission(baks[2], FILES[2])
        g = headless.Game(None, lock=True, timeout=120)
        try:
            g.capture_log()
            for s in TO_LEVEL_LIST.split(","):
                if s.startswith("w"): g.advance(float(s[1:]))
                else: g.press(s)
            g.menu_click(120, ROW_Y(2)); g.step(10); g.press("enter"); g.advance(10)
            for _ in range(4): g.press("enter"); g.advance(1.5)
            g.advance(2); g.menu_point(320, 330); g.shot(os.path.join(OUT, "sb_e2e_equipment.png"))
            if y_click:
                g.menu_click(150, y_click); g.advance(1); g.menu_point(320, 330); g.shot(os.path.join(OUT, "sb_e2e_bought.png"))
                g.press("enter"); g.advance(10)
                g.press("pagedown"); g.step(4); g.advance(0.5); g.shot(os.path.join(OUT, "sb_e2e_items.png"))
                for l in g.take_log():
                    if "ilverballer" in l or "WARNING" in l and "Silver" in l: print("log:", l[-110:])
        finally:
            g.close()
    finally:
        for f, b in zip(FILES, baks): os.replace(b, f)
    fresh = os.path.join(headless.C47, "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")
    print("restored; DLL == fresh:", open(FILES[0], "rb").read() == open(fresh, "rb").read())

if __name__ == "__main__":
    main()
