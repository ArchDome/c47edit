"""Automated headless test (a3-save-state; tasks/notes/a3-save-state.md): a load keeps the save's level-start rolls -
C2_1's warehouse (LevelControl2_1 Init: Warehouse = rand % 3 + 1) and C1_4's safe (C1_4_JadeFigure.sdl: SafePosition =
Random() * 4 band, the jade placed in that safe). NOT RUN yet.

The fault: a load restarts the level, which rolls again, and the saves never held the roll (it equals the level's start
value). C2_1: guards and the suitcase in one warehouse, Ivan's men in another. C1_4: the CIA agent told 47 of one safe, the
jade lies in another (the wrong one raises the alarm).
save_state.rs mirrors each roll into "RR_StRoll_<name>" (RR_St*: every save keeps it); on a load C2_1's Init hook puts the saved warehouse back before any
character reads it, and C1_4's jade, when it places itself, is put into the saved safe (its SetRefPosition, once) and
SafePosition follows.

Per level, one game (real route, Easy, god mode, the c47menu plugin of this checkout):
  1. the roll and its mirror (c47menu_save_state 7); F5.
  2. LOADS times F9: after each load the roll is the saved one, the mirror too, and the hook counted it
     (c47menu_save_state 5: C2_1 warehouses kept, C1_4 armed + the jade redirected); C1_4: the jade lies at the saved
     safe's spot object and nothing is still pending.
Muted, hidden desktop. RUN_ALONE (saves folder). Exit 0 = PASS.
mutate: OFF = save_state.rs off (c47menu_save_state 12) -> the level rolls again: red at "roll kept" (by chance green
(1/3)^6 for C2_1 and (1/4)^6 for C1_4 - both levels would have to pass by chance).
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts

RUN_ALONE = True
ASI = tc.ASI
MUTATE = [("const", "OFF", True)]
OFF = "--stock" in sys.argv                  # the fix off (c47menu_save_state 12): the game as on main - expected FAIL
LEVELS = [("C2_1", 0, 3), ("C1_4", 1, 4)]           # (level, index in c47menu_save_state 7, highest roll)
LOADS = 6                                           # stock: one roll in three stays by chance - six loads: (1/3)^6

def one(level, k, top, checks):
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return 0
    def rolls():
        v = call("c47menu_save_state", 7); return (v >> (8 * k)) & 0xff, (v >> (16 + 8 * k)) & 0xff
    def counts():
        v = call("c47menu_save_state", 5)
        return dict(kept=v & 0xff, armed=v >> 8 & 0xff, moved=v >> 16 & 0xff, h21=v >> 24 & 1, h14=v >> 25 & 1, setref=v >> 26 & 1,
                    on=v >> 27 & 1, pend=v >> 28 & 1)
    def wait_load(what, secs=180):
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.press("f9"); t0 = time.time()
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
        # a player's random numbers: lock=True makes the game deterministic, and headless.SEED_PATCH reseeds the engine's
        # generator (ZSysInterface vtable 0xf4, an LCG) every frame from game time - so every build of the level rolled
        # the same (12-25: 3 / 2 in every load and process, fix on or off). The stock game reseeds it every frame from
        # rdtsc (System.dll 0x0ffb17a0 -> vtable 0x128 = 0x0ffb1740): the original bytes back, the frames stay locked.
        rva, old, new = headless.SEED_PATCH; a = g.p.modules()["system.dll"] + rva
        if g.p.read(a, len(new)) == new: g.p.write(a, old)
        print(level, "random seed:", "rdtsc (stock)" if g.p.read(a, len(old)) == old else "NOT restored")
        g.capture_log(); g.menu_start_level(level); g.menu_click(503, 413); g.advance(10)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0)
        if OFF: call("c47menu_save_state", 12)
        c = counts(); print(level, "hooks:", c)
        checks["%s: Init hooked" % level] = c["h21" if level == "C2_1" else "h14"] == 1
        r, m = 0, 0
        for _ in range(20):
            tc.run(g, 1.0); r, m = rolls()
            if 1 <= r <= top and (OFF or m == r): break
        print(level, "roll", r, "mirror", m)
        checks["%s: rolled, mirrored" % level] = 1 <= r <= top and (OFF or m == r)
        checks["%s: saved" % level] = f5()
        kept = True
        for i in range(LOADS):
            c0 = counts()
            if not wait_load("%s load %d" % (level, i + 1)): kept = False; checks["%s: load %d done" % (level, i + 1)] = False; break
            tc.run(g, 4.0)
            r2, m2 = rolls(); c1 = counts()
            print("   roll", r2, "mirror", m2, "counts", c1)
            if r2 != r: kept = False
            if level == "C1_4":
                call("c47menu_save_state", 22); tc.run(g, 1.0); j = call("c47menu_save_state", 8)
                print("   jade nearest spot", j & 0xff, "at %d cm" % (j >> 8))
                if j & 0xff != r: kept = False
            if not OFF:
                if m2 != r: kept = False
                if level == "C2_1" and c1["kept"] <= c0["kept"]: kept = False
                if level == "C1_4" and (c1["armed"] <= c0["armed"] or c1["moved"] <= c0["moved"] or not c1["setref"]
                                        or c1["on"] or c1["pend"]): kept = False
        checks["%s: roll kept over %d loads" % (level, LOADS)] = kept
        checks["%s: game alive" % level] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc()
        print("stopped early:", e); checks["%s: ran to the end" % level] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)

def main():
    checks = {}
    for level, k, top in LEVELS: one(level, k, top, checks)
    for k, v in checks.items(): print("  %-52s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
