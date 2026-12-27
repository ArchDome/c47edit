"""Automated headless test: keyboard and controller reach the mod's Options rows (c47menu options.rs + menu.rs nav_step,
007: "controller support everywhere").

Main menu, c47menu + c47hud copied with their own inis.
1. Options > Graphics, keyboard: arrow Down until the pointer is on a mod row, on to "HUD"; Right = Hidden
   (the F4 state); Enter = Shown again.
2. Options > Sound & Music, controller (fake pad): RB = onto "Subtitles", A = off.
3. Options > Mouse & Keyboard, controller: D-pad down walks the page's key list (native_keys.rs, since c35839b) onto a
   key row, A = the page waits for a key, B = cancel (the capture ends, the screen stays up, the key unchanged).
"""
import os, sys, struct, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
import numpy as np
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0"), ("ini", "c47menu", "Controller", "Enabled", "0")]    # no rows / input.rs pad_init: no pad
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_pad_plugins")
SOUND, KEYS = (191, 168), (207, 250)
UP, DOWN, LEFT, RIGHT, A, B = 0x1, 0x2, 0x4, 0x8, 0x1000, 0x2000

PREF, VT_PAGE = 0x0fcc0000, 0x0feb5aac               # the Mouse & Keyboard page object (test_native_keys.py)

def find_page(g):
    """The keys page: the object with VT_PAGE whose rows (+0x48) and window (+8) are set (test_native_keys' scan)."""
    pat = np.uint32(g.p.modules()["hitmandlc.dlc"] + VT_PAGE - PREF); found = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 64 << 20: continue
        try: raw = np.frombuffer(g.p.read(base, size), dtype="<u4")
        except OSError: continue
        for i in np.nonzero(raw == pat)[0]:
            o = base + 4 * int(i)
            try:
                if 0 < g.p.u32(o + 0x48) and g.p.u32(o + 8): found.append(o)
            except OSError: pass
    return found[-1] if found else None

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nSubtitles=1\n[HUD]\nCenterDot=1\n[Controller]\nEnabled=1\nRepeatDelay=2000\n")
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def hover(): return (opt() >> 4) & 0xff
    def mods(): return g.plugin_call(asi, "c47menu_mod_settings")
    def pad(buttons, after=0.4):
        # The press spans 3 game frames (the menu handles it in a frame; shorter real-time holds lost presses). Under
        # the harness one lockstep frame costs ~0.17 s of wall time, so the hold is ~0.5-0.8 s: past c47menu's default
        # auto-repeat (RepeatDelay 400 ms, wall clock) one Down moved two rows (2026-12-12: past Subtitles onto the
        # bottom button). This test's ini sets RepeatDelay=2000 (the plugin's maximum): one press = one step.
        t0 = time.perf_counter()
        g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, 0))
        for _ in range(3): g.step(1); time.sleep(0.03)
        g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        held = time.perf_counter() - t0
        if held > 1.8: print("  (pad %#x held %.2f s: near RepeatDelay 2 s)" % (buttons, held))
        for _ in range(3): g.step(1); time.sleep(0.03)
        g.advance(after)
    def go(xy, want):
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*xy); g.advance(1.5)
            t0 = time.perf_counter()                       # c47menu sets the screen state on its own (wall-clock) thread
            while opt() & 0xf != want and time.perf_counter() - t0 < 3.0: g.step(1); time.sleep(0.05)
            if opt() & 0xf == want: return True
            pp = g.plugin_call(asi, "c47menu_pointer")
            print("  go %s: screen %d, want %d, pointer %d,%d" % (xy, opt() & 0xf, want, pp >> 16, pp & 0xffff))
            g.shot(os.path.join(OUT, "options_pad_go_%d_%d.png" % (want, _)))
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        return False
    def back(): g.press("esc"); g.advance(1.2); g.press("esc"); g.advance(1.2)
    try:
        G.boot(g)
        # 1. graphics, keyboard
        res["graphics up"] = go(G.GRAPHICS, 2)
        seen = []
        # the Graphics mod rows are native ZBUTTONs now (native_rows.rs): the arrows walk onto the "HUD" one
        gb = g.remote.alloc(b"\0" * 32); g.plugin_call(asi, "c47menu_native_gfx", (gb,))
        hb = struct.unpack("<8I", g.p.read(gb, 32))[1]
        hx0, hy0 = struct.unpack("<2f", g.p.read(hb + 8, 8)) if hb else (0, 0)
        hw, hh = struct.unpack("<2f", g.p.read(hb + 0x20, 8)) if hb else (0, 0)
        def on_hud():
            pp = g.plugin_call(asi, "c47menu_pointer"); x, y = pp >> 16, pp & 0xffff
            seen.append((x, y)); return hb and hx0 <= x <= hx0 + 2 * hw and hy0 <= y <= hy0 + 2 * hh
        for _ in range(14):
            g.press("arrowdown"); g.advance(0.3)
            if on_hud(): break
        print("keyboard down: pointer", seen, "HUD row box (%.0f,%.0f)-(%.0f,%.0f)" % (hx0, hy0, hx0 + 2 * hw, hy0 + 2 * hh))
        res["keys reach HUD row"] = bool(hb) and on_hud()
        g.press("arrowright"); g.advance(0.4); res["right = hidden"] = (mods() >> 1) & 1 == 1
        g.press("enter"); g.advance(0.6); res["enter = shown"] = (mods() >> 1) & 1 == 0
        back()
        # 2. sound, controller
        res["sound up"] = go(SOUND, 1)
        seen = []
        pp = g.plugin_call(asi, "c47menu_pointer"); print("  sound start pointer %d,%d" % (pp >> 16, pp & 0xffff))
        # the Subtitles row is a native ZBUTTON now (native_rows.rs): the D-pad walks onto it like the stock buttons
        buf = g.remote.alloc(b"\0" * 12)
        g.plugin_call(asi, "c47menu_native_subs", (buf,))
        nb = struct.unpack("<3I", g.p.read(buf, 12))[1]
        bx, by = struct.unpack("<2f", g.p.read(nb + 8, 8)) if nb else (0, 0)
        bw, bh = struct.unpack("<2f", g.p.read(nb + 0x20, 8)) if nb else (0, 0)
        def on_row():
            pp = g.plugin_call(asi, "c47menu_pointer"); x, y = pp >> 16, pp & 0xffff
            seen.append((x, y))
            return nb and bx <= x <= bx + 2 * bw and by <= y <= by + 2 * bh
        for b in (DOWN,) * 6:
            pad(b, 0.3)
            if on_row(): break
        print("pad down: pointer", seen, "row box (%.0f,%.0f)-(%.0f,%.0f)" % (bx, by, bx + 2 * bw, by + 2 * bh))
        res["pad reaches Subtitles"] = bool(nb) and on_row()
        pad(A, 0.6); res["A = subtitles off"] = mods() & 1 == 0
        back()
        # 3. keys, controller
        res["keys screen up"] = go(KEYS, 3)
        # since c35839b the D-pad walks the page's own key list (native_keys.rs nk_step: the buttons above the list,
        # every key row, then Load default x2, Ok, Cancel); c47menu_nk_nav = target | moves << 16 (target = row index,
        # or 0x1000 | button id). A = the stock click = the page waits for a key (page +0x47); B = Esc ends the capture.
        page = find_page(g)
        nb4 = g.remote.alloc(b"\0" * 16)
        def nav():
            v = g.plugin_call(asi, "c47menu_nk_nav", (nb4,)); return v & 0xffff, v >> 16
        def key_text(i):                                   # the row's key text (rows: page +0x48, 16 bytes each)
            kt = g.p.u32(g.p.u32(page + 0x48) + 16 * i + 4)
            return g.p.read(g.p.u32(kt + 0x10b), 24).split(b"\0")[0].decode("latin-1") if kt else ""
        seen = []; m0 = nav()[1]
        for _ in range(3): pad(DOWN, 0.3); seen.append(nav()[0])
        t, m1 = nav()
        if page and t < 0x1000 and key_text(t) in ("Hold", "Toggle"):     # the crouch mode row flips, it never captures
            pad(DOWN, 0.3); t, m1 = nav(); seen.append(t)
        print("pad down on the key list: page %s, targets %s (%d moves)" % (hex(page) if page else None, ["%#x" % v for v in seen], m1 - m0))
        res["pad reaches a key row"] = bool(page) and t < 0x1000 and m1 - m0 >= 3
        k0 = key_text(t) if res["pad reaches a key row"] else None
        pad(A, 0.5); armed = g.p.read(page + 0x47, 1)[0] if page else 0
        res["A = waiting for a key"] = res["pad reaches a key row"] and armed == 1
        pad(B, 0.8); after = g.p.read(page + 0x47, 1)[0] if page else 1
        k1 = key_text(t) if res["pad reaches a key row"] else None
        print("row %s key %r: A -> waiting %d; B -> waiting %d, screen %d, key %r" % (t, k0, armed, after, opt() & 0xf, k1))
        res["B = cancel, screen stays"] = after == 0 and opt() & 0xf == 3 and k1 == k0
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) >= 12
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
