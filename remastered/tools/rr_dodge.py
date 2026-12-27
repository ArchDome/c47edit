"""Remastered and Restored: aiming at a guard no longer keeps him from fighting (C4_1; switch `dodge_cooldown`;
tasks/notes/guards-1224.md).

Owner, playtest 038 (18:13): "when i'm right up next to them they don't even try and fight me ... he just tries to path
around me". In that session guards also attacked object 0 (fixed since by ab485282, rr_body_blame.py). What is left is stock,
measured in the unmodified game too:
  - each time 47's pointer comes onto a character the engine sends him MSG_RequestPointerOptions once (a pointer that
    rests on him sends nothing more; aiming past him and back sends it again);
  - AttackTarget (AllLevels/Std/Guard.sdl) answers with EvadeLeftRight every time: reaction time, a side step or a jump
    back, 0.5 s, then AttackTarget from its first line (stop, aim, pose, choose the distance) - 1 to 2.5 s without his
    normal attack. A pointer that slides on and off him, as in any close fight, restarts that before he gets to shoot.
Now (Guard.sdl): the dodge happens only from DODGE_M away, and at most once in DODGE_S .. DODGE_S + DODGE_RND s. Closer he
keeps attacking; Dist3Meters has its own side steps and backward jumps.
"""
import os

LEVELS = ("C4_1",)
DODGE_M = 6.0
DODGE_S = 6.0
DODGE_RND = 3.0
MARK = "R&R dodge"
MEMBER_ANCHOR = "\tint        rDeadBody;\n"
MEMBER = "\tfloat      fRRDodgeNext = 0.0; // R&R dodge (rr_dodge.py): no side step for the pointer before this game time\n"
FUNC_ANCHOR = "\tfunction OnBeginGuard() {\n"
FUNC = ("\t// R&R dodge (rr_dodge.py): may he answer 47's pointer with a side step now?\n"
        "\tfunction bool RRMayDodge() {\n"
        "\t\tfloat fRRNow = System.GetTime();\n"
        "\t\tif (fRRNow < fRRDodgeNext)\n"
        "\t\t\treturn false;\n"
        "\t\tif (TrackLinkObj.GetDistanceToObject(iRefTarget) < %.1f)\n"
        "\t\t\treturn false;\n"
        "\t\tfRRDodgeNext = fRRNow + %.1f + System.random() * %.1f;\n"
        "\t\treturn true;\n"
        "\t}\n"
        "\n" % (DODGE_M, DODGE_S, DODGE_RND))
OLD = "\t\t\t\t\tif (bHitmanVisible) {\n\t\t\t\t\t\tswitchState(EvadeLeftRight);\n"
NEW = "\t\t\t\t\tif (bHitmanVisible) {\n\t\t\t\t\t\tif (RRMayDodge()) { switchState(EvadeLeftRight); }   // R&R dodge\n"
EDITS = [(MEMBER_ANCHOR, MEMBER_ANCHOR + MEMBER), (FUNC_ANCHOR, FUNC + FUNC_ANCHOR), (OLD, NEW)]


def _apply(text, edits):
    """The edits, each with the line ends of its own spot (the built Guard.sdl mixes LF and CRLF); None if one doesn't fit."""
    for a, b in edits:
        if text.count(a) != 1:
            a, b = a.replace("\n", "\r\n"), b.replace("\n", "\r\n")
            if text.count(a) != 1: return None
        text = text.replace(a, b)
    return text


def patch_guard(text):
    """Guard.sdl patched, or None (already done / unknown text)."""
    return None if MARK in text else _apply(text, EDITS)


def unpatch(text):
    """Guard.sdl with the dodge edits taken out again (tests' --stock); None if they aren't there."""
    return _apply(text, [(NEW, OLD), (FUNC, ""), (MEMBER, "")]) if MARK in text else None   # own lines only: later patches add lines beside them


def patch(tag, read, names):
    """read(member) -> bytes (after the other guard patches, before rr_disarm). Returns {member: bytes}."""
    out = {}
    if tag not in LEVELS: return out
    for n in names:
        if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl":
            r = patch_guard(read(n).decode("latin-1"))
            if r: out[n] = r.encode("latin-1")
    return out
