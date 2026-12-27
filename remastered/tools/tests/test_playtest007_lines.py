"""Static test (no game): playtest 007 dialogue / cutscene fixes in the built release (build/release from build_mod).

  - small talk: guards in a "Female" suit (C1_4's AsianBodyguard_Female) say none of the male barks (rr_small_talk)
  - trespass: a female bodyguard warns without the male voice line and never becomes Smith's curser; the curse waits
    for RR_SmithOut (Smith out of the front door), once (RR_SmithCursed); gunfire no longer pulls the shooter away
  - smith_escape: Smith sets RR_SmithOut on the front steps (and resets it with RR_SmithCursed when he starts running)
  - detonator_grip: C1_2's BombCar_Ignition model lies along the grip (|y|, |z| <= 12 cm in the item group's frame)
  - druglord_taunts: C4_3 DrugLord.sdl's Mocking goes to the in-world RRSpeech, not DialogRun
  - the C1_2 bomb cut sequence stays must-finish (Esc does nothing; c47menu shows no skip prompt for it)
  - talk_anims (prototype): only checked when built with it on
Each check is skipped (not failed) when its feature is off in mod/features.ini.
"""
import os, sys, zipfile, configparser
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S

REL = os.path.join(C47, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean install's levels (none of the fixes): a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
cp = configparser.ConfigParser(); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return False
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))
def skip(name): print("skip %s (feature off)" % name)

def member(level, name):
    z = zipfile.ZipFile(os.path.join(REL, level))
    hits = [n for n in z.namelist() if n.lower().endswith("/" + name.lower())]
    return z.read(hits[0]).decode("latin-1") if hits else None

C14 = os.path.join("C1_HongKong", "C1_4.zip"); C12 = os.path.join("C1_HongKong", "C1_2.zip")
C43 = os.path.join("C4_ColombianRainForest", "C4_3.zip")

if on("guard_small_talk") and on("script_size_limit"):
    g = member(C14, "Guard.sdl")
    check("small talk: female guards keep quiet", g and 'sGuardDress.contains("Female")' in g)
else: skip("small talk")
if on("guard_escort") or on("trespass"):
    a = member(C14, "C1_4_AlarmGuard.sdl") or ""
    check("trespass: female warns without the voice line", a.count('sGuardDress.contains("Female")') >= 2)
    check("trespass: curse waits for RR_SmithOut, once", "RR_SmithOut" in a and "RR_SmithCursed" in a)
else: skip("trespass")
if on("smith_escape"):
    s = member(C14, "C1_4_CIAAgent.sdl") or ""
    i = s.find('Com.SetSceneInt("RR_SmithOut", 1);')
    check("smith: RR_SmithOut on the front steps, after the -750 / 300 leg", i > 0 and s.rfind("RunToAbsolute(-750.0", 0, i) > 0
          and s.find("RunToAbsolute(-4350.0") > i)
else: skip("smith_escape")
if on("detonator_grip"):
    import rr_detonator_grip as D
    lo, hi = D.bounds(S.Level(os.path.join(REL, C12)))
    check("detonator lies along the grip", max(abs(lo[1]), abs(hi[1]), abs(lo[2]), abs(hi[2])) <= 12.0,
          "y %.1f..%.1f z %.1f..%.1f" % (lo[1], hi[1], lo[2], hi[2]))
else: skip("detonator_grip")
if on("druglord_taunts"):
    d = member(C43, "DrugLord.sdl") or ""
    check("drug lord mocks in the world", d.count("SwitchState(RRSpeech)") == 3 and "SwitchState(DialogRun)" not in d)
else: skip("druglord_taunts")
import rr_skip_cutscene as K
lv = S.Level(os.path.join(REL, C12))
check("C1_2 PlaceBomb stays must-finish", K.must_finish(lv, "PlaceBomb", ["CutSequences"]) == 1)
if on("talk_anims"):
    g = member(C14, "C1_4_DoorGuard.sdl") or ""
    check("talk animations on in-world lines", 'TrackLinkObj.PlayAnim("UB_Talking0' in g)
else: skip("talk_anims")
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
