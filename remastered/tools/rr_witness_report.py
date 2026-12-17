"""Remastered and Restored: civilians report a gun in a disguise (switch `witness_reports`, off by default;
tasks/notes/notoriety.md "Rank 7").

Stock (AllLevels/Std/Neutral.sdl, shared by every civilian in C1_1..C3_1 and C5_1): a civilian who sees 47 ARMED only
panics when 47 is in his own suit ("Hero") or killing someone - a gun in hand while disguised is ignored. When he does
panic (RunToSafeLocation) he already 'screams for help' on the way: BroadcastHelpRequest with 47's position and
CURRENT OUTFIT (sHelpSuit), which guards answer (ExamineHelpRequest) and which marks that outfit as the threat.

Now (Blood Money style): a civilian who sees 47 armed in a disguise within RR_WitnessRange cm (scene int written by
c47menu alert.rs from [Alert] WitnessRange; 0 / unset = 12 m) panics the same way. With alert_levels on he also sets
RR_DressSeen = 1, so the plugin remembers the outfit as blown. ObjectVisible is an edge event (when 47 comes into
view), so the reaction is immediate, like the stock one.
GSC notes: && evaluates every operand (no side effects in these checks); int -> float through a float variable.
"""
import os

BLOCK = """				// R&R witness report: a gun in hand while disguised is reported too
				if (ev.iRefVisible == irefHitman) {
					if (TrackLinkObj.IsObjectArmed(ev.iRefVisible)) {
						if (!checkdress.contains("Hero")) {
							if (!iIsKilling) {
								int iRRWRange = Com.GetSceneInt("RR_WitnessRange");
								float fRRWRange = 12.0;
								if (iRRWRange > 0) {
									fRRWRange = iRRWRange;
									fRRWRange = fRRWRange / 100.0;
								}
								if (TrackLinkObj.GetDistanceToObject(ev.iRefVisible) < fRRWRange) {
									System.print("RRWITNESS armed");
									Com.SetSceneInt("RR_DressSeen", 1);
									ActivateRunToSafeLocation();
								}
							}
						}
					}
				}
"""
ANCHOR = "int iIsKilling = TrackLinkObj.IsObjectKilling(ev.iRefVisible);"

def patch_neutral(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    i = text.index(ANCHOR)
    e = text.index("\n", i) + 1
    return text[:e] + BLOCK.replace("\n", nl) + text[e:]

def patch(tag, read, names):
    """read(member) -> bytes. Returns {Neutral.sdl member: bytes} or {} (levels without civilians)."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "neutral.sdl":
            t = read(n).decode("latin-1")
            if "R&R witness report" not in t and ANCHOR in t: out[n] = patch_neutral(t).encode("latin-1")
    return out
