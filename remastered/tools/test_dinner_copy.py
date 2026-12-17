"""Test-only: C1_4 copy where Lee Hong and Tzun go to dinner right away, with 47 placed next to the dinner table.

The herb shop owner normally sends GoToDinner after he puts the poison on the counter. Here his start state sends
the same three commands after a few seconds. Writes the TEST install's C1_4.zip (restore from build/release after).

python test_dinner_copy.py [--dx 0] [--dz -250] [--suit NAME] [--clear 3000]
  --dx/--dz  offset of 47 from Lee Hong's chair at the dinner table (game units, 100 = 1 m)
  --suit     Tzun's checks see 47 in this suit (test only), e.g. RedDragon_Test or AsianWaiter_Green
  --clear    guards whose post is within this distance of the table are sent far away (0 = keep them)
  --quips    47's combat one-liners fire whenever allowed (Guard.sdl chances set to 1)
  --soup     adds the chef state RRTestSoup: the soup bowl into 47's right hand, as his poison cut sequence
             ends (the test switches him to it: c47menu_sv_set_state; tests/test_saves_poison_dinner.py); prints RRTEST soup
  --poison   (> 0) Tzun plays the poisoned-soup cut sequence as soon as he sits down (tests/test_poison_cut.py);
             prints RRTEST walk / RRTEST poison
"""
import sys, os, zipfile, shutil, argparse, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "re"))
import c47spk as S, testcopy, pscr, rr_free_speech

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "build", "release", "C1_HongKong", "C1_4.zip")
DST = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "..", "build", "Hitman Codename 47 TEST", "C1_HongKong", "C1_4.zip")
HERB = "Scripts/C1_HongKong/C1_4_HerbShopOwner.sdl"

STATE = """	// TEST ONLY: start the dinner straight away
	state RRTestDinner()
	{
		sleep(3.0);
		GeomObj.SendCommand( refLeeHong, "GoToDinner" );
		GeomObj.SendCommand( refZun, "GoToDinner" );
		GeomObj.SendCommand( refChef, "ServeSoupPosition" );
		SwitchState( StartingPoint );
	}

"""

SOUP = """	// TEST ONLY: the soup in 47's hand
	state RRTestSoup()
	{
		GeomObj.HideObject( refBowl );
		Item.SetOwner( iRefHitman, refSuperBowl );
		Item.AttachRHand( iRefHitman, refSuperBowl );
		System.print("RRTEST soup");
		SwitchState( StartingPoint );
	}

"""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dx", type=float, default=0.0); ap.add_argument("--dz", type=float, default=-250.0)
    ap.add_argument("--suit"); ap.add_argument("--clear", type=float, default=3000.0); ap.add_argument("--out")
    ap.add_argument("--poison", type=float, default=0.0, help="> 0: Tzun starts the poison cut sequence when he sits down")
    ap.add_argument("--soup", action="store_true", help="adds the chef state RRTestSoup (the soup bowl into 47's hand)")
    ap.add_argument("--quips", action="store_true", help="47's combat one-liners always fire (tests/test_hitman_oneliners.py)")
    a = ap.parse_args()
    zi = zipfile.ZipFile(SRC); t = zi.read(HERB).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"
    assert t.count("SetStartState( StartingPoint );") == 1
    t = t.replace("SetStartState( StartingPoint );", "SetStartState( RRTestDinner );")
    i = list(rr_free_speech.MAIN_HANDLER.finditer(t))[-1].start() + 1
    t = t[:i] + STATE.replace("\n", nl) + t[i:]
    scripts = {HERB: t.encode("latin-1")}
    zm = "Scripts/C1_HongKong/C1_4_Zun.sdl"; z = zi.read(zm).decode("latin-1")
    if a.suit:
        line = "string sSuit = TrackLinkObj.GetSuit( iRefHitman );"; assert z.count(line) == 1
        z = z.replace(line, 'string sSuit = "%s";' % a.suit); scripts[zm] = z.encode("latin-1")
    if a.quips:
        # TEST ONLY: 47's one-liners (rr_hitman_oneliners) always fire when allowed (chance 1, no cooldown skip)
        gm = [n for n in zi.namelist() if n.lower().endswith("/guard.sdl")][0]; gt = zi.read(gm).decode("latin-1")
        import rr_hitman_oneliners as Q
        for line in (Q.FIGHT, Q.AFTER):
            assert gt.count(line) == 1, line
            parts = line.split(", "); parts[2] = "1.0"; gt = gt.replace(line, ", ".join(parts))
        scripts[gm] = gt.encode("latin-1")
    if a.poison:
        # TEST ONLY: once seated, Tzun plays the poisoned-soup cut sequence as if 47 had served the soup
        # (markers so a failed run shows how far Tzun got; no sleep before the switch: while he slept, an event
        # from the main handler - CheckInsideEnter -> DinnerCheck, a warning - could switch him away first)
        walk = "TrackLinkObj.SetAbsolutePosition( refPosDinnerZun );"; assert z.count(walk) == 1
        z = z.replace(walk, 'System.print("RRTEST walk"); ' + walk)
        seated = "bAtDinnerTable = true;"; assert z.count(seated) == 1
        z = z.replace(seated, seated + ' System.print("RRTEST poison"); SwitchState( PlayCutSeq_PoisonZun );')
        scripts[zm] = z.encode("latin-1")
    if a.soup:
        # TEST ONLY: what the end of the chef's PlayCutSeq_PoisonFood does (bowl hidden, the soup in 47's hand)
        cm = "Scripts/C1_HongKong/C1_4_Chef.sdl"; c = zi.read(cm).decode("latin-1")
        assert c.count("\tstate StartingPoint()") == 1
        c = c.replace("\tstate StartingPoint()", SOUP.replace("\n", nl) + "\tstate StartingPoint()")
        scripts[cm] = c.encode("latin-1")
    testcopy.make(SRC, DST, drop=["C1_4_HerbShopOwner.sdl"] + (["C1_4_Chef.sdl"] if a.soup else []), scripts=scripts)
    lv = S.Level(DST); W = testcopy.world_positions(lv)
    hong = [o for o in lv.objects if o.path == ["Characters", "TriadLeader"] and o.classname == "ZTRACKLNKOBJ"][0]
    for e in hong.dbl.entries:
        if e[0] == S.T_SCRIPT and len(e[2].entries) > 2:
            sd = e[2]; names = [d.split("=")[0].split()[-1] for d in sd.entries[1][2].split(";") if d.strip()]
            prm = {n: sd.entries[k + 2][2] for k, n in enumerate(names) if k + 2 < len(sd.entries)}
    # Lee Hong's chair: Pos_SitDown_Triadleader lives in the poison cutscene group, which the game places at
    # refPosCutSeq (Box103) rotated -90 degrees (checked against the restaurant's MatPos_Chair objects):
    # world = Box103 + (local z, 0, -local x)
    box = W[lv.byid[prm["refPosCutSeq"]].id][3, :3]
    loc = W[[x for x in lv.objects if x.name == "Pos_SitDown_Triadleader"][0].id][3, :3]
    seat = box + np.array([loc[2], 0.0, -loc[0]])
    if a.clear:
        far = [x for x in lv.objects if x.name == "CutSequence01Objects"][0]; moved = 0
        for o in lv.objects:
            if o.path[:1] != ["Characters"] or o.classname != "ZTRACKLNKOBJ" or o.path[-1] in ("ZunTheBodyguard", "TriadLeader"): continue
            for e in o.dbl.entries:
                if e[0] == S.T_SCRIPT and len(e[2].entries) > 2:
                    sd = e[2]; names = [d.split("=")[0].split()[-1] for d in sd.entries[1][2].split(";") if d.strip()]
                    if "GuardPoint" in names and names.index("GuardPoint") + 2 < len(sd.entries):
                        ge = sd.entries[names.index("GuardPoint") + 2]; g = lv.byid.get(ge[2])
                        if g and np.linalg.norm(W[g.id][3, [0, 2]] - seat[[0, 2]]) < a.clear:
                            ge[2] = far.id; lv.dirty.add(o); moved += 1
        tmp = DST + ".c.zip"; lv.save(tmp); shutil.move(tmp, DST); print("guards sent away:", moved)
    pos = seat + np.array([a.dx, 20.0, a.dz]); testcopy.place_hero(DST, pos)
    print("Lee Hong chair", np.round(seat), "47 at", np.round(pos))

if __name__ == "__main__":
    main()
