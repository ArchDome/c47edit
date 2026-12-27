"""Automated headless test: a save made while guards are turning to 47's steps (feature `footstep_turn`,
c47menu footstep_turn.rs; tasks/notes/footstep-turn.md) loads clean.

C1_4 by the real menu route, sound on, god 1, the test install's c47menu.ini with [Noise] FootstepTurn=1 (TurnSpeedDps=90: a fixed number works too). For a guard who
stands in Lee Hong's lobby and for one on his round there: 47 walks up behind him, he turns, and F5 is pressed when he is about
half way round (saves.rs stores the way he faced before the turn: footstep_turn.rs ft_saved); then F9 through the restart. A guard on one of mansion_patrols' rounds
(HQStairsDown since 12-26) is taken while he is at his post, and must walk his round afterwards and be back at his post a round later. After the load, for each:
  - nobody is held (byte +0x8fe) and the plugin holds nobody
  - the standing guard faces his old way again (within 30 deg, inside SETTLE s), at his post
  - the walking guard is on his round again (over 2 m walked in SETTLE s)
PASS: every check. MUTATE / `--off`: FootstepTurn=0 -> nobody turns -> FAIL.
About 6 minutes (two loads).
"""
import math, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import detection_rig as R
import test_checkpoint as tc
import test_footstep_turn as F
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Noise", "FootstepTurn", "0")]
SETTLE = 30.0
STANDS, WALKS = "RedDragonMemberTriadHQStairsDown", F.WALKS
PLUG = os.path.join(TOOLS, "test-results", "footstep_turn_save_%d" % os.getpid())

def plugin():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(F.ASI, os.path.join(PLUG, "c47menu.asi"))
    ini = open(F.INI or os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    ini = re.sub(r"(?m)^(FootstepTurn|TurnSpeedDps|LookMs|PauseMs)=.*\n", "", ini)
    ini = ini.replace("[Noise]\n", "[Noise]\nFootstepTurn=%d\nTurnSpeedDps=90\nLookMs=2500\nPauseMs=300\n" % (not F.OFF), 1)
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    asi = plugin(); ok = {}
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[asi], sound=True)
    call = lambda name, *a: g.plugin_call(asi, name, a)
    r = F.Rig.__new__(F.Rig); r.g = g; r.asi = asi
    def names(): r.h = g.hero(); r.by = R.chars_by_name(g)
    try:
        al.to_level(g, al.ROW["C1_4"], al.has_laptop("C1_4")); call("c47menu_sv_set_difficulty", 1)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 5.0); r.dbgp = R.sym(g, asi, "c47menu_footturn"); print("dbg", r.dbg())
        for who, name in (("stands", STANDS), ("walks", WALKS)):
            names(); t = r.by[name]
            if who == "stands": r.at_post(t, 10.0)                       # (mansion_patrols: he is there 20 s of every 80)
            rnd = r.on_round(t); r.clear([t], g.char_pos(t))
            for _ in range(1000):
                a = g.char_pos(t); g.step(3); p = g.char_pos(t); mv = math.dist(a, p) > 10 and g.p.read(t + 0x941, 1)[0]
                if who == "stands" and not mv or who == "walks" and mv and -250 < p[0] < 620: break
            home = r.face(t); R.place(g, F.off(p, home + 180, 180), home); g.step(2)
            r.go(["forward"], 70, lambda: r.phase(t) != 0)
            for _ in range(200):
                if r.phase(t) == 0 or abs(F.wrap(r.face(t) - home)) > 80: break
                g.step(1)
            swing = abs(F.wrap(r.face(t) - home)); ok[who + ": turning at the save"] = r.phase(t) == 2 and swing > 60
            print("%s: at %s facing %.0f, %.0f deg round, phase %d, %s" % (who, [round(v) for v in p], home, swing, r.phase(t), R.state(g, t)))
            R.place(g, F.ROAD, None)                                     # (away from everybody: the load must not start a fight)
            clock = (g.time() + r.ofs) % 80; n0 = set(ts.quick_saves()); g.press("f5"); tc.run(g, 1.5)
            print("  at the end of the save: phase %d, %.0f deg round" % (r.phase(t), abs(F.wrap(r.face(t) - home))))
            ok[who + ": saved"] = len(set(ts.quick_saves()) - n0) > 0
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9"); tc.run(g, 0.3)
            ok[who + ": loaded"] = al.wait_load(g, call, loads0, "C1_4", al.has_laptop("C1_4"), [0])
            v = call("c47menu_sv_tofs") & 0x7fffffff; r.ofs = (v - (v >> 30 << 31)) / 1000.0     # what saves.rs adds to the scripts' clock now
            print("  scripts' clock %+.1f s; on the guards' round at the save %.1f, after the load %.1f" % (r.ofs, clock, (g.time() + r.ofs) % 80))
            g._hero = 0; names(); t = r.by[name]; p1 = g.char_pos(t)
            held = [n for n, c in r.by.items() if g.p.read(c + 0x8fe, 1)[0]]
            print("  loaded: at %s facing %.0f, phase %d, held: %s, %s" % ([round(v) for v in p1], r.face(t), r.phase(t), held, R.state(g, t)))
            ok[who + ": nobody held after the load"] = not held and r.phase(t) == 0
            T0 = g.time(); went = 0.0; last = p1; back = None
            while g.time() - T0 < SETTLE:
                g.advance(0.5); q = g.char_pos(t); went += math.dist(q, last); last = q
                e = abs(F.wrap(r.face(t) - home))
                if who == "stands" and e < 30 and R.hdist(q, p) < 60 and back is None: back = g.time() - T0
                if who == "walks" and went > 200: break
            print("  %.1f s later: walked %.0f cm, facing %.0f (%.0f off his old way; right after %s s), %s"
                  % (g.time() - T0, went, r.face(t), abs(F.wrap(r.face(t) - home)), back if back is None else round(back, 1), R.state(g, t)))
            if who == "stands" and rnd:                                  # at his post facing his old way first, then on with his round, and back again
                ok["stands: faces his old way again"] = back is not None and back < 10
                trail = []
                for _ in range(45):                                          # two rounds and a bit: (the guards' clock, cm from his post, facing, under way)
                    g.advance(4.0); trail.append((round((g.time() + r.ofs) % 80), round(R.hdist(g.char_pos(t), p)), round(r.face(t)), g.p.read(t + 0x941, 1)[0]))
                print("  his rounds:", trail)
                there = r.at_post(t, 5.0); e = abs(F.wrap(r.face(t) - home)); q = g.char_pos(t)
                print("  a round later: %s, %.0f cm from his post, %.0f deg off his old way" % (R.state(g, t), R.hdist(q, p), e))
                ok["stands: walked his round"] = went > 200; ok["stands: at his post again"] = there and R.hdist(q, p) < 60 and e < 30
            elif who == "stands": ok["stands: faces his old way again"] = abs(F.wrap(r.face(t) - home)) < 30; ok["stands: at his post"] = R.hdist(last, p) < 60
            else: ok["walks: on his round again"] = went > 200
        ok["alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError, KeyError):
        import traceback; traceback.print_exc(); ok["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(PLUG, ignore_errors=True); shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in ok.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    good = bool(ok) and all(ok.values()); print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)

if __name__ == "__main__":
    main()
