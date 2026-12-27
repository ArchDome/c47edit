"""Automated headless test (save-while-waiting, 12-25): a character WAITING for a scene no longer keeps saves off.

saves.rs scene_busy refuses a save while a character's script state is a dialog / cut sequence (owner decision 12-03).
C4_3's drug lord STARTS in DrugLord.WaitForCutSeq - he sits in his chair until 47 goes inside the mansion
(CheckInsideEnter -> InCutSeq, 5 s sniffing, SniffCoke) - so C4_3 could not be saved at all before that. A state whose
own name starts with "Wait" is a passive wait now (sv_pure.rs busy_state).

Real route into C4_3 (level list -> laptop Start), Easy, god mode + invisible (headless C4_3 kills a standing 47 at
~70-100 s), the c47menu plugin of this checkout. One game:
  1. ~20 s in: the drug lord in WaitForCutSeq, nobody keeps saves off (c47menu_sv_busy_who), F5 saves at once
     ("Quicksaved"), the F6 screen's save saves, the autosave (made due by c47menu_sv_autosave_now) saves ("Autosaved").
  2. F9: the load holds that moment - the drug lord still in WaitForCutSeq, in his chair (within 1 m of where he sat).
  3. 47 is put into the mansion's CheckInside box (from outside it): he leaves the wait as without a load -
     InCutSeq / SniffCoke seen.
--noload: step 2 skipped (the same entry without a load: what step 3 should look like).
--stock-rule: the old rule (only .WaitOnDialog / .WaitForDialog passive) is not switchable in the plugin; the old
behaviour is main's plugin: run this test with C47_ASI pointing at a main build to see step 1 fail.
Muted, hidden desktop. RUN_ALONE (saves folder). Exit 0 = PASS.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta

RUN_ALONE = True
ASI = os.environ.get("C47_ASI", tc.ASI)
MUTATE = [("feature_off", "saves")]
NOLOAD = "--noload" in sys.argv
LEVEL = "C4_3"
MSG_QUICK, MSG_AUTO, MSG_NOT_NOW = 12, 10, 15
BOX = (49092.6, 402.8, -21470.1)          # Characters/OutsideDrugLordOffice: CheckInsideEnter -> the drug lord (C4_3.zip)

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
    buf = g.remote.alloc(b"\0" * 128)
    def who():
        t = call("c47menu_sv_busy_who", buf)
        return g.p.read(buf, 128).split(b"\0")[0].decode("latin-1") if t else "nobody"
    saves = lambda: call("c47menu_sv_dbg") & 0xff
    def saved_by(what, act, want_msg):
        s0, b0 = saves(), call("c47menu_sv_blocked")
        act(); tc.run(g, 1.5)
        msg = call("c47menu_sv_msg") & 0xff
        ok = saves() > s0
        print("  %s: saves %d -> %d, message %d, refused %d, busy: %s" % (what, s0, saves(), msg, call("c47menu_sv_blocked") - b0, who()))
        return ok and (want_msg is None or msg == want_msg)
    def wait_load(secs=180):
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.press("f9"); t0 = time.time()
        while time.time() - t0 < secs:
            tc.run(g, 0.5)
            if not g.alive(): return False
            if time.time() - t0 > 3 and ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0:
                print("  load done in %.1f s" % (time.time() - t0)); return True
        print("  load NOT done (sv_state %#x, sv_err %#x)" % (call("c47menu_sv_state"), call("c47menu_sv_err"))); return False
    def drug_lord():
        cs = tc.chars(g)
        return next((v for k, v in cs.items() if k.lower().replace("_", "") == "druglord"), 0)
    try:
        g.capture_log(); g.menu_start_level(LEVEL); g.menu_click(503, 413); g.advance(10)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 8.0)                                                   # ~20 s into the mission
        dl = drug_lord()
        st0 = ta.state(g, dl) if dl else ""
        p0 = wpos(g, dl) if dl else None
        print("1: drug lord %#x in %s at %s; busy: %s" % (dl, st0, None if p0 is None else p0.round(), who()))
        checks["1: drug lord waits (WaitForCutSeq)"] = st0.endswith("WaitForCutSeq")
        checks["1: nobody keeps saves off"] = who() == "nobody"
        checks["1: F5 saves at ~20 s"] = saved_by("F5", lambda: g.press("f5"), MSG_QUICK)
        def f6():
            g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        checks["1: the F6 screen saves"] = saved_by("F6 screen", f6, None)
        checks["1: autosave saves"] = saved_by("autosave", lambda: call("c47menu_sv_autosave_now"), MSG_AUTO)
        if not NOLOAD:
            checks["2: load done"] = wait_load()
            tc.run(g, 6.0)
            dl = drug_lord()
            st1 = ta.state(g, dl) if dl else ""
            p1 = wpos(g, dl) if dl else None
            d = float(np.linalg.norm(p1 - p0)) if p1 is not None and p0 is not None else 1e9
            print("2: after the load: drug lord %#x in %s, %.0f cm from his seat" % (dl, st1, d))
            checks["2: still waiting in his chair"] = st1.endswith("WaitForCutSeq") and d < 100
        # 3: 47 walks into the mansion's CheckInside box (Characters/OutsideDrugLordOffice, world position from the level;
        # the box sends CheckInsideEnter to the drug lord): from 5 m south of it into its centre (an entry needs an outside first)
        seen = set(); moved = 0.0
        if dl:
            pd = wpos(g, dl)
            for dz in (-500.0, 0.0):
                tc.move(g, g.hero(), (BOX[0], BOX[1] + 20.0, BOX[2] + dz)); tc.run(g, 1.5)
            for _ in range(20):
                s = ta.state(g, dl); seen.add(s.split(".")[-1])
                moved = max(moved, float(np.linalg.norm(wpos(g, dl) - pd)))
                if "SniffCoke" in s: break
                tc.run(g, 1.0)
        print("3: 47 inside: drug lord states seen %s, moved up to %.0f cm" % (sorted(seen), moved))
        checks["3: he leaves the wait (InCutSeq / SniffCoke)"] = bool(seen & {"InCutSeq", "SniffCoke"})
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
