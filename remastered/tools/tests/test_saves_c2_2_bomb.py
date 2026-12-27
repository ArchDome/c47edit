"""Automated headless test (a3-bomb-save; tasks/notes/a3-bomb-save.md): C2_2's bomb survives F5 / F9, and a save from before
the fix stays finishable.

The fault: Boris dead, the bomb ticking, F5, F9 -> the load is a fresh level; the bomb came back unarmed, its Disarm action
hidden, no countdown, and Boris' OnDead (the only script that arms it after his death) does not run again. LevelControl2_2
ends the mission in success only with Boris killed + nuke disarmed + ship secured (HitmanDlc 0x0fcfb880), so the mission
could only be aborted. bomb_save.rs mirrors the bomb into scene values the saves keep and arms it again after a load.

Real route into C2_2 (level list -> laptop Start), Easy, god mode, the c47menu plugin of this checkout. One game:
  1. An OLD save: the mirror off (c47menu_bomb_save 10, what a build before the fix writes), Boris killed (the Die native;
     if his OnDead did not arm the bomb within 2 s, the plugin sends what it sends: ArmBomb2 + BorisKilled), the bomb
     ticks. F5: the save holds no RR_BombState. Mirror on again, F9.
     Expected: after the load the bomb is armed again on its own fresh clock (old-save rule, >= 225 s left), the
     "Nuke disarmed" objective shown (LevelControl +0x214), Boris still killed (+0x215), the clock runs.
  2. A NEW save: 8 s later F5 (RR_BombState 1, RR_BombLeft = the clock), 6 s more, F9.
     Expected: armed again with the saved time (within 8 s below it, never above + 1), restored by the saved clock (not the
     old-save rule), and the time goes on (5 s later it is lower).
  2b. F9 again at once (the same save, a second load in a row - review 12-25: the plugin's per-copy state must not
     carry over when 47 gets the old address): armed again with the saved time, restored once more, a new copy seen.
  4. The bomb goes off (SetTimer 3 + ArmBomb2: c47menu_bomb_save 23); its warnings ran the tick's index (a DLL global
     the game only counts up) to 5. Then a fresh restart (F11 twice; with 47 dead: the saves cleared and the respawn,
     which starts from the mission start). Boris killed again (his OnDead arms the bomb on its 240 s clock):
     the index started at 0 again, and the first warning (180 s) comes - it moves to 1 (review 12-25: it stayed 5).
  3. (in the restarted copy) 47 disarms it (DisarmBomb, what the action sends), the ship is secured (ShipSecured, what
     the last guard's death sends): LevelControl +0x216 / +0x217 set, and its end runs (+0x218 cleared: mission status
     + MSG_TerminateLevel).
Muted, hidden desktop. RUN_ALONE (saves folder). Exit 0 = PASS.
--stock: the fix off for the whole run (c47menu_bomb_save 12: the game as before it) - expected FAIL at "armed again"
(the fault itself: after the load the bomb stays unarmed).
mutate: MUTE_ALL = the mirror off for the whole run -> step 2 restores nothing of its own: red at "restored with the saved
time" (the old-save rule then gives a fresh 240 s).
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts

RUN_ALONE = True
ASI = tc.ASI
MUTATE = [("const", "MUTE_ALL", True)]
MUTE_ALL = False
STOCK = "--stock" in sys.argv
LEVEL = "C2_2"

def bomb(call):
    v = call("c47menu_bomb_save", 0)
    return dict(found=v & 1, armed=v >> 1 & 1, disarmed=v >> 2 & 1, blown=v >> 3 & 1, left=v >> 4 & 0xfff, lc=v >> 16 & 1,
                shown=v >> 17 & 1, killed=v >> 18 & 1, lc_disarmed=v >> 19 & 1, secured=v >> 20 & 1,
                over=v >> 21 & 1)                                  # over = +0x218: 1 while running, 0 once the end ran

def counts(call):
    v = call("c47menu_bomb_save", 1); s = call("c47menu_bomb_save", 2)
    return dict(restored=v & 0xff, old=v >> 8 & 0xff, writes=v >> 16, stored=None if s & 0xff == 0xff else s & 0xff, stored_left=s >> 8)

def f11(g):
    """F11 (QuickRestart: twice restarts; test_quick_restart.f10)."""
    import ctypes
    u = ctypes.windll.user32
    u.PostMessageW(g.hwnd, 0x0100, 0x7a, 1 | (0x57 << 16)); g.step(5)
    u.PostMessageW(g.hwnd, 0x0101, 0x7a, 1 | (0x57 << 16) | (3 << 30)); g.step(1)

def kill(g, t):
    """The Die native on the game thread (test_saves_all_levels.kill)."""
    die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
    code = bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    checks = {}
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return 0
    def wait_load(what, secs=180):
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); t0 = time.time()
        while time.time() - t0 < secs:
            tc.run(g, 0.5)
            if not g.alive(): return False
            if time.time() - t0 > 3 and ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0:
                print("   %s: load done in %.1f s" % (what, time.time() - t0)); return True
        print("   %s: load NOT done in %d s (sv_state %#x, sv_err %#x)" % (what, secs, call("c47menu_sv_state"), call("c47menu_sv_err")))
        return False
    def f5(what):
        f0 = call("c47menu_sv_dbg") & 0xff
        for _ in range(8):
            g.press("f5"); tc.run(g, 1.5)
            if call("c47menu_sv_dbg") & 0xff > f0: return True
            tc.run(g, 3.0)
        print("   %s: F5 refused" % what); return False
    def until(cond, secs):
        t0 = time.time()
        while time.time() - t0 < secs:
            tc.run(g, 0.5); b = bomb(call)
            if cond(b): return b
        return bomb(call)
    try:
        g.capture_log(); g.menu_start_level(LEVEL); g.menu_click(503, 413); g.advance(10)
        for _ in range(6):                                                   # the intro, if one is still up
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0); tc.run(g, 2.0)
        b = bomb(call); print("in C2_2:", b)
        checks["C2_2: LevelControl2_2 and the bomb found"] = b["lc"] == 1 and b["found"] == 1 and b["armed"] == 0
        if STOCK: call("c47menu_bomb_save", 12); print("--stock: the fix is off")
        # 1. the old save
        call("c47menu_bomb_save", 10)
        boris = tc.chars(g).get("Boris")
        checks["Boris found"] = bool(boris)
        if boris: kill(g, boris)
        b = until(lambda b: b["armed"], 2.0)
        if not b["armed"]:
            print("   Boris' OnDead did not arm it: sending what it sends"); call("c47menu_bomb_save", 20)
            b = until(lambda b: b["armed"], 3.0)
        print("Boris dead:", b, counts(call))
        checks["1: the bomb ticks, Boris killed"] = b["armed"] == 1 and b["killed"] == 1
        tc.run(g, 3.0)
        checks["1: saved"] = f5("old save")
        checks["1: the save holds no RR_BombState (mirror off)"] = counts(call)["stored"] is None
        if not MUTE_ALL: call("c47menu_bomb_save", 11)
        checks["1: load done"] = wait_load("old save")
        b = until(lambda b: b["armed"], 35.0); c = counts(call)
        print("after the old save's load:", b, c)
        checks["1: armed again on its own clock (old-save rule)"] = b["armed"] == 1 and c["old"] >= 1 and b["left"] >= 225
        checks["1: objective shown, Boris still killed, not disarmed"] = b["shown"] == 1 and b["killed"] == 1 and b["lc_disarmed"] == 0
        l0 = b["left"]; tc.run(g, 4.0)
        checks["1: the clock runs"] = bomb(call)["left"] < l0
        # 2. the new save
        tc.run(g, 8.0)
        before = counts(call)["stored_left"]          # the mirror's time just before F5: the file can hold no more
        checks["2: saved"] = f5("new save")
        c = counts(call); saved = c["stored_left"]    # ... and ~1.5 s after (f5 waits for the save): no less - 8; print("saved:", c, bomb(call))
        checks["2: the save holds the ticking bomb"] = MUTE_ALL or (c["stored"] == 1 and 0 < saved < 240)
        tc.run(g, 6.0)
        r0 = c["restored"]
        checks["2: load done"] = wait_load("new save")
        b = until(lambda b: b["armed"], 20.0); c = counts(call)
        print("after the new save's load: %s %s (saved %d..%d s)" % (b, c, saved, before))
        checks["2: restored with the saved time"] = b["armed"] == 1 and c["restored"] > r0 and saved - 8 <= b["left"] <= before + 1
        checks["2: objective shown, Boris still killed"] = b["shown"] == 1 and b["killed"] == 1
        l0 = b["left"]; tc.run(g, 5.0); b = bomb(call)
        checks["2: the time goes on"] = b["armed"] == 1 and b["left"] < l0
        # 2b. a second load in a row
        r0 = counts(call)["restored"]; cp0 = call("c47menu_bomb_save", 3) & 0xffff
        checks["2b: second load done"] = wait_load("the same save again")
        b = until(lambda b: b["armed"], 20.0); c = counts(call); cp1 = call("c47menu_bomb_save", 3) & 0xffff
        print("after the second load: %s %s (saved %d..%d s, new copies %d -> %d)" % (b, c, saved, before, cp0, cp1))
        checks["2b: armed again with the saved time"] = b["armed"] == 1 and c["restored"] > r0 and saved - 8 <= b["left"] <= before + 1
        checks["2b: a new copy seen"] = cp1 > cp0
        # 4. the explosion, then a fresh restart
        call("c47menu_bomb_save", 23)
        b = until(lambda b: b["blown"], 15.0); tc.run(g, 3.0)
        wi = call("c47menu_bomb_save", 4); print("blown:", b, "warning index", wi)
        checks["4: the bomb went off, its warnings ran (index 5)"] = b["blown"] == 1 and wi == 5
        g.take_log(); seq0 = call("c47menu_bomb_save", 5)
        alive = False
        try: alive = g.p.u32(g.hero() + 0x3024) not in (0,) and g.p.u32(g.hero() + 0x3024) < 0x80000000
        except Exception: pass
        if alive:
            for _ in range(2): f11(g); g.advance(1.0)
        else:
            shutil.rmtree(ts.SAVES, ignore_errors=True); g.press("enter")
        # the restart pushes the level's scenes again (airport.rs am_level_seq counts them); the log line is only shown
        seen = []; seq1 = seq0
        for _ in range(480):
            g.advance(0.25); time.sleep(0.1); seen += g.take_log(); seq1 = call("c47menu_bomb_save", 5)
            if seq1 > seq0 and any(l.rstrip().endswith(LEVEL + "_Laptop") for l in seen[-3:]): break
        for l in seen:
            if "cene" in l: print("   log:", l.strip()[:120])
        restarted = seq1 > seq0
        print("restart (%s): %s (level scenes %d -> %d)" % ("F11 F11" if alive else "respawn from the mission start",
              "the level pushed again" if restarted else "NO restart", seq0, seq1))
        checks["4: restarted"] = restarted
        g.advance(3); g.menu_click(503, 413); g.advance(10)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0)
        b = bomb(call); print("the restarted copy:", b, "warning index", call("c47menu_bomb_save", 4), "copies %#x" % call("c47menu_bomb_save", 3))
        checks["4: a fresh bomb (not armed, not blown)"] = b["found"] == 1 and b["armed"] == 0 and b["blown"] == 0
        boris = tc.chars(g).get("Boris")
        if boris: kill(g, boris)
        b = until(lambda b: b["armed"], 3.0)
        if not b["armed"]: call("c47menu_bomb_save", 20); b = until(lambda b: b["armed"], 3.0)
        wi0 = call("c47menu_bomb_save", 4); print("Boris dead again:", b, "warning index", wi0)
        checks["4: the warning index starts at 0 again"] = b["armed"] == 1 and wi0 == 0
        b = until(lambda b: b["left"] < 178, 75.0); wi1 = call("c47menu_bomb_save", 4)
        print("past 180 s: left %d, warning index %d" % (b["left"], wi1))
        checks["4: the first warning comes (index 1)"] = b["left"] < 180 and wi1 == 1   # stock: stays 5, no warning
        # 3. disarm + ship secured -> the mission ends in success
        g.take_log(); call("c47menu_bomb_save", 21)
        b = until(lambda b: b["lc_disarmed"], 10.0); print("disarmed:", b)
        checks["3: disarmed (bomb and LevelControl)"] = b["disarmed"] == 1 and b["lc_disarmed"] == 1
        tc.run(g, 8.0)                                                       # the disarm cutscene
        call("c47menu_bomb_save", 22)
        # +0x218 ("running" below) is 1 from the level's start; with Boris killed + disarmed + secured the handler's tail
        # (HitmanDlc 0x0fcfbba5) clears it, sets the mission status (vfunc 0xb0) and sends MSG_TerminateLevel to 47
        # straight (no log line): +0x218 dropping to 0 = the success end ran
        b = until(lambda b: b["secured"] and not b["over"], 15.0); tc.run(g, 2.0)
        ended = b["secured"] == 1 and b["over"] == 0
        print("ship secured:", b, "the end ran (+0x218 cleared)" if ended else "the end did not run")
        checks["3: the mission ends in success (LevelControl's end ran)"] = ended
        checks["game alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc()
        print("stopped early:", e, "- game alive:", g.alive()); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-56s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
