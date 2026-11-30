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
Other C1_4 sequences with MustFinish = 1 (not changed): FreeConcubine (Lei Ling), C1_4_ConcubineExit, PoisonZun,
Put_Poison_In_Food, C1_4_Boat (mission exit).
"""
LIST_PATH = ["CutScenes/C1_HongKong/C1_4_FreeCIA.zip"]
LIST_NAME = "CutSequenceList"

def _flags(o):
    """Index of the MustFinish entry: the ZLIST_CutSequenceList members follow the ZLIST's GeomList (type 9) and its
    end marker (type 6): FullScreen, MustFinish, CreateParentGroups, end marker. (c47spk's member-name lookup
    doesn't line up for this class, so go by position and check the shape.)"""
    E = o.dbl.entries
    k = [i for i, e in enumerate(E) if e[0] == 9][0]
    assert E[k + 1][0] == 6 and E[k + 5][0] == 6 and all(E[k + j][0] == 3 for j in (2, 3, 4)), "CutSequenceList layout"
    return k + 3

def apply(lv):
    """Set MustFinish = 0 on C1_4's free-the-agent cut sequence. Returns True if changed."""
    hits = [o for o in lv.objects if o.classname == "ZLIST" and o.name == LIST_NAME and o.path == LIST_PATH]
    assert len(hits) == 1, "C1_4_FreeCIA CutSequenceList not found"
    o = hits[0]; i = _flags(o)
    if o.dbl.entries[i][2] == 0: return False
    o.dbl.entries[i][2] = 0; lv.dirty.add(o)
    return True

def must_finish(lv):
    o = [o for o in lv.objects if o.classname == "ZLIST" and o.name == LIST_NAME and o.path == LIST_PATH][0]
    return o.dbl.entries[_flags(o)][2]
