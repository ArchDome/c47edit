"""Automated headless test: one save system (owner 2026-12-01) - F5 = the quicksave slot, respawn = load the newest
save, and "+ New save" never overwrites another difficulty's file (c47menu saves.rs; Antigravity review).

Real route into C1_2, no sound.
  1. Normal: F6 -> "+ New save" (slot 01). Easy: F6 -> "+ New save" -> must be slot 02 (the Normal one stays).
     Back to Normal.
  2. F5 = quicksave: a new C47Saves\\m<level>_NN.sav written (Q51; slot 99 before 12-23), it counts against Normal's 5 (3 used now).
  3. 47 is moved 6 m and killed (a fatal hit, test_death_wait's kill): the failed end is held, the death screen
     offers a respawn. Enter -> the newest save (the quicksave) loads through the full restore, 47 alive at the
     quicksave's spot; respawns: 1, from the quicksave's slot; saves used still 3.
  4. Professional: killed again -> no respawn started, the game-over laptop comes by itself (Q50; it waited for Enter).
`--stock`: without the plugin (expected to FAIL).
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
from test_death_wait import kill

RUN_ALONE = True      # real menu route + wall-clock plugin logic
ASI = tc.ASI
MUTATE = [("feature_off", "saves"), ("ini", "c47menu", "Saves", "RespawnsNormal", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def files(suffix):
    return [f for f in glob.glob(os.path.join(ts.SAVES, "*.sav")) if f.endswith(suffix)]

def wait_hold(g, call, secs=40):
    end = time.time() + secs
    while time.time() < end:
        if (call("c47menu_death") >> 8) & 1: return True
        tc.run(g, 0.5)
    return False

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}
    try:
        tc.to_mission(g)
        tc.wait_limo(g)                                      # C1_2's limo window: F5/F6 saves are refused until the passengers left the car
        # 1. a new save on another difficulty takes a free slot
        call("c47menu_sv_set_difficulty", 1); tc.run(g, 3.0)
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        call("c47menu_sv_set_difficulty", 0)
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        call("c47menu_sv_set_difficulty", 1)
        print("after Normal + Easy new saves:", sorted(os.path.basename(f) for f in glob.glob(os.path.join(ts.SAVES, "*.sav"))))
        checks["other difficulty kept"] = len(files("_01.sav")) == 1 and len(files("_02.sav")) == 1
        # 2. F5 = quicksave
        h = g.hero(); p0 = np.array(g.hero_pos())
        tc.move(g, h, p0 + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        g.p.write(h + 0x3024, struct.pack("<i", 80)); tc.run(g, 0.5)
        q_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        st = call("c47menu_sv_state")
        qs = ts.quick_saves()                                  # Q51 (12-23): F5 takes a free slot (3 here), no longer slot 99
        q_slot = int(qs[0][-6:-4]) if len(qs) == 1 else -1
        print("F5: quicksave files %s, saves used %d" % ([os.path.basename(f) for f in qs], (st >> 4) & 0xff))
        checks["quicksave written"] = len(qs) == 1 and (st >> 4) & 0xff == 3
        # 3. die -> Enter = respawn at the newest save (the quicksave)
        tc.move(g, h, q_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        kill(g)
        held = wait_hold(g, call)
        r0 = call("c47menu_sv_respawns"); loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        print("dead: held %s, respawns %#x" % (held, r0))
        g.take_log(); g.press("enter")
        seen = []
        for i in range(320):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        print("after Enter: respawns %#x, no-save ends %#x, load error %#x, load phase %d" % (call("c47menu_sv_respawns"), call("c47menu_sv_no_save_ends"), call("c47menu_sv_err"), call("c47menu_sv_state") >> 28))
        print("   scenes after Enter:", [l.rstrip()[-40:] for l in seen][-10:])
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 1.0)
        g._hero = 0
        h2 = g.hero(); hp2 = struct.unpack("<i", g.p.read(h2 + 0x3024, 4))[0]
        d = float(np.linalg.norm(np.array(g.hero_pos()) - q_pos)); r1 = call("c47menu_sv_respawns"); st = call("c47menu_sv_state")
        print("after the respawn: 47 %.0f cm from the quicksave spot, health %d (saved 80); respawns %#x; saves used %d"
              % (d, hp2, r1, (st >> 4) & 0xff))
        checks["respawn loads newest"] = held and d < 50 and hp2 == 80 and r1 & 0xff == 1 and (r1 >> 8) & 1 == 1 and (r1 >> 16) & 0xff == q_slot
        # owner, playtest 009: "after dying and pressing Enter to restart from the last save, 47 came back with FULL
        # health" - the saved health must still be there a while later (a level start / difficulty step can reset it)
        tc.run(g, 10.0); g._hero = 0
        hp3 = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        print("10 s after the respawn: health %d" % hp3)
        checks["saved health kept 10 s after the respawn"] = hp3 == 80
        checks["respawn uses no save"] = (st >> 4) & 0xff == 3 and (r1 >> 24) == 1
        # 4. Professional: no respawn
        call("c47menu_sv_set_difficulty", 2); tc.run(g, 1.0)
        # Q50 (playtest 041): with no respawn the failed end is no longer held for Enter - it goes on to the game-over
        # laptop by itself (test_game_over.py). So: the laptop comes within 40 s with no key, and no respawn was used.
        g.take_log(); kill(g); laptop = False
        for i in range(160):
            tc.run(g, 0.25)
            if any("_Laptop" in l for l in g.take_log()): laptop = True; break
        r2 = call("c47menu_sv_respawns")
        print("Professional: laptop by itself %s, respawns %#x" % (laptop, r2))
        checks["professional none"] = laptop and r2 & 0xff == 1
    except (OSError, RuntimeError) as e:
        import traceback; traceback.print_exc()
        print("the test stopped early:", e)
    finally:
        try:
            ev = [e for e in (getattr(g, "_crash", None) or []) if isinstance(e, dict)]
            if not g.alive(): print("game gone; last debug events:", ev[-4:])
        except Exception as e: print("crash info:", e)
        try: g.close()
        except Exception as e: print("close:", e)
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-22s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 6 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
