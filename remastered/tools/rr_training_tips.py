"""Remastered and Restored: C0_1 training tips that explain the controls (switch `training_tips`).

The tip texts, triggers and display times live in tasks/notes/training-tips.md (one table, edited by the owner); this
module reads that table at build time and
  - adds the texts to Setup/locale.zip's resources.xml as C0_1/Briefing/RRTips/<id>K (keyboard) and <id>P (pad),
  - patches C0_1's MissionControl.sdl, the trainer's script: after his lines for a room (state EnterRoom) or for a
    picked-up item (state pickup), RRRoomTips() / RRItemTips() post that room's / item's tips one after the other
    (scene int RR_TipShow = tip number * 2 + 1 for the pad text, then wait the tip's seconds),
  - patches C0_1's Dummy.sdl (the training dummies: actors that never die, idle loop): a dummy picks the posted tip
    up and shows it in the HUD info box (TrackLinkObj.DisplayInfo, like the game's own info messages). Not the
    trainer's subtitle line: Dialog.ShowText is voice driven and shows nothing for a text-only resource (A2 run).
Once per profile: tip <id> is skipped when scene int RR_Tip_<id> is set. c47menu (training_tips.rs) sets those from
c47menu.ini [TrainingTips] when the level starts (scene int RR_TipsLevel = 1 tells it this is the training; it
answers RR_TipsReady = 1), and saves every RR_Tip_<id> the script sets. Without c47menu the script waits 3 s for
RR_TipsReady and then goes on: tips show once per visit. Scene int RR_InputPad (c47menu: the pad was the last input
device) picks the <id>P text when it exists.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(os.path.dirname(HERE), "tasks", "notes", "training-tips.md")
if not os.path.exists(TABLE):                     # the installer bundle: package_nexus --add-data puts a copy next to the modules
    TABLE = os.path.join(HERE, "training-tips.md")
PFX = "C0_1/Briefing/RRTips/"
MEMBER = "Scripts/C0_Training/MissionControl.sdl"

def tips(path=TABLE):
    """[(id, kind, [names], secs, keyboard text, pad text)] from the markdown table."""
    out = []
    with open(path, encoding="utf-8") as f: lines = f.read().splitlines()
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] in ("id", "") or set(cells[0]) <= set("-"): continue
        tid, trig, secs, kb, pad = cells[:5]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", tid) or ":" not in trig: continue
        for one in trig.split(";"):                      # "room:X; item:A,B" = either one (the tip still shows once)
            kind, names = one.strip().split(":", 1)
            assert kind in ("room", "item"), "training-tips.md: trigger %r" % one
            out.append((tid, kind, [n.strip() for n in names.split(",") if n.strip()], float(secs), kb, pad))
    assert out, "training-tips.md: no tips found"
    return out

def _xml(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").encode("latin-1", "replace")

LOCALE_ANCHOR = re.compile(rb'<folder id="C0_1">\s*<folder id="Briefing">')

def locale_xml(x, path=TABLE):
    """resources.xml bytes with the RRTips folder (None = anchor not found / already there)."""
    if b'<folder id="RRTips">' in x: return None
    m = list(LOCALE_ANCHOR.finditer(x))
    if len(m) != 1: return None
    res = b""
    done = set()
    for tid, kind, names, secs, kb, pad in tips(path):
        if tid in done: continue
        done.add(tid)
        res += b'<resource id="%sK">\n<string>%s</string>\n</resource>\n' % (tid.encode(), _xml(kb))
        if pad: res += b'<resource id="%sP">\n<string>%s</string>\n</resource>\n' % (tid.encode(), _xml(pad))
    return x[:m[0].end()] + b'<folder id="RRTips">' + res + b"</folder>\n" + x[m[0].end():]

FUNCTIONS = """
	// R&R training_tips: one tip, once per profile (scene int RR_Tip_<id>; c47menu keeps them in c47menu.ini).
	// A plain script cannot show text-only lines (Dialog.ShowText is voice driven, the subtitle stays empty), so the
	// tip goes to the HUD info box through a training dummy (Dummy.sdl RRShowTip): scene int RR_TipShow = n*2 + pad.
	function RRTip(string sRRId, int iRRNum, float fRRSecs)
	{
		float fRRW = 0.0;
		int iRRCode = iRRNum * 2;
		if (Com.GetSceneInt("RR_Tip_" # sRRId) != 0)
			return;
		while (Com.GetSceneInt("RR_TipsReady") == 0 && fRRW < 3.0) {
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		if (Com.GetSceneInt("RR_Tip_" # sRRId) != 0)
			return;
		if (Com.GetSceneInt("RR_InputPad") != 0) {
			if (Dialog.ResourceExists("%(pfx)s" # sRRId # "P"))
				iRRCode = iRRCode + 1;
		}
		fRRW = 0.0;
		while (Com.GetSceneInt("RR_TipShow") != 0 && fRRW < 2.0) {
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		Com.SetSceneInt("RR_Tip_" # sRRId, 1);
		Com.SetSceneInt("RR_TipShow", iRRCode);
		System.print("RRTIP " # sRRId # " " # iRRCode);
		sleep(fRRSecs);
	}

	function RRRoomTips()
	{
%(rooms)s	}

	function RRItemTips()
	{
%(items)s	}
"""

DUMMY = "Scripts/C0_Training/Dummy.sdl"
DUMMY_FUNC = """
	// R&R training_tips: show the tip MissionControl posted (scene int RR_TipShow = n*2 + pad) in the HUD info box
	function RRShowTip(int iRRCode)
	{
%(cases)s	}

	state Idle() {
		int iRRTip = 0;
		while (1) {
			iRRTip = Com.GetSceneInt("RR_TipShow");
			if (iRRTip != 0) {
				Com.SetSceneInt("RR_TipShow", 0);
				RRShowTip(iRRTip);
			}
			sleep(0.25);
		}
	}
"""
DUMMY_ANCHOR = "\tstate Idle() {\n\t\tsleep(10.0);\n\t}\n"

def patch_dummy(t, path=TABLE):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = re.sub(r"[ \t]+\n", "\n", t.replace("\r\n", "\n"))
    if "RRShowTip" in t: return t.replace("\n", nl)
    assert t.count(DUMMY_ANCHOR) == 1, "Dummy.sdl not as expected"
    rows = {r[0]: r for r in tips(path)}
    cases = ""
    for n, tid in enumerate(tip_ids(path), 1):
        for code, suf in ((2 * n, "K"), (2 * n + 1, "P" if rows[tid][5] else "K")):
            cases += ('\t\tif (iRRCode == %d) {\n\t\t\tSystem.print("RRTIPSHOW %s%s");\n'
                      '\t\t\tTrackLinkObj.DisplayInfo("%s%s%s", 1, 0.0, 0.0, 0.0);\n\t\t}\n') % (code, tid, suf, PFX, tid, suf)
    t = t.replace(DUMMY_ANCHOR, (DUMMY_FUNC % {"cases": cases}).lstrip("\n"))
    return t.replace("\n", nl)

def _calls(rows, var):
    num = {tid: n for n, tid in enumerate(tip_ids(), 1)}
    by = {}
    for tid, kind, names, secs, kb, pad in rows:
        for n in names: by.setdefault(n, []).append((tid, secs))
    s = ""
    for n, ts in by.items():
        s += '\t\tif (%s == "%s") {\n' % (var, n)
        for tid, secs in ts: s += '\t\t\tRRTip("%s", %d, %.1f);\n' % (tid, num[tid], secs)
        s += "\t\t}\n"
    return s

FUNC_ANCHOR = "\tstate ShowerRoom_Redressed()"
CTOR_ANCHOR = "\t\tSetStartState(idle);\n"
ROOM_ANCHOR = "\t\t\t\ti++;\n\t\t\t}\n\n\t\t}\n\t\tswitchState(idle);\n\n\n\t}\n\n\tstate EnterRoom0()"
ITEM_ANCHOR = "\t\t\t\ti++;\n\t\t\t}\n\n\t\t\tswitchState(CloseCombatCourse_patience);\n"

def patch_text(t, path=TABLE):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRRoomTips" in t: return t.replace("\n", nl)
    t = re.sub(r"[ \t]+\n", "\n", t)
    for a in (FUNC_ANCHOR, CTOR_ANCHOR, ROOM_ANCHOR, ITEM_ANCHOR):
        assert t.count(a) == 1, "MissionControl.sdl not as expected: " + a.strip()[:50]
    rows = tips(path)
    funcs = FUNCTIONS % {"pfx": PFX, "rooms": _calls([r for r in rows if r[1] == "room"], "RoomName"),
                         "items": _calls([r for r in rows if r[1] == "item"], "ItemName")}
    t = t.replace(FUNC_ANCHOR, funcs.lstrip("\n") + "\n\n" + FUNC_ANCHOR)       # functions before the first state
    t = t.replace(CTOR_ANCHOR, CTOR_ANCHOR + '\t\tCom.SetSceneInt("RR_TipsLevel", 1);\t// R&R training_tips: c47menu loads the seen tips\n')
    t = t.replace(ROOM_ANCHOR, ROOM_ANCHOR.replace("\t\t\t\ti++;\n\t\t\t}\n\n\t\t}", "\t\t\t\ti++;\n\t\t\t}\n\t\t\tRRRoomTips();\n\n\t\t}", 1))
    t = t.replace(ITEM_ANCHOR, "\t\t\t\ti++;\n\t\t\t}\n\t\t\tRRItemTips();\n\n\t\t\tswitchState(CloseCombatCourse_patience);\n")
    return t.replace("\n", nl)

def patch(tag, read, names):
    if tag != "C0_1": return {}
    out = {}
    for n in names:
        if n == MEMBER: out[n] = patch_text(read(n).decode("latin-1")).encode("latin-1")
        elif n == DUMMY: out[n] = patch_dummy(read(n).decode("latin-1")).encode("latin-1")
    return out

def tip_ids(path=TABLE):
    return sorted(set(r[0] for r in tips(path)))
