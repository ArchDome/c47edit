"""Automated headless test: the mod's Options pages (c47menu options.rs pages; spec 2.1 / 2.4, 007).

Main menu; c47menu, c47hud, c47gfx, c47turn copied to a test folder with their own inis.
1. Options > Graphics > "Post FX & camera": the page opens. Graphics preset (c47gfx.ini starts Custom with bloom +
   sharpen on): Custom -> Original turns every effect off LIVE (c47gfx_post_count(0) mask 0, no restart), Original ->
   Modern puts the Modern set on (mask != 0, level grade mode 1) - the row's c47gfx_preset call used to pass the name
   with a trailing \\0, which c47menu's export() never matches (bughunt-menus.md 2). Bloom: Off -> Subtle (c47gfx.ini Bloom=1,
   BloomStrength=35; live: c47gfx's effect mask has bloom). Camera sway: 50% -> 75% (ScreenSway=1, SwayStrength=75;
   live: c47gfx_sway strength 75). Esc closes the page, the Graphics screen stays.
2. Options > Mouse & Keyboard > "More settings": the Mod & controller page. "Number key" -> Take at once
   (c47menu.ini QuickTake=1, live); "Steady turning *" -> Off (c47turn.ini SteadyHead=0, from the next start).
   Controller B closes the page, the screen stays.
Screenshots: tools/test-results/options_pages_{post,mod}.png.
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0"), ("ini", "c47menu", "Controller", "Enabled", "0")]    # no pages / no pad (B)
# "" = the built c47menu.asi; a name = tools/test-results/menus_fix/<name>/c47menu.asi, a build with one fix reverted
# (mutate.py --sabotage "const:MENU_ASI:'nofix1'" = the preset row's old b"c47gfx_preset\\0": expected FAIL)
MENU_ASI = ""
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_pages_plugins")
KEYS = (207, 250)
B = 0x2000
ROW = lambda i: 90 + 16 * i + 8                   # options.rs PG_TOP / PG_ROW: item i's centre (its column)

def ini(name):
    p = os.path.join(PLUG, name)
    return [l.strip() for l in open(p, encoding="latin-1")] if os.path.exists(p) else []

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi", "c47gfx.asi", "c47turn.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    if MENU_ASI: shutil.copy2(os.path.join(OUT, "menus_fix", MENU_ASI, "c47menu.asi"), os.path.join(PLUG, "c47menu.asi")); print("c47menu.asi:", MENU_ASI)
    for n, t in (("c47menu.ini", "[Menu]\nQuickTake=0\n[Controller]\nEnabled=1\n"), ("c47hud.ini", "[HUD]\nScale=auto\n"),
                 ("c47gfx.ini", "[Post]\nPreset=2\nBloom=1\nBloomStrength=35\nSharpen=1\n[Window]\nScreenSway=1\nSwayStrength=50\n"), ("c47turn.ini", "[Turn]\nSteadyHead=1\n")):
        with open(os.path.join(PLUG, n), "w") as f: f.write(t)
    asi = os.path.join(PLUG, "c47menu.asi"); gfx = os.path.join(PLUG, "c47gfx.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi] + [os.path.join(PLUG, n) for n in ("c47hud.asi", "c47gfx.asi", "c47turn.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def page(): return g.plugin_call(asi, "c47menu_page")
    def go(xy, want):
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*xy); g.advance(1.5)
            if G.wait_opt(opt, want): return True
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        return False
    def back(): g.press("esc"); g.advance(1.2); g.press("esc"); g.advance(1.2)
    def pad(buttons, after=0.6):
        g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, 0))
        for _ in range(3): g.step(1); time.sleep(0.03)
        g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        for _ in range(3): g.step(1); time.sleep(0.03)
        g.advance(after)
    try:
        G.boot(g)
        res["graphics up"] = go(G.GRAPHICS, 2)
        g.menu_click(100, 373); g.advance(0.8)
        res["post page open"] = page() & 0xf == 1
        m0 = g.plugin_call(gfx, "c47gfx_post_count", (0,))
        g.menu_click(150, ROW(0)); g.advance(0.6)                       # Graphics preset: Custom -> Original
        m1 = g.plugin_call(gfx, "c47gfx_post_count", (0,)); i1 = ini("c47gfx.ini")
        g.menu_click(150, ROW(0)); g.advance(0.6)                       # Original -> Modern
        m2 = g.plugin_call(gfx, "c47gfx_post_count", (0,)); lv2 = g.plugin_call(gfx, "c47gfx_post_count", (10,)); i2 = ini("c47gfx.ini")
        print("preset: mask %#x (Custom, bloom + sharpen) -> Original %#x (Preset=0 %s) -> Modern %#x level mode %d (Preset=1 %s)"
              % (m0, m1, "Preset=0" in i1, m2, lv2, "Preset=1" in i2))
        res["preset Original applies live"] = m0 != 0 and m1 == 0 and "Preset=0" in i1 and "Bloom=0" in i1
        res["preset Modern applies live"] = m2 != 0 and lv2 == 1 and "Preset=1" in i2
        g.menu_click(150, ROW(3)); g.advance(0.6)                       # Bloom (row 0 is the preset)
        mask = g.plugin_call(gfx, "c47gfx_post_count", (0,))
        res["bloom subtle"] = "Bloom=1" in ini("c47gfx.ini") and "BloomStrength=35" in ini("c47gfx.ini") and mask & 4 != 0
        res["preset is Custom after one change"] = "Preset=2" in ini("c47gfx.ini")
        g.menu_click(150, ROW(12)); g.advance(0.6)                      # Camera sway (after Depth haze, Tonemap, Character light / shadows)
        sw = g.plugin_call(gfx, "c47gfx_sway")
        res["sway 75"] = "SwayStrength=75" in ini("c47gfx.ini") and (sw >> 16) == 75 and (sw >> 8) & 1 == 1
        f0 = opt() >> 24; g.advance(0.5); f1 = opt() >> 24; print("overlay frames %d -> %d, menu state %#x" % (f0, f1, g.plugin_call(asi, "c47menu_state")))
        g.shot(os.path.join(OUT, "options_pages_post.png"))
        print("post page: %#x, mask %#x, sway %#x, c47gfx.ini %s" % (page(), mask, sw, ini("c47gfx.ini")))
        g.press("esc"); g.advance(1.0)
        res["esc closes the page only"] = page() & 0xf == 0 and opt() & 0xf == 2
        back()
        res["keys up"] = go(KEYS, 3)
        g.menu_click(540, 96 + 26 + 19 * 11 + 9); g.advance(0.8)
        res["mod page open"] = page() & 0xf == 2
        g.menu_click(150, ROW(4)); g.advance(0.6)                       # Number key
        res["quick take at once"] = "QuickTake=1" in ini("c47menu.ini") and (page() >> (4 + 8)) & 3 == 1
        g.menu_click(150, ROW(7)); g.advance(0.6)                       # Steady turning
        res["steady head off"] = "SteadyHead=0" in ini("c47turn.ini")
        g.shot(os.path.join(OUT, "options_pages_mod.png"))
        print("mod page: %#x; c47menu.ini %s; c47turn.ini %s" % (page(), ini("c47menu.ini"), ini("c47turn.ini")))
        pad(B)
        res["B closes the page only"] = page() & 0xf == 0 and opt() & 0xf == 3
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) >= 14
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
