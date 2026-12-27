"""Automated headless test: the suspicion meter follows the NEW 47 after a load (tasks/notes/bughunt-ai.md 1, branch ai-fix).

The bug: suspicion.rs sus_hero kept its cached 47 while the object still had the player vtable, with no health check.
A load / restart can leave the old copy's dead 47 in the object table (C1_1: tasks/notes/saves-handoff.md "47 falls
after the restart": the dead old 47 keeps falling, y -1e6), so the cache stayed on that corpse: every sight of the real
47 then failed `resolve(rec) != hero` and went through stock (spotted at once, no meter), and rating.rs / badass.rs /
alert.rs / noise.rs read the corpse. Fix: the cache is kept only while 47 is alive (as restart.rs hero()).

Real route into C1_1 (menu row 1), Easy, god 1. c47menu copied with the TEST install's ini plus [Menu] Suspicion=1.
Probe ("sights"): 47 is moved 1 m from each of the 6 characters nearest him in turn (within 2 m a character sees him);
c47menu_sus [0] = the sight hook's calls, [1] + [2] + [3] = sights it judged as 47's (held / no grounds / full).
  1. before the save: the probe gives judged sights > 0 (the staging works).
  2. F5, 47 moved, F9 through the restart; the player-vtable objects in the table are counted (a dead one left = the
     old copy's 47 lingers, the case this test is about - printed).
  3. after the load: the probe again: judged sights > 0 (pre-fix: only [0] rises, every sight passes unjudged).
`--stock`: the pre-fix plugin (C47_PREFIX_ASI, default J:\\GameDev\\C47-wt\\ai-fix-prefix\\c47menu.asi). 2026-12-22: it
PASSES too - the old copy's 47 no longer lingers after this F9 (one player object after the load), so the stale cache
is not reached here; this stays a regression check that the meter judges the new 47's sights after a load.
"""
import os, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as SA

RUN_ALONE = True
STOCK = "--stock" in sys.argv
LEVEL = "C1_1"
MUTATE = [("ini", "c47menu", "Menu", "Suspicion", "0")]    # tests/mutate.py: no suspicion hook judging = FAIL
PLUG = os.path.join(TOOLS, "test-results", "suspicion_restart_plugin")
PREFIX_ASI = os.environ.get("C47_PREFIX_ASI", r"J:\GameDev\C47-wt\ai-fix-prefix\c47menu.asi")

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(PREFIX_ASI if STOCK else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    ini = headless.ini_set(base, "Menu", {"Suspicion": "1"})
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    asi = make_plugin()
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    laptop = SA.has_laptop(LEVEL)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    def sus():
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        b = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_sus\x00")))
        return np.array(struct.unpack("<16I", g.p.read(b, 64)), dtype=np.int64)
    def players():
        """(player-vtable objects in the table, how many of them have health > 0)"""
        vt = g.p.modules()["hitmandlc.dlc"] + g.HERO_VTABLE
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        n = alive = 0
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.u32(int(p)) == vt:
                    n += 1; alive += struct.unpack("<i", g.p.read(int(p) + 0x3024, 4))[0] > 0
            except OSError: pass
        return n, alive
    def probe(tag):
        s0 = sus(); g._hero = 0
        h = np.array(g.hero_pos())
        cs = sorted((t for t in g.characters()), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        cs = [t for t in cs if np.linalg.norm(np.array(g.char_pos(t)) - h) > 30][:6]
        for t in cs:
            c = np.array(g.char_pos(t))
            tc.move(g, g.hero(), tuple(float(x) for x in c + np.array([100.0, 5.0, 0]))); tc.run(g, 1.5)
            tc.move(g, g.hero(), tuple(float(x) for x in c + np.array([4000.0, 5.0, 0]))); tc.run(g, 0.5)   # out of sight: the next one sends again
        d = sus() - s0
        judged = int(d[1] + d[2] + d[3])
        print("%s: %d characters visited; sight hook calls %d, judged as 47's %d (held %d, no grounds %d, full %d)"
              % (tag, len(cs), d[0], judged, d[1], d[2], d[3]))
        return int(d[0]), judged
    checks = {}; manual = [0]
    try:
        SA.to_level(g, SA.ROW[LEVEL], laptop)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 10.0)
        print("player objects (all, alive) before: %s" % (players(),))
        calls, judged = probe("before the save")
        checks["before: sights judged (staging)"] = calls > 0 and judged > 0
        g._hero = 0
        g.press("f5"); tc.run(g, 2.0)
        print("after F5: sv_dbg %#x state %#x err %d" % (call("c47menu_sv_dbg"), call("c47menu_sv_state"), call("c47menu_sv_err")))
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        done = SA.wait_load(g, call, loads0, LEVEL, laptop, manual)
        print("load done: %s" % done)
        checks["the load finished"] = bool(done)
        tc.run(g, 5.0); g._hero = 0
        print("player objects (all, alive) after the load: %s (more than one = the old copy's 47 lingers)" % (players(),))
        calls, judged = probe("after the load")
        checks["after: sights judged as 47's"] = calls > 0 and judged > 0
        checks["game alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-36s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 4 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
