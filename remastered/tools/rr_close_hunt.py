"""Remastered and Restored: a guard who loses 47 a few metres away closes in around the obstacle (C4_1; needs hunt_ai;
Q32, tasks/notes/sw-jungle.md).

Owner, playtest 041 (snapshots 006-007): "a guard behind a tree root does nothing at all" - Patrol_03_Solder_02 knelt
2.7 m from 47 behind a root, aiming, for 11 s.

What stock does (AllLevels/Std/Guard.sdl, Alert.HuntTarget / SlowApproachAiming):
  - AttackTarget's ObjectNotVisible (the root cuts his line of sight) -> Alert.HuntTarget.
  - HuntTarget's first line: still aiming and 47 within 4 m -> Alert.SlowApproachAiming (before the hunt AI's code, so
    rr_hunt_ai's calls and direct legs never run).
  - SlowApproachAiming: WalkToAbsLocationWait to 47's last seen spot. In C4_1's jungle the pathfinder has no path
    off the trails ("Unresolvable path for Patrol_03_Solder_02", every frame), so the walk returns at once; then
    Stand_Tense, sleep(10) and Alert.StandDown - he stands where he is for 10 s and goes back to his patrol with 47
    2-4 m away (headless: 0-1 cm moved, 0 damage, StandDown at 12 s; tools/tests/test_jungle_root_guard.py --stock).
Now (C4_1's Guard.sdl, after rr_hunt_ai): when that walk ends more than 1.5 m short of the spot, he closes in on a
direct run (the hunt AI's RRHuntGo in direct mode: the pathfinder off, side steps around what blocks him), aims at the
spot again and goes on as stock (Stand_Tense; seeing 47 on the way = ObjectVisible = the attack). Log: "RRCLOSE direct".
"""
import os

MARK = "R&R close hunt"
ANCHOR = ("\t\t\tStartPath();\n"
          "\t\t\tWalkToAbsLocationWait(tLastSuspectPos.fx, tLastSuspectPos.fy, tLastSuspectPos.fz);\n")
NEXT = ("\t\t\tCtrl.QueryAttackTarget(iRefThis);\n"
        "\t\t\tPlayAnimLoop(\"Stand_Tense\");\n")
BLOCK = ("\t\t\t// R&R close hunt (rr_close_hunt.py; Q32): no path to where 47 was last seen (the jungle, a root between) - stock\n"
         "\t\t\t// stood here 10 s and stood down with 47 a few metres away. Close in on a direct run around the obstacle.\n"
         "\t\t\tPosition tRRCh = TrackLinkObj.GetPosition();\n"
         "\t\t\tfloat fRRChx = tLastSuspectPos.fx - tRRCh.fx;\n"
         "\t\t\tfloat fRRChz = tLastSuspectPos.fz - tRRCh.fz;\n"
         "\t\t\tif (fRRChx * fRRChx + fRRChz * fRRChz > 22500.0) {\n"
         "\t\t\t\tSystem.print(\"RRCLOSE direct @\" # iRefThis);\n"
         "\t\t\t\tiRRHuntWasDir = 1;\n"
         "\t\t\t\tfRRDirT = System.GetTime();\n"
         "\t\t\t\tiRRHuntKeep = 0;\n"
         "\t\t\t\tRRHuntGo(tLastSuspectPos.fx, tLastSuspectPos.fy, tLastSuspectPos.fz, false, 8.0);\n"
         "\t\t\t\tLockAimAtPos(tLastSuspectPos.fx, tLastSuspectPos.fy, tLastSuspectPos.fz);\n"
         "\t\t\t}\n")


def patch_guard(text):
    if MARK in text or "function int RRHuntGo(" not in text: return None   # needs the hunt AI's direct runs
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if t.count(ANCHOR + NEXT) != 1: return None
    return t.replace(ANCHOR + NEXT, ANCHOR + BLOCK + NEXT).replace("\n", nl)


def patch(tag, read, names):
    """C4_1 only. read(member) -> bytes (after the other guard patches, rr_hunt_ai included). Returns {member: bytes}."""
    out = {}
    if tag != "C4_1": return out
    for n in names:
        if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl":
            r = patch_guard(read(n).decode("latin-1"))
            if r: out[n] = r.encode("latin-1")
    return out


def unpatch(text):
    """Guard.sdl with the close hunt taken out again (tests' --stock); None if it isn't there."""
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if t.count(BLOCK) != 1: return None
    return t.replace(BLOCK, "").replace("\n", nl)
