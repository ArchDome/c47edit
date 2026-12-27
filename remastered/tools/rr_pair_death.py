"""Remastered and Restored: a soldier whose talking partner is killed stops waiting for him (C4_1; switch `pair_death`;
tasks/notes/guards-1224.md).

Owner, playtest 038 (18:08): "I just shot their friends and they're looking at nothing right now".

What stock does (Scripts/C4_ColombianRainForest/C4_1_ColumbianPairedGuard.sdl, 35 soldiers, most in pairs): Listen and
WaitingToTalk lock his facing on the partner and loop for ever; only a message from the partner (StartTalking,
StopListening) ends them. A dying partner sends PartnerDeath, whose handler only clears rPartner. So the survivor stands
in that loop, facing the spot, for good, unless a sound or 47 himself alarms him.
Now: PartnerDeath, or a partner found dead while waiting (some deaths never send the message), puts an unalarmed survivor
(iStatus 0) in RRPartnerDown: facing unlocked, a short moment, then the stock Alert.ApproachDeadBody on the partner, the
same as for any body he sees. The moment lets the stock reaction to the death scream win (Ctrl.ApproachCrimeScene), and
the body is recorded only after it. Log: "RRPAIR partner down".

The U'wa pair (C4_1_IndianPairedGuard.sdl: one eats, one guards, they swap with a short talk) has the same endless loop:
Listening ends only with the talker's StartEating. He gets the same state; there is no PartnerDeath message there, so the loop
itself looks whether the talker is dead. As with any body an U'wa finds, he holds it against 47 afterwards (stock,
OnEndExamineBody).
"""
import os

MARK = "R&R pair death"
MEMBER_ANCHOR = "\tbool bTimeToListen;\n"
MEMBER = "\tint iRRBody = 0;   // R&R pair death (rr_pair_death.py): the partner who died\n"
STATE_ANCHOR = "\tstate Listen ()\n"
STATE = ("\t// R&R pair death (rr_pair_death.py): the partner is dead - stop waiting for him and go and look at the body\n"
         "\tfunction RRPartnerDied ()\n"
         "\t{\n"
         "\t\tif (rPartner) {\n"
         "\t\t\tiRRBody = rPartner;\n"
         "\t\t}\n"
         "\t\trPartner = 0;\n"
         "\t\tbTimeToListen = false;\n"
         "\t\tif (iStatus == 0) {\n"
         "\t\t\tswitchState (RRPartnerDown);\n"
         "\t\t}\n"
         "\t}\n"
         "\n"
         "\n"
         "\tstate RRPartnerDown ()\n"
         "\t{\n"
         "\t\tSystem.print (\"RRPAIR partner down @\" # iRefThis);\n"
         "\t\tUnlockFacing ();\n"
         "\t\tsleep (0.5 + System.random () * 0.5);\n"
         "\t\tif (iRRBody) {\n"
         "\t\t\tif (!IsRecordedBody (iRRBody)) {\n"
         "\t\t\t\tRecordDeadBody (iRRBody);\n"
         "\t\t\t\trDeadBody = iRRBody;\n"
         "\t\t\t\tiPathResult = 2;   // ApproachDeadBody waits for a path result first; he may never have walked\n"
         "\t\t\t\tswitchAbsDerivedState (Alert.ApproachDeadBody);\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\t\tswitchState (Guard);\n"
         "\t}\n"
         "\n"
         "\n")
LOOPS = ("\t\twhile (1) {\n\t\t\tPlayAnimWait (\"UB_Stand_Relaxed\");\n",      # Listen
         "\t\twhile (1) {\n\t\t\tPlayAnimWait (\"Stand_Relaxed\");\n")         # WaitingToTalk
CHECK = ("\t\t\tif (rPartner) {   // R&R pair death: a death that sent no PartnerDeath\n"
         "\t\t\t\tif (TrackLinkObj.IsDeadBody (rPartner)) {\n"
         "\t\t\t\t\tRRPartnerDied ();\n"
         "\t\t\t\t}\n"
         "\t\t\t}\n")
EVENT = "\t\tPartnerDeath: {\n\t\t\trPartner = 0;\n"
EVENT_NEW = "\t\tPartnerDeath: {\n\t\t\tRRPartnerDied ();   // R&R pair death\n"
MEMBER_FILE = "c4_1_columbianpairedguard.sdl"
INDIAN_FILE = "c4_1_indianpairedguard.sdl"


def _edits():
    e = [(MEMBER_ANCHOR, MEMBER_ANCHOR + MEMBER), (STATE_ANCHOR, STATE + STATE_ANCHOR), (EVENT, EVENT_NEW)]
    return e + [(l, l.replace("{\n", "{\n" + CHECK, 1)) for l in LOOPS]


def _indian_edits():
    anchor = "\tstate Listening ()\n"; loop = "\t\twhile (true) {\n\t\t\tPlayAnimWait (\"UB_Smile\");"
    down = STATE[STATE.index("\tstate RRPartnerDown ()"):].replace("iRRBody", "Partner").replace(
        "\t\tUnlockFacing ();\n", "\t\tUnlockFacing ();\n\t\tLookAt (0);\n")
    check = ("\t\t\tif (Partner) {   // R&R pair death\n"
             "\t\t\t\tif (iStatus == 0 && TrackLinkObj.IsDeadBody (Partner)) {\n"
             "\t\t\t\t\tswitchState (RRPartnerDown);\n"
             "\t\t\t\t}\n"
             "\t\t\t}\n")
    return [(anchor, "\t// R&R pair death (rr_pair_death.py): the talker is dead - go and look at him\n" + down + anchor),
            (loop, loop.replace("{\n", "{\n" + check, 1))]


def _apply(text, edits):
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    for a, b in edits:
        if t.count(a) != 1: return None
        t = t.replace(a, b)
    return t.replace("\n", nl)


EDITS = {MEMBER_FILE: _edits, INDIAN_FILE: _indian_edits}


def patch_paired(text, name=MEMBER_FILE):
    """The paired guards' script `name` (a key of EDITS) patched, or None (already done / unknown text)."""
    return None if MARK in text else _apply(text, EDITS[name]())


def unpatch(text, name=MEMBER_FILE):
    """The file with the pair death edits taken out again (tests' --stock); None if they aren't there."""
    return _apply(text, [(b, a) for a, b in reversed(EDITS[name]())]) if MARK in text else None


def patch(tag, read, names):
    """C4_1 only. read(member) -> bytes (after the other script patches). Returns {member: bytes}."""
    out = {}
    if tag != "C4_1": return out
    for n in names:
        f = os.path.basename(n.replace("\\", "/")).lower()
        if f in EDITS:
            r = patch_paired(read(n).decode("latin-1"), f)
            if r: out[n] = r.encode("latin-1")
    return out
