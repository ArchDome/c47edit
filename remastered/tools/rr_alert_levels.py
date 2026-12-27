"""Remastered and Restored: alert levels in every mission - guards check disguises once the level is on edge (switch
`alert_levels`, off by default; c47menu alert.rs; tasks/notes/alert.md).

The plugin keeps the level (scene int RR_AlertLevel: 0 calm, 1 bodies found / disguise doubted / shot heard, 2 alarm /
lockdown) and writes what the guards need each moment:
  RR_AlertRange  cm  - how close 47 in a disguise must be for a guard to start doubting it (0 = calm: stock)
  RR_AlertSpotMs ms  - how long that guard must see him that close before he sees through it (a hint at half)
  RR_DressBlown  0/1 - 47 wears an outfit a guard already saw through this mission (the plugin's numbers are then
                       the blown ones)
The guard sets RR_DressSeen = 1 when he sees through a disguise; the plugin remembers that outfit as blown.

Built on the small-talk patch (switch `guard_small_talk`, needs `script_size_limit`), like rr_enforcers_all: it adds
RRAlertPoll() next to every RRBarkPoll() call (relaxed idle, patrol animations, waypoint walks, 47's footsteps), and
the doubt ACCUMULATES the time between polls (max 3 s per poll) while 47 stays near and visible.
GSC notes: && evaluates every operand -> separate ifs; no string # float; int -> float through a float variable.
Different from rr_enforcers_all: ANY guard (not only same-outfit colleagues), only while the alert level is up (or
the outfit is blown), with the plugin's range and time.
"""
LOCALE = [("RRAlertDoubt", "A guard is looking at your disguise closely - keep your distance."),
          ("RRAlertSpotted", "A guard saw through your disguise!")]
LOCALE_ANCHOR = b'<resource id="AlertedByShooting">'        # AllLevels/Warnings (unique in resources.xml)

MEMBERS = """	// R&R alert levels: disguise doubt
	float      fRRASusp = 0.0;
	float      fRRALast = -100.0;
	bool       bRRANear = false;
	bool       bRRAInfo = false;
"""

SUIT_LINE = "string sRRA47 = TrackLinkObj.GetSuit(iRefHitman);"

FUNCTION = """
	// R&R: forget the alert doubt
	function RRAlertClear() {
		fRRASusp = 0.0;
		bRRANear = false;
		bRRAInfo = false;
	}

	// R&R: alert level up (or a blown outfit) -> a guard who sees 47 in a disguise close by sees through it
	function RRAlertPoll() {
		if (iStatus != 0)
			return;
		int iRRARange = Com.GetSceneInt("RR_AlertRange");
		if (iRRARange <= 0) {
			RRAlertClear();
			return;
		}
		if (!bHitmanVisible) {
			RRAlertClear();
			return;
		}
		%(suit)s
		if (sRRA47 == "Hero") {
			RRAlertClear();
			return;
		}
		float fRRANow = System.GetTime();
		float fRRAdt = fRRANow - fRRALast;
		fRRALast = fRRANow;
		float fRRARange = iRRARange;
		fRRARange = fRRARange / 100.0;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > fRRARange) {
			RRAlertClear();
			return;
		}
		if (!bRRANear) {
			bRRANear = true;
			return;
		}
		if (fRRAdt > 3.0)
			fRRAdt = 3.0;
		fRRASusp = fRRASusp + fRRAdt;
		int iRRASpot = Com.GetSceneInt("RR_AlertSpotMs");
		float fRRASpot = iRRASpot;
		fRRASpot = fRRASpot / 1000.0;
		if (!bRRAInfo) {
			if (fRRASusp > fRRASpot / 2.0) {
				TrackLinkObj.DisplayWarning("AllLevels/Warnings/RRAlertDoubt", 1, 0.0, 0.0, 0.0);
				System.print("RRALERT doubt");
				bRRAInfo = true;
				// the hint always comes a poll before he acts: one poll can be 3 s, longer than both times at level 2
				// (1.5 s) or in a blown outfit (0.8 s), and the two texts came in the same moment (12-25)
				fRRASusp = fRRASpot / 2.0;
				return;
			}
		}
		if (fRRASusp > fRRASpot) {
			TrackLinkObj.DisplayWarning("AllLevels/Warnings/RRAlertSpotted", 1, 0.0, 0.0, 0.0);
			System.print("RRALERT spotted");
			Com.SetSceneInt("RR_DressSeen", 1);
			RRAlertClear();
			NewTarget(iRefHitman);
			switchAbsDerivedState(AttackTarget);
		}
	}
"""

BARK_FUNC = "\n\t// R&R: guard small talk - a relaxed guard remarks on 47 when he comes close"

def _fix(text, s):
    return s.replace("\n", "\r\n" if "\r\n" in text else "\n")

def patch_texts(texts):
    """texts: {member: str} of the small-talk-patched guard scripts (maybe also enforcers_all-patched).
    Returns {member: str} with the alert poll added; {} if Guard.sdl has no small talk."""
    guard = [n for n in texts if n.lower().endswith("/guard.sdl")]
    if not guard or "function RRBarkPoll()" not in texts[guard[0]]: return {}
    out = {}
    for n, t in texts.items():
        if "RRAlertPoll" in t: continue
        if n == guard[0]:
            a = t.index("string     sRRBark;")
            a = t.index("\n", a) + 1
            t = t[:a] + _fix(t, MEMBERS) + t[a:]
            b = t.index(_fix(t, BARK_FUNC))
            t = t[:b] + _fix(t, FUNCTION % {"suit": SUIT_LINE}) + t[b:]
        if t.count("RRBarkPoll();"):
            t = t.replace("RRBarkPoll();", "RRBarkPoll(); RRAlertPoll();")
            out[n] = t
    return out
