"""Remastered and Restored: noise lure (Hitman-WoA-style distraction) for every mission's guards.

Stock guards ignore bullet impacts further than 4 m away (closer ones make them "Attacked"). With this, an idle guard
(iStatus 0) who hears a bullet hit something 4-12 m from him, while he can't see 47, comes to check it out: he walks to
the spot with his weapon raised (the game's own Alert.SlowApproachAiming), stays tense there ~10 s, then stands down and
returns to his post. A silenced shot into a wall or the floor near a guard is the "coin": lure him away from a door.

Patched into the shared Guard.sdl of each level (main handler's Msg_Sound, case 6 = BULLETIMPACT), after the small-talk
patch (switch `noise_lure`, needs `script_size_limit` like small talk). Conditions are plain nested ifs (GSC's &&
evaluates every operand).
"""
import os, re
import rr_small_talk

LURE = """								// R&R lure: an impact 4-12 m away, shooter unseen, guard idle -> he comes to look
								if (ev.fDistance > 4.0) {
									if (ev.fDistance < 12.0) {
										if (!bHitmanVisible) {
											if (iStatus == 0) {
												if (!IsTarget(iRefHitman)) {
												if (RRLureFree(ev.fx, ev.fz) == 1) {
													tLastSuspectPos.fx = ev.fx;
													tLastSuspectPos.fy = ev.fy;
													tLastSuspectPos.fz = ev.fz;
													LockAimAtPos(ev.fx, ev.fy, ev.fz);
													System.print("RRLURE");
													switchAbsDerivedState(Alert.SlowApproachAiming);
													musthandle = true;
												} else {
													musthandle = true;   // sound taken by another guard (or already ours): no stock reaction
												}
												}
											}
										}
									}
								}
"""

# One investigator per sound (owner, playtests 029 F12 009 / 030: "many guards still investigate the same thrown
# object sound"): the first guard claims the spot for 12 s; another guard's sound within 3 m of it is left alone.
# Thrown items / the coin (rr_coin): c47menu tells the nearest guard first (so the nearest idle one claims it) and the
# others glance at the claimer (RRGlance) until c47menu's "stop looking" (type 28); tasks/notes/one-investigator.md.
CLAIM = """
	// R&R lure: 1 = this sound is free to investigate (and is now claimed), 0 = another guard took it
	function int RRLureFree(float fRRx, float fRRz) {
		float fRRNow = System.GetTime();
		float fRRdx = fRRx - Com.GetSceneFloat("RR_LureX");
		float fRRdz = fRRz - Com.GetSceneFloat("RR_LureZ");
		float fRRAt = Com.GetSceneFloat("RR_LureAt");
		if (fRRAt > 0.0) {
			if (fRRNow - fRRAt < 12.0) {
				if (fRRdx * fRRdx + fRRdz * fRRdz < 90000.0) {
					return 0;
				}
			}
		}
		Com.SetSceneFloat("RR_LureAt", fRRNow);
		Com.SetSceneFloat("RR_LureX", fRRx);
		Com.SetSceneFloat("RR_LureZ", fRRz);
		Com.SetSceneInt("RR_LureBy", iRefThis);
		return 1;
	}

	// R&R lure: a thrown item's sound another guard took - only turn the head to him (c47menu coin.rs reads
	// RR_Glanced right after telling this guard and sends Msg_Sound 28 = stop looking, GlanceMs later)
	function RRGlance() {
		int iRRBy = Com.GetSceneInt("RR_LureBy");
		if (Com.GetSceneInt("RR_NoGlance") != 0) {
			iRRBy = 0;
		}
		if (iRRBy != 0) {
			if (iRRBy != iRefThis) {
				LookAt(iRRBy);
				Com.SetSceneInt("RR_Glanced", 1);
				System.print("RRGLANCE");
			}
		}
	}
"""

def add_claim(text):
    """RRLureFree once per Guard.sdl, after the constructor (rr_coin shares it)."""
    if "function int RRLureFree" in text: return text
    nl = "\r\n" if "\r\n" in text else "\n"
    c = text.index("constructor()"); i = text.index("{", c); depth = 0
    for j in range(i, len(text)):
        if text[j] == "{": depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0: break
    return text[:j + 1] + CLAIM.replace("\n", nl) + text[j + 1:]

def patch_guard(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    text = add_claim(text)
    hs = list(rr_small_talk.MAIN_HANDLER.finditer(text)); assert hs, "Guard handleEvent"
    h = hs[-1].start()
    m = re.search(r"case 6:\s*\{[^\n]*\n", text[h:]); assert m, "bullet impact case"
    e = h + m.end()
    return text[:e] + LURE.replace("\n", nl) + text[e:]

def patch(tag, read, names):
    """read(member) -> bytes (current content, e.g. after small talk). Returns {Guard.sdl member: bytes} or {}."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "R&R lure" not in t: out[n] = patch_guard(t).encode("latin-1")
    return out
