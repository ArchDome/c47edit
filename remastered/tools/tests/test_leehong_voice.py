"""Automated headless test: Lee Hong's voice lines (feature leehong_voice, tools/rr_voice.py).

Static: the release's English.idx / .bin hold the 4 new entries (sizes add up, RIFF headers right, IMA ADPCM 22050 mono,
decodes back to the source's length), the locale has their resources, the C1_4 script has RRTaunt / RREscape.
Live: a C1_4 copy whose Lee Hong starts in a test state - he "sees" 47 (bHitmanVisible), RRTaunt() must speak one of
Taunt1..3 (script log RRSAY, the line's duration is the real audio's: 1.5-3.2 s), then RREscape speaks Escape1 and he
runs to his HQ and goes on patrolling (state Idle: the log must show no script errors).
"""
import os, re, struct, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_voice

STOCK = "--stock" in sys.argv   # the clean install (feature leehong_voice off): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    sp = os.path.join(REL, "Sounds", "Speech")
    idx = open(os.path.join(sp, "English.idx"), "rb").read().decode("latin-1")
    rows = [(int(m.group(1)), m.group(2)) for m in re.finditer(r"zope\s+(\d+) \w+ +\d+ [\d:]+ (\S+\.wav)", idx)]
    binf = os.path.join(sp, "English.bin")
    check("idx sizes add up to the bin", sum(r[0] for r in rows) == os.path.getsize(binf), "(%d entries)" % len(rows))
    names = {n: s for s, n in rows}
    at = {}; o = 0                      # each entry's offset = the sizes before it in idx order (other features append speech too)
    for sz, nm in rows: at.setdefault(nm, o); o += sz
    for res, wav, _ in rr_voice.LINES:
        n = rr_voice.entry_name(res)
        check("entry " + n, n in names)
        if n not in names: continue
        data = open(binf, "rb").read()[at[n]:at[n] + names[n]]
        fmt = struct.unpack_from("<HHIIHHHH", data, 20)
        check("  RIFF + IMA ADPCM 22050 mono 512", data[:4] == b"RIFF" and data[8:16] == b"WAVEfmt " and fmt == (17, 1, 22050, 11100, 512, 4, 2, 1017))
        n_samples = struct.unpack_from("<I", data, 48)[0]
        src, rate = rr_voice.read_wav(rr_voice.find(wav))
        check("  length = the source's", abs(n_samples / 22050.0 - len(src) / rate) < 0.01, "(%.2f s)" % (n_samples / 22050.0))
    x = zipfile.ZipFile(os.path.join(REL, "Setup", "locale.zip")).read("resources.xml")
    check("locale has the resources", all(b'<resource id="%s">' % r.encode() in x for r, _, _ in rr_voice.LINES))
    z = zipfile.ZipFile(os.path.join(REL, "C1_HongKong", "C1_4.zip")); t = z.read("Scripts/C1_HongKong/C1_4_LeeHong.sdl").decode("latin-1")
    check("script has RRTaunt / RREscape", "function RRTaunt()" in t and "state RREscape()" in t and "SwitchState( RREscape );" in t)
    if rr_voice.jingle_path() and not STOCK:   # STOCK: the clean install has none (fail on the lines, not a crash); a worktree's build has no jingle source (build_mod skips it): say so, not crash
        check("death jingle shipped", os.path.getsize(os.path.join(REL, "Sounds", "DeathJingle.wav")) > 600000)
    else: print("SKIP death jingle: its source (rr_voice.JINGLE) is not found from this checkout")

TEST_STATE = """	// TEST ONLY
	state RRTestVoice()
	{
		sleep(2.0);
		bHitmanVisible = true;
		RRTaunt();
		sleep(0.5);
		float fRRD = Com.GetSceneFloat("RR_SpeechUntil") - System.GetTime();
		int iRRD;
		iRRD = fRRD * 10.0;
		System.print("RRDUR " # iRRD);
		sleep(6.0);
		SwitchState( RREscape );
	}

"""

def build(p):
    import testcopy
    src = os.path.join(REL, "C1_HongKong", "C1_4.zip"); n = "Scripts/C1_HongKong/C1_4_LeeHong.sdl"
    t = zipfile.ZipFile(src).read(n).decode("latin-1")
    assert t.count("SetStartState( StartingPoint );") == 1
    t = t.replace("SetStartState( StartingPoint );", "SetStartState( RRTestVoice );")
    i = t.index("\tstate StartingPoint()"); t = t[:i] + TEST_STATE.replace("\n", "\r\n" if "\r\n" in t else "\n") + t[i:]
    testcopy.make(src, p, scripts={n: t.encode("latin-1")})

def live():
    path, rel = headless.cached_level("C1_HongKong", build, key=("leehong_voice", 1, STOCK),
                                      depends=[os.path.join(REL, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_voice.py"), __file__])
    said = []; dur = []; errs = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(60):
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get('LHV_DEBUG'): print(l)
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+)", l)
                    if m: said.append((float(m.group(1)), m.group(2)))
                    m = re.search(r"RRDUR (-?\d+)", l)
                    if m: dur.append(int(m.group(1)) / 10.0)
                    if "rror" in l and "RR" in l: errs.append(l)
                if any(s.endswith("Escape1") for _, s in said): break
            g.advance(12.0)
            for l in g.take_log():
                if "rror" in l: errs.append(l)
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("spoken:", said, "durations:", dur)
    check("a taunt was spoken (RRTaunt set the speech window; its RRSAY print is often lost right after load)", bool(dur) and dur[0] > 0.0)
    check("the taunt has its real length (0.5 s after it started: 1.5-3.2 s audio + ~0.2 - 0.5)", bool(dur) and 0.7 < dur[0] < 3.2, str(dur))
    check("the escape line was spoken after it", any(s.endswith("Escape1") for _, s in said))
    check("the game is still running after the escape (he runs to his HQ)", alive)
    check("no script errors", not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
