"""Static test (no game, ~30 s): the level scripts (.sdl) as our patches leave them, checked against what the levels, the
locale, the game's DLLs and the plugins really have. The checks are in tools/gsc_check.py, the parser in tools/gsc_parse.py.

Every built level is compared with the same level of the clean install: only faults that are NOT in the clean level count
(the shipped scripts have about 45 of their own). Kinds:
  syntax twice order return type name function args   what the one-pass compiler stumbles over (a script that does not
                                                      compile is dropped without a word: its people have no AI)
  nested        a native call inside a native call that spoils its signature (the whole script is dropped; Q62)
  braces        an if without braces in an event handler (a parse error there, fine in functions and states)
  include parent state event native                   something named that does not exist
  line sound anim scene                               a locale line, sound, clip or scene value nothing provides
  shortcut      a function that acts, inside && or || (GSC runs both sides always)
  loop stuck    an endless loop without a wait; a state with no way out of its own
  speaker       an in-world line with no dialog actor set first
  metres        a distance call compared with a number of cm
  pathfinder    an Alert state that walks after the hunt AI may have left the pathfinder off
  sibling       the same shipped script changed in one level and not in another
  must          a fix of a found bug that must stay in (MUST below)
ALLOW lists what is meant to be so, with the reason. The self-test plants one fault of each kind and must find it.

    python tests/test_script_refs.py            all levels + self-test
    python tests/test_script_refs.py C1_4       one level (no sibling check)
    python tests/test_script_refs.py --all      also print what ALLOW covers
    python tests/test_script_refs.py --built D  another folder of built levels (D/<chapter>/<level>.zip, D/Setup/locale.zip)
"""
import glob, hashlib, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import gsc_check as C, gsc_parse as G

FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH"); BUILT = os.path.join(ROOT, "build", "release")

# (kind, file, part of "where: detail", reason)
ALLOW = [
    ("anim", "armed.sdl", "crouch_down", "only the fallback when his skeleton has no RR_PickUp_Gun; PlayAnim of an unknown clip does nothing (rr_disarm.py)"),
    ("anim", "armed.sdl", "crouch_up", "the same fallback, standing up again"),
    ("anim", "guard.sdl", "crouch_down", "rr_secure.py: the same fallback"),
    ("anim", "guard.sdl", "crouch_up", "rr_secure.py: the same fallback"),
    ("scene", "guard.sdl", "rr_escorter", "written by C1_4's guards only; 0 everywhere else is right (rr_small_talk.py)"),
    ("shortcut", "guard.sdl", "istarget()", "IsTarget only refreshes the memory of the known outfit (rr_cooldown); running it when 47 is out of sight does nothing"),
    ("shortcut", "c1_4_towerguard.sdl", "validateattack()", "a stock line; the act is the same IsTarget memory (he is not one of C1_4's alarm guards, so no escort starts in there)"),
    ("shortcut", "c1_4_zun.sdl", "zunshouldwarn()", "both sides are meant to run: the suspicion clock ticks while he walks"),
    ("stuck", "pedestrian.sdl", "state walk", "C1_1's own script, brought into C1_4 as it is (rr_street_civilians.py), so C1_4's clean level has nothing to compare it with"),
    ("stuck", "armed.sdl", "rrunarmed", "47 took his gun: he stands there on purpose (rr_disarm.py); a hit or a sound still goes to the normal handlers"),
    ("sibling", "patrolguard.sdl", "not in c0_1", "no guard remarks in the training level (rr_small_talk.py)"),
    ("sibling", "pedestrian.sdl", "changed in c1_1, not in c1_2 c1_3", "47's mission-start line is said by a pedestrian in C1_1 only (rr_intro_lines.py)"),
]

# Real faults somebody else is working on: printed on every run, but they do not fail it. Take the line out with the fix.
OPEN = []

# (level, file, function / state, pattern in its source, what goes wrong without it) - one line per fixed bug
MUST = [
    ("C1_4", "c1_4_alarmguard.sdl", "function %s" % f, r"RREscortOver\s*\(", "an escort cut short leaves RR_Escorter set: no guard warns a trespasser again")
    for f in ("OnAttackTarget", "OnHuntTarget", "OnEndStandDown", "OnStrangulate", "OnDead", "OnBeginGuard")] + [
    ("C1_4", "c1_4_alarmguard.sdl", "function ValidateAttack", r"RREscortStale\s*\(", "an escort nobody ended (a drugged guard) blocks all others for good"),
    ("C1_4", "c1_4_alarmguard.sdl", "state RRShootSmith", r"iStatus = 0;\s*HolsterWeapon\(\);", "patrol guards walk on with the gun out and status 2 after shooting at Smith"),
    ("C2_1", "ivan.sdl", "state LeaveDeal", r"bRRAtDeal = false;", "a body seen on the ride out would call the hidden Ivan back out of the car"),
    ("*", "armed.sdl", "state RRFetchGun", r"EnablePathFinder\(1\);[^}]*RunToAbsLocationWait", "disarmed on a straight hunt run: he runs for his gun without the pathfinder"),
]


def level_zips(base): return {os.path.basename(z)[:-4]: z for z in sorted(glob.glob(os.path.join(base, "C*", "*.zip"))) if re.match(r"C\d_\d\.zip$", os.path.basename(z))}

def unit_source(text, unit):
    """Source of 'state X' / 'function X' (braces counted), '' if it is not there."""
    kind, name = unit.split()
    m = re.search(r"(?im)^[ \t]*%s\b[^\n{;]*\b%s\s*\([^)]*\)\s*\{" % (kind, name), text)
    if not m: return ""
    d = 0
    for t in re.finditer(r'"[^"\n]*"|//[^\n]*|/\*.*?\*/|[{}]', text[m.end() - 1:], re.S):
        d += {"{": 1, "}": -1}.get(t.group(0), 0)
        if d == 0: return text[m.start():m.end() - 1 + t.end()]
    return ""

def musts(lv):
    out = []
    for tag, f, unit, pat, why in MUST:
        if tag not in ("*", lv.tag) or f not in lv.texts: continue
        if not re.search(pat, unit_source(lv.texts[f], unit)): out.append(C.Problem("must", f, unit, why, 0))
    return out

def siblings(clean, built):
    """A script shipped with the same bytes in several levels, patched in some of them only."""
    groups = {}; out = []
    for tag, lv in clean.items():
        for f, t in lv.texts.items(): groups.setdefault((f, hashlib.md5(t.encode("latin-1")).hexdigest()), []).append(tag)
    for (f, _), tags in sorted(groups.items()):
        tags = [t for t in tags if t in built]
        done = [t for t in tags if built[t].texts.get(f) != clean[t].texts[f]]
        if done and len(done) < len(tags):
            out.append(C.Problem("sibling", f, "file", "changed in %s, not in %s" % (" ".join(done), " ".join(t for t in tags if t not in done)), 0))
    return out

def allowed(p, table=ALLOW):
    for kind, f, part, why in table:
        if p.kind == kind and p.file == f and part in (p.where + ": " + p.detail).lower(): return why
    return None


# ------------------------------------------------------------------ the self-test: one planted fault of each kind
FN = "\n\tfunction OnHuntTarget() {}\n"
ST = "\n\tstate GuardAlert() {\n"
def fn(body, head="function RRPlant()"): return [(FN, FN + "\t" + head + " {\n\t\t" + body + "\n\t}\n")]
def st(body, more=""): return [(ST, "\n\tstate RRPlant() {\n\t\t" + body + "\n" + more + "\t}\n" + ST)]
PLANTS = [      # (kind, [(old, new)] in C1_4's Guard.sdl)
    ("syntax", fn("iStatus = = 1;")),
    ("syntax", fn("if (iStatus { return; }")),
    ("include", [('script Guard', '#include "Nowhere.sdl"\nscript Guard')]),
    ("parent", [("script Guard extends ", "script Guard extends No")]),
    ("twice", fn("return;", "function OnBeginGuard()")),
    ("twice", fn("switch (iStatus) {\n\t\t\tcase 1: { return; }\n\t\t\tcase 1: { iStatus = 0; }\n\t\t}")),
    ("order", fn("if (RRLate()) { return; }") + [(ST, "\n\tfunction int RRLate() {\n\t\treturn 1;\n\t}\n" + ST)]),
    ("return", fn("return;", "function int RRPlant()")),
    ("type", fn("Positoin tRRx;")),
    ("name", fn("iStatos = 1;")),
    ("function", fn("RunToAbsLocationWiat(1.0, 2.0, 3.0);")),
    ("args", fn("RunToAbsLocationWait(1.0, 2.0);")),
    ("args", fn('TrackLinkObj.DisplayInfo("AllLevels/Info/SuspectBehaviour", 1);')),
    ("args", fn("RunToAbsLocationWait(-750.0, 0.0, 300.0);")),
    ("args", fn("bool bRRPlantA = true; bool bRRPlantB = false; bRRPlantB = bRRPlantA;")),
    ("args", fn("RunToAbsLocationWait(fRRPlant + 1.0, 0.0, 300.0);", "function RRPlant(float fRRPlant)")),
    ("nested", fn('Com.SetSceneFloat("RR_SpeechUntil", System.GetTime() + 1.0);')),
    ("nested", fn('Com.SetSceneInt("RR_SubOwner", TrackLinkObj.Ref());')),
    ("state", fn("switchAbsDerivedState(Alert.StandUp);")),
    ("braces", [("\n\t\tUnknownEvent:", "\n\t\tHelpRequestAccepted: {\n\t\t\tif (iStatus == 0)\n\t\t\t\tiStatus = 0;\n\t\t}\n\t\tUnknownEvent:")]),
    ("event", [("\n\t\tUnknownEvent:", "\n\t\tRRNobodySendsThis: { }\n\t\tUnknownEvent:")]),
    ("event", fn('TrackLinkObj.SendScriptCommand(iRefTarget, "RRNobodyHasThis");')),
    ("native", fn("TrackLinkObj.EnableThePathFinder(1);")),
    ("scene", fn('if (Com.GetSceneInt("RR_NobodyWritesThis")) { return; }')),
    ("metres", fn("if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 350.0) { return; }")),
    ("line", fn('Dialog.OneLiner("AllLevels/GuardsChinese/Repel/99G");')),
    ("line", fn('DialogPrefix = "C1_4/Dialogs_1/Nobody/";')),
    ("sound", fn('TrackLinkObj.PlaySound("*NoSuchShout*");')),
    ("anim", fn('PlayAnimWait("Stand_On_Head");')),
    ("shortcut", fn("GoToGuardPoint();\n\t\treturn true;", "function bool RRActs()") + [(ST, "\n\tstate RRPlant() {\n\t\tif (bHitmanVisible && RRActs()) { switchState(Guard); }\n\t}\n" + ST)]),
    ("loop", st("while (1) { iStatus = 0; }\n\t\tswitchState(Guard);")),
    ("stuck", st("sleep(1.0);")),
    ("speaker", st('sleep(Dialog.ShowText("AllLevels/GuardsChinese/Repel/1G"));\n\t\tswitchState(Guard);')),
    ("pathfinder", [("\t\t\tTrackLinkObj.EnablePathFinder(1);   // R&R hunt AI: on again after a straight leg (rr_hunt_ai.py)\n\t\t\tiStatus = 2;\n\t\t\t//system.print(\"GOGOGO", "\t\t\tiStatus = 2;\n\t\t\t//system.print(\"GOGOGO")]),
]

def plant(good, vocab, base, edits):
    """The problems a level gets from edits to its Guard.sdl that it did not have before."""
    t = good.texts["guard.sdl"]
    for a, b in edits:
        m = list(re.finditer(re.escape(a), t, re.I)); assert m, "the self-test's anchor is gone from Guard.sdl: %r" % a[:60]
        t = t[:m[-1].start()] + b + t[m[-1].end():]
    lv = C.Level.__new__(C.Level); lv.tag = good.tag; lv.locale = good.locale; lv.sounds = good.sounds; lv.anims = good.anims
    lv.load(dict(good.texts, **{"guard.sdl": t}), reuse=good, changed="guard.sdl")
    return [p for p in C.check(lv, vocab, only={"guard.sdl"}) if p.key() not in base]

def selftest(good, clean, vocab):
    bad = []; base = {p.key() for p in C.check(good, vocab, only={"guard.sdl"})}
    for kind, edits in PLANTS:
        got = plant(good, vocab, base, edits)
        if not any(p.kind == kind for p in got): bad.append("planted %s not found: %r -> %s" % (kind, edits[0][1][-70:], [str(p) for p in got][:3]))
    # sibling / must: undo our patch in one level
    f = "guard.sdl"; keep = good.texts
    good.texts = dict(keep, **{f: clean[good.tag].texts[f], "c1_4_alarmguard.sdl": clean[good.tag].texts["c1_4_alarmguard.sdl"]})
    if not any(p.file == f for p in siblings(clean, dict(BUILT_LEVELS))): bad.append("planted sibling not found")
    if len(musts(good)) < 8: bad.append("planted must not found")
    good.texts = keep
    return bad


BUILT_LEVELS = {}
def main():
    global BUILT
    if "--built" in sys.argv: BUILT = os.path.abspath(sys.argv[sys.argv.index("--built") + 1])
    t0 = time.time(); only = [a for a in sys.argv[1:] if re.match(r"C\d_\d$", a)]; show = "--all" in sys.argv
    fz, bz = level_zips(FRESH), level_zips(BUILT)
    if not bz: print("SKIP: no build/release (run build_mod.py)"); sys.exit(2)
    loc = C.locale_ids(os.path.join(FRESH, "Setup", "locale.zip")); loc2 = C.locale_ids(os.path.join(BUILT, "Setup", "locale.zip"))
    clean = {t: C.Level(z, loc, repeat_dir=FRESH) for t, z in fz.items()}
    def data(p): return open(p, "rb").read()
    dll = b"".join(data(p) for e in ("dll", "exe", "dlc") for p in sorted(glob.glob(os.path.join(FRESH, "*." + e))))
    plug = "".join(open(p, encoding="utf-8", errors="replace").read() for p in sorted(glob.glob(os.path.join(ROOT, "plugins", "*", "src", "*.rs"))))
    vocab = C.Vocabulary(clean.values(), dll, plug)
    errors = sorted({(f.name, str(e)) for lv in clean.values() for f in lv.files.values() for e in f.errors})
    found = {}; covered = {}; known = {}
    def put(p): return known if allowed(p, OPEN) else covered if allowed(p) else found
    for tag, z in bz.items():
        if only and tag not in only: continue
        lv = BUILT_LEVELS[tag] = C.Level(z, loc2, repeat_dir=FRESH)
        old = {p.key() for p in C.check(clean[tag], vocab)}
        for p in [p for p in C.check(lv, vocab) if p.key() not in old] + musts(lv):
            put(p).setdefault(p.key(), (p, []))[1].append("%s:%s" % (tag, p.line))
    if not only:
        for p in siblings(clean, BUILT_LEVELS): put(p).setdefault(p.key(), (p, []))[1].append("-")
    for title, d in (("", found), ("open: ", known), ("allowed: ", covered)):
        if d is covered and not show: continue
        for k in sorted(d): p, at = d[k]; print("%s%s  [%s]" % (title, p, " ".join(at)))
    bad = []
    if "C1_4" in BUILT_LEVELS: bad = selftest(BUILT_LEVELS["C1_4"], clean, vocab)
    for b in bad: print("self-test: " + b)
    if errors: print("the parser fails on shipped scripts: %s" % errors[:5])
    print("%d built levels, %d new problems, %d open, %d allowed; self-test %d planted, %d missed; %.0f s"
          % (len(BUILT_LEVELS), len(found), len(known), len(covered), len(PLANTS) + 2 if BUILT_LEVELS.get("C1_4") else 0, len(bad), time.time() - t0))
    ok = not found and not bad and not errors
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
