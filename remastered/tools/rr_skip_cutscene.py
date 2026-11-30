"""Remastered and Restored: C1_4 - Esc skips the free-the-CIA-agent cut sequence (switch `skip_smith_cutscene`).

The engine already has a skip for in-level cut sequences (HitmanDlc, Engine/EventsBase CutSequence.cpp, found
2026-11-29 with the Ghidra export):
  - CCutSequenceList init (0xfe10fd0) reads the list's ZLIST_CutSequenceList members in order: FullScreen -> +0x5d,
    MustFinish -> +0x5e, CreateParentGroups -> +0xc.
  - On start, a FullScreen sequence enables the action "DropCutSequence" (action manager [sysinterface+0x37b1]
    vfunc 0x4c(name, 1); disabled again at the end, 0xfe12d10). Its default key is VK_ESCAPE (action table entry
    at 0xfef3e40: {"DropCutSequence", 2, "VK_ESCAPE"}, action map "CutSequenceActionMap").
  - The per-frame update (0xfe13820) ends the sequence when its time reaches the end frame, OR when MustFinish
    (+0x5e) is 0 and DropCutSequence is pressed (vfunc 0x24) - the same end call (vfunc 0x26c) and the same
    clean-up next frame (0xfe13680: restores the proxied objects, sends CutSequence_End to whoever started it).
So the skip is just a level property: most of the game's cut sequences ship with MustFinish = 0 (C1_1 heli arrival,
C1_3 toilet climbs, C2_2 nuke, C3_1 dentist, C5 ...), C1_4's C1_4_FreeCIA.zip/CutSequenceList ships with 1.
This sets it to 0. The CIA agent's script waits for CutSequence_End either way, so it carries on exactly as after a
full viewing (bFree, "received safe location", Leaving). Test: tests/test_skip_smith_cutscene.py.
Lei Ling's two sequences: LEI below (switch skip_lei_cutscenes). Still MustFinish = 1: PoisonZun, Put_Poison_In_Food,
C1_4_Boat (mission exit).
"""
LIST_PATH = ["CutScenes/C1_HongKong/C1_4_FreeCIA.zip"]
LIST_NAME = "CutSequenceList"
SMITH = [(LIST_NAME, LIST_PATH)]
# Lei Ling (switch skip_lei_cutscenes): the ladder / roof sequence (her rCutSeqRoof, state CutSeq_Ladder) and the
# goodbye (rCSGoodBye_List, PlayCutSeq_GoodBye) - both MustFinish = 1 in the shipped level
LEI = [("CutSequenceList", ["CutScenes/C1_HongKong/FreeConcubine.zip", "Cuts"]),
       ("CutSequenceList", ["CutScenes/C1_HongKong/C1_4_ConcubineExit.zip"])]
LISTS = SMITH + LEI

def _flags(o):
    """Index of the MustFinish entry: the ZLIST_CutSequenceList members follow the ZLIST's GeomList (type 9) and its
    end marker (type 6): FullScreen, MustFinish, CreateParentGroups, end marker. (c47spk's member-name lookup
    doesn't line up for this class, so go by position and check the shape.)"""
    E = o.dbl.entries
    k = [i for i, e in enumerate(E) if e[0] == 9][0]
    assert E[k + 1][0] == 6 and E[k + 5][0] == 6 and all(E[k + j][0] == 3 for j in (2, 3, 4)), "CutSequenceList layout"
    return k + 3

def _find(lv, name, path):
    hits = [o for o in lv.objects if o.classname == "ZLIST" and o.name == name and o.path == path]
    assert len(hits) == 1, "%s/%s not found" % ("/".join(path), name)
    return hits[0]

def apply(lv, lists=SMITH):
    """Set MustFinish = 0 on the given cut sequence lists (default: the free-the-agent one). Returns how many changed."""
    n = 0
    for name, path in lists:
        o = _find(lv, name, path); i = _flags(o)
        if o.dbl.entries[i][2] != 0:
            o.dbl.entries[i][2] = 0; lv.dirty.add(o); n += 1
    return n

def must_finish(lv, name=LIST_NAME, path=LIST_PATH):
    o = _find(lv, name, path)
    return o.dbl.entries[_flags(o)][2]

# ---------------------------------------------------------------- Lei Ling (switch skip_lei_cutscenes)
# The ladder sequence carries 47 and Lei from the brothel roof down the backyard fire stairs (full viewing: ~14.9 s,
# 47 ends at about (4181, 14, 3956)). Dropping it leaves both wherever the animation had them - e.g. 3 s in: up on the
# roof at (3170, 1249, 4246), where Lei's RunToRefLocationWait(rPosSafeBackyard) has no path and returns at once
# (`scratch/lei_cutseq_probe.py ladder --esc 3 --mustfinish 0`). So when it ended early her script puts them on the
# sequence's own ground marks (C1_4_Rescue_Concubine/Pos_hitman06 and Pos_Concubine04, 1-2 m from where a full viewing
# leaves them): 47 with TrackLinkObj.MoveHitman (as C1_3's police chief does after his throw-out sequence), Lei with
# SetAbsolutePosition. Two new script parameters on her character carry the refs (ZGEOMREF, appended to her script
# DBL: declaration string + value entry before the end marker). The goodbye sequence ends with both on the ground
# 15 cm from the full-viewing spot: nothing to fix there.
LEI_CHAR = ["Characters", "Concubine"]
LEI_MEMBER = "Scripts/C1_HongKong/C1_4_Lei.sdl"
LEI_MARKS = [("rRRLadderEndHm", "Pos_hitman06"), ("rRRLadderEndLei", "Pos_Concubine04")]
MARK_PATH = ["<clip>", "CutScenes/C1_HongKong/FreeConcubine.zip", "C1_4_Rescue_Concubine"]
LADDER_FULL = 13.5          # seconds: a sequence that ended sooner was skipped (full viewing ~14.9 s)

def add_lei_refs(lv):
    """Append the two ZGEOMREF parameters to Lei's script DBL. Returns True if changed."""
    import c47spk as S
    ch = [o for o in lv.objects if o.path == LEI_CHAR and o.classname == "ZTRACKLNKOBJ"]
    assert len(ch) == 1, "Lei's character"
    sd = [e for e in ch[0].dbl.entries if e[0] == S.T_SCRIPT and len(e[2].entries) > 2][0][2]
    decl = sd.entries[1][2]
    if LEI_MARKS[0][0] in decl: return False
    assert sd.entries[-1][0] == 6 and "Lei.sdl" in sd.entries[0][2]
    for name, obj in LEI_MARKS:
        hits = [o for o in lv.objects if o.name == obj and o.path[-1] == MARK_PATH[-1] and MARK_PATH[1] in o.path]
        assert len(hits) == 1, obj
        sd.entries[1][2] += "ZGEOMREF %s;" % name
        sd.entries.insert(len(sd.entries) - 1, [8, 0, hits[0].id])
    lv.dirty.add(ch[0])
    return True

LEI_IMPORT_OLD = "\t\tREF rCutSeqRoof;"
LEI_IMPORT_NEW = "\t\tREF rRRLadderEndHm;\t\t// R&R: ground marks for a skipped ladder sequence (rr_skip_cutscene.py)\n\t\tREF rRRLadderEndLei;\n\t\tREF rCutSeqRoof;"
LEI_STATE_OLD = "\tstate CutSeq_Ladder()\n\t{\n"
LEI_STATE_NEW = "\tstate CutSeq_Ladder()\n\t{\n\t\tfloat fRRCS = System.GetTime();\n"
LEI_END_OLD = """		TrackLinkObj.sendcommand( rCutSeqRoof, "CutSequence_Start" );
		waitForEvent( CutSequence_End );
"""
LEI_END_NEW = """		TrackLinkObj.sendcommand( rCutSeqRoof, "CutSequence_Start" );
		waitForEvent( CutSequence_End );
		// R&R: skipped with Esc (MustFinish 0): the sequence normally ends with 47 and Lei at the bottom of the fire
		// stairs - put them there instead of wherever the animation had them (rr_skip_cutscene.py)
		if (System.GetTime() - fRRCS < %.1f) {
			System.print("RRLEI ladder skipped");
			TrackLinkObj.MoveHitman(rRRLadderEndHm);
			TrackLinkObj.SetAbsolutePosition(rRRLadderEndLei);
		}
""" % LADDER_FULL

def patch_lei_text(t):
    assert "rRRLadderEndHm" not in t, "C1_4_Lei.sdl already patched"
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    for old, new in ((LEI_IMPORT_OLD, LEI_IMPORT_NEW), (LEI_STATE_OLD, LEI_STATE_NEW), (LEI_END_OLD, LEI_END_NEW)):
        assert t.count(old) == 1, ("C1_4_Lei.sdl not as expected", old[:40])
        t = t.replace(old, new)
    return t.replace("\n", nl)

def patch_lei(read):
    return {LEI_MEMBER: patch_lei_text(read(LEI_MEMBER).decode("latin-1")).encode("latin-1")}
