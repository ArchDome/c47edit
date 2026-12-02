"""Automated headless test: the mod's Options rows from a mission (Esc -> Options; c47menu options.rs, 007).

C1_2 started the real way (main menu -> level list -> laptop start), c47menu + c47hud copied with their own inis.
Esc in a mission opens the Options hub. 1. Sound & Music: the Subtitles row is up and toggles. 2. Graphics: "HUD"
-> Always on. 3. Mouse & Keyboard: Pistols -> 7. Back in the mission: the HUD stays up (always on: the health box is
not moved off), and 7 opens the item menu (the pistol slot's new key).
Screenshots: tools/test-results/options_ingame_{hub,sound,graphics,keys,mission}.png.
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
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
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nSubtitles=1\n[HUD]\nHUDMode=1\nCenterDot=0\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def mods(): return g.plugin_call(asi, "c47menu_mod_settings")
    def screen(xy, want):
        for _ in range(3):
            g.menu_click(*xy); g.advance(1.5)
            if opt() & 0xf == want: return True
        return False
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
        for _ in range(6):
            h = g.plugin_call(asi, "c47menu_hud"); print("hud %#x ctx %#x" % (h, g.plugin_call(asi, "c47menu_ctx")))
            if (h >> 11) & 1: break
            g.advance(2.0)
        res["calm hud hidden"] = (g.plugin_call(asi, "c47menu_hud") >> 11) & 1 == 1
        res["dot off (CenterDot=0)"] = (g.plugin_call(asi, "c47menu_hud") >> 10) & 1 == 0 and g.plugin_call(asi, "c47menu_hud_dot") & 0x60 == 0
        print("dot state in the mission %#x" % g.plugin_call(asi, "c47menu_hud_dot"))
        g.press("esc"); g.advance(1.5); g.shot(os.path.join(OUT, "options_ingame_hub.png"))
        res["sound up"] = screen(SOUND, 1); g.advance(0.5); g.shot(os.path.join(OUT, "options_ingame_sound.png"))
        g.menu_click(300, 227); g.advance(0.5); res["subs off"] = mods() & 1 == 0
        g.menu_click(300, 227); g.advance(0.5); res["subs on"] = mods() & 1 == 1
        g.press("esc"); g.advance(1.5)
        res["graphics up"] = screen(G.GRAPHICS, 2); g.advance(0.5); g.shot(os.path.join(OUT, "options_ingame_graphics.png"))
        g.menu_click(100, 324); g.advance(0.5)
        res["hud always"] = (mods() >> 1) & 1 == 0 and "HUDMode=0" in ini("c47menu.ini")
        g.plugin_call(asi, "c47menu_hud_set", (0, 1))   # (HUD always on, as just set) CenterDot on while paused (review: never shown again)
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
        res["hud up (always on)"] = (hud >> 8) & 1 == 1 and (hud >> 11) & 1 == 0
        ds = g.plugin_call(asi, "c47menu_hud_dot"); print("back: hud %#x dot state %#x" % (hud, ds))
        res["dot shown again"] = ds & 0x60 != 0                # (c47menu_hud stops updating once nothing is ours)
        g.press("7"); g.advance(1.0); g.shot(os.path.join(OUT, "options_ingame_mission.png"))
        lst = None
        sq = g.plugin_call(asi, "c47menu_squares")
        res["7 opens the item menu"] = sq & 0xff > 0
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) >= 13
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
