"""Scratch (a2-buymenu): the new pistols through the real shop. Needs a TEST install built with new_silverballers = yes
and [Menu] ShopSilverballers=1 in its scripts/c47menu.ini.  Real menu -> C1_2 -> laptop Equipment page: list the
checkbox rows (names + y), open the (i) preview of each new row (screens), tick the new rows, Enter -> mission; the
mission's item list (engine log ammo lines + the item bar cycle) must show the bought pistols.  Hitman.sav restored.
Screens -> test-results/shop_new_*.png"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_laptop_previews import centre, objects, VT_BUTTON
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)
NEW = ("silverballer", "silverballer sd")
BACK = (565, 362)                                            # (i) preview: back arrow, 640x480 menu coords

def rows(g):
    vt = g.p.modules()["hitmandlc.dlc"] + (VT_BUTTON - 0x0fcc0000)
    infos, checks = [], []
    for p, nm in objects(g):
        try: fl = g.p.u32(p + 0x3c); v = g.p.u32(p)
        except OSError: continue
        if v == vt and fl & 0x100000:
            if nm == "WeaponInfo": infos.append(centre(g, p))
            elif nm.startswith("Checkbutton_"): checks.append((nm[12:].strip(), centre(g, p)))
    return sorted(checks, key=lambda c: c[1][1]), infos

def main():
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrtest"
    shutil.copy2(sav, bak)
    try:
        asi = os.path.join(headless.GAME, "scripts", "c47menu.asi")   # no sound = no ASI loader: inject the install's copy
        g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
        try:
            g.capture_log()
            g.advance(1.0); print("shop_rows state: %#x" % g.plugin_call(asi, "c47menu_shop_rows"))
            g.menu_start_level("C1_2", laptop_pages=4); g.advance(2)
            g.menu_point(320, 330); g.shot(os.path.join(OUT, "shop_new_page.png"))
            checks, infos = rows(g)
            print("rows:", [(n, c[1]) for n, c in checks])
            new = [(n, c) for n, c in checks if n.lower() in NEW]
            print("new rows:", [n for n, c in new])
            for n, (cx, cy) in new:                                  # (i) preview of each new row
                if infos:
                    ix, iy = min(infos, key=lambda c: abs(c[1] - cy))
                    g.menu_click(ix, iy); g.advance(2.0)
                    g.shot(os.path.join(OUT, "shop_new_preview_%s.png" % n.lower().replace(" ", "_")))
                    g.menu_click(*BACK); g.advance(1.5)                 # the preview's back arrow
            for n, (cx, cy) in new:                                  # tick
                g.menu_click(cx, cy); g.advance(1)
            g.menu_point(320, 330); g.shot(os.path.join(OUT, "shop_new_ticked.png"))
            g.take_log(); g.press("enter"); g.advance(10)
            ammo = sorted(set(l.split("for ")[-1].strip(". \r\n") for l in g.take_log() if "Inv pic not initialized" in l))
            print("mission ammo:", ammo)
            seen = []
            for _ in range(16):
                g.press("pagedown"); g.step(4)
                try: seen.append(Q.bar_row(g)[1])
                except Exception: seen.append(None)
            print("bar cycle:", seen)
            g.advance(0.5); g.shot(os.path.join(OUT, "shop_new_mission.png"))
            print("alive:", g.alive())
        finally:
            g.close()
    finally:
        os.replace(bak, sav)

if __name__ == "__main__":
    main()
