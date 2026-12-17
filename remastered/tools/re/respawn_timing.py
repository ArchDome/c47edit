"""UNFINISHED (2026-12-08: in this harness neither F9 nor the respawn got past the briefing laptop - the plugin's restart
steps never ran; see test_saves_respawn.py for the working route). Load-speed lane: wall-clock timeline of an F9 quickload and of a respawn after death, split at the
engine's own log lines (Terminatelevel, laptop / Pre / level pushes, Alloc Sequence ok, Pop Scene) and the plugin's
"load done" (c47menu_sv_dbg load counter + c47menu_sv_state idle).

python re/respawn_timing.py [--plugins DIR] [--json out.json]
Real route into C1_2 (test_checkpoint.to_mission), waits out the limo, F5, then:
  1. F9 -> timeline until the load is done;
  2. 47 killed (fatal hit) -> game seconds until the death hold (prompt) -> Enter -> timeline until the load is done.
The run uses tc.run (one frame per ~20 ms of wall time, like the saves tests) because the plugin's restart steps are
timed in wall-clock milliseconds. Muted, hidden desktop. Plugins: DIR/c47gfx, c47hud, c47turn, c47menu.asi (default:
this worktree's mod/assets/plugins with the test install's inis).
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
from test_death_wait import kill
from load_timing import TList, ORDER

def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d

MARKS = ("Terminatelevel", "Execute Push Scene", "Execute Pop Scene", "Alloc Sequence ok")

def timeline(g, call, t0, loads0, limit=120):
    """Steps the game until the plugin's load is done; returns [(seconds since t0, event)]."""
    ev = []; end = time.time() + limit; done = None; pushed_level = False
    while time.time() < end:
        tc.run(g, 0.1)
        for l in g.take_log():
            s = str(l).split(")", 1)[-1].strip()
            if any(m in s for m in MARKS): ev.append((round(l.t - t0, 2), s[:70]))
            if "Push Scene" in s and s.rstrip().lower().endswith("c1_2"): pushed_level = True
        if pushed_level and ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0:
            done = time.perf_counter() - t0; ev.append((round(done, 2), "plugin: load done")); break
    return ev, done

def main():
    pd = arg("--plugins")
    if pd: plugs = [os.path.join(pd, n + ".asi") for n in ORDER if os.path.exists(os.path.join(pd, n + ".asi"))]
    else: plugs = [os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", n + ".asi") for n in ORDER]
    menu = [p for p in plugs if p.endswith("c47menu.asi")][0]
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=plugs)
    call = lambda name, *a: g.plugin_call(menu, name, a)
    out = {"plugins": pd or "mod/assets/plugins"}
    try:
        g.log = TList(); tc.to_mission(g); tc.wait_limo(g)
        g.press("f5"); tc.run(g, 2.0); g.take_log()
        # 1. F9
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        t0 = time.perf_counter(); g.press("f9")
        ev, done = timeline(g, call, t0, loads0)
        out["f9"] = {"done_s": done, "events": ev}
        print("F9 quickload: done after %s s" % (round(done, 1) if done else "-"))
        for t, e in ev: print("   %6.2f  %s" % (t, e))
        tc.run(g, 3.0); g.take_log()
        # 2. death -> hold -> Enter = respawn
        g._hero = 0; kill(g); gt0 = g.time(); tk = time.perf_counter(); held = None
        while time.perf_counter() - tk < 60:
            tc.run(g, 0.1)
            if (call("c47menu_death") >> 8) & 1: held = g.time() - gt0; break
        print("death -> respawn prompt: %s s of game time" % (round(held, 1) if held is not None else "never"))
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log()
        t0 = time.perf_counter(); g.press("enter")
        ev, done = timeline(g, call, t0, loads0)
        out["respawn"] = {"death_cam_game_s": held, "done_s": done, "events": ev}
        print("respawn (Enter at the prompt): done after %s s" % (round(done, 1) if done else "-"))
        for t, e in ev: print("   %6.2f  %s" % (t, e))
        out["alive"] = g.alive()
    finally:
        g.close()
    if arg("--json"): json.dump(out, open(arg("--json"), "w"), indent=1)

if __name__ == "__main__":
    main()
