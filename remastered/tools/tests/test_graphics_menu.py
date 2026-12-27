"""Automated headless test: Options > Graphics tells the truth (feature graphics_menu, scripts\\c47gfx.asi).

Main menu -> Options -> Graphics with the test install's max-quality Hitman.ini (OpenGL, Anisotropy 2, DisableDXT,
DisablePAL, TrilinearFiltering, ShadowDetail 2, TextureResolution 0, ColorDepth 32, windowed):
  1. what the screen SHOWS (red ticks in the screenshot, the Resolution slider's entry, the labels looked up) vs
     what the ini / engine has: every quality box must show ticked (anisotropic, trilinear, uncompressed textures,
     full-colour textures, light maps; full screen unticked = the test's windowed ini), the slider on the running
     size, more than the stock 5 sizes and at least one widescreen size listed
  2. untick "Uncompressed textures" -> Ok: Hitman.ini loses DisableDXT, keeps the other graphics keys
  3. reopen, "Load default": maximum quality (desktop size, 32-bit, all shadows, full textures, every box ticked);
     Cancel (nothing applied)
`--stock`: without the plugin (expected to FAIL: compression / vertex lighting boxes show unticked although the
quality is at its best, the antialias box is dead, 4:3 sizes only, Load default = low settings).
SKIP (not FAIL) when the primary display offers no widescreen size (the owner's main monitor asleep, Q22).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True      # menu clicks (see HEADLESS.md)
# c47gfx is the feature (Game(plugins=[G.GFX]); no plugin_call). Not no_plugin c47menu: it isn't loaded here (NOT APPLIED)
MUTATE = [("no_plugin", "c47gfx")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
LABEL_KEYS = ("RRScreen", "RRTexturesFull", "RRPaletteFull", "RRLightMaps", "RRTrilinear")

def main():
    stock = "--stock" in sys.argv
    why = G.no_wide_display()          # Q22: "all sizes incl. widescreen" needs a landscape primary display
    if why: print("SKIP: " + why); sys.exit(0)
    out = os.path.join(TOOLS, "test-results", "graphics_menu"); os.makedirs(out, exist_ok=True)
    tag = "stock_" if stock else ""
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[] if stock else [G.GFX])
    checks = {}
    # Options -> Ok writes the TEST install's Hitman.cfg (shared by every test): put it back afterwards (as
    # test_graphics_resolution; run_all's state guard: "LEAK: Hitman.cfg changed")
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()
    try:
        ini0 = G.ini_lines(g.ini)
        G.boot(g)
        obj = G.open_graphics(g)
        checks["screen opened"] = obj is not None
        if not obj: raise StopIteration
        g.advance(0.5); shot = os.path.join(out, tag + "1_graphics.png"); g.shot(shot)
        # 1. shown vs real
        st, modes = G.screen_state(g, obj), G.mode_table(g)
        si = g.sysinterface(); real = (g.p.u32(si + 0x21), g.p.u32(si + 0x25))
        shown_res = modes[st["index"]] if 0 <= st["index"] < len(modes) else None
        t = G.ticks(shot)
        want = [True, True, True, True, True, False]
        print("ini graphics lines:", [l for l in ini0 if l.split()[0].lower() in (
            "drawdll", "anisotropy", "disabledxt", "disablepal", "trilinearfiltering", "shadowdetail",
            "textureresolution", "colordepth", "disablelight", "window", "resolution")])
        for name, shown, w in zip(G.BOX_NAMES, t, want):
            print("  box %-28s shows %-9s want %s" % (name, "TICKED" if shown else "unticked", "ticked" if w else "unticked"))
        print("  resolution slider shows %s, engine renders %s; %d sizes listed, widescreen: %s" % (
            shown_res, real, len(modes), [m for m in modes if m[0] * 10 > m[1] * 14][:6]))
        print("  shadows %d (2 = all), texture %d (3 = full), depth %d" % (st["shadows"], st["tex"], st["depth"]))
        texts = {k.strip("/").split("/")[-1]: txt for _, k, txt in g.take_text()}
        labels = [k for k in LABEL_KEYS if k in texts]
        print("  labels looked up:", ["%s = %r" % (k, texts[k]) for k in labels])
        checks["boxes show the ini"] = t == want
        checks["resolution shown = real"] = shown_res == real
        checks["all sizes incl. widescreen"] = len(modes) > 5 and any(m[0] * 10 > m[1] * 14 for m in modes)
        checks["sliders max"] = (st["shadows"], st["tex"], st["depth"]) == (2, 3, 32)
        checks["new labels"] = len(labels) == len(LABEL_KEYS)
        # 2. untick "Uncompressed textures" (the third box), Ok -> DisableDXT leaves the ini
        p2 = os.path.join(out, tag + "2_untick.png")
        G.click_until(g, (G.BOX_X, G.BOX_ROWS[2]), lambda: (g.shot(p2), not G.ticks(p2)[2])[1], wait=0.5)
        G.click_until(g, G.OK, lambda: not G.on_graphics(g), wait=3)
        ini1 = G.ini_lines(g.ini)
        gone = [l for l in ini0 if l not in ini1]; new = [l for l in ini1 if l not in ini0]
        print("  after unticking the texture box + Ok: removed %s, added %s" % (gone, new))
        checks["untick saved"] = gone == ["DisableDXT"] and new == []
        # 3. Load default = maximum (then Cancel)
        g.press("esc"); g.advance(2)
        obj = G.open_graphics(g)
        checks["screen reopened"] = obj is not None
        if not obj: raise StopIteration
        shot = os.path.join(out, tag + "3_load_default.png")
        G.click_until(g, G.LOAD_DEFAULT, lambda: (g.shot(shot), G.screen_state(g, obj)["shadows"] == 2 and
                                                  G.screen_state(g, obj)["tex"] == 3 and G.ticks(shot)[5])[1], wait=1)
        st = G.screen_state(g, obj); t = G.ticks(shot)
        modes = G.mode_table(g)
        print("  Load default: %dx%d %d-bit, shadows %d, texture %d, full screen %d, boxes %s" % (
            st["w"], st["h"], st["depth"], st["shadows"], st["tex"], st["full"], t))
        print("  desktop", G.desktop())
        checks["load default = max"] = ((st["depth"], st["shadows"], st["tex"]) == (32, 2, 3) and t == [True] * 6
                                        and (st["w"], st["h"]) == G.desktop())
        G.click_until(g, G.CANCEL, lambda: not G.on_graphics(g))
    except StopIteration:
        pass
    finally:
        g.close(); open(cfg, "wb").write(cfg_keep)
    for k, v in checks.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
