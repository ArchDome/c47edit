"""Automated headless test (a3-save-state; tasks/notes/a3-save-state.md): C4_3's escape plane after a save made between the
two targets. PASS 12-25 (--stock FAIL: plane not shown, 47 not flown out); C4_3 saves need save-while-waiting.

The fault: C4_3MissionControl.sdl (a script on 47's Ground, not kept by the saves) hides the plane's FlyPlane action at the
start and shows it when its count of targets reaches 2 (the drug lord's death, the lab remote). A load gives the count 0,
and neither event comes again, so a save made after the first target can never fly out. LevelControl4_3 keeps lab
(+0x1e0) and drug lord (+0x1e1) - those the saves keep; save_state.rs shows the action when both are set.

Real route into C4_3 (level list -> laptop power), Easy, god mode, the c47menu plugin of this checkout. One game:
  1. The drug lord's death as his OnDead sends it (DrugLordKilled to 47's Ground: the mission script counts 1,
     LevelControl4_3 +0x1e1). F5 = the bad moment. F9.
  2. After the load: +0x1e1 back, +0x1e0 not; the plane not shown yet.
  3. The lab remote as it fires (ItemActivateConfirmed to 47's Ground: the script counts 1 - stock: stuck - destroys the
     remote, starts the lab's explosion, sends LabDestroyed: +0x1e0).
     Expected: the plugin shows the plane's action (c47menu_save_state 0 bits 24..), and 47 at the plane pressing the
     action key flies out: the mission ends in success (Terminatelevel in the log).
Muted, hidden desktop. RUN_ALONE (saves folder). Exit 0 = PASS.
mutate: OFF = save_state.rs off (c47menu_save_state 12) -> the plane stays hidden: red at "plane shown" / "flew out". 47 "invisible 1" too: headless C4_3 kills him at ~70-100 s even in god mode, and his death also
ends in Terminatelevel - the fly-out check needs him alive and prints the log lines that led to the end.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc
import test_saves as ts

RUN_ALONE = True
ASI = tc.ASI
MUTATE = [("const", "OFF", True)]
OFF = "--stock" in sys.argv                  # the fix off (c47menu_save_state 12): the game as on main - expected FAIL
LEVEL = "C4_3"

def wpos(g, t):
    """A geom's world position (vfunc 0x190(&matrix, &pos), game thread; test_saves_all_levels.wpos)."""
    buf = g.remote.alloc(bytes(52 + 16)); P = lambda v: struct.pack("<I", v)
    code = b"\x60\x68" + P(buf + 52) + b"\x68" + P(buf) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    return np.array(struct.unpack("<3f", g.p.read(buf + 52, 12)))

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    checks = {}
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return 0
    def st(): v = call("c47menu_save_state", 3); return dict(lc=v & 1, lab=v >> 1 & 1, lord=v >> 2 & 1, plane=v >> 3 & 1)
    def shows(): return call("c47menu_save_state", 0) >> 24
    def wait_load(what, secs=180):
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); t0 = time.time()
        while time.time() - t0 < secs:
            tc.run(g, 0.5)
            if not g.alive(): return False
            if time.time() - t0 > 3 and ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0:
                print("   %s: load done in %.1f s" % (what, time.time() - t0)); return True
        print("   %s: load NOT done (sv_state %#x, sv_err %#x)" % (what, call("c47menu_sv_state"), call("c47menu_sv_err"))); return False
    def f5():
        f0 = call("c47menu_sv_dbg") & 0xff
        for _ in range(8):
            g.press("f5"); tc.run(g, 1.5)
            if call("c47menu_sv_dbg") & 0xff > f0: return True
            tc.run(g, 3.0)
        return False
    try:
        g.capture_log(); g.menu_start_level(LEVEL); g.menu_click(503, 413); g.advance(10)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0)
        if OFF: call("c47menu_save_state", 12)
        tc.run(g, 2.0)
        s = st(); print("in C4_3:", s)
        checks["C4_3: LevelControl4_3 found, nothing done"] = s["lc"] == 1 and s["lab"] == 0 and s["lord"] == 0
        # 1. the first target, then the bad save
        call("c47menu_save_state", 20); tc.run(g, 2.0); s = st(); print("drug lord dead:", s)
        checks["1: drug lord flag set"] = s["lord"] == 1 and s["lab"] == 0
        tc.run(g, 2.0)
        checks["1: saved"] = f5()
        checks["1: load done"] = wait_load("after the drug lord")
        tc.run(g, 6.0); s = st(); print("after the load:", s, "plane shows", shows())
        checks["2: drug lord flag back, lab not, plane not shown"] = s["lord"] == 1 and s["lab"] == 0 and shows() == 0
        # 3. the lab remote: stock would count 1 of 2 here and never show the plane
        g.take_log(); call("c47menu_save_state", 21); tc.run(g, 8.0)
        s = st(); n = shows(); print("lab blown:", s, "plane shows", n)
        checks["3: lab flag set"] = s["lab"] == 1
        checks["3: plane shown"] = n >= 1 and s["plane"] == 1
        plane = call("c47menu_save_state", 4)
        ended = died = False; seen = []
        def hp():                                       # test_pain_voice.health; -1 = no 47 (the level went away)
            try: g._hero = 0; h = g.hero(); return struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] if h else -1
            except RuntimeError: return -1
        scene = lambda: g.p.cstr(call("c47menu_airport_last"), 64).lower()
        # the mission's end: its Terminatelevel line, or the scenes that follow a won C4_3 (C4_3_Laptop -> C3_1_Pre ->
        # C3_1; 12-26 trial: the line was not seen, the next level came, and the test fell over 47's absence)
        moved_on = lambda: scene().endswith("c4_3_laptop") or "c3_1" in scene()
        if plane:
            p = wpos(g, plane); print("plane at", p.round())
            for dx, dz in ((250, 0), (-250, 0), (0, 250), (0, -250), (150, 150)):
                tc.move(g, g.hero(), (float(p[0] + dx), float(p[1] + 30), float(p[2] + dz))); tc.run(g, 1.0)
                print("   action at the plane (+%d,+%d), 47's health %d" % (dx, dz, hp()))
                g.press("action"); tc.run(g, 4.0)
                for _ in range(20):
                    ls = g.take_log(); seen += ls
                    if any("Hitman died" in l for l in ls) or hp() == 0: died = True
                    if any("erminatelevel" in l for l in ls) or moved_on(): ended = True; break
                    tc.run(g, 1.0)
                if ended or died: break
                if hp() < 0: print("   47 gone after the action, scene %r" % scene()); break
        # Terminatelevel also ends a failed mission (47's death camera): show what led to it
        for l in seen:
            if any(k in l for k in ("Hitman died", "erminatelevel", "Scene", "FlyPlane", "Plane", "Mission")):
                print("   log:", l.strip()[:140])
        print("Terminatelevel" if ended else "the plane did not take 47 out", "- 47 died" if died else "- 47 alive",
              "- last scene %r" % scene())
        checks["3: 47 flew out (mission ends, 47 alive)"] = ended and not died
        checks["game alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc()
        print("stopped early:", e); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-52s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
