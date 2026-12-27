"""Automated headless test (Q45 + Q46, C1_3 bot 12-22): a kill objective and the body survive a save / load.

C1_3 by the real route (level list row 3), Easy, god mode (the alerted guards must not end 47 before the F9), muted:
  1. 10 s in, the Red Dragon member (`rRedDragonMember`, object RedDragonMember) is killed through the REAL hit path
     (c47menu_badass_test 2: the engine's ProjectileHit with hit info, as 47's gun gives it) - so being.sdl's Dead
     state runs and the level's ActorDeadRef (HitmanDlc 0x0fcf9470) completes RedDragonMemberKilled and counts the
     LevelControl's +0x24f down (its ExitBox needs 0 for the mission's success).
  2. 6 s later (the body at rest): objectives, the LevelControl counter and the body's world spot are read; F5.
  3. F9 (through the restart; test_saves_all_levels.wait_load), 3 s, read again; and again 15 s later.
Checks: the kill completed the objective (the test's own premise), F5 saved, the load finished, after the load
RedDragonMemberKilled is Accomplished (at once and 15 s later), every objective as saved, the LevelControl counter
+0x24f as saved, the body within 40 cm of its saved height (Q46: it came back 1.4 m up in the air) by its world matrix
and by its group position (what the bot read), and the body still within 40 cm after 15 s.
MUTATE: [Saves] MissionState=0 -> red at the objective / counter checks (the body check is Q46's own: see notes).
`--level-only`: stop after the kill (premise check). `--from-sav DIR/NAME`: research, load another save (Q46).   exit 0 = pass
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import objectives_probe
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as ta
import test_saves_alert as tal

MUTATE = [("ini", "c47menu", "Saves", "MissionState", "0")]
RUN_ALONE = False                   # one level, no timing measured: needs one game slot
ASI = tc.ASI
LEVEL = "C1_3"
TARGET = "RedDragonMember"
OBJ = "RedDragonMemberKilled"
COUNTER = 0x24f                    # C1_3 LevelControl: kills / hide still to do (from 3; ExitBox needs 0)
HEAD_CM = (172, 168, 176, 164, 180, 150, 120)
BODY_CM = 40.0
WAIT_AT = (2200.0, 19.0, 5330.0)       # the bot's waiting spot on the street
NEAR_CM = 1800.0

def objectives(g):
    objs, _, _ = objectives_probe.read_tables(g)
    return {n: s.lower().replace(" ", "") == "accomplished" for n, s in (objs or [])}

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    laptop = ta.has_laptop(LEVEL)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    res = {}; manual = [0]
    u32 = lambda a: struct.unpack("<I", g.p.read(a, 4))[0]
    def counter():
        lc = call("c47menu_sv_ms", 5)
        return (u32(lc + COUNTER), hex(lc)) if lc else (None, "no LevelControl")
    def grp(t):
        """The body's group position (+8 of [t+0x44], parent-local): what the C1_3 bot read (play-c13 walklib cpos) when
        it saw the body 1.4 m up; the world matrix (wpos) may stay where the ragdoll began."""
        try: return np.array(g.char_pos(t), dtype=float).round() if t else None
        except Exception: return None
    def target():
        try: ts_ = ta.named(g, TARGET)
        except RuntimeError: return 0                  # no 47 (no level): the load failed
        return ts_[0] if ts_ else 0
    try:
        ta.to_level(g, ta.ROW[LEVEL], laptop)
        call("c47menu_sv_set_difficulty", 0)
        sc = [l.rstrip().lower() for l in g.take_log() if "push scene" in l.lower()]
        res["the right level"] = any(l.endswith("\\" + LEVEL.lower()) for l in sc)
        if not res["the right level"]: raise RuntimeError("not %s; scenes pushed: %s" % (LEVEL, [l[-30:] for l in sc[-3:]]))
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            print("  a menu is still up %d s in: Esc" % (i * 5)); g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 10.0)
        if "--from-sav" in sys.argv: return from_sav(g, call, laptop, manual, grp, target)
        o0 = objectives(g); c0 = counter()
        print("start: objectives %s; counter %s; LevelControl lookup %s" % (o0, c0, [hex(call("c47menu_sv_ms", k)) for k in (5, 8, 9, 10)]))
        t = target()
        if not t: raise RuntimeError("no %s" % TARGET)
        wref = call("c47menu_disarm_gunref", t)
        wt = np.array(ta.wpos(g, t), dtype=float)
        print("  %s at %s (world %s), state %s, gun ref %#x; 47 at %s" % (TARGET, np.round(g.char_pos(t)), wt, tal.state(g, t), wref, np.round(g.hero_pos())))
        # He waits off the map (WaitForSignal) until his meeting; the C1_3 bot (play-c13, 12-22) waited for him on the
        # street at (2200, 14, 5330) and shot him there ~8 m off, ~100 s in. A teleport next to him while he waits put
        # 47 where no floor is (run 3: y -1097).
        tc.move(g, g.hero(), WAIT_AT); tc.run(g, 1.0)
        print("  47 put at %s (asked %s)" % (np.round(g.hero_pos()), WAIT_AT))
        t_end = time.time() + 300; last = None
        while time.time() < t_end:
            st = tal.state(g, t); d = np.linalg.norm(np.array(ta.wpos(g, t)) - np.array(g.hero_pos()))
            if st != last: print("  %s: %s, %.0f cm from 47" % (TARGET, st, d)); last = st
            if st and "WaitForSignal" not in st and d < NEAR_CM: break
            tc.run(g, 2.0)
        print("  %s %s, %.0f cm from 47, at %s" % (TARGET, tal.state(g, t), np.linalg.norm(np.array(ta.wpos(g, t)) - np.array(g.hero_pos())), ta.wpos(g, t)))
        for i, cm in enumerate(HEAD_CM * 2):
            call("c47menu_badass_test", 1, 0, 0, 0); tc.run(g, 0.1)
            r = call("c47menu_badass_test", 2, t, wref, cm); tc.run(g, 0.6)
            print("  hit %d at %d cm: handler %#x, dead %s, state %s" % (i + 1, cm, r, ta.dead(g, t), tal.state(g, t)))
            if ta.dead(g, t): break
        res["the target killed by the hit path"] = bool(ta.dead(g, t))
        if not res["the target killed by the hit path"]: return report(res)
        p0 = np.array(g.hero_pos())                     # 47 walks a little off the teleport spot (a save of a teleport spot can drop him on the load)
        for key in ("back", "left", "forward", "right"):
            g.hold(key, 1.0); g.step(2)
            if np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]) > 40: break
        tc.run(g, 6.0)
        o1 = objectives(g); c1 = counter(); w1 = np.array(ta.wpos(g, t)); gp1 = grp(t)
        print("after the kill: objectives %s; counter %s; body at %s (group %s)" % (o1, c1, w1, gp1))
        res["the kill completed %s (premise)" % OBJ] = o1.get(OBJ) is True
        if "--level-only" in sys.argv: return report(res)
        sv_files = lambda: ts.quick_saves()
        mt0 = max([os.path.getmtime(p) for p in sv_files()] or [0])
        for i in range(30):
            g.press("f5"); tc.run(g, 1.5)
            if max([os.path.getmtime(p) for p in sv_files()] or [0]) > mt0: break
            if i % 5 == 0: print("  F5 refused (message %d): again" % (call("c47menu_sv_msg") & 0xff))
            tc.run(g, 0.5)
        res["F5 saved"] = max([os.path.getmtime(p) for p in sv_files()] or [0]) > mt0
        o_s = objectives(g); c_s = counter(); w_s = np.array(ta.wpos(g, t)); g_s = grp(t)
        print("at the save: objectives %s; counter %s; body at %s (group %s); captured objectives %d, LevelControl fields %d" % (
            o_s, c_s, w_s, g_s, call("c47menu_sv_ms", 3), call("c47menu_sv_ms", 4)))
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        res["load done"] = ta.wait_load(g, call, loads0, LEVEL, laptop, manual)
        if not res["load done"]: return report(res)
        tc.run(g, 3.0); g._hero = 0
        t2 = target()
        o2 = objectives(g); c2 = counter(); w2 = np.array(ta.wpos(g, t2)) if t2 else None; g2 = grp(t2)
        print("after the load: objectives %s; counter %s; body %s at %s (group %s, dead %s); sv_ms %s; rg_dbg %#x" % (
            o2, c2, hex(t2), w2, g2, ta.dead(g, t2) if t2 else None, [call("c47menu_sv_ms", k) for k in range(8)], call("c47menu_rg_dbg")))
        tc.run(g, 15.0)
        o3 = objectives(g); c3 = counter(); w3 = np.array(ta.wpos(g, t2)) if t2 else None; g3 = grp(t2)
        print("15 s later: objectives %s; counter %s; body at %s (group %s)" % (o3, c3, w3, g3))
        res["after the load %s done" % OBJ] = o2.get(OBJ) is True
        res["15 s later %s still done" % OBJ] = o3.get(OBJ) is True
        res["every objective as saved"] = o3 == o_s
        res["LevelControl counter +0x%x as saved (%s)" % (COUNTER, c_s[0])] = c_s[0] is not None and c3[0] == c_s[0]
        res["the body at its saved height (Q46)"] = (w2 is not None and abs(w2[1] - w_s[1]) <= BODY_CM
                                                     and g2 is not None and g_s is not None and abs(g2[1] - g_s[1]) <= BODY_CM)
        res["the body still there 15 s later"] = (w3 is not None and np.linalg.norm(w3 - w_s) <= BODY_CM
                                                  and g3 is not None and np.linalg.norm(g3 - g_s) <= BODY_CM)
    finally:
        try: g.close()
        except Exception: pass
    return report(res)

def from_sav(g, call, laptop, manual, grp, target):
    """Research (Q46): load a save made elsewhere (`--from-sav DIR/NAME`: NAME.sav / NAME.bmp, e.g. the C1_3 bot's
    red.sav) through the quicksave slot, then follow the target's body: group position, world matrix, ragdoll counters."""
    src = sys.argv[sys.argv.index("--from-sav") + 1]
    sv_files = lambda: ts.quick_saves("*")
    for i in range(10):
        g.press("f5"); tc.run(g, 1.5)
        if sv_files(): break
    for f in sv_files():
        e = os.path.splitext(f)[1]
        if os.path.exists(src + e): shutil.copy2(src + e, f); print("  %s -> %s" % (src + e, f))
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.take_log(); g.press("f9")
    ok = ta.wait_load(g, call, loads0, LEVEL, laptop, manual)
    print("  load done %s" % ok)
    if not ok: return 1
    g._hero = 0; t0 = time.time()
    for k in range(10):
        t = target()
        print("  +%4.1f s: body %s group %s world %s dead %s; objectives %s; rg_dbg %#x ck_laid %#x" % (time.time() - t0, hex(t), grp(t),
              ta.wpos(g, t) if t else None, ta.dead(g, t) if t else None, objectives(g), call("c47menu_rg_dbg"), call("c47menu_ck_laid")))
        tc.run(g, 0.5 if k < 4 else 3.0)
    return 0

def report(res):
    print()
    for k, v in res.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
