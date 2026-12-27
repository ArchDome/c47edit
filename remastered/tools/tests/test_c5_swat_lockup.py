"""Automated headless test: a SWAT squad that hears 47 during its last-known-spot search does not lock up
(review 12-23 of Q57 part A, tools/rr_swat.py LOCKFIX, switch swat_fair_search).

The bug: HeardTarget (rank 0) or ActOnTargetContact during a search (bRRSearch still true) put the point man in
CoordAttack with nobody seeing 47. TeamCtrl's CoordAttack acts only on members that see him, so nothing happened: the
members slept after their one PromptAction, no ResumeMission came, the squad stood still for ever.

C5_1 test copy of the test install's level (god 1). Test-only script lines:
  TeamCtrl SpotTarget: "RRT spot" when a member sees 47 as the target.
  SwatMember, the point man's CheckOutLastTgtSpot (the search) on arrival at the spot: ONCE per level, sends his team
    HeardTarget from rank 0 (47 is invisible and far away: nobody sees him) and prints "RRT heard <point man>".
  TeamCtrl PMCommand 1 (the point man back on his sweep) prints "RRT sweep <point man>".
Flow (as test_c5_swat_search part 2): raid started at TriggerSwat, 47 visible until a squad sees him, +3 s, then
teleported to the ground-floor lobby (= the last known spot), invisible, and 1 s later moved unseen to his start
outside (a squad close by sees him even with "invisible 1"). Expected: a search starts, the injected HeardTarget fires, and
that squad's point man is back on the sweep within 40 s ("RRT sweep" with his ref).
`--nofix`: the same patch with LOCKFIX off (the merged 12-23 version) = expected FAIL (the squad stays stuck).
`--spotted` (review 12-23 of the fix): HeardTarget rank 0, then at once a SpotTarget of 47 from rank 1, so 47 is
seen again before TeamCtrl's Control loop sends the search order CoordAttack queued. Expected: that stale order is
dropped (no "RRSWAT coord order 1/2" within 3 s). Its `--nofix` = rr_swat.SPOTCLEAR off: the order goes out (FAIL).
(The fake sighting slot stays set, so the squad is not expected back on its sweep in this case.)
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy, rr_swat
from test_suspicion import place
from test_c5_swat_search import world_spots, d2, P0, H, CLEAN, member
import numpy as np

RUN_ALONE = True
RUN_ALL_SPLIT = [["--heard"], ["--contact"], ["--stale"], ["--spotted"]]
NOFIX = "--nofix" in sys.argv
CONTACT = "--contact" in sys.argv      # ActOnTargetContact from rank 1 (keeps the spot) instead of HeardTarget rank 0
STALE = "--stale" in sys.argv          # first a non-47 SpotTarget from rank 2 (iNumVisible 1, a sighting slot on a man
                                       # far from 47: no command within 15 m), then ActOnTargetContact rank 1
SPOTTED = "--spotted" in sys.argv      # HeardTarget rank 0, then 47 seen (SpotTarget rank 1) before the queued order
CASE = "spotted" if SPOTTED else "stale" if STALE else "contact" if CONTACT else "heard"
MUTATE = [("const", "NOFIX", True)]
WINDOW = 90.0

# the kneel at the spot; swat_yell puts the point man's call-out between it and the sleep (the clean script has none)
HEARD_RE = re.compile(r'PlayAnimLoop\("Shoot_Pose_kneeling"\);\n\t\t\t(?=sleep\(6\.0\);\n|if \(System\.Random\(\) < [0-9.]+\) \{[^\n]*swat_yell)')
HEARD_TEST = """if (Com.GetSceneInt("RRT_Heard") == 0) {   // TEST: 47 heard during the search (nobody sees him)
				Com.SetSceneInt("RRT_Heard", 1);
				Com.SetSceneInt("RRT_Team", iRefTeamCtrl);
				System.print("RRT heard " # iRefThis);
				%s
			}
			"""
PMCMD_AT = "\t\t\tPMCommand: {\n"
PMCMD_TEST = """				if (ev.iCommand == 1) { System.print("RRT sweep " # iRefMembers[0]); }   // TEST: point man back on the sweep
"""

SPOTTED_AT = "\t\t\tif (iRRCoordCmd) {"
SPOTTED_TEST = """if (Com.GetSceneInt("RRT_Spotted") == 1) {   // TEST: 47 seen while the order waits
				Com.SetSceneInt("RRT_Spotted", 2);
				int rRRT = Com.GetSceneInt("RRT_Team");
				System.print("RRT spotted order " # iRRCoordCmd);
				GeomObj.SendScriptCommand_ii(rRRT, "SpotTarget", 1, 1);
			}
"""

# diagnosis prints (point man states)
DIAG = [("\t\t\tiCommand = 20; // enter rush-to-last-tgt-pos mode\n",
         '\t\t\tSystem.print("RRT cos enter " # iRefThis);\n'),
        ("\t\t\twaitForCondition(iCommandResponse);\n\n\t\t\tPosition pos = TrackLinkObj.GetObjectPos(iRefTarget);\n",
         '\t\t\tSystem.print("RRT cos go " # iRefThis # " corner " # iRefCornerLoc);\n'),
        ("\t\tstate CoordAttack() {\n", '\t\t\tSystem.print("RRT coord " # iRefThis);\n'),
        ("\t\tstate ResumeMission() {\n", '\t\t\tSystem.print("RRT resumemission " # iRefThis);\n')]

def build(p, nofix, case):
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    z = zipfile.ZipFile(src); zc = zipfile.ZipFile(CLEAN); sw = {}; nl = {}
    for b in ("swatbase.sdl", "swatmember.sdl", "teamctrl.sdl"):
        n = member(z, b)
        if nofix:            # the clean scripts with the merged patch minus the fix
            t = zc.read(member(zc, b)).decode("latin-1")
            nl[n] = "\r\n" if "\r\n" in t else "\n"
            if case == "spotted": rr_swat.SPOTCLEAR = False      # the merged lock-up fix without the spot clear
            else: rr_swat.LOCKFIX = False
            try: t = rr_swat.patch_text(b, t.replace("\r\n", "\n"))
            finally: rr_swat.LOCKFIX = True; rr_swat.SPOTCLEAR = True
        else:                # the test install's scripts (as build_mod made them)
            t = z.read(n).decode("latin-1"); nl[n] = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
        sw[n] = t
    n = member(z, "teamctrl.sdl"); t = sw[n]
    a = "\t\t\tSpotTarget: {\n\t\t\t\tiTgtVisible[ev.iMemberRank] = 1;\n"
    assert t.count(a) == 1, "TeamCtrl SpotTarget"
    t = t.replace(a, a + '\t\t\t\tif (ev.iIsTarget) { System.print("RRT spot " # ev.iMemberRank); }\n')
    a = "\t\t\tHeardTarget: {\n"
    assert t.count(a) == 1, "TeamCtrl HeardTarget"
    t = t.replace(a, a + '\t\t\t\tSystem.print("RRT heardtarget " # ev.iMemberRank);\n')
    assert t.count(PMCMD_AT) == 1, "TeamCtrl PMCommand"
    t = t.replace(PMCMD_AT, PMCMD_AT + PMCMD_TEST)
    if case == "spotted":   # 47 seen (SpotTarget of 47 from rank 1) just before the loop sends the queued order
        # (the point man's own code stops after his HeardTarget send - his state was switched inside it - so the
        #  sighting is sent by TeamCtrl's loop to itself, before its order check)
        assert t.count(SPOTTED_AT) == 1, "TeamCtrl coord order loop"
        t = t.replace(SPOTTED_AT, SPOTTED_TEST + SPOTTED_AT)
    sw[n] = t
    n = member(z, "swatmember.sdl"); t = sw[n]
    assert "R&R fair search" in t, "SwatMember not patched (swat_fair_search off in the test install?)"
    assert len(HEARD_RE.findall(t)) == 1, "SwatMember CheckOutLastTgtSpot"
    for a, b in DIAG:
        assert t.count(a) == 1, a
        t = t.replace(a, a + b)
    send = {"heard": 'GeomObj.SendScriptCommand_i(iRefTeamCtrl, "HeardTarget", 0);',
            "contact": 'GeomObj.SendScriptCommand_i(iRefTeamCtrl, "ActOnTargetContact", 1);',
            "stale": 'GeomObj.SendScriptCommand_ii(iRefTeamCtrl, "SpotTarget", 2, 0);\n\t\t\t\t'
                     'GeomObj.SendScriptCommand_i(iRefTeamCtrl, "ActOnTargetContact", 1);',
            "spotted": 'Com.SetSceneInt("RRT_Spotted", 1);\n\t\t\t\t'
                       'GeomObj.SendScriptCommand_i(iRefTeamCtrl, "HeardTarget", 0);'}[case]
    t = HEARD_RE.sub(lambda m: HEARD_TEST % send + m.group(0), t)
    sw[n] = t
    testcopy.make(src, p, drop=("",), scripts={k: v.replace("\n", nl[k]).encode("latin-1") for k, v in sw.items()})

def run():
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    path, rel = headless.cached_level("C5_Sanitarium", lambda p: build(p, NOFIX, CASE),
                                      key=("c5_swat_lockup", 11, NOFIX, CASE),
                                      depends=[src, CLEAN, __file__, rr_swat.__file__])
    res = {}; logs = []
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], text=True, lock=True, plugins=[], timeout=150)
        try:
            g.capture_log()
            def name(t): return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            def log():
                new = [l.strip() for l in g.take_log()]
                for l in new:
                    if ("RRSWAT" in l and " tgt " not in l) or "RRT " in l or ("rror" in l and "Unable to locate" not in l):
                        print("   %6.1f log: %s" % (g.time(), l[l.find("]") + 1:][:150]))
                logs.extend(new); return new
            def swat():
                cs = [c for c in g.characters() if name(c).startswith("Police SWAT")]
                return list(zip(cs, world_spots(g, cs)))
            def seen(s, n0=0): return any(s in l for l in logs[n0:])
            g.advance(40.0); log()
            S = tuple(g.hero_pos())                 # 47's start (after the arrival): away from the SWAT sweep
            g.cmd("invisible 1"); place(g, P0, 0.0); g.advance(1.0)
            spawn = {c: p for c, p in swat()}
            live = False
            for _ in range(90):
                g.advance(1.0); log()
                if any(d2(p, spawn.get(c, p)) > 200 for c, p in swat()): live = True; break
            res["SWAT out on their sweep"] = live
            print("SWAT live after %.0f s" % g.time())
            if not live: return res
            # wait (still invisible) until a SWAT man is within 16 m on 47's floor (as test_c5_swat_search's coin step)
            for _ in range(120):
                g.advance(1.0); log()
                hp = np.array(g.hero_pos())
                if any(d2(p, hp) < 1600 for c, p in swat() if abs(p[1] - hp[1]) < 250): break
            print("a SWAT man within 16 m at %.0f s" % g.time())
            # contact: 47 visible, walked toward the nearest SWAT man until one sees him
            g.cmd("invisible 0"); n0 = len(logs); spot = False
            for i in range(120):
                g.advance(0.5); log()
                if seen("RRT spot", n0): spot = True; break
                if i % 6 == 5:
                    hp = np.array(g.hero_pos()); near = sorted((d2(p, hp), tuple(p)) for c, p in swat() if abs(p[1] - hp[1]) < 250)
                    if near and near[0][0] > 400:
                        q = np.array(near[0][1]); v = (q - hp) / max(near[0][0], 1.0)
                        place(g, (hp[0] + 200 * v[0], hp[1] + 10, hp[2] + 200 * v[2]), None)
            res["a squad saw 47"] = spot
            if not spot: return res
            g.advance(3.0); log()
            # teleported while still visible (the members lose sight of him the normal way: ObjectNotVisible), invisible 1 s later
            # ("invisible 1" first left bHitmanVisible set: their position reads then followed him to the lobby)
            place(g, H, 0.0); g.advance(1.0); log(); g.cmd("invisible 1"); g.advance(1.0); log()
            # The lobby is now the last known spot (TeamCtrl LostTarget reads where he is when the last viewer loses
            # him: after a teleport, the new place). 47 leaves it unseen, back to his start (a squad close by sees him
            # even with "invisible 1"), so the search there finds nobody and must end in the sweep.
            place(g, S, None); g.advance(0.5)
            print("47 hidden (last known spot the lobby, now at his start %s, %.0f cm from it) at %.1f s"
                  % (np.round(S), d2(S, H), g.time()))
            # the search, the injected HeardTarget, then that squad back on its sweep
            t_heard = None; t_res = None; pm = None; n_heard = None
            for _ in range(240):                    # up to 120 s for a search to reach its spot
                g.advance(0.5); new_ = log()
                for l in new_:
                    m = re.search(r"RRT heard (\d+)", l)
                    if m and t_heard is None: t_heard = g.time(); pm = m.group(1); n_heard = len(logs) - len(new_)
                    if pm and re.search(r"RRT sweep %s\b" % pm, l) and t_res is None: t_res = g.time()
                if t_res is not None: break
                if t_heard is not None and g.time() - t_heard > (3.0 if CASE == "spotted" else WINDOW): break
            res["a search started and 47 was heard during it"] = t_heard is not None
            if CASE == "spotted":
                stale = t_heard is not None and any(re.search(r"RRSWAT coord order [12]\b", l) for l in logs[n_heard:])
                spotted = any("RRT spotted order 1" in l for l in logs[n_heard:])
                print("heard + spotted at %s: sighting with the search order queued %s, stale order sent %s"
                      % (t_heard, spotted, stale))
                res["47 seen while a search order was queued"] = spotted
                res["no stale search / sweep order after 47 is seen"] = t_heard is not None and not stale
                errs = [l for l in logs if "rror" in l and "Unable to locate" not in l and "DialogScript.cpp" not in l]
                res["no script errors"] = not errs
                for e in errs[:5]: print("   ERR", e[:160])
                res["alive"] = g.alive()
                return res
            stuck = t_heard is not None and t_res is None
            print("heard at %s, that point man back on the sweep at %s%s" % (t_heard, t_res, "  <- STUCK" if stuck else ""))
            res["the squad is back on its sweep within %.0f s" % WINDOW] = t_res is not None
            errs = [l for l in logs if "rror" in l and "Unable to locate" not in l and "DialogScript.cpp" not in l]
            res["no script errors"] = not errs
            for e in errs[:5]: print("   ERR", e[:160])
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
    return res

if __name__ == "__main__":
    res = run()
    print(res)
    ok = bool(res) and all(res.values()) and len(res) >= 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
