"""Automated headless test: the mod's rows on the stock Options screens (c47menu options.rs; owner's 005 notes, 007).

Main menu, c47menu + c47hud copied to a test folder with their own inis (the test writes them).
1. Options > Sound & Music: the Subtitles checkbox; a click turns subtitles off (live + c47menu.ini Subtitles=0),
   another click on again.
2. Options > Graphics: "HUD" click = Hidden (the F4 state), again = Shown, "Centre dot" click = Off (CenterDot=0), "HUD size"
   click = Auto -> 1.00x (c47hud.ini Scale=1.00), right click = back to Auto.
3. Options > Mouse & Keyboard: the item-keys panel; click "Pistols", press 7 -> slot 2 = 7 (Quick2Key=55); click
   "Melee", press 7 -> swapped (slot 1 = 7, slot 2 = 1); click "SMGs", Esc -> kept, and the screen is still up.
Screenshots: tools/test-results/options_menus_{sound,graphics,keys}.png.
`--stock`: no plugins (expected to FAIL: nothing to find).
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]    # options.rs op_init (lib.rs [Menu] OptionsRows): no rows; --stock exits FAIL before any check
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_menus_plugins")
SOUND, KEYS = (191, 168), (207, 250)
headless.Game.KEYS.setdefault("7", (0x37, 8))

def ini(name):
    p = os.path.join(PLUG, name)
    return [l.strip() for l in open(p, encoding="latin-1")] if os.path.exists(p) else []

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nSubtitles=1\n[HUD]\nCenterDot=1\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    # the item-keys rebinds below also go into the test install's Hitman.cfg when it has RR mappings (native_keys.rs
    # nk_panel_key) and Hitman.cfg wins over any ini at the next start: 2026-12-21 nightly, the left-over swap (RRSlot1 =
    # 7, RRSlot2 = 1) broke every later "giveall" item test (quick_items, shop_fill, saves_many_items, ...). Put it back.
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[] if stock else [asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def mods(): return g.plugin_call(asi, "c47menu_mod_settings")
    def go(xy, want):
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*xy); g.advance(1.5)
            if G.wait_opt(opt, want): return True
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        return False
    def back(): g.press("esc"); g.advance(1.2); g.press("esc"); g.advance(1.2)
    try:
        G.boot(g)
        if stock: raise SystemExit("stock run: no plugin - FAIL")
        # 1. sound
        res["sound up"] = go(SOUND, 1); g.shot(os.path.join(OUT, "options_menus_sound.png"))
        g.menu_click(130, 352); g.advance(0.5); m1 = mods()
        res["subs off"] = m1 & 1 == 0 and "Subtitles=0" in ini("c47menu.ini")
        g.menu_click(130, 352); g.advance(0.5)
        res["subs on"] = mods() & 1 == 1 and "Subtitles=1" in ini("c47menu.ini")
        back()
        # 2. graphics
        res["graphics up"] = go(G.GRAPHICS, 2); g.advance(0.5); g.shot(os.path.join(OUT, "options_menus_graphics.png"))
        g.menu_click(100, 324); g.advance(0.5)                  # "HUD: Shown / Hidden" (= F4); auto-hide gone
        res["hud hidden"] = (mods() >> 1) & 1 == 1
        g.menu_click(100, 324); g.advance(0.5)
        res["hud shown"] = (mods() >> 1) & 1 == 0
        g.menu_click(100, 349); g.advance(0.5)
        res["dot off"] = (mods() >> 2) & 1 == 0 and "CenterDot=0" in ini("c47menu.ini")
        g.menu_click(100, 299); g.advance(0.8)
        res["hud size 1.00"] = (mods() >> 8) == 100 and "Scale=1.00" in ini("c47hud.ini")
        g.menu_point(100, 299); g.step(6)                                    # right click = back one value
        headless.u32.PostMessageW(g.hwnd, 0x0204, 2, (240 << 16) | 320); g.step(4)
        headless.u32.PostMessageW(g.hwnd, 0x0205, 0, (240 << 16) | 320); g.advance(0.8)
        res["hud size back"] = (mods() >> 8) == 0 and "Scale=auto" in ini("c47hud.ini")
        print("graphics: mods %#x, c47menu.ini %s, c47hud.ini %s" % (mods(), ini("c47menu.ini"), ini("c47hud.ini")))
        back()
        # 3. mouse & keyboard
        res["keys up"] = go(KEYS, 3); g.advance(0.5)
        k0 = [g.plugin_call(asi, "c47menu_quick_key", (i,)) for i in range(7)]
        g.menu_click(540, 159); g.advance(0.4); cap = (opt() >> 12) & 0xf
        g.shot(os.path.join(OUT, "options_menus_keys.png"))
        g.press("7"); g.advance(0.5)
        k1 = [g.plugin_call(asi, "c47menu_quick_key", (i,)) for i in range(7)]; ini1 = ini("c47menu.ini")
        g.menu_click(540, 137); g.advance(0.4); g.press("7"); g.advance(0.5)
        k2 = [g.plugin_call(asi, "c47menu_quick_key", (i,)) for i in range(7)]
        g.menu_click(540, 181); g.advance(0.4); g.press("esc"); g.advance(0.8)
        k3 = [g.plugin_call(asi, "c47menu_quick_key", (i,)) for i in range(7)]
        print("keys: capture %d; %s -> %s -> %s -> %s; ini %s" % (cap, k0, k1, k2, k3,
              [l for l in ini("c47menu.ini") if l.startswith("Quick")]))
        res["capture"] = cap == 2
        res["pistols = 7"] = k1[1] == 0x37 and "Quick2Key=55" in ini1
        res["swap"] = k2[0] == 0x37 and k2[1] == k0[0] and "Quick1Key=55" in ini("c47menu.ini") and "Quick2Key=49" in ini("c47menu.ini")
        res["esc keeps"] = k3 == k2 and opt() & 0xf == 3
        res["alive"] = g.alive()
    finally:
        g.close()
        open(cfg, "wb").write(cfg_keep)
    print(res)
    ok = all(res.values()) and len(res) >= 12
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
