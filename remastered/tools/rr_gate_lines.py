"""Remastered and Restored: C2_2 - the gate guards always say their "leave" line (switch `gate_lines`).

Playtest 041 (owner): "sometimes in C2_2 the guards at the gates that tell 47 to leave have their dialogue silent and
the subtitles don't even pop up."

Cause (stock C2_2 Enemy.sdl, state DenyAccess): every C2_2 enemy shares ONE speech clock, scene float
"DialogTimeStamp". DenyAccess only starts the line (DialogRun -> Dialog.ShowText = voice + subtitle) when that clock is
more than 10 s old; otherwise the guard only makes his blocking gesture. The clock is also set by every C2_2 enemy's
combat shout (OnAttackTargetPlaySound, at most every 5 s while anyone is in AttackTarget - in the mod far more often:
the hunt AI re-enters AttackTarget), by Ivan, and by the other gates' guards. So walking up to a gate within 10 s of any
of those -> a silent gate guard; a fight anywhere on the piers keeps every gate silent while it lasts.

Second cause: C2_2 was missing from rr_free_speech.TARGETS, so its warnings still ran through being.sdl's DialogRun,
which first asks for the engine's one dialog mode (WaitForNifEvent(DLG_ENTER, Dialog.RequestEnter()): camera cut, 47
frozen). Both gate guards get the box event and both switch to DialogRun; whoever does not get the mode, or any time
the mode is not granted, stands there in DialogRun with no voice and no subtitle. C2_2's Enemy.sdl is now a free
speech target (in-world RRSpeech: ShowText only, lines take turns through RR_SpeechUntil) - rr_free_speech.py.

Now the gate line has its own rule: a guard warns 47 unless a gate warning started less than GAP s ago (that is his
partner at the same gate saying it) - the shout clock no longer silences him. The shared clock is still set, so the
shouts keep their spacing.
"""
MEMBER = "Scripts/C2_RotterdamHabor/C2_2/Enemy.sdl"
GAP = 4.0       # s: a gate warning started this recently -> the partner (or the speaker himself) stays quiet

OLD = """			float fTimeStamp = COM.GetSceneFloat("DialogTimeStamp");
			float fTime = System.GetTime();
			if(fTime-fTimeStamp>10.0) {
				COM.SetSceneFloat("DialogTimeStamp", fTime);
"""
NEW = """			float fTimeStamp = COM.GetSceneFloat("DialogTimeStamp");
			float fTime = System.GetTime();
			// R&R gate lines (rr_gate_lines.py): the warning no longer waits for the shared 10 s speech clock (set by
			// every combat shout); only a gate warning started under %(gap).1f s ago (his partner's) keeps him quiet.
			// The line itself waits its turn behind any other in-world line (free speech's RR_SpeechUntil).
			float fRRGate = COM.GetSceneFloat("RR_GateLineAt");
			if(fTime - fRRGate >= %(gap).1f || fTime < fRRGate) {
				COM.SetSceneFloat("DialogTimeStamp", fTime);
				COM.SetSceneFloat("RR_GateLineAt", fTime);
				system.print("RRGATE warns");
""" % {"gap": GAP}

CTOR_OLD = """		COM.SetSceneFloat("DialogTimeStamp", -30.0);
"""
CTOR_NEW = """		COM.SetSceneFloat("DialogTimeStamp", -30.0);
		COM.SetSceneFloat("RR_GateLineAt", -30.0);
"""

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    for old, new in ((OLD, NEW), (CTOR_OLD, CTOR_NEW)):
        assert t.count(old) == 1, ("C2_2 Enemy.sdl not as expected", old[:60], t.count(old))
        t = t.replace(old, new)
    return t.replace("\n", nl)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
