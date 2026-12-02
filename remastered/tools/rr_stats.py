"""Remastered and Restored: mission statistics for the rating system (switch `rating`, tasks/SPEC_RATING.md).

The scripts count what the engine's own events show, into scene ints (Com.SetSceneInt). c47menu (rating.rs) reads
them, adds what only the engine knows (shots, time, disguises) and decides Silent Assassin. Scene ints named RR_*
are part of every save (saves.rs scene values), so F5 / F9 and respawns restore the stats for free.

  being.sdl  Dead state (every character; the same place that sends KillPerson to the level control):
               RR_StKGrd (iDNACode 2 = guard), RR_StKCiv (1 = civilian), RR_StKTgt (anything else = a target / special);
               kills the Dead state never sees (the Die native) are counted by rating.rs from the dead flags
  Guard.sdl  ExamineBody  -> RR_StBodies (a body found by a guard; the same body twice in a row counts once)
             NewTarget(47) while the guard sees him -> RR_StWit (first time for this guard = a witness) and
                  RR_StSpot (a new "spotted" when no guard recognised him for 20 s)
             OnAttackTarget (a guard goes for 47) -> RR_StAlarm (once per 20 s)
"""
import os

BEING_FUNCS = """	// R&R stats (rr_stats.py)
	function RRStatInc(string sRRName) {
		Com.SetSceneInt(sRRName, Com.GetSceneInt(sRRName) + 1);
	}
	function RRStatKill(int iRRDna) {
		if (iRRDna == 1) {
			RRStatInc("RR_StKCiv");
		}
		else {
			if (iRRDna == 2) {
				RRStatInc("RR_StKGrd");
			}
			else {
				RRStatInc("RR_StKTgt");
			}
		}
	}
	// a counter at most once per 20 s of game time
	function RRStatEvery(string sRRName, string sRRClock) {
		float fRRNow = System.GetTime();
		float fRRLast = Com.GetSceneFloat(sRRClock);
		if (fRRLast <= 0.0 || fRRNow - fRRLast > 20.0) {
			RRStatInc(sRRName);
		}
		Com.SetSceneFloat(sRRClock, fRRNow);
	}

"""
BEING_MEMBER_OLD = "int\t\t iDNACode = 0;\n"
BEING_MEMBER_NEW = "int\t\t iDNACode = 0;\n\tbool\t bRRWit = false;   // R&R stats: this character already counted as a witness\n"
DEAD_OLD = "\tfunction OnPreKilled() {}\n"      # functions must come before the states
DEAD_ANCHOR_OLD = "\t\tGeomObj.SendCommand_i(LevelControl, \"KillPerson\", iDNACode);\n"
DEAD_ANCHOR_NEW = DEAD_ANCHOR_OLD + "\t\tRRStatKill(iDNACode);\n"

EXAMINE_OLD = "\tfunction ExamineBody(int rBody) {\n\t\tstring str;\n"
EXAMINE_NEW = ("\tfunction ExamineBody(int rBody) {\n\t\tstring str;\n"
               "\t\tif (Com.GetSceneInt(\"RR_StBodyLast\") != rBody) {\n"
               "\t\t\tCom.SetSceneInt(\"RR_StBodyLast\", rBody);\n"
               "\t\t\tRRStatInc(\"RR_StBodies\");\n"
               "\t\t}\n")
NEWTARGET_OLD = "\t\tif (rObject && rObject == iRefHitman) { // odd behavior results in this temporary hack\n"
NEWTARGET_NEW = (NEWTARGET_OLD +
                 "\t\t\tif (bHitmanVisible) {\n"
                 "\t\t\t\tif (!bRRWit) {\n"
                 "\t\t\t\t\tbRRWit = true;\n"
                 "\t\t\t\t\tRRStatInc(\"RR_StWit\");\n"
                 "\t\t\t\t}\n"
                 "\t\t\t\tRRStatEvery(\"RR_StSpot\", \"RR_StSpotAt\");\n"
                 "\t\t\t}\n")
ATTACK_OLD = "\tstate AttackTarget() {\n\t\tOnAttackTarget();\n"
ATTACK_NEW = ATTACK_OLD + "\t\tRRStatEvery(\"RR_StAlarm\", \"RR_StAlarmAt\");\n"

def _sub(t, old, new, what):
    assert t.count(old) == 1, ("rr_stats: not as expected", what, t.count(old))
    return t.replace(old, new)

def patch_being(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    t = _sub(t, BEING_MEMBER_OLD, BEING_MEMBER_NEW, "being member")
    t = _sub(t, DEAD_OLD, BEING_FUNCS + DEAD_OLD, "being Dead")
    t = _sub(t, DEAD_ANCHOR_OLD, DEAD_ANCHOR_NEW, "being KillPerson")
    return t.replace("\n", nl)

def patch_guard(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    t = _sub(t, EXAMINE_OLD, EXAMINE_NEW, "guard ExamineBody")
    t = _sub(t, NEWTARGET_OLD, NEWTARGET_NEW, "guard NewTarget")
    t = _sub(t, ATTACK_OLD, ATTACK_NEW, "guard AttackTarget")
    return t.replace("\n", nl)

def patch(tag, read, names):
    """read(member) -> bytes (current content after the other patches). Returns {member: bytes}."""
    out = {}
    for n in names:
        b = os.path.basename(n.replace("\\", "/")).lower()
        if b not in ("being.sdl", "guard.sdl"): continue
        t = read(n).decode("latin-1")
        if "R&R stats" in t: continue
        out[n] = (patch_being(t) if b == "being.sdl" else patch_guard(t)).encode("latin-1")
    return out
