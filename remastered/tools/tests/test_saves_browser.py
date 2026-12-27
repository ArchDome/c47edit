"""Automated headless test: the main menu's save browser (owner 12-23: "click on a mission and you can see all of the
saves you've ever made for that mission, grouped ... like the date where you did that mission"; "make it so that these
loads are properly saved permanently and can be used for debugging"; tasks/notes/saves-menu.md).

Game 1 (real route to C1_2, Easy, past the limo window) = playthrough 1: 47 +3 m x, health 90, F5 (save A).
Game 2 (a new start of C1_2) = playthrough 2: +1.5 m x, health 70, F5 (B); back at the start, health 50, F5 (C);
then one more F5 (D) and D deleted on the F6 screen (Left = Delete, Enter twice).
Checks on the files:
  - two playthroughs (c47menu_sm_saves: the run id of each game; different);
  - a sidecar .json beside every save: valid JSON, save.kind "quicksave", save.mission "C1_2", save.playthrough =
    that game's run, "state" = the F12 snapshot JSON (the plugin runs with PlaytestDebug=1, a private copy);
  - F12 in game 2 (c47menu_pt_snap) took the newest save (C) along into Feedback (<snapshot>_save.sav .bmp .json);
  - the deleted D is not gone but in the archive folder (.sav, .bmp, .json), its slot file gone.
Save B is then packaged as a scenario (tools/make_scenario.py: C47Saves/Scenarios/b_scenario.*, a question).
Game 3 boots to the main menu, opens "Load game" (a click on our button):
  - level 0: 2 rows (C1_2, Scenarios);  Enter on C1_2 -> level 1 (playthroughs): 2 rows;
  - Down + Enter -> level 2: the older playthrough's saves: 1 row (A);  Esc -> level 1 (2 rows);  Esc -> level 0;
  - Down + Enter -> the scenarios: 1 row;  Enter loads it (copied into a free slot of C1_2): 47 within 50 cm of B's
    spot, health 70; 2 s later the scene is recorded in loads\\<save>_<time>.json (the playtest snapshot JSON).
Muted, hidden desktop, no real mouse. RUN_ALONE (menus, saves folder). Exit 0 = PASS.
"""
import glob, json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_saves_main_menu_load as mm
import make_scenario

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "Browser", "0")]       # saves.rs: one flat list, no tree -> red at level 0
# a private copy of the plugin with playtest mode on (PlaytestDebug=1: F12 snapshots, the sidecars' "state")
PLUG = os.path.join(TOOLS, "test-results", "saves_browser_plugin")
ASI = os.path.join(PLUG, "c47menu.asi")
FEED = os.path.join(headless.GAME, "Feedback")

def sm_saves(g, call):
    buf = g.remote.alloc(b"\0" * 4)
    n = call("c47menu_sm_saves", buf)
    return n, struct.unpack("<I", g.p.read(buf, 4))[0]

def mission_game(states, delete_extra=False):
    """A game in C1_2: for each (offset, health) move 47, set health, F5. -> ([47's spots], run id, checks) or None."""
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    out = None
    try:
        tc.to_mission(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 3.0); tc.wait_limo(g)
        h = g.hero(); p0 = np.array(g.hero_pos())
        spots, ok = [], True
        def f5():
            n0 = call("c47menu_sv_dbg") & 0xff
            g.press("f5")
            for _ in range(20):
                tc.run(g, 0.25)
                if (call("c47menu_sv_dbg") & 0xff) > n0: break
            return (call("c47menu_sv_dbg") & 0xff) == n0 + 1
        for off, hp in states:
            tc.move(g, h, p0 + np.array([off, 10.0, 0.0])); g.p.write(h + 0x3024, struct.pack("<i", hp)); tc.run(g, 1.5)
            spots.append(np.array(g.hero_pos()))
            ok &= f5()
        n, run = sm_saves(g, call)
        print("  saved %d; sidecars %d, archived %d, playthrough %d" % (len(states), n & 0xffff, n >> 16, run))
        dele = None
        if delete_extra:
            call("c47menu_pt_snap"); tc.run(g, 2.0)              # F12 (as the key): the newest save (C) goes along
            snap = call("c47menu_sm_snap_saves")
            print("  F12: snapshots with a save %d" % snap)
            ok &= snap == 1
            ok &= f5()                                           # D
            g.press("f6"); tc.run(g, 1.5)
            g.press("arrowdown"); tc.run(g, 0.3)                 # row 1 = the newest save (D)
            g.press("arrowleft"); tc.run(g, 0.3)                 # Left: Load -> Delete
            g.press("enter"); tc.run(g, 0.5); g.press("enter"); tc.run(g, 1.0)
            g.press("esc"); tc.run(g, 1.0)
            n2, _ = sm_saves(g, call)
            dele = n2 >> 16
            print("  D deleted on the F6 screen: archived files %d" % dele)
        out = (spots, run, ok, dele)
    except (OSError, RuntimeError, TimeoutError):
        import traceback; traceback.print_exc()
    finally:
        try: g.close()
        except Exception: pass
    return out

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\n")
    feed0 = set(glob.glob(os.path.join(FEED, "*")))
    checks = {}
    g1 = mission_game([(300.0, 90)])
    g2 = mission_game([(150.0, 70), (0.0, 50)], delete_extra=True)
    checks["games 1 and 2 ran, every F5 saved"] = bool(g1 and g2 and g1[2] and g2[2])
    if not checks["games 1 and 2 ran, every F5 saved"]:
        return finish(checks)
    A = g1[0][0]; run1, run2 = g1[1], g2[1]
    checks["two playthroughs"] = run1 != 0 and run2 != 0 and run1 != run2
    # ---- the files: sidecars, the archive
    savs = sorted(glob.glob(os.path.join(ts.SAVES, "**", "m*_[0-9][0-9].sav"), recursive=True))
    good = 0
    for f in savs:
        try:
            j = json.load(open(f[:-3] + "json", encoding="utf-8", errors="replace"))
            sv = j["save"]
            print("  %s: %s %s %s playthrough %s state %s" % (os.path.basename(f), sv.get("kind"), sv.get("mission"),
                  sv.get("difficulty"), sv.get("playthrough"), "null" if j.get("state") is None else "yes"))
            good += (sv.get("kind") == "quicksave" and sv.get("mission") == "C1_2" and sv.get("playthrough") in (run1, run2)
                     and isinstance(j.get("state"), dict) and "hero" in j["state"])      # playtest mode: the snapshot JSON
        except (OSError, ValueError, KeyError) as e:
            print("  %s: sidecar bad (%s)" % (os.path.basename(f), e))
    checks["3 saves left, each with its sidecar .json"] = len(savs) == 3 and good == 3
    arch = glob.glob(os.path.join(ts.SAVES, "**", "archive", "*"), recursive=True)
    print("  archive:", sorted(os.path.basename(a) for a in arch))
    snaps = [f for f in glob.glob(os.path.join(FEED, "*_save.*")) if f not in feed0]
    c_sav = [f for f in savs if f.endswith("_03.sav")]
    print("  F12 took along:", sorted(os.path.basename(f) for f in snaps))
    checks["F12: the newest save (C) in Feedback (.sav .bmp .json)"] = (len(snaps) == 3 and bool(c_sav) and
        any(f.endswith("_save.sav") and os.path.getsize(f) == os.path.getsize(c_sav[0]) for f in snaps))
    for f in set(glob.glob(os.path.join(FEED, "*"))) - feed0:
        try: os.remove(f)
        except OSError: pass
    checks["the deleted save kept in archive\\ (.sav .bmp .json)"] = (g2[3] == 3 and
        sorted(os.path.splitext(a)[1] for a in arch) == [".bmp", ".json", ".sav"])
    # ---- save B as a scenario (the tool the owner's scenarios are made with)
    b_sav = [f for f in savs if f.endswith("_02.sav")]
    if b_sav:
        argv0 = sys.argv
        sys.argv = ["make_scenario.py", b_sav[0], "b_scenario", "Is 47 back at B with 70 health?", os.path.dirname(ts.SAVES)]
        try: make_scenario.main()
        except SystemExit: pass
        sys.argv = argv0
    checks["scenario packaged"] = os.path.isfile(os.path.join(ts.SAVES, "Scenarios", "b_scenario.sav"))
    B = g2[0][0]
    # ---- game 3: the browser
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    def st():
        v = call("c47menu_sv_state")
        return {"up": v & 1, "rows": (v >> 16) & 0xff, "level": (v >> 24) & 3, "all": (v >> 27) & 1}
    try:
        mm.to_main_menu(g)
        buf = g.remote.alloc(b"\0" * 16)
        call("c47menu_sm_state", buf)
        btn, opens, hooked, win0 = struct.unpack("<4I", g.p.read(buf, 16))
        ours = [b for b in mm.intro_buttons(g, g.p.u32(btn + 0x44)) if b[0] == mm.SM_ID] if btn else []
        if ours:
            _, x, y, hx, hy, sh = ours[0]
            g.menu_click(*g.menu_px(x + hx, y + hy)); g.advance(1.0)
        s0 = st(); print("level 0:", s0)
        g.shot(os.path.join(TOOLS, "test-results", "saves_browser_missions.png"))
        checks["level 0: C1_2 + Scenarios"] = s0["up"] == 1 and s0["all"] == 1 and s0["level"] == 0 and s0["rows"] == 2
        if not checks["level 0: C1_2 + Scenarios"]:
            checks["the scenario loaded (B's spot, health 70)"] = False
            raise StopIteration
        g.press("enter"); tc.run(g, 0.5); s1 = st(); print("level 1:", s1)
        g.shot(os.path.join(TOOLS, "test-results", "saves_browser_playthroughs.png"))
        checks["level 1: two playthrough rows"] = s1["level"] == 1 and s1["rows"] == 2
        g.press("arrowdown"); tc.run(g, 0.3); g.press("enter"); tc.run(g, 0.5); s2 = st(); print("level 2:", s2)
        g.shot(os.path.join(TOOLS, "test-results", "saves_browser_saves.png"))
        checks["level 2: the older playthrough's one save"] = s2["level"] == 2 and s2["rows"] == 1
        g.press("esc"); tc.run(g, 0.5); s3 = st(); print("after Esc:", s3)
        checks["Esc: back one level, the screen still up"] = s3["up"] == 1 and s3["level"] == 1 and s3["rows"] == 2
        g.press("esc"); tc.run(g, 0.5); s4 = st(); print("Esc again:", s4)
        checks["Esc again: the missions"] = s4["up"] == 1 and s4["level"] == 0 and s4["rows"] == 2
        g.press("arrowdown"); tc.run(g, 0.3); g.press("enter"); tc.run(g, 0.5); s5 = st(); print("Scenarios:", s5)
        g.shot(os.path.join(TOOLS, "test-results", "saves_browser_scenarios.png"))
        checks["Scenarios: one row"] = s5["level"] == 1 and s5["rows"] == 1
        before = set(glob.glob(os.path.join(ts.SAVES, "**", "m*_[0-9][0-9].sav"), recursive=True))
        g.take_log(); g.press("enter"); tc.run(g, 0.5)
        ok = al.wait_load(g, call, 0, "C1_2", True, [0])
        tc.run(g, 1.0); g._hero = 0
        p = np.array(g.hero_pos()); hv = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        d = float(np.linalg.norm(p - B))
        new = set(glob.glob(os.path.join(ts.SAVES, "**", "m*_[0-9][0-9].sav"), recursive=True)) - before
        print("after the scenario load: done %s, 47 %.0f cm from B's spot, health %d (B: 70); copied to %s"
              % (ok, d, hv, [os.path.basename(f) for f in new]))
        checks["the scenario loaded (B's spot, health 70)"] = ok and d < 50 and hv == 70 and len(new) == 1
        tc.run(g, 3.0)                                           # the load's scene record, 2 s after the load
        recs = glob.glob(os.path.join(ts.SAVES, "**", "loads", "*.json"), recursive=True)
        rj = {}
        try: rj = json.load(open(recs[0], encoding="utf-8", errors="replace")) if recs else {}
        except (OSError, ValueError): pass
        print("load records: %d (export %d) %s" % (len(recs), call("c47menu_sm_records"), [os.path.basename(f) for f in recs]))
        checks["a load record (loads\\*.json: the scene 2 s after)"] = (len(recs) == 1 and call("c47menu_sm_records") == 1
            and isinstance(rj.get("state"), dict) and "characters_within_30m" in rj["state"])
        checks["game alive at the end"] = g.alive()
    except StopIteration: pass
    except (OSError, RuntimeError, TimeoutError):
        import traceback; traceback.print_exc(); checks["game 3 ran"] = False
    finally:
        try: g.close()
        except Exception: pass
    return finish(checks)

def finish(checks):
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-56s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
