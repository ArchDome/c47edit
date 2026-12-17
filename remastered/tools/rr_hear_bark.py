"""Remastered and Restored: a guard who goes to look at a noise says so first (feature `hear_bark`; owner 2026-12-08:
"guards who investigate first say something like, hmm what was that?").

C47's speech has no such line (Setup/locale.zip: guards only have Action / IntoAlarm / Provocation / Repel / GoAway /
NoEntrance / Shot / Frisk). Blood Money's generic guards have one set for an interesting sound:
Streams/Dialog/AllLevels/Oneliners/Generic/Guards/Audios/Interesting/All_G_G_A_Interest_0nG.wav, in the owner's
extracted audio (HitmanAudioTool "Hitman Games Audio/H Blood Money", never in git). Like rr_voice's Lee Hong lines
they are converted to the game's speech format and appended to Sounds/Speech/English.idx + .bin as the global
resources AllLevels/GuardsHear/Interest/1G..3G, with subtitles in Setup/locale.zip (the texts are guesses: the lines
were not transcribed - owner, please check them).

Guard.sdl (on top of rr_coin's Msg_Sound case 21, the coin / thrown-item landing): right where an idle guard who
could not see 47 starts to walk over (System.print("RRCOIN")), RRHearBark() says one of the lines with
Dialog.OneLiner (an in-world one-liner with its subtitle, as rr_guard_curses / C2_2 Enemy.sdl). Once per noise: the
landing is posted to every guard in range in one go (coin.rs sound_event), so a level-wide cooldown (scene float
RR_HearBarkNext, 4 s) lets the first guard who reacts speak and nobody else; never over another in-world line
(RR_SpeechUntil). No line in the speech pack (source audio missing) = silent, as before.
"""
import os, re
import rr_voice

SRC_DIRS = [os.path.join(rr_voice.C47, "editors", "HitmanAudioTool_v1.0.1", "Hitman Games Audio", "H Blood Money",
                         "Streams", "Dialog", "AllLevels", "Oneliners", "Generic", "Guards", "Audios", "Interesting"),
            r"J:\GameDev\C47\editors\HitmanAudioTool_v1.0.1\Hitman Games Audio\H Blood Money\Streams\Dialog\AllLevels"
            r"\Oneliners\Generic\Guards\Audios\Interesting",
            os.path.join(rr_voice.C47, "mod", "assets", "voice")]
PREFIX = "AllLevels/GuardsHear/Interest/"
# (resource, source wav, subtitle)
LINES = [("1G", "All_G_G_A_Interest_01G.wav", "Huh? What was that?"),
         ("2G", "All_G_G_A_Interest_02G.wav", "What was that?"),
         ("3G", "All_G_G_A_Interest_03G.wav", "Hm? What's that?")]
LOCALE_ANCHOR = b'<folder id="GuardsEuropeans">'

def find(name):
    for d in SRC_DIRS:
        p = os.path.join(d, name)
        if os.path.isfile(p): return p
    return None

def available(): return all(find(w) for _, w, _ in LINES)

def entry_name(res): return (PREFIX + res).replace("/", "_") + ".wav"

def pack_speech(fresh_dir, out_dir):
    """Append the lines to out_dir's Sounds/Speech/English.idx + .bin (copied from fresh_dir first when out_dir has
    none yet, e.g. rr_voice added nothing). Returns the number of entries added."""
    src = os.path.join(fresh_dir, "Sounds", "Speech"); dst = os.path.join(out_dir, "Sounds", "Speech")
    base = dst if os.path.isfile(os.path.join(dst, "English.idx")) and os.path.isfile(os.path.join(dst, "English.bin")) else src
    idx = open(os.path.join(base, "English.idx"), "rb").read().decode("latin-1")
    names = {m.group(1) for m in re.finditer(r"\s(\S+\.wav)\s*$", idx, re.M)}
    new = [(entry_name(r), find(w)) for r, w, _ in LINES if entry_name(r) not in names]
    if not new or any(p is None for _, p in new): return 0
    os.makedirs(dst, exist_ok=True)
    if base is src:
        import shutil
        shutil.copy2(os.path.join(src, "English.bin"), os.path.join(dst, "English.bin"))
    add = ""
    with open(os.path.join(dst, "English.bin"), "ab") as f:
        for name, p in new:
            w = rr_voice.speech_wav(p); f.write(w); add += rr_voice.idx_line(len(w), name)
    if not idx.endswith("\r\n"): idx += "\r\n"
    open(os.path.join(dst, "English.idx"), "wb").write((idx + add).encode("latin-1"))
    return len(new)

def locale_xml(x):
    """resources.xml bytes with the lines' subtitles added (None = anchor not found / already there)."""
    if b'<folder id="GuardsHear">' in x or x.count(LOCALE_ANCHOR) != 1: return None
    res = b"".join(b'<resource id="%s">\n<string>%s</string>\n<file/>\n</resource>\n' % (r.encode(), t.encode()) for r, _, t in LINES)
    extra = b'<folder id="GuardsHear"><folder id="Interest">' + res + b'</folder>\n</folder>\n'
    return x.replace(LOCALE_ANCHOR, extra + LOCALE_ANCHOR)

FUNCTION = """
	// R&R hear_bark (rr_hear_bark.py): the first guard who goes to look at a noise says "what was that?" (once per noise)
	function RRHearBark() {
		float fRRNow = System.GetTime();
		if (fRRNow < Com.GetSceneFloat("RR_HearBarkNext"))
			return;
		if (fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		Com.SetSceneFloat("RR_HearBarkNext", fRRNow + 4.0);
		int iRRNum = System.random() * %(n)d.0;
		iRRNum = iRRNum + 1;
		if (iRRNum > %(n)d)
			iRRNum = %(n)d;
		string sRRHear = "%(pfx)s" # iRRNum # "G";
		if (!Dialog.ResourceExists(sRRHear))
			return;
		System.print("RRHEARBARK " # sRRHear);
		Dialog.OneLiner(sRRHear);
	}
""" % {"n": len(LINES), "pfx": PREFIX}
CALL_AT = 'System.print("RRCOIN");'

def _after_constructor(t):
    c = t.index("constructor()"); i = t.index("{", c); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return j + 1
    raise ValueError("constructor")

def patch_guard(t):
    """Guard.sdl text after rr_coin: the function + its call where the guard starts to walk over."""
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRHearBark" in t or t.count(CALL_AT) != 1: return t.replace("\n", nl)
    i = t.index(CALL_AT); ind = t[t.rindex("\n", 0, i) + 1:i]
    t = t[:i] + "RRHearBark();\n" + ind + t[i:]
    k = _after_constructor(t)
    return (t[:k] + FUNCTION + t[k:]).replace("\n", nl)

def patch(tag, read, names):
    """read(member) -> bytes (after rr_coin). Returns {Guard.sdl member: bytes} or {}."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "R&R coin" in t and "RRHearBark" not in t: out[n] = patch_guard(t).encode("latin-1")
    return out
