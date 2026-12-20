"""Remastered and Restored: the coin (Blood Money style distraction; feature `coin`, c47menu coin.rs).

c47menu sends the coin's landing to every character near the spot as the engine's own Msg_Sound script event with
sound type 21 (coin.rs COIN_TYPE). Patched into the shared Guard.sdl of each level (main handler's Msg_Sound switch,
next to the stock cases):
  - the guard can see 47 (bHitmanVisible) as it lands: not fooled - he looks at 47 (RRCOINSEEN);
  - else, idle (iStatus 0) and 47 not his target: he walks to the spot with the game's own Alert.SlowApproachAiming
    (what the noise lure uses), stays tense there ~10 s, then goes back to his post (RRCOIN).
  - one investigator per sound: c47menu tells the nearest guard first; the first idle one claims the spot
    (rr_lure.RRLureFree), the others only turn their heads to him (RRGlance, RRGLANCE) until c47menu sends type 28
    ("stop looking": LookAt(0)) [Throw] GlanceMs later (tasks/notes/one-investigator.md).
Other scripts (civilians, being.sdl) ignore an unknown type. Conditions are plain nested ifs (GSC's && evaluates every
operand). Needs `script_size_limit` like the noise lure.
"""
import os, re
import rr_small_talk, rr_lure

COIN = """						case 21: { // R&R coin (c47menu coin.rs)
							if (ev.fDistance < 30.0) {
								if (bHitmanVisible) {
									System.print("RRCOINSEEN");
									LookAt(iRefHitman);
								}
								else {
									if (iStatus == 0) {
										if (!IsTarget(iRefHitman)) {
										if (RRLureFree(ev.fx, ev.fz) == 1) {   // one investigator per sound (rr_lure)
											tLastSuspectPos.fx = ev.fx;
											tLastSuspectPos.fy = ev.fy;
											tLastSuspectPos.fz = ev.fz;
											LockAimAtPos(ev.fx, ev.fy, ev.fz);
											System.print("RRCOIN");
											switchAbsDerivedState(Alert.SlowApproachAiming);
											musthandle = true;
										} else {
											RRGlance();          // taken by another guard: only turn the head to him
											musthandle = true;   // sound taken by another guard (or already ours): no stock reaction
										}
										}
									}
								}
							}
						}
						case 28: { // R&R: stop looking after a glance (c47menu coin.rs lure_release)
							if (iStatus == 0) {
								LookAt(0);
							}
							musthandle = true;
						}
"""

def patch_guard(text):
    if "R&R coin" in text: return text
    nl = "\r\n" if "\r\n" in text else "\n"
    hs = list(rr_small_talk.MAIN_HANDLER.finditer(text)); assert hs, "Guard handleEvent"
    h = hs[-1].start()
    m = re.search(r"\n([ \t]*)case 9:\s*\{", text[h:]); assert m, "silent shot case"
    e = h + m.start() + 1
    return rr_lure.add_claim(text[:e] + COIN.replace("\n", nl) + text[e:])

def patch(tag, read, names):
    """read(member) -> bytes (current content, e.g. after the lure). Returns {Guard.sdl member: bytes} or {}."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "R&R coin" not in t: out[n] = patch_guard(t).encode("latin-1")
    return out
