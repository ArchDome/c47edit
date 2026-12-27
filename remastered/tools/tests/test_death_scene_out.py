"""Automated headless test: 47 dies with a save to go back to, and the player touches nothing (owner, playtest 044, C1_4: the respawn offer came
after 4 s and stayed for ever, but the game's death scene ends after 20 s; 47 is under the world then, the picture is empty, he fell until
Alt+F4). Real route, own profile, a quicksave (F5), 47 killed:
  1. the offer is up from about 4 s on, while the scene still films the body;
  2. when the scene has run out (15 to 26 s of game time) the laptop comes by itself, as it does with no save;
  3. it writes "Failed" and has "Load save" selected; one Enter loads the save, no restart: 47 lives, at the save's spot.
Four more, in C1_4 only:
  late   Enter in the last second of the scene, 19 s after the death: loads the save;
  f9     F9 while the offer is up: refused for a dead 47 (saves.rs "dead: no F5 / F9", as ever), the offer still stands, Enter loads the save;
  esc    Esc while the offer is up skips the scene (the game's own Esc): at once the failed page, whose Load save works;
  wind   second wind on, 5 s: no offer while its window is open; it comes about 4 s after the window has closed.
python tests/test_death_scene_out.py [C1_2] [C1_4] [late] [f9] [esc] [wind]     exit 0 = pass.   C47_ASI=<an older c47menu.asi>: 2 must FAIL.
--watch [KEY]: no judging: a picture every 2 s for 40 s (test-results/death_scene_out/), then KEY (backspace, esc, f9) and 6 pictures more.
--stock (with --watch): no plugin at all, no save - the game's own way."""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(TOOLS, "re"), TOOLS]
import numpy as np
import headless, test_checkpoint as tc, test_saves as ts, test_saves_c1_4 as t4, test_game_over as go
from test_death_wait import kill

RUN_ALONE = True
SCENE = (15.0, 26.0)
ASI = os.environ.get("C47_ASI", tc.ASI)
OUT = os.path.join(TOOLS, "test-results", "death_scene_out")

CASES = ("late", "f9", "esc", "wind")

def one(level, watch=None, stock=False, tag="new", case=""):
    res = {}; plug = os.path.join(OUT, "plug_" + tag); os.makedirs(plug, exist_ok=True); asi = os.path.join(plug, "c47menu.asi")
    if not stock:
        shutil.copy2(ASI, asi); ini = os.path.join(headless.GAME, "scripts", "c47menu.ini")
        if os.path.exists(ini): shutil.copy2(ini, os.path.join(plug, "c47menu.ini"))
        import ctypes
        for k, v in (("Enabled", "1" if case == "wind" else "0"), ("Seconds", "5")): ctypes.windll.kernel32.WritePrivateProfileStringW("SecondWind", k, v, os.path.join(plug, "c47menu.ini"))
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=600, own_profile=True, plugins=[] if stock else [asi]); call = lambda n, *a: g.plugin_call(asi, n, a)
    hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
    def look():
        try: g._hero = 0; p = g.hero_pos(); return "47 at (%.0f, %.0f, %.0f), health %d" % (*p, hp())
        except Exception as e: return "no 47 (%s)" % type(e).__name__
    pic = lambda n: g.shot(os.path.join(OUT, "%s_%s_%s.png" % (tag, level, n)), blank_ok=True)
    try:
        (t4.to_level if level == "C1_4" else tc.to_mission)(g); end = g.time() + 30
        while g.time() < end and not any(g.hero_pos()): g.advance(0.5)
        if level == "C1_2" and not stock: tc.wait_limo(g)
        tc.run(g, 3.0); spot = np.array(g.hero_pos())
        if not stock:
            call("c47menu_sv_set_difficulty", 1); g.press("f5"); tc.run(g, 4.0); n = len(glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)); res["the quicksave is made"] = n > 0
        held = (lambda: False) if stock else (lambda: bool(call("c47menu_death") >> 8 & 1))
        print("%s %s: %s" % (tag, level, look()), flush=True); g.take_log(); t = 0.0
        if case == "wind": call("c47menu_sw_test", 1)                     # the next death counts as a gunshot
        kill(g); offer = lap = None; nxt = 0.0
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff if not stock else 0
        if case == "wind":
            g.advance(0.2); res["second wind opens"] = call("c47menu_sw") & 0xff == 1; early = False; end = time.time() + 30
            while time.time() < end and call("c47menu_sw") & 0xff == 1: tc.run(g, 0.2); early |= held()
            res["no offer while its window is open"] = not early and not held(); print("   the window closed: %s" % look(), flush=True)
        while t < 40.0:
            g.advance(0.5); t += 0.5
            if offer is None and held(): offer = t
            new = g.take_log()
            for l in new:
                if any(w in l for w in ("Hitman died", "Starting cs", "Setting HM", "erminatelevel", "ush Scene", "ush scene")): print("   %4.1f %s" % (t, l.strip()[-90:]), flush=True)
            if lap is None and any("_Laptop" in l and "ush" in l for l in new): lap = t
            if watch is not None and t >= nxt: pic("%02d" % t); print("   %4.1f offer %s; %s" % (t, held(), look()), flush=True); nxt += 2.0
            if watch is None and lap: break
            if case in ("late", "f9") and t >= (19.0 if case == "late" else 8.0):
                res["the offer is up, the scene still runs"] = held() and lap is None; t4.LEVEL = level; g.take_log()
                if case == "f9": g.press("f9"); tc.run(g, 2.0); res["F9: nothing loads, the offer still stands"] = held() and (call("c47menu_sv_dbg") >> 8) & 0xff == loads0 and not any("ush" in l and "cene" in l for l in g.take_log())
                g.press("enter")
                ok = t4.wait_load(g, call, loads0, case); g._hero = 0; g.advance(1.0); d = float(np.linalg.norm(np.array(g.hero_pos()) - spot)); print("   %s: %s, %.0f cm from the save" % (case, look(), d))
                res["the save is loaded: he lives, at its spot"] = bool(ok) and hp() > 0 and d < 60; g.advance(5.0); res["5 s later still"] = hp() > 0 and not held(); return res
            if case == "esc" and t == 8.0:
                g.press("esc"); print("   Esc", flush=True)
        print("%s %s: offer after %s s, laptop after %s s; %s" % (tag, level, offer, lap, look()), flush=True)
        if watch:
            g.press(watch); print("   key %s" % watch, flush=True)
            for i in range(6):
                g.advance(2.0); pic("%s_%02d" % (watch, 2 * i + 2)); print("   +%2d s offer %s; %s; %s" % (2 * i + 2, held(), look(), [l.strip()[-60:] for l in g.take_log() if "ush" in l and "cene" in l]), flush=True)
        if watch is not None: return res
        res["the respawn offer is up after about 4 s"] = offer is not None and 3.0 <= offer <= 7.0
        res["the laptop comes when the scene was skipped" if case == "esc" else "the laptop comes by itself when the scene has run out"] = lap is not None and (8.0 <= lap <= 12.0 if case == "esc" else SCENE[0] <= lap <= SCENE[1])
        if not lap: return res
        go.OUT = OUT; tf, _ = go.wait_failed(g, "%s_%s_failed" % (tag, level)); end = time.time() + 15        # (GameOverReadMs is real time, the test's game runs faster than that)
        while time.time() < end and call("c47menu_gameover") >> 24 & 0xff == 0: g.advance(0.25)
        g.advance(0.5); st = call("c47menu_gameover")
        res['"Failed" is written, the buttons are up, "Load save" selected'] = tf is not None and st >> 24 & 0xff > 0 and st & 0xf == 2 and (st >> 4) & 0xf == 0; pic("page")
        loads = (call("c47menu_sv_dbg") >> 8) & 0xff; pr = call("c47menu_gameover_presses"); g.take_log(); g.press("enter"); t4.LEVEL = level; g.advance(0.5); pr2 = call("c47menu_gameover_presses")
        res["one Enter: a load is started, no restart"] = pr2 & 0xff == (pr & 0xff) + 1 and pr2 >> 8 & 0xff == pr >> 8 & 0xff
        ok = t4.wait_load(g, call, loads, "from the failed page"); g._hero = 0; g.advance(1.0); d = float(np.linalg.norm(np.array(g.hero_pos()) - spot)); print("   after Load save: %s, %.0f cm from the save" % (look(), d))
        res["Load save: he lives, at the save's spot"] = bool(ok) and hp() > 0 and d < 60
    finally: g.close()
    return res

def main():
    os.makedirs(OUT, exist_ok=True); a = sys.argv[1:]; jobs = [(x, "") for x in a if x in ("C1_2", "C1_4")] + [("C1_4", x) for x in a if x in CASES and "--watch" not in a] or [("C1_4", ""), ("C1_2", "")] + [("C1_4", x) for x in CASES]; stock = "--stock" in a
    watch = None
    if "--watch" in a: watch = next((x for x in a if x in ("backspace", "esc", "f9")), "")
    tag = next((x[6:] for x in a if x.startswith("--tag=")), "stock" if stock else "new"); good = True
    for l, c in jobs:
        r = one(l, watch, stock, tag, c); ok = bool(r or watch is not None) and all(r.values()); good &= ok
        print("%s %s %s: %s" % ("ok  " if ok else "FAIL", l, c, "; ".join("%s %s" % (k, "yes" if v else "NO") for k, v in r.items())), flush=True)
    print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)

if __name__ == "__main__": main()
