"""An F9 that can't load yet says so (c47menu saves.rs MSG_LOAD_NOT_YET, owner 2026-12-09): before, an F9 over the
briefing laptop, a menu in the mission or with no 47 yet did nothing at all (the playtest 020 ship's test_checkpoint
game 2). When F9 is allowed is unchanged - only the message is new. C1_2, own profile, Normal:
  1. front-end menu: F9 -> no message (nothing to load into: not "try again in a moment").
  2. briefing laptop up: F9 -> "Can't load yet - try again in a moment" (sv_msg 17, sv_f5 2), no load started.
  3. in the mission: F5 -> "Quicksaved"; the pause menu (Esc) up: F9 -> the same message, no load started.
  4. menu closed, 47 moved 6 m: F9 -> load started (sv_msg 5, MSG_LOADING: no text drawn since 2026-12-15) and the load puts him back within 50 cm of the saved spot.
Muted, off-screen (hidden desktop), posted keys only, no mouse. RUN_ALONE (saves folder). Exit 0 = PASS.
"""
import os, sys, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc

RUN_ALONE = True
ASI = tc.ASI
MSG_LOADING, MSG_QUICK, MSG_NOT_YET = 5, 12, 17

def laptop_off(g, call, wait=8.0):
    """Start the mission from the briefing laptop: the plugin may power it itself; Esc only if it is still up after
    `wait` s - an Esc after it went down opened the Options screen in the mission (and everything after waited)."""
    t0 = time.time()
    while time.time() - t0 < wait:
        g.advance(0.5)
        if not call("c47menu_laptop_up") & 1: g.advance(1.0); return False
    g.press("esc"); g.advance(1.0); return True

def main():
    saves = os.path.join(headless.GAME, "C47Saves"); shutil.rmtree(saves, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    msg = lambda: call("c47menu_sv_msg") & 0xff
    loads = lambda: (call("c47menu_checkpoint") >> 8) & 0xff
    checks = {}
    def f9(tag):
        print("   before F9 %s: input lock 0x%x, checkpoint 0x%x, restart 0x%x, sv_state 0x%x" % (tag, call("c47menu_lk_state"),
              call("c47menu_checkpoint"), call("c47menu_rs"), call("c47menu_sv_state")))
        g.press("f9"); tc.run(g, 0.5)
        r = (msg(), call("c47menu_sv_f5"), call("c47menu_laptop_up") & 1)
        print("   F9 %s: sv_msg %d, sv_f5 %d, laptop %d" % (tag, *r)); return r
    try:
        # ---- 1. the front-end menu (tc.to_mission, split)
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        m, f, _ = f9("front-end menu")
        checks["front-end menu: no message"] = m == 0
        # ---- 2. the briefing laptop
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        t0 = time.time()
        while time.time() - t0 < 30 and not call("c47menu_laptop_up") & 1: g.advance(0.5)
        l0 = loads()
        m, f, lap = f9("briefing laptop")
        checks["laptop: 'Can't load yet'"] = lap == 1 and m == MSG_NOT_YET and f == 2
        laptop_off(g, call); g.advance(8)
        tc.wait_ready(g, False); tc.wait_limo(g)
        checks["laptop: no load started"] = loads() == l0
        call("c47menu_sv_set_difficulty", 1)             # Normal: the fresh profile is Professional (no saves)
        # ---- 3. F5, then the pause menu
        g._hero = 0; h = g.hero()        # test_checkpoint's spots (a move from the start spot dropped 47 out of the world)
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        checks["F5: Quicksaved"] = msg() == MSG_QUICK
        g.press("esc"); tc.run(g, 1.5)
        m, f, _ = f9("pause menu")
        checks["pause menu: 'Can't load yet'"] = m == MSG_NOT_YET and f == 2
        g.press("esc"); tc.run(g, 1.5)
        tc.wait_ready(g, False); tc.run(g, 2.5)
        checks["pause menu: no load started"] = loads() == l0 and msg() != MSG_LOADING
        # ---- 4. a normal F9 still loads
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        moved = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        m, f, _ = f9("in the mission")
        checks["in the mission: load started (msg 5)"] = m == MSG_LOADING
        g.take_log(); t0 = time.time(); powered = False
        while time.time() - t0 < 90:
            tc.run(g, 0.5)
            d = call("c47menu_checkpoint")
            sc = [l.rstrip() for l in g.take_log() if "cene" in l]
            # the load's fresh level shows its briefing laptop (under the curtain: laptop_up does not see it); the
            # plugin powers it itself, Esc only if it is still up after 5 s (test_checkpoint.power_briefing)
            if not powered and any(l.endswith("C1_2_Laptop") for l in sc): powered = True; print("   laptop: Esc pressed %s" % tc.power_briefing(g))
            if sc or int(time.time() - t0) % 10 == 0: print("   %4.1f s: checkpoint %#x, laptop %d, sv_state %#x, sv_msg %d, sv_err %#x, %s" % (time.time() - t0, d,
                  call("c47menu_laptop_up") & 1, call("c47menu_sv_state"), msg(), call("c47menu_sv_err"), sc[-2:]))
            if ((d >> 8) & 0xff) > l0 and (d >> 28) == 0: break
        tc.run(g, 1.0); g._hero = 0
        dist = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        print("   47 was %.0f cm away, after the load %.0f cm from the saved spot (%.0f s)" % (moved, dist, time.time() - t0))
        checks["F9 loads: back at the saved spot"] = moved > 300 and dist < 50
    finally:
        g.close(); shutil.rmtree(saves, ignore_errors=True)
    for k, v in checks.items(): print("  %s %s" % ("ok  " if v else "FAIL", k))
    ok = len(checks) == 8 and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
