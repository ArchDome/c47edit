"""Remastered and Restored: C0_1 training tips that explain the controls (switch `training_tips`).

The tip texts, triggers and display times live in tasks/notes/training-tips.md (one table, edited by the owner); this
module reads that table at build time and
  - adds the texts to Setup/locale.zip's resources.xml as C0_1/Briefing/RRTips/<id>K (keyboard) and <id>P (pad),
  - patches C0_1's MissionControl.sdl, the trainer's script: after his lines for a room (state EnterRoom) or for a
    picked-up item (state pickup), RRRoomTips() / RRItemTips() show that room's / item's tips one after the other in
    the same subtitle line (Dialog.ShowText, held for the tip's seconds, then Dialog.RemoveText).
Once per profile: tip <id> is skipped when scene int RR_Tip_<id> is set. c47menu (training_tips.rs) sets those from
c47menu.ini [TrainingTips] when the level starts (scene int RR_TipsLevel = 1 tells it this is the training; it
answers RR_TipsReady = 1), and saves every RR_Tip_<id> the script sets. Without c47menu the script waits 3 s for
RR_TipsReady and then goes on: tips show once per visit. Scene int RR_InputPad (c47menu: the pad was the last input
device) picks the <id>P text when it exists.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(os.path.dirname(HERE), "tasks", "notes", "training-tips.md")
PFX = "C0_1/Briefing/RRTips/"
MEMBER = "Scripts/C0_Training/MissionControl.sdl"

def tips(path=TABLE):
    """[(id, kind, [names], secs, keyboard text, pad text)] from the markdown table."""
    out = []
    for line in open(path, encoding="utf-8").read().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] in ("id", "") or set(cells[0]) <= set("-"): continue
        tid, trig, secs, kb, pad = cells[:5]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", tid) or ":" not in trig: continue
        kind, names = trig.split(":", 1)
        assert kind in ("room", "item"), "training-tips.md: trigger %r" % trig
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
    for tid, kind, names, secs, kb, pad in tips(path):
        res += b'<resource id="%sK">\n<string>%s</string>\n</resource>\n' % (tid.encode(), _xml(kb))
        if pad: res += b'<resource id="%sP">\n<string>%s</string>\n</resource>\n' % (tid.encode(), _xml(pad))
    return x[:m[0].end()] + b'<folder id="RRTips">' + res + b"</folder>\n" + x[m[0].end():]

FUNCTIONS = """
	// R&R training_tips: one tip, once per profile (scene int RR_Tip_<id>; c47menu keeps them in c47menu.ini)
	function RRTip(string sRRId, float fRRSecs)
	{
		if (Com.GetSceneInt("RR_Tip_" # sRRId) != 0)
			return;
		float fRRW = 0.0;
		while (Com.GetSceneInt("RR_TipsReady") == 0 && fRRW < 3.0) {
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		if (Com.GetSceneInt("RR_Tip_" # sRRId) != 0)
			return;
		string sRRRes = "%(pfx)s" # sRRId # "K";
		if (Com.GetSceneInt("RR_InputPad") != 0) {
			if (Dialog.ResourceExists("%(pfx)s" # sRRId # "P"))
				sRRRes = "%(pfx)s" # sRRId # "P";
		}
		Com.SetSceneInt("RR_Tip_" # sRRId, 1);
		System.print("RRTIP " # sRRRes);
		Dialog.ShowText(sRRRes);
		sleep(fRRSecs);
		Dialog.RemoveText();
		sleep(0.5);
	}

	function RRRoomTips()
	{
%(rooms)s	}

	function RRItemTips()
	{
%(items)s	}
"""

def _calls(rows, var):
    by = {}
    for tid, kind, names, secs, kb, pad in rows:
        for n in names: by.setdefault(n, []).append((tid, secs))
    s = ""
    for n, ts in by.items():
        s += '\t\tif (%s == "%s") {\n' % (var, n)
        for tid, secs in ts: s += '\t\t\tRRTip("%s", %.1f);\n' % (tid, secs)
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
    return {n: patch_text(read(n).decode("latin-1")).encode("latin-1") for n in names if n == MEMBER}

def tip_ids(path=TABLE):
    return [r[0] for r in tips(path)]
