"""Static test: no SWAT radio / speech line can play in a C1_2 fight (Q37; owner playtest 041: "C1_2 has a weird glitch
that while in combat you can sometimes hear swat audio chatter" - C1_2 has no SWAT).

Cause (tools/rr_extra_sounds.py no_swat_radio): C1_2's four gang ZActionArbiters broadcast BCSound "RadioTalk" when their
group reports a new target (HitmanDlc 0xfd91620), and RadioTalk's wave is Sound\\C5_Sanitarium\\Waves\\CutScenes\\
Swat_Com2.wav (C5's SWAT radio). Every other mission's arbiters have BCSound 0.

What the test lists (every sound / speech line a C1_2 fight can start), for the test install's C1_2:
  A. level sounds that something can play, with their wave: every arbiter's BCSound (fight start), every member of every
     sound set (the character voice sets the scripts' PlaySound("*Pain*" / "*Attack*" / "*Hey*" ...) patterns pick from),
     every SNDREF property of any object (item states, geometry sounds), every sound the level's scripts name literally;
  B. speech lines (Sounds/Speech/English.idx): every generic AllLevels_* line (any guard voice set), every C1_2_* line,
     and every line under a speech path the level's scripts or the installed plugins (scripts\\c47*.asi) name.
A SWAT line = a sound / wave / speech name containing "swat" or "walkie". The full list is written to
test-results/no_swat_c1_2.txt. Pass = none in A or B, and (control: the detector works) the clean install's C1_2 has
RadioTalk / Swat_Com2 on its arbiters.
--root DIR: judge another install's C1_2 (e.g. a playtest copy; read only).  --stock (= MUTATE const STOCK): judge the
clean install's C1_2 -> expected FAIL.   exit 0 = pass
"""
import glob, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S
import rr_sd_sounds as R
import rr_extra_sounds as X

STOCK = "--stock" in sys.argv     # the clean install's C1_2 (stock BCSound RadioTalk): expected FAIL
MUTATE = [("const", "STOCK", True)]
RUN_ALONE = False
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(TOOLS, "test-results", "no_swat_c1_2.txt")

def game_root():
    if "--root" in sys.argv: return sys.argv[sys.argv.index("--root") + 1]
    if STOCK: return FRESH
    sys.path.insert(0, os.path.join(TOOLS, "re")); import headless
    return headless.GAME

def level_sounds(z):
    """[(why, sound name, wave)] for every sound of level zip `z` that something can play."""
    lv = S.Level(z); _, types, sndr = R.audio(lv)
    waves, nm = X.sound_waves(lv)
    out = []
    def add(why, i):
        if i: out.append((why, nm.get(i, "#%d" % i), waves.get(i, "(set)" if i not in waves else "?")))
    sets = {i: o for o, i, n, p in X.sets_of(types["SETC"])}
    def members(i, seen):
        if i in seen: return
        seen.add(i)
        for m in X._set_members(types["SETC"].subchunks[sets[i]]):
            if m in sets: members(m, seen)
            else: add("set %s" % nm.get(i, i), m)
    for o in lv.objects:
        try: pr = o.props()
        except Exception: continue
        for name, t, v in pr:
            if t == S.T_SND and v:
                if o.classname == "ZActionArbiter": add("arbiter %s %s" % (o.name, name), v)
                else: add("%s %s.%s" % (o.classname, o.name, name), v)
    seen = set()
    for i in sets: members(i, seen)
    # sounds the level's scripts name literally (PlaySound("LimoDriver_Pissing"), GeomSound_PlaySound ...)
    zr = zipfile.ZipFile(z)
    text = "".join(zr.read(f).decode("latin-1") for f in zr.namelist() if f.lower().endswith(".sdl"))
    lits = set(re.findall(r'"([^"]{2,80})"', text))
    for i, n in nm.items():
        if n in lits and i in waves: add("script literal", i)
    return out, text

def speech_lines(root, script_text):
    """[(why, speech line)] a C1_2 fight can start."""
    idx = open(os.path.join(root, "Sounds", "Speech", "English.idx"), "rb").read().decode("latin-1")
    names = re.findall(r"(\S+)\.wav", idx)
    prefixes = {}
    for s in re.findall(r'"([A-Za-z0-9_]+/[A-Za-z0-9_/]+)', script_text): prefixes[s.replace("/", "_")] = "C1_2 script"
    for asi in glob.glob(os.path.join(root, "scripts", "c47*.asi")):
        data = open(asi, "rb").read()
        for s in re.findall(rb"([A-Za-z0-9_]{3,}/[A-Za-z0-9_/]{3,})\x00", data):
            prefixes.setdefault(s.decode().replace("/", "_"), os.path.basename(asi))
    out = []
    for n in names:
        why = ("generic AllLevels voice" if n.startswith("AllLevels_") else "C1_2 line" if n.startswith("C1_2_") else
               next(("named by %s (%s)" % (w, p) for p, w in prefixes.items() if len(p) >= 6 and n.startswith(p)), None))
        if why: out.append((why, n))
    return out

def judge(z, root, label, report):
    snds, text = level_sounds(z)
    speech = speech_lines(root, text)
    bad = [s for s in snds if X.is_swat(s[1] + " " + s[2])] + [s for s in speech if X.is_swat(s[1])]
    arb = [s for s in snds if s[0].startswith("arbiter")]
    report.append("== %s (%s)" % (label, z))
    report += ["SOUND %-60s %-28s %s" % s for s in snds] + ["SPEECH %-40s %s" % s for s in speech]
    print("  %s: %d level sounds (%d from arbiters), %d speech lines; SWAT lines: %d"
          % (label, len(snds), len(arb), len(speech), len(bad)))
    for a in arb: print("    arbiter sound: %s -> %s (%s)" % a)
    for b in bad[:12]: print("    SWAT: %s" % (b,))
    return bad

def main():
    root = game_root()
    z = os.path.join(root, "C1_HongKong", "C1_2.zip")
    report = []
    bad = judge(z, root, "judged C1_2", report)
    ok = not bad
    if not STOCK and "--root" not in sys.argv:            # control: the detector sees the stock radio
        cbad = judge(os.path.join(FRESH, "C1_HongKong", "C1_2.zip"), FRESH, "control: clean C1_2", report)
        ctrl = any("RadioTalk" in b[1] and "arbiter" in b[0] for b in cbad)
        print("  control (clean C1_2 has the SWAT radio on its arbiters): %s" % ctrl)
        ok = ok and ctrl
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(report) + "\n")
    print("  full list: %s" % OUT)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
