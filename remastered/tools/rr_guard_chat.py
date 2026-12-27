"""Remastered and Restored: C4_1 - the Colombian soldiers' cut two-man banter (switch `guard_chat`, needs
`guard_small_talk`: it uses that feature's idle / patrol hooks).

C4_1/Dialog/Guard/1..4 are four voiced two-line exchanges between two soldiers (1GA, then 2GB; subtitles in
Setup/locale.zip) that no script plays. There are no fixed guard pairs in the level data, so soldiers pair up at run
time: wherever rr_small_talk calls RRBarkPoll() (a relaxed guard idling, stepping through a patrol animation or walking
to his next waypoint), RRChatPoll() runs first:
  - only relaxed (iStatus 0) soldiers in a Colombian outfit, 47 within 15 m (someone to overhear it), no other in-world
    line running, level-wide gap of 60-120 s between exchanges, each exchange once (scene int RR_ChatSet = last used);
  - a soldier with nobody to talk to advertises himself (scene int RR_ChatSeek = his ref, RR_ChatSeekT = time); a
    second soldier within 5 m of a fresh (< 10 s) advertiser answers (RR_ChatReply = his ref); at his next poll the
    advertiser starts the exchange with whoever answered last. Only the advertiser starts: 2026-12-03 in game, when
    the answerer started it, two soldiers answered the same advertiser in one frame and both said line 1.
State RRChat: he stops and looks at his partner, says line 1 (in-world, no dialog camera), the partner says line 2
(the partner is only the dialog actor - he goes on with whatever he was doing), then back to his Guard state.
"""
import re

PFX = "C4_1/Dialog/Guard/"
SETS = 4

MEMBERS = """
	// R&R guard_chat
	int        iRRChatPartner = 0;
"""

FUNCTION = """
	// R&R guard_chat: pair up with a nearby soldier for one of the cut two-line exchanges
	function RRChatPoll() {
		if (iStatus != 0)
			return;
		if (!sGuardDress.contains("Columbian"))
			return;
		if (Com.GetSceneInt("RR_ChatSet") >= %(sets)d)
			return;
		float fRRNow = System.GetTime();
		if (fRRNow < Com.GetSceneFloat("RR_ChatNext"))
			return;
		if (fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 15.0)
			return;
		int iRRSeek = Com.GetSceneInt("RR_ChatSeek");
		float fRRSeekT = Com.GetSceneFloat("RR_ChatSeekT");
		int iRRReply = Com.GetSceneInt("RR_ChatReply");
		if (iRRSeek == iRefThis && iRRReply != 0 && iRRReply != iRefThis && fRRNow - fRRSeekT < 10.0) {
			// I advertised and someone answered: I start (only the advertiser starts, so one exchange at a time)
			Com.SetSceneInt("RR_ChatSeek", 0);
			Com.SetSceneInt("RR_ChatReply", 0);
			if (TrackLinkObj.IsDeadBody(iRRReply))
				return;
			if (TrackLinkObj.GetDistanceToObject(iRRReply) > 5.0)
				return;
			float fRRNext = fRRNow + 60.0 + System.random() * 60.0;
			Com.SetSceneFloat("RR_ChatNext", fRRNext);
			iRRChatPartner = iRRReply;
			switchAbsDerivedState(RRChat);
		}
		bool bRRFresh = false;
		if (iRRSeek != 0 && iRRSeek != iRefThis && fRRNow - fRRSeekT < 10.0)
			bRRFresh = true;
		if (bRRFresh) {
			if (TrackLinkObj.IsDeadBody(iRRSeek))
				bRRFresh = false;
		}
		if (!bRRFresh) {
			if (iRRSeek != iRefThis)
				Com.SetSceneInt("RR_ChatReply", 0);
			Com.SetSceneInt("RR_ChatSeek", iRefThis);
			Com.SetSceneFloat("RR_ChatSeekT", fRRNow);
			return;
		}
		if (TrackLinkObj.GetDistanceToObject(iRRSeek) > 5.0)
			return;
		// answer the advertiser (several may answer in one frame: the last write wins, he starts with that one)
		Com.SetSceneInt("RR_ChatReply", iRefThis);
	}
""" % {"sets": SETS}

STATE = """	// R&R guard_chat: one exchange, in-world
	state RRChat() {
		int iRRSet = Com.GetSceneInt("RR_ChatSet") + 1;
		string sRRA = "%(pfx)s" # iRRSet # "/1GA";
		string sRRB = "%(pfx)s" # iRRSet # "/2GB";
		int iRRMe = iRefThis;
		int iRRYou = iRRChatPartner;
		float fRRT;
		float fRRU;
		Com.SetSceneInt("RR_ChatSet", iRRSet);
		StopPath();
		TrackLinkObj.LookAt(iRRYou);
		Dialog.SetActorA(iRRMe);
		Dialog.SetActorB(0);
		System.print("RRSAY " # sRRA);
		fRRT = Dialog.ShowText(sRRA);
		fRRU = System.GetTime() + fRRT + 0.3;
		Com.SetSceneFloat("RR_SpeechUntil", fRRU);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fRRT);
		sleep(0.3);
		if (!TrackLinkObj.IsDeadBody(iRRYou)) {
			Dialog.SetActorA(0);
			Dialog.SetActorB(iRRYou);	// a ...B line is spoken by dialog actor B (DialogScript: "Unable to locate actor B")
			System.print("RRSAY " # sRRB);
			fRRT = Dialog.ShowText(sRRB);
			fRRU = System.GetTime() + fRRT;
			Com.SetSceneFloat("RR_SpeechUntil", fRRU);
			Com.SetSceneInt("RR_SubOwner", iRefThis);
			sleep(fRRT);
		}
		// the subtitle comes off only if it is still ours (RR_SubOwner, as rr_trespass / rr_free_speech; Antigravity 12-25)
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		TrackLinkObj.LookAt(0);
		switchAbsDerivedState(Guard);
	}

""" % {"pfx": PFX}

MAIN_HANDLER = re.compile(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)\s*\{\n")

def _after_constructor(t):
    c = t.index("constructor()"); i = t.index("{", c); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return j + 1
    raise ValueError("constructor")

def patch_guard(t):
    a = re.search(r"\n\tint\s+rDeadBody;[^\n]*\n", t); assert a, "rDeadBody member"
    t = t[:a.end()] + MEMBERS + t[a.end():]
    k = _after_constructor(t)
    t = t[:k] + FUNCTION + t[k:]                       # before RRBarkPoll (also right after the constructor)
    hs = list(MAIN_HANDLER.finditer(t)); assert hs, "Guard main handleEvent"
    i = hs[-1].start() + 1
    return t[:i] + STATE + t[i:]

def patch(tag, read, names):
    """C4_1 only. Every guard script that calls RRBarkPoll() (rr_small_talk, already applied) calls RRChatPoll() first."""
    if tag != "C4_1": return {}
    out = {}
    for n in names:
        if not n.lower().endswith(".sdl"): continue
        t0 = read(n).decode("latin-1")
        if "RRChatPoll" in t0 or "RRBarkPoll();" not in t0 and not n.lower().endswith("/guard.sdl"): continue
        nl = "\r\n" if "\r\n" in t0 else "\n"; t = t0.replace("\r\n", "\n")
        if n.lower().endswith("/guard.sdl"):
            if "function RRBarkPoll()" not in t: return {}          # small talk not applied: no hooks to ride on
            t = patch_guard(t)
        t = t.replace("RRBarkPoll();", "RRChatPoll(); RRBarkPoll();")
        out[n] = t.replace("\n", nl).encode("latin-1")
    return out
