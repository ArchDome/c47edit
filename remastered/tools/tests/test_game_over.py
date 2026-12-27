"""Automated headless test: the game-over screen (Q50; owner, playtest 041: "If you wait long enough on the death
cutscene, or just skip it, it should take you to that laptop screen that says mission failed ... the failure text should
load in faster ... get rid of the new white text that says mission failed ... two buttons near the bottom, load save and
restart mission").

C1_2, real route (death.rs game over, saves.rs's respawn / load route, restart.rs's laptop restart):
1. Professional (no respawn), 47 killed, NO key: the briefing laptop's mission status comes by itself right after the
   whole death scene (nothing to load: DeathCamNoSaveSecs 0 = the game's own ~20 s, playtest 043 "the death cutscene is
   skipped very quickly"); no death-screen line drawn (c47menu_death_text_frames unchanged);
   "Failed" on the page within FAIL_LIMIT s of game time after the push (screen pixels, as probe_gameover measured the
   stock 8.0 s); both buttons drawn; "Load save" greyed (no Professional save), so "Restart mission" is selected.
   A click on "Restart mission" restarts: <level>_Pre pushed, a new 47 after the briefing.
2. Professional again, Enter 2 s into the death camera (skipped; not 1 s any more: since playtest 042 a press in the first
   1.5 s does not count, test_death_grace.py): the laptop comes sooner than the camera's 4 s (game time); Enter on
   the game-over page (Restart selected) restarts again (keys).
3. Normal, a quicksave (F5) at a moved spot with 80 health, 47 killed: the respawn offer is held (its line drawn);
   Backspace = give up -> the game-over page; arrows move the selection; "Load save" selected -> golden picture of the
   page; Enter -> the save loads: 47 back at the quicksave spot with health 80.
`--stock`: the plugin with GameOverScreen=0 (its own ini) = the old hold with "Mission failed - press Enter" (expected
FAIL: no laptop without a key; prints the stock "Failed" time). `--bless`: write the golden (look at it first).
"""
import glob, os, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, golden
import test_checkpoint as tc
import test_saves as ts
from test_death_wait import kill
from test_saves_respawn import wait_hold

RUN_ALONE = True                                          # real menu route, menu clicks
MUTATE = [("ini", "c47menu", "Menu", "GameOverScreen", "0")]
OUT = os.path.join(TOOLS, "test-results", "game_over")
FAIL_LIMIT = 5.0                                          # s of game time from the laptop push to "Failed" (stock: 8.0)
CAM = 4.0                                                 # DeathCamSecs (build_mod's default): a death with a save to load
SCENE = (15.0, 26.0)                                      # the whole scene, game s to the laptop (stock: 20.1)
READ = 1.5                                                # GameOverReadMs: no button / Enter until "Failed" stood this long
headless.Game.KEYS["f5"] = (0x74, 0x3F)

def failed_px(path):
    """Bright pixels where the status page writes "Failed" (640x480 picture: x 280-360, y 255-275)."""
    from PIL import Image
    im = np.asarray(Image.open(path).convert("L").resize((640, 480)))
    return int((im[255:275, 280:360] > 150).sum())

def wait_laptop(g, secs, key_at=None, key="enter"):
    """Game seconds until the laptop is pushed (None = not within secs). key_at: press `key` then."""
    t = 0.0
    while t < secs:
        if key_at is not None and abs(t - key_at) < 0.01: g.press(key)
        tc.run(g, 0.25); t += 0.25
        if any("_Laptop" in l for l in g.take_log()): return t
    return None

def wait_failed(g, tag, secs=15.0):
    t = 0.0
    while t < secs:
        tc.run(g, 0.25); t += 0.25
        p = os.path.join(OUT, "%s_%04.1f.png" % (tag, t)); g.shot(p)
        if failed_px(p) > 50: return t, p
    return None, None

def wait_restart(g, secs=60.0):
    """Restart: <level>_Pre pushed, then the briefing laptop powered, then a living 47. (pre seen, new 47)"""
    pre = False; t = 0.0
    while t < secs and not pre:
        tc.run(g, 0.5); t += 0.5
        pre = any("_Pre" in l and "ush" in l for l in g.take_log())
    if not pre: return False, False
    tc.run(g, 6.0); tc.power_briefing(g)
    for _ in range(30):
        g._hero = 0; h = g.hero()
        if h and struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] > 0: return True, True
        tc.run(g, 1.0)
    return True, False

def main():
    stock = "--stock" in sys.argv
    asi = tc.ASI
    if stock:
        d = os.path.join(TOOLS, "test-results", "game_over_off"); os.makedirs(d, exist_ok=True)
        shutil.copy2(tc.ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
        with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nGameOverScreen=0\n")
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=600, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    checks = {}
    def rect_centre(i):
        a, b = call("c47menu_gameover_rect", 2 * i), call("c47menu_gameover_rect", 2 * i + 1)
        return ((a & 0xffff) + (b & 0xffff)) / 2.0, ((a >> 16) + (b >> 16)) / 2.0
    try:
        tc.to_mission(g); tc.wait_limo(g)
        # ---- 1. Professional, waited
        call("c47menu_sv_set_difficulty", 2); tc.run(g, 2.0)
        txt0 = call("c47menu_death_text_frames")
        g.take_log(); kill(g)
        lap = wait_laptop(g, SCENE[1] + 4.0)
        held = (call("c47menu_death") >> 8) & 1
        print("1. Professional, no key: laptop %s; hold now %d; death-screen line frames %d -> %d"
              % ("pushed %.2f s after the death" % lap if lap else "NOT pushed within %.0f s" % (SCENE[1] + 4), held, txt0, call("c47menu_death_text_frames")))
        checks["waited: the laptop by itself after the whole scene"] = lap is not None and SCENE[0] <= lap <= SCENE[1]
        if lap is None: g.press("enter"); lap = wait_laptop(g, 10.0)          # (stock: go on to measure the page)
        tf, pic = wait_failed(g, "p1")
        print("   'Failed' up %s after the laptop push (stock measured 8.0 s; limit %.1f s)" % ("%.2f s" % tf if tf else "NOT within 15 s", FAIL_LIMIT))
        checks["'Failed' up fast"] = tf is not None and tf <= FAIL_LIMIT
        early = call("c47menu_gameover") & 0xf; pr = call("c47menu_gameover_presses"); g.take_log(); g.press("enter")
        for _ in range(12): tc.run(g, 0.25)                                    # (READ s and a margin)
        left = [l for l in g.take_log() if "ush" in l]; pr2 = call("c47menu_gameover_presses")
        print("   Enter as 'Failed' comes: state then %d, presses %#x -> %#x, scenes pushed %d" % (early, pr, pr2, len(left)))
        checks["a press before 'Failed' is read does nothing"] = pr2 == pr and not left
        go = call("c47menu_gameover"); pr0 = call("c47menu_gameover_presses")
        print("   game over %#x (state %d, selected %d, screens %d, straight on %d, frames %d); fail ms %d"
              % (go, go & 0xf, (go >> 4) & 0xf, (go >> 8) & 0xff, (go >> 16) & 0xff, go >> 24, call("c47menu_gameover_fail_ms")))
        checks["no death-screen line (white text)"] = call("c47menu_death_text_frames") == txt0
        checks["buttons up, Restart selected (no save)"] = go & 0xf == 2 and (go >> 4) & 0xf == 1 and (go >> 24) > 0
        g.shot(os.path.join(OUT, "p1_buttons.png"))
        cx, cy = rect_centre(1)
        print("   Restart mission button centre (layout) %.0f, %.0f" % (cx, cy))
        g.take_log(); g.menu_click(cx, cy)
        pre, alive = wait_restart(g)
        pr1 = call("c47menu_gameover_presses")
        print("   click on Restart mission: presses %#x -> %#x, %s_Pre pushed %s, new 47 alive %s" % (pr0, pr1, "", pre, alive))
        checks["click: Restart mission restarts"] = (pr1 >> 8) & 0xff == ((pr0 >> 8) & 0xff) + 1 and pre and alive
        # ---- 2. Professional, skipped
        tc.wait_limo(g); tc.run(g, 1.0)
        g.take_log(); kill(g)
        # game time throughout (tc.run is wall time: 2 s of it on a busy PC can still be inside the grace)
        g.advance(2.0); early = any("_Laptop" in l for l in g.take_log())
        g.press("enter"); lap2, t = None, 2.2
        while lap2 is None and t < CAM + 8.0:
            g.advance(0.25); t += 0.25
            if any("_Laptop" in l for l in g.take_log()): lap2 = t
        ids = call("c47menu_gameover_ids")
        print("2. Professional, Enter 2 s in: laptop %s; ends whose StoreHitmanGlobalValues id was one of 47's item ids "
              "(blanked for the end) so far: %d" % ("pushed %.2f s after the death" % lap2 if lap2 else "NOT pushed", ids))
        checks["skipped: the laptop sooner than the camera"] = not early and lap2 is not None and lap2 < CAM
        tf2, _ = wait_failed(g, "p2"); tc.run(g, READ + 1.0)
        pr0 = call("c47menu_gameover_presses")
        g.take_log(); g.press("enter")
        pre, alive = wait_restart(g)
        pr1 = call("c47menu_gameover_presses")
        print("   'Failed' %s s; Enter: presses %#x -> %#x, _Pre pushed %s, new 47 %s" % (tf2, pr0, pr1, pre, alive))
        checks["keys: Enter on Restart mission restarts"] = (pr1 >> 8) & 0xff == ((pr0 >> 8) & 0xff) + 1 and pre and alive
        # ---- 3. Normal, a quicksave, respawn offered -> give up -> Load save
        tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1); tc.run(g, 2.0)
        h = g.hero(); p0 = np.array(g.hero_pos())
        tc.move(g, h, p0 + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        g.p.write(h + 0x3024, struct.pack("<i", 80)); tc.run(g, 0.5)
        q_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        nq = len(glob.glob(os.path.join(ts.SAVES, "*.sav")))
        tc.move(g, h, q_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        txt0 = call("c47menu_death_text_frames")
        kill(g)
        held = wait_hold(g, call); tc.run(g, 1.0)
        txt1 = call("c47menu_death_text_frames")
        print("3. Normal, %d save(s): respawn offer held %s, its line drawn %d frames" % (nq, held, txt1 - txt0))
        checks["a respawn offer still waits on the body"] = nq >= 1 and held and txt1 > txt0
        g.take_log(); g.press("backspace")
        lap3 = wait_laptop(g, 10.0)
        tf3, _ = wait_failed(g, "p3"); tc.run(g, READ + 1.0)
        go = call("c47menu_gameover")
        sel0 = (go >> 4) & 0xf
        g.press("arrowright"); tc.run(g, 0.3); sel1 = (call("c47menu_gameover") >> 4) & 0xf
        g.press("arrowleft"); tc.run(g, 0.3); sel2 = (call("c47menu_gameover") >> 4) & 0xf
        print("   Backspace: laptop %s, 'Failed' %s s; selected %d -> right %d -> left %d" % (lap3, tf3, sel0, sel1, sel2))
        checks["give up -> game over, Load save selected, arrows move"] = lap3 is not None and go & 0xf == 2 and sel0 == 0 and sel1 == 1 and sel2 == 0
        tc.run(g, 1.0)
        img = os.path.join(OUT, "golden_now.png"); g.shot(img)
        # masks: the engine's debug text lines at the left (headless debug HUD), the Mercers counter
        r = golden.check("game_over", "load_selected", img, region=(0.05, 0.45, 0.97, 0.83), masks=[(0.0, 0.45, 0.40, 0.70)])
        checks["the page looks like its golden"] = r.ok
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; pr0 = call("c47menu_gameover_presses")
        g.take_log(); g.press("enter")
        tc.run(g, 2.0); pr1 = call("c47menu_gameover_presses")
        seen = []
        for i in range(240):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 90
        while time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 1.0); g._hero = 0
        h2 = g.hero(); hp2 = struct.unpack("<i", g.p.read(h2 + 0x3024, 4))[0] if h2 else None
        dist = float(np.linalg.norm(np.array(g.hero_pos()) - q_pos)) if h2 else 1e9
        print("   Enter on Load save: presses %#x -> %#x; load error %#x; 47 %.0f cm from the quicksave spot, health %s (saved 80)"
              % (pr0, pr1, call("c47menu_sv_err"), dist, hp2))
        checks["Load save loads the save"] = pr1 & 0xff == (pr0 & 0xff) + 1 and dist < 50 and hp2 == 80
    except (OSError, RuntimeError) as e:
        import traceback; traceback.print_exc()
        print("the test stopped early:", e)
    finally:
        try:
            if not g.alive(): print("the game is gone")
        finally:
            g.close()
    for k, v in checks.items(): print("  %-58s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 12 and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
