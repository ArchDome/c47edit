"""Automated headless test (a3-save-state; tasks/notes/a3-save-state.md): C4_1's chief after a save made after the idol
cutscene. NOT RUN yet.

The fault: the chief talks only while the scene BOOL CutSequenceHasPlayed is set (C4_1_IndianChief.sdl:45); every Indian
guard clears it at the level start (C4_1_IndianGuard.sdl:26) and the bodyguard sets it at the end of the idol cutscene
(C4_1_IndianBodyguard.sdl:54). The saves kept no bools, so after such a load the chief never talks and the mission (his
second talk once the brother is free: SetMissionStatus 1 + TerminateLevel) cannot end. Also LevelControl4_1 played the
idol cutscene a second time (its +0x1e8 is not saved, the scene int ShowCutSequence is: HitmanDlc 0x0fd00c50).

Real route into C4_1 (level list -> laptop power), Easy, god mode, the c47menu plugin of this checkout. One game:
  1. 47 gets the idol (FigureHoly) and stands by the bodyguard who receives it: a guard sees it, the idol cutscene plays,
     the bodyguard takes the idol, CutSequenceHasPlayed = 1 (c47menu_save_state 2).
  2. An OLD save: the bool mirror off (c47menu_save_state 10), F5, mirror on, F9. Expected: +0x1e8 set by the load (no
     second cutscene), CutSequenceHasPlayed set from lHasidol (c47menu_save_state 1).
  3. A NEW save: F5 (the mirror holds RRB_CutSequenceHasPlayed), F9. Expected: the bool restored from its mirror.
  4. 47 by the chief: the chief talks (objective Idol Secured accomplished - he had not before the save), 47 alive.
     Before that the Colombians are killed and the brother set Running; the mission's end (Terminatelevel) is printed, not
     checked (12-26: the brother did not reach ChiefMeetPoint in 240 s).
Muted, hidden desktop. RUN_ALONE (saves folder). Exit 0 = PASS.
mutate: OFF = save_state.rs off (c47menu_save_state 12) -> the chief stays silent: red at "bool back" / "chief talks".
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import test_saves as ts

RUN_ALONE = True
ASI = tc.ASI
MUTATE = [("const", "OFF", True)]
OFF = "--stock" in sys.argv                  # the fix off (c47menu_save_state 12): the game as on main - expected FAIL
LEVEL = "C4_1"

def level_names():
    """(bodyguard who receives the idol, chief) group names, from the level data (c47lvl, read only)."""
    import c47lvl as L
    z = glob.glob(os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C4_*", "C4_1.zip"))[0]
    lv = L.open_level(z); bg = chief = brother = None
    for o in lv.objects:
        try: d, names = L.script_vars(o)
        except Exception: continue
        sdl = str(d.entries[0][2])
        vals = dict(zip(names, [e[2] for e in d.entries[2:]]))
        if sdl.endswith("C4_1_IndianBodyguard.sdl") and vals.get("ReceivesIdol") == 1: bg = o.path[-1]
        if sdl.endswith("C4_1_IndianChief.sdl"): chief = o.path[-1]
        if sdl.endswith("C4_1_IndianBrother.sdl"): brother = o.path[-1]
    return bg, chief, brother

def script_state(g, t):
    vm = g.p.u32(t + 0xa43)
    return g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else None

def set_state(g, asi, t, name):
    """c47menu_sv_set_state(t, name) on the game thread (test_saves_alert.set_state)."""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    fn = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_sv_set_state\0")))
    nm = g.remote.alloc(name.encode() + b"\0")
    code = (b"\x68" + struct.pack("<I", nm) + b"\x68" + struct.pack("<I", t) + b"\xb8" + struct.pack("<I", fn)
            + b"\xff\xd0" + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def kill(g, t):
    die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
    code = bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    bg_name, chief_name, brother_name = level_names(); print("bodyguard %r, chief %r" % (bg_name, chief_name))
    checks = {"level data: bodyguard and chief found": bool(bg_name and chief_name)}
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return 0
    def c41():
        v = call("c47menu_save_state", 2)
        return dict(lc=v & 1, played_lc=v >> 1 & 1, flag=v >> 2 & 1, show=v >> 3 & 1, idol=v >> 4 & 1)
    def fixes(): v = call("c47menu_save_state", 1); return v & 0xff, v >> 8 & 0xff
    def restored(): return call("c47menu_save_state", 0) >> 8 & 0xff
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
    def cutscene_log(): return [l for l in g.take_log() if "utsequence" in l.lower() or "cutseq" in l.lower()]
    try:
        g.capture_log(); g.menu_start_level(LEVEL); g.menu_click(503, 413); g.advance(10)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0)
        if OFF: call("c47menu_save_state", 12)
        tc.run(g, 2.0)
        s = c41(); print("in C4_1:", s)
        checks["C4_1: LevelControl4_1 found, no cutscene yet"] = s["lc"] == 1 and s["played_lc"] == 0 and s["flag"] == 0
        # 1. the idol cutscene; the bool mirror off from here to the old save, so that save holds no RRB_ value
        call("c47menu_save_state", 10)
        start = tuple(float(x) for x in g.char_pos(g.hero()))        # 47's start: outside the village
        tc.give(g, "FigureHoly"); tc.run(g, 1.0)
        chars = tc.chars(g); bg = chars.get(bg_name)
        if bg:
            p = g.char_pos(bg); tc.move(g, g.hero(), (float(p[0]) + 150.0, float(p[1]), float(p[2]))); tc.run(g, 1.0)
        t0 = time.time()
        while time.time() - t0 < 20 and not c41()["show"]: tc.run(g, 1.0)
        if not c41()["show"]:
            # headless: no Indian guard's ObjectVisible came with the idol in 47's hands in time - set what his
            # CheckHitmanForIdol sets (ShowCutSequence 1); LevelControl4_1 plays the cutscene from it (HitmanDlc 0x0fd00c50)
            print("   no guard asked for the idol cutscene in 20 s: ShowCutSequence 1 as CheckHitmanForIdol sets it")
            call("c47menu_save_state", 23)
        # LevelControl4_1 looks at ShowCutSequence (HitmanDlc 0x0fd00c50) when 47 comes INTO the village: 12-25 --stock it
        # played once step 4 put 47 by the chief, a fix run with 47 sent there from the bodyguard did not (already
        # inside?). So: out to his start, then to the chief - again every 20 s.
        chief = tc.chars(g).get(chief_name)
        t0 = time.time()
        while time.time() - t0 < 120 and not c41()["flag"]:
            if chief and not c41()["played_lc"]:
                tc.move(g, g.hero(), start); tc.run(g, 2.0)
                p = g.char_pos(chief); tc.move(g, g.hero(), (float(p[0]) + 120.0, float(p[1]), float(p[2])))
            for _ in range(20):
                tc.run(g, 1.0)
                if c41()["flag"]: break
        s = c41(); print("after the idol cutscene:", s)
        checks["1: the idol cutscene played, the bool set"] = s["played_lc"] == 1 and s["flag"] == 1 and s["idol"] == 1
        g.cmd("invisible 1")          # from here on: no one shoots 47 (the guards had to SEE him with the idol for the cutscene)
        tc.run(g, 3.0)
        early = [l for l in g.take_log() if "Idol Secured is now Accomplished" in l]
        checks["1: the chief has not talked before the save"] = not early     # else step 4 proves nothing
        # 2. an old save (no mirrors: off since step 1), the bad moment
        checks["2: saved (old)"] = f5()
        call("c47menu_save_state", 11)
        f0 = fixes()
        checks["2: load done"] = wait_load("old save")
        tc.run(g, 3.0); cutscene_log(); tc.run(g, 8.0)
        s = c41(); f1 = fixes(); again = cutscene_log(); print("after the old save's load:", s, "fixes", f0, "->", f1, "cutscene lines", again[:3])
        checks["2: no second idol cutscene (+0x1e8 set by the load)"] = s["played_lc"] == 1 and f1[0] > f0[0]
        checks["2: the bool back (from lHasidol)"] = s["flag"] == 1 and f1[1] > f0[1]
        # 3. a new save
        tc.run(g, 3.0)                                          # the mirror writes RRB_CutSequenceHasPlayed
        checks["3: saved (new)"] = f5()
        r0 = restored()
        checks["3: load done"] = wait_load("new save")
        tc.run(g, 4.0); s = c41(); print("after the new save's load:", s, "bools restored", r0, "->", restored())
        checks["3: the bool restored from its mirror"] = s["flag"] == 1 and restored() > r0 and s["played_lc"] == 1
        # 4. the end: the brother freed, the chief talks twice
        chars = tc.chars(g); n = 0
        for nm, t in chars.items():
            if ("olumbian" in nm or "olombian" in nm) and not g.p.read(t + 0x76e, 1)[0]: kill(g, t); n += 1
        print("Colombians killed:", n)
        # the brother leaves Captured only when attacked / a shot lands by him (C4_1_IndianBrother.sdl ActionOnAttacked ->
        # Cowering -> LookAround -> Running -> BrotherIsFree to the chief); the Die native fires none. LookAround asks every
        # actor in range (500) whether it is Colombian and cowers again if one answers (any living Colombian on the map):
        # Running now, the step after the question (this step tests the chief after the loads, not the brother)
        bro = tc.chars(g).get(brother_name) if brother_name else None
        if bro:
            st0 = script_state(g, bro) or ""
            full = (st0.rsplit(".", 1)[0] + ".Running") if "." in st0 else "C4_1_IndianBrother.Running"
            set_state(g, ASI, bro, full); tc.run(g, 1.0)
            print("brother %r: %s -> %s" % (brother_name, st0, script_state(g, bro)))
            tc.run(g, 20.0); print("   after 20 s: %s" % script_state(g, bro))
        # Terminatelevel also ends a failed mission (47's death): 47 must be alive at the end; the lines are printed
        # The check is the chief's talk after the loads (its end: objective Idol Secured accomplished): the fault was a
        # chief who never talks once a load lost CutSequenceHasPlayed. The mission's end also needs the brother at
        # ChiefMeetPoint (12-26 runs: set to Running he did not get there in 240 s) - printed, not checked.
        g.take_log(); ended = died = False; t0 = time.time(); seen = []; talked_at = None
        chief = tc.chars(g).get(chief_name)
        while time.time() - t0 < 240 and g.alive() and not (talked_at and time.time() - talked_at > 60):
            if chief:
                p = g.char_pos(chief); tc.move(g, g.hero(), (float(p[0]) + 120.0, float(p[1]), float(p[2])))
            tc.run(g, 2.0); ls = g.take_log(); seen += ls
            if any("Hitman died" in l for l in ls): died = True
            if talked_at is None and any("Idol Secured is now Accomplished" in l for l in ls): talked_at = time.time()
            if any("erminatelevel" in l for l in ls): ended = True; break
        for l in seen:
            if any(k in l for k in ("Hitman died", "erminatelevel", "Scene", "Mission", "bjective")): print("   log:", l.strip()[:140])
        print("the chief talked" if talked_at else "the chief did not talk", "/", "Terminatelevel" if ended else "no end",
              "- 47 died" if died else "- 47 alive")
        checks["4: the chief talks after the loads (Idol Secured, 47 alive)"] = talked_at is not None and not died
        checks["game alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc()
        print("stopped early:", e); checks["ran to the end"] = False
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
