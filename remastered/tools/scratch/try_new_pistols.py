"""Scratch (a2-buymenu): the new Silverballer / SD items in a mission. A private C1_4 copy run through
rr_new_pistols.apply_zip, c47menu with [Menu] ShopSilverballers=1 (shop_rows.rs) from a test folder; giveall; the item
bar cycled for the names; pick GunSilverballer, fire; pick GunSilverballerSD, fire; then the Hardballer and, with Ctrl
held, the Silverballer (dual wield of two different items).  Screens -> test-results/new_pistols_*.png"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import build_mod as B, rr_new_pistols as N
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)
PLUG = os.path.join(OUT, "new_pistols_plugin"); os.makedirs(PLUG, exist_ok=True)
u32 = headless.u32

def main():
    rows_on = "--norows" not in sys.argv
    shutil.copy2(Q.ASI, os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(
        headless.ini_set(base, "Menu", {"ShopSilverballers": "1" if rows_on else "0"}) if hasattr(headless, "ini_set")
        else base.replace("[Menu]", "[Menu]\nShopSilverballers=%d" % rows_on, 1))
    asi = os.path.join(PLUG, "c47menu.asi")
    path, rel = headless.private_level("C1_HongKong")
    if "--built" in sys.argv:            # the install was built with new_silverballers = yes: its level as it is
        shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    else:
        print("level:", N.apply_zip(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path, B.SILVERBALLER_DONOR,
                                    B.SILVERBALLER_GLB, headless.GAME))
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=150, plugins=[asi])
    try:
        g.advance(1.5)
        print("shop_rows state: %#x" % g.plugin_call(asi, "c47menu_shop_rows"))
        hero = g.hero()
        seen = []
        for _ in range(32):
            g.press("pagedown"); g.step(3)
            try: seen.append(Q.bar_row(g)[1])
            except Exception: seen.append(None)
        print("bar cycle:", seen)
        def pick(want, ctrl=False, tag=None):
            if ctrl: g.key_down("map"); g.step(2)          # Tab = the mod's DualKey (Ctrl is swallowed while it is set)
            got = None
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got == want: break
            Q.click(g); g.advance(0.5)
            if ctrl: g.key_up("map"); g.step(2)
            g.advance(1.0); g.shot(os.path.join(OUT, "new_pistols_%s.png" % (tag or want)))
            print("pick %s%s: bar %s, in hand %s" % ("Ctrl+" if ctrl else "", want, got, Q.in_hand(g, hero)))
            return got == want
        def fire(n=2):
            c = (240 << 16) | 320
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.4)
        for it in ("GunSilverballer", "GunSilverballerSD"):
            if pick(it): fire(); g.shot(os.path.join(OUT, "new_pistols_%s_fired.png" % it))
        if pick("GunHardBaller", tag="dual_1"):
            pick("GunSilverballer", ctrl=True, tag="dual_2"); fire(); g.shot(os.path.join(OUT, "new_pistols_dual_fired.png"))
        print("alive:", g.alive())
    finally:
        g.close()
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

if __name__ == "__main__":
    main()
