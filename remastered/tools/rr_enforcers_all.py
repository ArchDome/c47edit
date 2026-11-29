"""Remastered and Restored: enforcers in every mission (switch `enforcers_all`, EXPERIMENTAL, off by default).

Hitman-WoA-style "colleagues": a guard wearing the SAME outfit as 47's disguise gets suspicious when 47 lingers within
4 m in view - a HUD hint after ~1.5 s ("keep your distance"), after ~5 s he sees through the disguise and attacks.
Other guards keep accepting the disguise as before. This makes levels where you walk among your outfit's guards
(C2 sailors, C4 soldiers, C5 SWAT) much harder, hence off by default.

Built on the small-talk patch (switch `guard_small_talk`, which needs `script_size_limit`): it adds RRColleaguePoll()
next to every RRBarkPoll() call (the relaxed-idle loop, patrol animations, waypoint walks and 47's footsteps), so the
same guards poll at the same moments. Suspicion ACCUMULATES the time between polls (max 3 s per poll) while 47 stays
near, like the C1_4 enforcers (rr_enforcers.py); out of sight, further than 4 m or another outfit clears it.
GSC notes: && evaluates every operand, so the checks are separate ifs; no string # float.
"""
LOCALE = [("RRColleague", "A guard in the same uniform is looking at you closely - keep your distance."),
          ("RRColleagueSpotted", "A guard saw through your disguise!")]
LOCALE_ANCHOR = b'<resource id="AlertedByShooting">'        # AllLevels/Warnings (unique in resources.xml)

MEMBERS = """	// R&R colleague suspicion (enforcers in every mission)
	float      fRRCSusp = 0.0;
	float      fRRCLast = -100.0;
	bool       bRRCNear = false;
	bool       bRRCInfo = false;
"""

# the suit line is on its own so tests can replace it (tests/test_enforcers_all.py)
SUIT_LINE = "string sRRC47 = TrackLinkObj.GetSuit(iRefHitman);"

FUNCTION = """
	// R&R: forget the colleague suspicion
	function RRColleagueClear() {
		fRRCSusp = 0.0;
		bRRCNear = false;
		bRRCInfo = false;
	}

	// R&R: a guard in the same outfit as 47's disguise sees through it if 47 lingers within 4 m
	function RRColleaguePoll() {
		if (iStatus != 0)
			return;
		if (!bHitmanVisible) {
			RRColleagueClear();
			return;
		}
		%(suit)s
		if (sRRC47 == "Hero") {
			RRColleagueClear();
			return;
		}
		if (sRRC47 != sGuardDress) {
			RRColleagueClear();
			return;
		}
		float fRRCNow = System.GetTime();
		float fRRCdt = fRRCNow - fRRCLast;
		fRRCLast = fRRCNow;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 4.0) {
			RRColleagueClear();
			return;
		}
		if (!bRRCNear) {
			bRRCNear = true;
			return;
		}
		if (fRRCdt > 3.0)
			fRRCdt = 3.0;
		fRRCSusp = fRRCSusp + fRRCdt;
		if (!bRRCInfo) {
			if (fRRCSusp > 1.5) {
				TrackLinkObj.DisplayWarning("AllLevels/Warnings/RRColleague", 1, 0.0, 0.0, 0.0);
				System.print("RRCOLLEAGUE hint");
				bRRCInfo = true;
			}
		}
		if (fRRCSusp > 5.0) {
			TrackLinkObj.DisplayWarning("AllLevels/Warnings/RRColleagueSpotted", 1, 0.0, 0.0, 0.0);
			System.print("RRCOLLEAGUE spotted");
			RRColleagueClear();
			NewTarget(iRefHitman);
			switchAbsDerivedState(AttackTarget);
		}
	}
"""

BARK_FUNC = "\n\t// R&R: guard small talk - a relaxed guard remarks on 47 when he comes close"

def _fix(text, s):
    return s.replace("\n", "\r\n" if "\r\n" in text else "\n")

def patch_texts(texts):
    """texts: {member: str} of the small-talk-patched guard scripts (Guard.sdl + derived ones with hooks).
    Returns {member: str} with the colleague poll added; {} if Guard.sdl has no small talk."""
    guard = [n for n in texts if n.lower().endswith("/guard.sdl")]
    if not guard or "function RRBarkPoll()" not in texts[guard[0]]: return {}
    out = {}
    for n, t in texts.items():
        if "RRColleaguePoll" in t: continue
        if n == guard[0]:
            # members after the small-talk members; functions just before RRBarkPoll's (defined before every use)
            a = t.index("string     sRRBark;")
            a = t.index("\n", a) + 1
            t = t[:a] + _fix(t, MEMBERS) + t[a:]
            b = t.index(_fix(t, BARK_FUNC))
            t = t[:b] + _fix(t, FUNCTION % {"suit": SUIT_LINE}) + t[b:]
        k = t.count("RRBarkPoll();")
        if k:
            t = t.replace("RRBarkPoll();", "RRBarkPoll(); RRColleaguePoll();")
            out[n] = t
    return out
