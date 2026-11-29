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
													tLastSuspectPos.fx = ev.fx;
													tLastSuspectPos.fy = ev.fy;
													tLastSuspectPos.fz = ev.fz;
													LockAimAtPos(ev.fx, ev.fy, ev.fz);
													System.print("RRLURE");
													switchAbsDerivedState(Alert.SlowApproachAiming);
													musthandle = true;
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
