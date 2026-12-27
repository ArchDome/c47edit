"""Automated headless test: the mod's Options rows from a mission (Esc -> Options; c47menu options.rs, 007).

C1_2 started the real way (main menu -> level list -> laptop start), c47menu + c47hud copied with their own inis.
Esc in a mission opens the Options hub. 1. Sound & Music: the Subtitles row is up and toggles. 2. Graphics: "HUD"
-> Hidden, again -> Shown. 3. Mouse & Keyboard: Pistols -> 7. Back in the mission: the HUD is up (NEWWeaponDisplay not
moved off), the centre dot (set on while paused) shows again, and 7 opens the item menu (the pistol slot's new key).
Screenshots: tools/test-results/options_ingame_{hub,sound,graphics,keys,mission}.png.
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]    # options.rs op_init (lib.rs: [Menu] OptionsRows): no rows, no screens
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_ingame_plugins")
SOUND, KEYS = (191, 168), (207, 250)
headless.Game.KEYS.setdefault("7", (0x37, 8))

def ini(name):
    p = os.path.join(PLUG, name)
    return [l.strip() for l in open(p, encoding="latin-1")] if os.path.exists(p) else []

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nSubtitles=1\n[HUD]\nCenterDot=0\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    # Pistols -> 7 below also goes into the test install's Hitman.cfg when it has RR mappings (native_keys.rs nk_panel_key;
    # test_options_menus): put it back, or every later item test gets the swapped keys.
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def mods(): return g.plugin_call(asi, "c47menu_mod_settings")
    def screen(xy, want):
        for _ in range(3):
            g.menu_click(*xy); g.advance(1.5)
            if G.wait_opt(opt, want): return True
        return False
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
        # (the HUD tick hides a dot the game shows again on the next game-thread frame: give it up to 2 s - 2026-12-11 an alone
        # run read "dot up" in the same tick that posted the hide, the dot state right after was hidden)
        for _ in range(16):
            dot_off = (g.plugin_call(asi, "c47menu_hud") >> 10) & 1 == 0 and g.plugin_call(asi, "c47menu_hud_dot") & 0x60 == 0
            if dot_off: break
            g.advance(0.25)
        res["dot off (CenterDot=0)"] = dot_off
        print("dot state in the mission %#x" % g.plugin_call(asi, "c47menu_hud_dot"))
        g.press("esc"); g.advance(1.5); g.shot(os.path.join(OUT, "options_ingame_hub.png"))
        res["sound up"] = screen(SOUND, 1); g.advance(0.5); g.shot(os.path.join(OUT, "options_ingame_sound.png"))
        g.menu_click(130, 352); g.advance(0.5); res["subs off"] = mods() & 1 == 0
        g.menu_click(130, 352); g.advance(0.5); res["subs on"] = mods() & 1 == 1
        g.press("esc"); g.advance(1.5)
        res["graphics up"] = screen(G.GRAPHICS, 2); g.advance(0.5); g.shot(os.path.join(OUT, "options_ingame_graphics.png"))
        g.menu_click(100, 324); g.advance(0.5)                  # "HUD: Shown / Hidden" (= F4); auto-hide gone
        res["hud hidden"] = (mods() >> 1) & 1 == 1
        g.menu_click(100, 324); g.advance(0.5)
        res["hud shown"] = (mods() >> 1) & 1 == 0
        g.plugin_call(asi, "c47menu_hud_set", (1,))   # CenterDot on while paused (review: never shown again)
        print("dot state paused %#x" % g.plugin_call(asi, "c47menu_hud_dot"))
        g.press("esc"); g.advance(1.5)
        res["keys up"] = screen(KEYS, 3); g.advance(0.5)
        g.menu_click(540, 159); g.advance(0.4); g.press("7"); g.advance(0.5)
        g.shot(os.path.join(OUT, "options_ingame_keys.png"))
        res["pistols = 7"] = g.plugin_call(asi, "c47menu_quick_key", (1,)) == 0x37
        g.press("esc"); g.advance(1.5); g.press("esc"); g.advance(2.0)
        res["back in mission"] = opt() & 0xf == 0
        for _ in range(12):                                   # the HUD is looked up again after the pause
            hud = g.plugin_call(asi, "c47menu_hud")
            if (hud >> 8) & 1 and not (hud >> 11) & 1 and g.plugin_call(asi, "c47menu_hud_dot") & 0x60: break
            g.advance(0.25)
        res["hud up"] = (hud >> 8) & 1 == 1 and (hud >> 11) & 1 == 0
        ds = g.plugin_call(asi, "c47menu_hud_dot"); print("back: hud %#x dot state %#x" % (hud, ds))
        res["dot shown again"] = ds & 0x60 != 0                # (c47menu_hud stops updating once nothing is ours)
        g.press("7"); g.advance(1.0); g.shot(os.path.join(OUT, "options_ingame_mission.png"))
        lst = None
        sq = g.plugin_call(asi, "c47menu_squares")
        res["7 opens the item menu"] = sq & 0xff > 0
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
