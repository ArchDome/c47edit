"""Automated headless test: C5_1 SWAT ID checks by disguise (Q57 part B, switch swat_id_checks, tools/rr_swat_ids.py).

C5_1 test copy of the test install's level (god 1, c47menu default ini: spotting.rs writes scene int RR_Blend). After
the arrival 47 is dressed (hero vfunc 0x504, test_suspicion_disguise.dress) and stands at TriggerSwat on the 2nd floor,
which starts the SWAT raid; the squads come out ~15 s later and sweep. 47 is visible to them throughout. The SWAT
scripts print RRSWAT idwant / idgo / idcheck asked / iddone <rank> <result> (0 pass, 1 gun, 2 walked, 3 kovacs, 4 lost).
Cases (one game each; run_all runs them as separate rows):
  orderly    Sanitarium, stands still        -> a check runs and passes (iddone 0), no squad turns on him
  gun        Sanitarium + a Beretta (test TeamCtrl: Item.CreateItem + SetOwner; giveall is not seen by Item.GetRef) -> iddone 1, 47 becomes the target ("RRT spot")
  walk       Sanitarium, 2.5 m step after "asked" -> iddone 2, target
  kovacs     Scientist_Assistant             -> a check passes (Kovacs is checked half as often: waits longer)
  kovacs_found  Scientist_Assistant, scene int RR_KovacsFound set at the start (test shortcut for "a SWAT man saw
             Kovacs's body"; the body sighting itself is RRBodySeen, not exercised here) -> iddone 3, target
  patient    Madman, alone                   -> a check runs (kind 3)
  killed     Sanitarium, the checking man dies right after "asked" -> TeamCtrl hears RRIdDone 4 ("RRT iddone recv"), so the
             squad is free to check again (before 12-24 bRRIdBusy stayed set for good); 47 is not the target
             "RRT busy at death" = TeamCtrl's bRRIdBusy when it hears of the death (must be 0). `--nostop`: the same scripts,
             RRIdStop without its message to TeamCtrl (as before 12-24) = expected FAIL of `killed`.
`--stock`: the clean install's SWAT scripts (no checks: a disguised 47 is ignored) = expected FAIL.
"""
import os, re, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
from test_suspicion import place
from test_suspicion_disguise import dress, outfit
from test_c5_swat_search import world_spots, d2, P0, CLEAN, member
import numpy as np

RUN_ALONE = True
STOCK = "--stock" in sys.argv
NOSTOP = "--nostop" in sys.argv
MUTATE = [("const", "STOCK", True)]
CASES = {"orderly": "Sanitarium", "gun": "Sanitarium", "walk": "Sanitarium", "kovacs": "Scientist_Assistant",
         "kovacs_found": "Scientist_Assistant", "patient": "Madman", "killed": "Sanitarium"}
RUN_ALL_SPLIT = [["orderly"], ["gun"], ["walk"], ["kovacs"], ["kovacs_found"], ["patient"], ["killed"]]
GUN = "GunSilverballer" if "--silverballer" in sys.argv else "GunBeretta92"      # --silverballer: a build with new_silverballers on
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")

def build(p, found=False, gun=False, killed=False):
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    z = zipfile.ZipFile(src); sw = {}
    if STOCK:
        zc = zipfile.ZipFile(CLEAN)
        for b in ("swatbase.sdl", "swatmember.sdl", "teamctrl.sdl"):
            sw[member(z, b)] = zc.read(member(zc, b))
    n = member(z, "teamctrl.sdl"); t = (sw.get(n) or z.read(n)).decode("latin-1")
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    a = "\t\t\tSpotTarget: {\n\t\t\t\tiTgtVisible[ev.iMemberRank] = 1;\n"
    assert t.count(a) == 1, "TeamCtrl SpotTarget"
    t = t.replace(a, a + '\t\t\t\tif (ev.iIsTarget) { System.print("RRT spot " # ev.iMemberRank); }\n')
    a = "\t\t\tRRIdDone: {\n"                    # what TeamCtrl hears of the check's end
    if not STOCK:
        assert t.count(a) == 1, "TeamCtrl RRIdDone"
        t = t.replace(a, a + '\t\t\t\tSystem.print("RRT iddone recv " # ev.iMemberRank # " " # ev.iResult);\n')
        a = "\t\t\tDied: {\n"                    # RRIdStop's message is sent before the Died one
        assert t.count(a) == 1, "TeamCtrl Died"
        t = t.replace(a, a + '\t\t\t\tif (bRRIdBusy) { System.print("RRT busy at death 1"); }\n'
                             '\t\t\t\tif (!bRRIdBusy) { System.print("RRT busy at death 0"); }\n')
    if NOSTOP:
        b = member(z, "swatbase.sdl"); bt = z.read(b).decode("latin-1")
        a = 'GeomObj.SendScriptCommand_ii(iRefTeamCtrl, "RRIdDone", iTeamRank, 4);'
        i = bt.index("function RRIdStop()"); j = bt.index(a, i)
        assert j - i < 300, "SwatBase RRIdStop"
        sw[b] = (bt[:j] + bt[j + len(a):]).encode("latin-1")
    if killed:   # the engine's head-shot message to the asking man (kill() from outside left his script running on, 12-24:
        # no OnDead, "iddone 0" from a dead man)
        b = member(z, "swatbase.sdl"); bt = (sw.get(b) or z.read(b)).decode("latin-1")
        m = re.findall(r'[ \t]*System\.print\("RRSWAT idcheck asked [^\n]*\n', bt)
        assert len(m) == 1, "SwatBase idcheck asked"
        sw[b] = bt.replace(m[0], m[0] + '\t\t\tif (Com.GetSceneInt("RRT_Kill") == 0) {\r\n\t\t\t\tCom.SetSceneInt("RRT_Kill", 1);\r\n'
                           '\t\t\t\tSystem.print("RRT the asking man dies");\r\n'
                           '\t\t\t\tTrackLinkObj.SendCommand(iRefThis, "Msg_InstantDeath");\r\n\t\t\t}\r\n').encode("latin-1")
    # kovacs_found: test shortcut for "a SWAT man saw Kovacs's body" - each TeamCtrl sets the scene int at start
    a = "\t\tsetStartState(Control);"   # (stock has trailing tabs after it)
    assert t.count(a) == 1, "TeamCtrl ctor"
    if found: t = t.replace(a, '\t\tCom.SetSceneInt("RR_KovacsFound", 1);\n' + a)
    if gun:   # the first TeamCtrl to start gives 47 a Beretta (as test_patdown: what Item.GetRef sees)
        a = "\tstate Control() {\n\t\tcountdown(5.0);\n"
        assert t.count(a) == 1, "TeamCtrl Control"
        t = t.replace(a, a + '\t\tif (Com.GetSceneInt("RRT_Gun") == 0) {\n\t\t\tCom.SetSceneInt("RRT_Gun", 1);\n'
                      '\t\t\tint rRRTi = Item.CreateItem("' + GUN + '");\n\t\t\tItem.SetOwner(iRefHitman, rRRTi);\n'
                      '\t\t\tSystem.print("RRT gun given " # rRRTi);\n\t\t}\n')
    sw[n] = t.replace("\n", nl).encode("latin-1")
    # SwatMember: "RRT vis <rank> <his target> <47>" when a member sees 47 (test only; shows sight + target state)
    n = member(z, "swatmember.sdl"); t = (sw.get(n) or z.read(n)).decode("latin-1")
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    a = "ObjectVisible: {\n"
    assert t.count(a) == 2, "SwatMember ObjectVisible"
    t = t.replace(a, a + '\t\t\t\tif (ev.iRefVisible == iRefHitman) { System.print("RRT vis " # iTeamRank # " " # iRefTarget # " " # iRefHitman); }\n')
    sw[n] = t.replace("\n", nl).encode("latin-1")
    testcopy.make(src, p, drop=("",), scripts=sw)

def run(case):
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    found = case == "kovacs_found"; gun = case == "gun"; killed = case == "killed"
    path, rel = headless.cached_level("C5_Sanitarium", lambda p: build(p, found, gun, killed), key=("c5_swat_ids", 7, STOCK, NOSTOP, found, gun and GUN, killed),
                                      depends=[src, CLEAN, __file__])
    res = {}; logs = []
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], text=True, lock=True, plugins=[ASI], timeout=150)
        try:
            g.capture_log()
            def name(t): return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            def log():
                new = [l.strip() for l in g.take_log()]
                for l in new:
                    if ("RRSWAT" in l and " tgt " not in l and " search " not in l) or ("RRT " in l and "RRT vis" not in l) \
                            or "RRSAY" in l or ("RRT vis" in l and l not in logs[-200:]) \
                            or ("rror" in l and "Unable to locate" not in l):
                        print("   log:", l[l.find("]") + 1:][:150])
                logs.extend(new); return new
            def swat():
                cs = [c for c in g.characters() if name(c).startswith("Police SWAT")]
                return list(zip(cs, world_spots(g, cs)))
            g.advance(40.0); log()
            want = CASES[case]
            dress(g, want); g.advance(0.5); worn = outfit(g, g.hero())
            print("case %s: dressed %r (wanted %r)" % (case, worn, want))
            res["dressed"] = worn is not None and want.lower() in worn.lower()
            place(g, P0, 0.0); g.advance(1.0)
            t0 = g.time(); asked = None; done = None; idgo = []; k = 0
            limit = 300.0 if case.startswith("kovacs") else 200.0
            while g.time() - t0 < limit:
                g.advance(0.5); new = log()
                for l in new:
                    m = re.search(r"RRSWAT idgo (\d+) kind (\d+)", l)
                    if m: idgo.append(int(m.group(2)))
                    if "RRSWAT idcheck asked" in l and asked is None:
                        asked = g.time()
                        if case == "walk":
                            hp = np.array(g.hero_pos()); place(g, (hp[0] + 250, hp[1] + 10, hp[2]), None)
                        if case == "killed": g.advance(6.0); log(); done = -1      # (he dies in his own script, see build)
                    m = re.search(r"RRSWAT iddone (\d+) (\d+)", l)
                    if m and done is None: done = int(m.group(2))
                if done is not None and done != 4: break
                k += 1
                if asked is None and k % 6 == 0:     # walk (2 m steps) toward the nearest SWAT man on his floor, as a
                    hp = np.array(g.hero_pos())       # player would: they only check him within 15 m
                    near = sorted((d2(p, hp), tuple(p)) for c, p in swat() if abs(p[1] - hp[1]) < 250)
                    if k % 20 == 0: print("   %.0f s: nearest SWAT man %s cm" % (g.time() - t0, round(near[0][0]) if near else None))
                    if not near and k % 20 == 0:      # none on his floor: next to the nearest one anywhere (5 m off)
                        anyf = sorted((d2(p, hp), tuple(p)) for c, p in swat())
                        print("   no SWAT on his floor; nearest anywhere %s" % (round(anyf[0][0]) if anyf else None))
                        if anyf:
                            q = np.array(anyf[0][1]); v = (hp - q); v[1] = 0; v = v / max(np.linalg.norm(v), 1.0)
                            place(g, (q[0] + 500 * v[0], q[1] + 10, q[2] + 500 * v[2]), None)
                    if near and near[0][0] > 600:
                        q = np.array(near[0][1]); v = (q - hp) / max(near[0][0], 1.0)
                        place(g, (hp[0] + 200 * v[0], hp[1] + 10, hp[2] + 200 * v[2]), None)
                if done == 4: done = None
            g.advance(4.0); log()
            spotted = any("RRT spot" in l for l in logs)
            print("check kinds asked: %s; asked at %s; result %s; 47 became the target: %s" % (idgo, asked, done, spotted))
            expect = {"orderly": 0, "gun": 1, "walk": 2, "kovacs": 0, "kovacs_found": 3, "patient": None, "killed": None}[case]
            res["a SWAT man stops 47 for an ID check"] = asked is not None
            if case == "patient":
                res["the check is a patient's (kind 3)"] = 3 in idgo
            elif case == "killed":
                res["he died"] = any("RRT busy at death" in l for l in logs)
                res["TeamCtrl hears that the check is over"] = any(re.search(r"RRT iddone recv \d+ 4", l) for l in logs)
                res["the squad is free again (bRRIdBusy off) when he is dead"] = [l[-1] for l in logs if "RRT busy at death" in l][:1] == ["0"]
                res["47 is not the target"] = not spotted
            else:
                res["result %s" % expect] = done == expect
                res["hostile only when the check fails"] = spotted == (expect != 0)
            errs = [l for l in logs if "rror" in l and "Unable to locate" not in l and "DialogScript.cpp" not in l]
            res["no script errors"] = not errs
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
    return res

if __name__ == "__main__":
    cases = [a for a in sys.argv[1:] if a in CASES] or list(CASES)
    ok = True
    for c in cases:
        res = run(c); print(c, res)
        ok &= bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
