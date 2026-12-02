"""Automated headless test: keyboard and controller reach the mod's Options rows (c47menu options.rs + menu.rs nav_step,
007: "controller support everywhere").

Main menu, c47menu + c47hud copied with their own inis.
1. Options > Graphics, keyboard: arrow Down until the pointer is on a mod row, on to "HUD"; Right = Always on
   (HUDMode 1 -> 0); Enter = back to Auto-hide.
2. Options > Sound & Music, controller (fake pad): RB = onto "Subtitles", A = off.
3. Options > Mouse & Keyboard, controller: RB jumps into the item-keys panel, D-pad down onto a slot, A = waiting for a key, B = cancel
   (the screen stays up, the key unchanged).
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_pad_plugins")
SOUND, KEYS = (191, 168), (207, 250)
UP, DOWN, LEFT, RIGHT, A, B = 0x1, 0x2, 0x4, 0x8, 0x1000, 0x2000

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nSubtitles=1\n[HUD]\nHUDMode=1\nCenterDot=1\n[Controller]\nEnabled=1\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def hover(): return (opt() >> 4) & 0xff
    def mods(): return g.plugin_call(asi, "c47menu_mod_settings")
    def pad(buttons, after=0.4):
        g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, 0))
        for _ in range(3): g.step(1); time.sleep(0.03)
        g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        for _ in range(3): g.step(1); time.sleep(0.03)
        g.advance(after)
    def go(xy, want):
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*xy); g.advance(1.5)
            if opt() & 0xf == want: return True
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        return False
    def back(): g.press("esc"); g.advance(1.2); g.press("esc"); g.advance(1.2)
    try:
        G.boot(g)
        # 1. graphics, keyboard
        res["graphics up"] = go(G.GRAPHICS, 2)
        seen = []
        for _ in range(14):
            g.press("arrowdown"); g.advance(0.3); seen.append(hover())
            if seen[-1] == 3: break                      # "HUD"
        print("keyboard down: hovers", seen)
        res["keys reach HUD row"] = 3 in seen
        g.press("arrowright"); g.advance(0.4); res["right = always on"] = (mods() >> 1) & 1 == 0
        g.press("enter"); g.advance(0.6); res["enter = auto-hide"] = (mods() >> 1) & 1 == 1
        back()
        # 2. sound, controller
        res["sound up"] = go(SOUND, 1)
        seen = []
        pp = g.plugin_call(asi, "c47menu_pointer"); print("  sound start pointer %d,%d" % (pp >> 16, pp & 0xffff))
        # RB jumps onto the mod row (the D-pad keeps to the stock columns; Left / Right on a knob = its volume)
        for b in (0x200,):
            pad(b, 0.3); seen.append(hover())
            pp = g.plugin_call(asi, "c47menu_pointer"); print("  sound navdbg %#x pointer %d,%d" % (g.plugin_call(asi, "c47menu_navdbg"), pp >> 16, pp & 0xffff))
            if seen[-1] == 1: break
        print("pad down: hovers", seen, "paddbg %#x navdbg %#x" % (g.plugin_call(asi, "c47menu_paddbg"), g.plugin_call(asi, "c47menu_navdbg")))
        res["pad reaches Subtitles"] = 1 in seen
        pad(A, 0.6); res["A = subtitles off"] = mods() & 1 == 0
        back()
        # 3. keys, controller
        res["keys screen up"] = go(KEYS, 3)
        seen = []
        RB, LB = 0x200, 0x100
        for b in (RB, DOWN, DOWN):
            pad(b, 0.3); seen.append(hover()); pp = g.plugin_call(asi, "c47menu_pointer"); print("  navdbg %#x pointer %d,%d" % (g.plugin_call(asi, "c47menu_navdbg"), pp >> 16, pp & 0xffff))
            if 10 <= seen[-1] <= 16 and b == DOWN: break
        print("pad right/down: hovers", seen)
        slot = seen[-1] - 10 if seen and 10 <= seen[-1] <= 16 else None
        res["pad reaches a slot"] = slot is not None
        k0 = g.plugin_call(asi, "c47menu_quick_key", (slot or 0,))
        pad(A, 0.5); cap = (opt() >> 12) & 0xf
        res["A = waiting for a key"] = slot is not None and cap == slot + 1
        pad(B, 0.8)
        res["B = cancel, screen stays"] = (opt() >> 12) & 0xf == 0 and opt() & 0xf == 3 \
            and g.plugin_call(asi, "c47menu_quick_key", (slot or 0,)) == k0
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) >= 12
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
