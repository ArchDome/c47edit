"""Remastered and Restored: guards notice a door opening near them while 47 is where he shouldn't be (switch
`door_notice`, off by default; tasks/notes/notoriety.md "Rank 8a").

Stock: DOOR sounds (type 5) reach guards within 10 m (HitmanDlc 0xfdfd8e0) but Guard.sdl's main handler ignores them.
Now an idle guard (iStatus 0) who hears a door within RR_DoorRange cm (scene int, written by c47menu alert.rs from
[Alert] DoorRange; 0 / unset = 6 m) while he can't see 47 comes to check - the noise lure's route
(Alert.SlowApproachAiming to the spot, tense ~10 s, back to his post) - but ONLY when 47 is trespassing (scene int
HitmanNotAllowedHere, C1_4's NoGo boxes) or the alert level is up (RR_AlertLevel >= 1, feature alert_levels).
Ordinary doors in public areas stay ignored, so the stock routine of guards walking past doors doesn't change.

Patched into the same switch as the noise lure (Guard.sdl's main handler Msg_Sound), as a new case 5 before case 6;
works with or without rr_lure. Needs script_size_limit like the other guard patches. GSC: separate ifs.
"""
import os, re
import rr_small_talk

CASE = """							case 5: {
								// R&R door notice: a door opened near an idle guard while 47 trespasses / the level is alert
								if (ev.rOwner != iRefThis) {
									if (!bHitmanVisible) {
										if (iStatus == 0) {
											int iRRDZone = Com.GetSceneInt("HitmanNotAllowedHere");
											int iRRDAlert = Com.GetSceneInt("RR_AlertLevel");
											if (iRRDZone + iRRDAlert > 0) {
												int iRRDRange = Com.GetSceneInt("RR_DoorRange");
												float fRRDRange = 6.0;
												if (iRRDRange > 0) {
													fRRDRange = iRRDRange;
													fRRDRange = fRRDRange / 100.0;
												}
												if (ev.fDistance < fRRDRange) {
													tLastSuspectPos.fx = ev.fx;
													tLastSuspectPos.fy = ev.fy;
													tLastSuspectPos.fz = ev.fz;
													LockAimAtPos(ev.fx, ev.fy, ev.fz);
													System.print("RRDOOR");
													switchAbsDerivedState(Alert.SlowApproachAiming);
												}
											}
										}
									}
								}
							}
"""

def patch_guard(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    hs = list(rr_small_talk.MAIN_HANDLER.finditer(text)); assert hs, "Guard handleEvent"
    h = hs[-1].start()
    m = re.search(r"\n([ \t]*)case 6:", text[h:]); assert m, "bullet impact case"
    at = h + m.start() + 1
    return text[:at] + CASE.replace("\n", nl) + text[at:]

def patch(tag, read, names):
    """read(member) -> bytes (current content, e.g. after small talk / lure). Returns {Guard.sdl member: bytes} or {}."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "R&R door notice" not in t: out[n] = patch_guard(t).encode("latin-1")
    return out
