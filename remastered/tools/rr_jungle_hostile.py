"""Remastered and Restored: 47's jungle suit is hostile on sight in C4_1 (switch `jungle_suit_hostile`; range key
`jungle_suit_range` in metres, 0 = as far as the soldier can see). Owner, for playtest 034: "when 47 is wearing his
jungle suit, it's actually hostile on sight". Notes: tasks/notes/jungle-suit-hostile.md.

What stock does (clean GOG scripts):
  - The suit is "Jungle" (TrackLinkObj.GetSuit; Clothes_Jungle exists only in the C4 levels).
  - C4_3 already attacks it on sight: C4_3ValidateAttack.sdl (base / patrol / mansion guards) returns 47 when he
    wears "Jungle", and IsPriorityDress("Jungle") is false.
  - C4_2's soldiers (columbian_guard, patrol, follower, square, 180, pig guard) already do too:
    `if (str.contains("jungle") && rObject == iRefHitman) return rObject;` in their ValidateAttack.
  - C4_1's soldiers (C4_1_ColumbianGuard.sdl, the base of every C4_1 Colombian class) do NOT: ValidateAttack only
    attacks an armed 47 (Guard.sdl ValidateAttackForGuard) or one carrying the idol (FigureHoly). So an unarmed 47
    in the jungle suit walks past them. This patch adds the C4_2 / C4_3 rule there.
  - The U'wa (C4_1_IndianGuard and its bodyguard / bridge / paired classes, chief, brother) are separate scripts
    (`extends Guard` / `Man`) and stay as they are: friends unless 47 attacks them, kills one or they find a body.
    The C4_1 helicopter soldier (ArmedPerson) is unchanged.
  - Untouched: an engaged guard (iStatus 1) as in ValidateAttackForGuard; the soldiers' BackOff after the river
    crossing (Msg_XCrossedMore: sight 1-2 m) still applies, since sight itself is the engine's.
GSC: plain nested ifs (&& evaluates every operand).
"""
import os

TARGET = "c4_1_columbianguard.sdl"
ANCHOR = "\t\tint tgt = ValidateAttackForGuard (rObject);\n"
MARK = "RRJUNGLE"

def block(range_m):
    dist = ""
    close = ""
    if range_m > 0:
        dist = "\t\t\t\t\t\tif (TrackLinkObj.GetDistanceToObject(iRefHitman) < %.1f) {\n" % range_m
        close = "\t\t\t\t\t\t}\n"
    inner = ("\t\t\t\t\t\t\tsystem.print(\"RRJUNGLE attack\");\n"
             "\t\t\t\t\t\t\ttgt = rObject;\n") if range_m > 0 else (
             "\t\t\t\t\t\tsystem.print(\"RRJUNGLE attack\");\n"
             "\t\t\t\t\t\ttgt = rObject;\n")
    return ("\t\t// R&R jungle suit hostile (rr_jungle_hostile.py): soldiers attack 47 on sight in his jungle suit, as in C4_2 / C4_3\n"
            "\t\tif (!tgt) {\n"
            "\t\t\tif (rObject == iRefHitman) {\n"
            "\t\t\t\tif (iStatus != 1) {\n"
            "\t\t\t\t\tif (TrackLinkObj.GetSuit(iRefHitman) == \"Jungle\") {\n"
            + dist + inner + close +
            "\t\t\t\t\t}\n"
            "\t\t\t\t}\n"
            "\t\t\t}\n"
            "\t\t}\n")

def patch_text(text, range_m=0.0):
    """The patched C4_1_ColumbianGuard.sdl text, or None (anchor missing / already patched)."""
    if MARK in text: return None
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if t.count(ANCHOR) != 1: return None
    return t.replace(ANCHOR, ANCHOR + block(range_m)).replace("\n", nl)

def patch(tag, read, names, range_m=0.0):
    """read(member) -> bytes (current content). Returns {member: bytes}; only C4_1 has the class."""
    out = {}
    if tag != "C4_1": return out
    for n in names:
        if os.path.basename(n.replace("\\", "/")).lower() == TARGET:
            r = patch_text(read(n).decode("latin-1"), range_m)
            if r: out[n] = r.encode("latin-1")
    return out
