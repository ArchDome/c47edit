"""Automated headless test: what happens to 47 while MISSION COMPLETE is on screen (death.rs dh_keep / dh_put_state; found at C1_4's boat,
2026-12-25: a guard shot him dead behind the screen, and Enter led to the laptop with "Failed").

Real route into C1_4, own profile. The four objectives are set as done, 47 walks from the dock into the boat's box, the boat's cut scene plays.
No god mode.
  shot   the screen is up, the guards who saw him fire: 20 s later 47 lives, and the plugin gave back what they shot off (> 0); then he is
         killed outright (the game's own Die). Enter: the laptop comes up, the end that ran was a success (state 4), no failed page.
         On the way there, in the boat's cut scene, he loses no health either.
  dead   all four objectives done, 47 is killed on the dock, 2 m before the boat's box: no MISSION COMPLETE, the end that runs is a failed one.
  save   a quicksave in the mission, then MISSION COMPLETE (review 2026-12-25: Enter loaded that save instead of ending the mission): F5 and F9
         over the screen do nothing, Enter ends it - the laptop, state 4, nothing loaded, no respawn.
  late   47 is killed outright in the boat's scene, the mission already set as done: no MISSION COMPLETE, a failed end.
python tests/test_end_screen_shot.py [shot] [dead] [save] [late]     exit 0 = pass
`--stock`: the plugin with the protection off cannot be had by a switch; run it with C47_ASI=<an older c47menu.asi>: `shot` must FAIL.
"""
import glob, math, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import headless, test_checkpoint as tc, test_saves as ts, test_saves_c1_4 as t4, test_saves_scene as tss
from test_respawns import kill
from test_suspicion import place

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "RatingScreen", "0")]
CASES = ("shot", "dead", "save", "late")
FLAGS = ("StatusJade", "StatusSafeCombination", "StatusSafeLocation", "StatusHong")
DOCK, BOAT = np.array([-1130.0, -578.0, 11610.0]), np.array([-1602.8, -578.0, 11597.6])
PLUG = os.path.join(TOOLS, "test-results", "end_screen_shot"); ASI = os.path.join(PLUG, "c47menu.asi")


def one(case):
    res = {}; g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI]); call = lambda n, *a: g.plugin_call(ASI, n, a); log = []
    screen = lambda: bool(call("c47menu_rating_screen") & 1); state = lambda lc: struct.unpack("<i", g.p.read(lc + 0x144, 4))[0]
    hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]; spared = lambda: call("c47menu_end_spared")

    def on(secs, stop=lambda: False):
        end = g.time() + secs
        while g.time() < end:
            g.advance(0.25); log.extend(g.take_log())
            if stop(): return True
        return False
    shot = lambda n: g.shot(os.path.join(TOOLS, "test-results", "end_screen_%s_%s.png" % (case, n)), blank_ok=True)
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.cmd("god 1"); g.cmd("invisible 1")          # god alone does not hold: 150 to 18 on the walk to the box
        saves = lambda: len(glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)); loads = lambda: (call("c47menu_sv_dbg") >> 8) & 0xff
        if case == "save":
            shutil.rmtree(ts.SAVES, ignore_errors=True); g.press("f5"); tc.run(g, 4.0); res["the quicksave is made"] = saves() == 1
            g.press("f9"); g.take_log(); res["it can be loaded"] = t4.wait_load(g, call, loads(), "save"); g._hero = 0; g.advance(3.0); g.cmd("god 1"); g.cmd("invisible 1")
        for n in FLAGS: tss.set_(g, n, 1)
        place(g, DOCK, 180.0); g.advance(0.3); end = g.time() + 6
        while g.time() < end and not any("CheckInsideEnter active" in l for l in log) and not (case == "dead" and g.hero_pos()[0] < -1200): g.hold("forward", 0.2); on(0.1)
        if case == "dead":
            g.cmd("god 0"); kill(g); held = lambda: call("c47menu_death") >> 8 & 1; on(60, lambda: screen() or held() or call("c47menu_laptop_up") & 1); s = screen(); shot("after"); g.press("backspace"); on(20.0); shot("page")   # backspace: no respawn at a save
            res["47 is dead"] = any("Hitman died" in l for l in log); res["he never was in the box"] = not any("CheckInsideEnter active" in l for l in log); res["no MISSION COMPLETE"] = not s and not screen()
            print("   the end that ran left state %d, game over %#x" % (call("c47menu_end_state"), call("c47menu_gameover"))); res["the end that ran is no success (state 4)"] = call("c47menu_end_state") in (1, 3); res["the failed page"] = call("c47menu_gameover") >> 8 & 0xff > 0; return res
        if case == "late":
            kill(g); res["he was in the box"] = any("CheckInsideEnter active" in l for l in log); fail = lambda: call("c47menu_gameover") >> 8 & 0xff > 0; on(60, lambda: screen() or fail() or call("c47menu_dead_wins") > 0); s = screen(); on(2.0); shot("held")
            if not fail(): g.press("backspace"); on(30.0, fail)      # an autosave offers a respawn: give up
            shot("page")
            print("   died: %s; ends of a dead 47 made failed ones: %d; the end that ran left state %d, game over %#x" % (any("Hitman died" in l for l in log), call("c47menu_dead_wins"), call("c47menu_end_state"), call("c47menu_gameover")))
            res["no MISSION COMPLETE"] = not s and not screen(); res["the failed page"] = call("c47menu_gameover") >> 8 & 0xff > 0; res["the end that ran is no success (state 4)"] = call("c47menu_end_state") != 4; return res
        res["he is in the boat's box"] = any("CheckInsideEnter active" in l for l in log); t0 = g.time()
        res["the plugin holds his health in the boat's scene"] = on(15, lambda: hp() > 1000 or screen()); print("   held %.1f s after the box, health %d" % (g.time() - t0, hp())); g.cmd("god 0"); g.cmd("invisible 0")
        h1 = hp()
        res["MISSION COMPLETE comes up"] = on(40, screen)
        if not res["MISSION COMPLETE comes up"]:
            print("   health %d; %s" % (hp(), [l.strip()[-90:] for l in log if "died" in l or "ission" in l or "Terminate" in l][-6:])); return res
        if case == "save":
            n, was, resp, keys = saves(), loads(), call("c47menu_sv_respawns"), call("c47menu_sv_won_keys"); on(1.0); g.press("f5"); on(2.0); g.press("f9"); on(5.0)
            res["F5 and F9 do nothing over the screen"] = screen() and saves() == n and loads() == was and call("c47menu_sv_won_keys") == keys + 2
        lc = call("c47menu_death_this"); h0 = hp(); print("   the screen is up: state %d, health %d, %d as the scene began, given back so far %d" % (state(lc), h0, h1, spared())); shot("up"); log.clear()
        if case == "shot":
            on(20.0); print("   20 s later: health %d, shot off and given back %d" % (hp(), spared())); shot("20s")
            res["no health lost in the boat's scene"] = h0 >= h1; res["the guards did hit him"] = spared() > 0; res["he lives, the screen is still up"] = hp() > 0 and screen() and not any("Hitman died" in l for l in log)
            kill(g); on(3.0); died = any("Hitman died" in l for l in log); print("   killed outright: %s, state now %d" % (died, state(lc))); res["then killed outright, the screen stays"] = died and screen()
        g.press("enter"); up = False
        t1 = time.time(); g.advance(1.0)
        while time.time() - t1 < 150:                         # the laptop's green page, by the wall clock: while it loads (black, a pistol) game time runs through at once
            g.advance(1.0); time.sleep(2.0); im = np.asarray(shot("page").convert("RGB"), float).reshape(-1, 3).mean(0); up = bool(im[1] > 1.4 * im[0] and im[1] > 12)
            if up: break
        print("   after Enter: laptop %s (%.0f s), state left %s, game over %#x" % (up, time.time() - t1, call("c47menu_end_state"), call("c47menu_gameover")))
        res["Enter: the laptop"] = up; res["the mission counts (state 4)"] = call("c47menu_end_state") == 4; res["no failed page"] = call("c47menu_gameover") >> 8 & 0xff == 0
        if case == "save": res["Enter loads nothing, no respawn"] = loads() == was and call("c47menu_sv_respawns") == resp
    finally: g.close()
    return res


def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(os.environ.get("C47_ASI", tc.ASI), ASI); shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), os.path.join(PLUG, "c47menu.ini")); ok = True
    for c in [a for a in sys.argv[1:] if a in CASES] or CASES:
        r = one(c); good = bool(r) and all(r.values()); ok &= good; print("%s %s: %s" % ("ok  " if good else "FAIL", c, "; ".join("%s %s" % (k, "yes" if v else "NO") for k, v in r.items())), flush=True)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
