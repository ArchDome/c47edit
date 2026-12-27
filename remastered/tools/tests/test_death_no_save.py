"""Automated headless test: death -> Enter with NO save in the mission = the plain mission-failed end, never a load of
nothing (playtest 030: "death, Enter 'load from save' while the mission had no save yet: the game loaded forever and a
second main-menu theme played" - the session log has the death at 20:19:22, Enter at 20:20:02, the briefing laptop
pushed and then nothing until the game was killed at 20:24).

Before (main c6b91c4): with no save, saves.rs sv_respawn restarted the mission under the load curtain (its theme
playing) and restart.rs had to press through the laptop the failed end brings up; when that press never came the
curtain stayed up for good. Now: no save = the game's own failed end (its mission status on the briefing laptop), no
curtain, no restart, no load (c47menu_sv_no_save_ends counts it).

C1_2, real route, Normal, no saves at all. 47 is killed (a fatal hit), the failed end is held, the death screen says
"no save" (no respawn offered). Enter: the laptop comes, the curtain is NOT up (and stays down 6 s later), no load or
restart runs, the laptop's buttons are shown (the player can go on from there), the game still runs.
`--stock`: no plugin -> expected FAIL.
Q50 (playtest 041): the failed end is no longer held for Enter when no respawn applies - it goes on to the game-over
laptop by itself. So the hold / Enter steps became "the laptop comes by itself"; the no-curtain / no-load checks stay.
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
from test_death_wait import kill

RUN_ALONE = True
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI

def buttons(g, call):
    buf = g.remote.alloc(bytes(1024)); n = call("c47menu_shown_buttons", buf, 1024)
    return n, g.p.read(buf, 1024).split(b"\0")[0].decode("latin-1")

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}
    try:
        tc.to_mission(g); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1); tc.run(g, 2.0)
        r0, n0, ls0 = call("c47menu_sv_respawns"), call("c47menu_sv_no_save_ends"), call("c47menu_ls")
        g.take_log(); kill(g); laptop = False; curtain = []
        print("before the death: respawns %#x, no-save ends %#x, curtain %#x" % (r0, n0, ls0))
        for i in range(160):
            tc.run(g, 0.25); curtain.append(call("c47menu_ls") & 1)
            if any("_Laptop" in l for l in g.take_log()): laptop = True; break
        tc.run(g, 6.0)
        ls1, st, rs = call("c47menu_ls"), call("c47menu_sv_state"), call("c47menu_rs")
        n1, r1 = call("c47menu_sv_no_save_ends"), call("c47menu_sv_respawns")
        nb, names = buttons(g, call)
        print("after the death: laptop pushed %s; curtain up in %d of %d samples, now %d (shows %d -> %d); load phase %d, restart "
              "state %d; no-save ends %#x; respawns %#x; buttons %d: %s" % (laptop, sum(curtain), len(curtain), ls1 & 1,
              ls0 >> 24, ls1 >> 24, st >> 28, rs & 0xff, n1, r1, nb, names[:120]))
        checks["the laptop comes by itself (the plain end)"] = laptop
        checks["no curtain, no load, no restart"] = not any(curtain) and ls1 & 1 == 0 and (ls1 >> 24) == (ls0 >> 24) and st >> 28 == 0 and rs & 0xff == 0
        # c47menu_sv_no_save_ends counts Enters with no save (sv_respawn); with no Enter any more it must stay put
        checks["no respawn used, no load tried"] = n1 == n0 and r1 & 0xff == r0 & 0xff
        checks["the laptop works (buttons shown), the game runs"] = g.alive() and "ButtonPower" in names
    finally:
        g.close()
    for k, v in checks.items(): print("  %-48s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
