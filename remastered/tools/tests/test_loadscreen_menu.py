"""Automated headless test: every load screen shows the level's splash + the red bar, also a load started from the PAUSE
MENU (playtest 030: "one load showed only black + the spinning Silverballer, the next one the splash and the bar").

Cause: the curtain shows the captured _Pre frame only when its scene matches the load's level, which loadscreen.rs took
from the LAST scene pushed - after the pause menu that is "OptionsScreen" (session log: Push OptionsScreen 19:47:06,
the load at 19:54:26), so the whole curtain stayed black. Also the first load in a level had no capture yet unless its
own _Pre frames got drawn. Now the level comes from the last LEVEL scene pushed (airport.rs am_level_scene) and the
_Pre frame of the level's own start is captured too.

C1_2, real route, Normal, c47menu with LoadScreen=1 and the repo's turntable (test_saves_load_theme.plugin_copy).
F5, walk away, Esc (pause menu up), Esc (it closes: OptionsScreen is now the last scene pushed, as in the owner's
log), F9. Pass: the curtain draws the level's art on (nearly) every frame from its first ones, the red bar goes on,
the turntable turns, 47 is back at the saved spot. Screenshots: test-results/loadscreen_menu/.
`--stock`: no plugin -> expected FAIL.
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves                                         # (F6 key)
import test_saves_load_theme as lt

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]   # lib.rs:722; the curtain off, not only the 030 scene fix
SHOTS = os.path.join(TOOLS, "test-results", "loadscreen_menu")

def main():
    stock = "--stock" in sys.argv
    asi = lt.plugin_copy(); os.makedirs(SHOTS, exist_ok=True)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[] if stock else [asi])
    call = (lambda n, *a: 0) if stock else (lambda n, *a: g.plugin_call(asi, n, a))
    checks = {}
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); tc.run(g, 1.0)
        for _ in range(3):
            g.press("esc"); tc.run(g, 2.0)
            if (call("c47menu_sv_state") >> 1) & 1: break
        menu = bool((call("c47menu_sv_state") >> 1) & 1)
        for _ in range(4):                                # close the pause menu
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 1.5)
        closed = not (call("c47menu_sv_state") >> 1) & 1
        tc.run(g, 1.0)
        art0, fr0 = call("c47menu_ls_art"), call("c47menu_ls") >> 8 & 0x3fff
        g.press("f9")
        print("pause menu up %s, closed again %s; F9 pressed" % (menu, closed))
        t0 = time.time()
        samples = []; shots = []; tts = []; t_down = None
        while time.time() - t0 < 60:
            tc.run(g, 0.25)
            ls = call("c47menu_ls")
            if ls & 1:
                fr, art = (ls >> 8 & 0x3fff) - fr0, call("c47menu_ls_art") - art0
                samples.append((round(time.time() - t0, 1), fr, art)); tts.append(call("c47menu_ls_tt"))
                if len(shots) < 2 and (len(samples) == 3 or (len(samples) > 3 and art > 0 and time.time() - t0 - shots[-1][0] > 2.0)):
                    im = g.shot(blank_ok=True); m = float(np.asarray(im.convert("L")).mean())
                    shots.append((round(time.time() - t0, 1), round(m, 1))); im.save(os.path.join(SHOTS, "load_%02d.png" % len(shots)))
            elif samples: t_down = time.time() - t0; break
        tc.run(g, 1.5)
        fr, art = (samples[-1][1], samples[-1][2]) if samples else (0, 0)
        first = [s for s in samples if s[1] > 0][:1]
        print("curtain samples (t, frames, art draws):", samples[::3][:16])
        print("curtain frames %d, drawn with the level's art %d; first sample with frames %s; down after %s s; shots %s" % (
              fr, art, first, None if t_down is None else round(t_down, 1), shots))
        bar, bar0, pre = call("c47menu_ls_bar"), call("c47menu_ls_bar0"), call("c47menu_ls_pre")
        frames_seen = sorted(set(x >> 8 & 0xff for x in tts if x >> 16))
        print("red bar: captured %d/1000, last drawn %d/1000 over %d frames; _Pre frames seen %d captured %d; turntable %d "
              "frames, frames seen %d" % (bar0, bar & 0xffff, bar >> 16, pre & 0xffff, pre >> 16, (tts[-1] & 0xff) if tts else 0, len(frames_seen)))
        g._hero = 0
        d = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        checks["load started after the pause menu"] = menu and closed and len(samples) >= 4
        checks["art on (nearly) every curtain frame"] = fr > 0 and art >= 0.9 * fr and bool(first) and first[0][2] > 0
        checks["the red bar goes on"] = (bar >> 16) > 0 and (bar & 0xffff) > bar0
        checks["the turntable turns"] = len(frames_seen) >= 3
        checks["47 at the saved spot (%d cm)" % d] = d < 50
    finally:
        g.close()
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
