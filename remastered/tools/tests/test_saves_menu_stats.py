"""Automated headless test: a save made from the PAUSE MENU keeps the mission stats (playtest 030, C1_4: "after loading
a save all the mission stats were reset" - timer, kills, shots, the live stats HUD).

Cause: the pause menu is a pushed scene (OptionsScreen), and the message manager's scene db (vfunc 0x30) answers the
top scene's, so a save from the menu's Save / Load screen walked the menu's scene store: the owner's save held 0 scene
values (and 0 world items), and the load reset every RR_St* stat. saves.rs now remembers the mission's db while it is
in play and reads that one when it saves over a menu (c47menu_sv_db_used counts those saves).

C1_2, real route (like test_rating_saves), Easy, c47menu with Rating=1:
  1. two NPCs killed (Die native), ~15 s of play.
  2. Esc (pause menu), F6 (the save screen over it), Enter = a new save; the save read the mission's db and holds the
     stats (scene values saved > 0). Esc, Esc back to the mission.
  3. a third NPC killed, 10 s more play.
  4. F6, the save's row, Enter = load: kills are 2 again and the mission time is the saved one (not ~0, not the later one).
`--stock`: no plugin -> expected FAIL.
"""
import glob, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts

RUN_ALONE = True
# mutate.py: SV_SKIP 16 = the load leaves the scene values out (saves.rs sv_place_living scene_restore, the RR_St*
# stats, c47menu_sv_skip) -> red at "the load brings the stats back"; saves off = no F6 screen -> red at once. The
# fix itself (the mission's db read over the pause menu, c47menu_sv_db_used) has no switch
MUTATE = [("const", "SV_SKIP", 16), ("feature_off", "saves")]
SV_SKIP = 0
ASI = tc.ASI
IDX = dict(k_guard=4, k_civ=5, k_target=6, time=11)

def main():
    stock = "--stock" in sys.argv
    shutil_rm = __import__("shutil").rmtree
    shutil_rm(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    get = lambda k: call("c47menu_rating_get", IDX[k])
    kills = lambda: get("k_guard") + get("k_civ") + get("k_target")
    secs = lambda: get("time") / 10.0
    checks = {}
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        call("c47menu_sv_set_difficulty", 0); tc.run(g, 2.0)
        tc.wait_limo(g)
        h = g.hero(); p0 = np.array(g.hero_pos())
        cs = sorted(tc.chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - p0))
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=cs[0][1]); g.remote.call(die, (), this=cs[1][1]); tc.run(g, 15.0)
        print("before the save: kills %d, mission time %.1f s" % (kills(), secs()))
        # the pause menu, then the save screen over it
        for _ in range(3):
            g.press("esc"); tc.run(g, 2.0)
            if (call("c47menu_sv_state") >> 1) & 1: break
        menu = bool((call("c47menu_sv_state") >> 1) & 1)
        g.press("f6"); tc.run(g, 1.5)
        st = call("c47menu_sv_state")
        print("pause menu up %s; save screen state %#x" % (menu, st))
        checks["save screen over the pause menu"] = menu and st & 1 == 1
        k_save, t_save = kills(), secs()
        db0 = call("c47menu_sv_db_used")
        g.press("enter"); tc.run(g, 1.0)
        sc = call("c47menu_sv_scene")
        files = sorted(glob.glob(os.path.join(ts.SAVES, "**", "*_01.sav"), recursive=True))
        print("saved: files %s, read the mission's db %d time(s), scene values saved %d (baseline %d)"
              % ([os.path.basename(f) for f in files], call("c47menu_sv_db_used") - db0, (sc >> 12) & 0xfff, sc & 0xfff))
        checks["save from the menu holds the stats"] = len(files) == 1 and call("c47menu_sv_db_used") > db0 and (sc >> 12) & 0xfff > 0
        for _ in range(4):
            if call("c47menu_sv_state") & 3 == 0: break
            g.press("esc"); tc.run(g, 1.5)
        tc.run(g, 1.0)
        g.remote.call(die, (), this=cs[2][1]); tc.run(g, 10.0)
        print("after more play: kills %d, mission time %.1f s" % (kills(), secs()))
        checks["more play counted"] = kills() == 3 and secs() > t_save + 5
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        g.press("f6"); tc.run(g, 1.5); g.press("arrowdown"); tc.run(g, 0.4)
        g.take_log(); g.press("enter")
        seen = []
        for i in range(320):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 1.0)
        k, t = kills(), secs()
        print("after the load: kills %d (saved %d), mission time %.1f s (saved %.1f s)" % (k, k_save, t, t_save))
        checks["the load brings the stats back"] = k == k_save == 2 and t_save > 10 and t_save - 1 <= t <= t_save + 8
    finally:
        g.close()
        shutil_rm(ts.SAVES, ignore_errors=True)       # the save in the shared test install's C47Saves (was left behind)
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
