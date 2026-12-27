"""Static test (no game, about 30 s): no level-script patch is dropped silently.

Why: many tools/rr_*.py script patchers return None / {} / the text as it was when one of their anchors is not found
exactly once - rr_hunt_ai.patch_guard drops the WHOLE hunt AI of a level that way if any of its 8 pathfinder anchors
stops matching, and nothing said so. build_mod.patch_level now passes every script patcher's result through got():
on a level the patcher is meant for (build_mod.SCRIPT_PATCHES: patcher -> level -> the script files it must change)
every one of those files must come out changed, else the level's notes say "NOT APPLIED <patcher> (<files>)" and the
build log prints a line.

What this runs: build_mod.patch_level itself - its real call sites, order, feature gates and stacking (each patcher reads
what the ones before it wrote) - on every clean mission level of FRESH, read as the build reads it (the mission's own
.zip; split_base only grafts hand-made groups and textures, no scripts), into test-results/patch_anchors/ (removed after).
Two passes over the 13 levels: (1) every script feature on (as test_guard_patch_stack; the widest net), (2) the script
switches of this checkout's mod/features.ini (what a build does). Both with BIG_SCRIPTS as script_size_limit says (the
raised compiler limit) and the non-script steps switched off or stubbed, so a level takes seconds:
  off      every switch patch_level reads only before its script part (models, sounds, armory, water, ...) and after it
           (fence, item rows, banana), and disguise_enforcers (rr_enforcers.py: owned by another session today, not read
           or run here - its C1_4 edits are not in the stack this test builds)
  stubbed  the zip steps behind switches the script part shares: rr_frisk_anim / rr_pickup_anim .apply_zip,
           rr_jungle_radio.apply_sounds, rr_extra_sounds.apply_snore, build_mod.armory_zip; voice_ready() = True
           (rr_voice's script patch does not need the wavs)
PASS when, on every level:
  1. no patch_level note says NOT APPLIED and no patcher asserted (an assert is loud, but still a patch that can't apply)
  2. (pass 1) every patcher SCRIPT_PATCHES lists for the level was called there (else a gate or a key changed: blind)
  3. every script file a patcher changed is in its SCRIPT_PATCHES entry (the table can't shrink while the patch applies)
and statically: every rr_* module the script part of patch_level imports is called through got() (rr_enforcers left
out), every got() key is in SCRIPT_PATCHES or names its own want= (rr_free_speech: its TARGETS; rr_talk_anims: none - it
has no anchors, it rewrites the lines the others added), and every SCRIPT_PATCHES key is a got() call. At least
MIN_LEVELS levels built.
`--stock` (and MUTATE): in both passes the first level is built from a copy whose Guard.sdl has one of rr_hunt_ai's pathfinder anchors
broken (one extra space): the hunt AI must come out NOT APPLIED there, so the test FAILS.
python tests/test_patch_anchors.py [C1_1 ...] [--stock] [--table]   (--table: print what each patcher changed per level)
Paths: FRESH of this checkout, or of the checkout named by env C47_DATA_ROOT (read only; a worktree without game data).
Not covered: whether the patched scripts compile and behave (the game's compiler runs at level load: headless tests);
rr_enforcers; the hand-made-level path (from_handmade, not used by build_mod.main for missions).
"""
import glob, os, re, shutil, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import build_mod as B

DATA = os.environ.get("C47_DATA_ROOT") or C47
FRESH = os.path.join(DATA, "Hitman Codename 47 GOG FRESH")
STOCK = "--stock" in sys.argv          # one anchor broken in a copy of the first level: must FAIL (a module switch for mutate.py)
MUTATE = [("const", "STOCK", True)]
OUT = os.path.join(TOOLS, "test-results", "patch_anchors")
LEFT_OUT = {"disguise_enforcers": "rr_enforcers"}    # switch -> module not run here (see the docstring)
MIN_LEVELS = 13
BREAK_OLD, BREAK_NEW = "state ExamineHelpRequest() {", "state ExamineHelpRequest()  {"   # rr_hunt_ai.PF_ANCHORS[2]

def patch_level_source():
    s = open(os.path.join(TOOLS, "build_mod.py"), encoding="utf-8").read()
    a = s.index("\ndef patch_level("); b = s.index("\ndef ", a + 10)
    body = s[a:b]
    k = body.index("\n    swap = {}\n"); e = body.index("if swap or restore:")
    return body[:k], body[k:e], body[e:]

def switches():
    """build_mod.F for this test: the switches patch_level reads only outside its script part off, the rest on."""
    pre, mid, post = patch_level_source()
    pat = r'(?:on|F\.get)\(\s*"(\w+)"'
    script = set(re.findall(pat, mid))
    off = (set(re.findall(pat, pre)) | set(re.findall(pat, post))) - script
    return dict({k: False for k in off}, **{k: False for k in LEFT_OUT})

def got_calls():
    """{got() key: its call text} of patch_level's script part (the first "rr_..." string after each got( )."""
    _, mid, _ = patch_level_source()
    out = {}
    for m in re.finditer(r"\bgot\(", mid):
        call = mid[m.end():m.end() + 400]
        k = re.search(r'"(rr_\w+(?:\.\w+)?)"', call)
        if k: out[k.group(1)] = call[:call.find("\n", k.end())]
    return out

def static_checks():
    """[problems]: the script part's rr_* imports and got() keys against SCRIPT_PATCHES."""
    _, mid, _ = patch_level_source()
    calls = got_calls(); keys = set(calls)
    mods = set(re.findall(r"import (rr_\w+)", mid))
    bad = []
    for m in sorted(mods):
        if m in LEFT_OUT.values(): continue
        if not any(k.split(".")[0] == m for k in keys): bad.append("build_mod imports %s in the script part, but no got() call covers it" % m)
    for k in sorted(keys - set(B.SCRIPT_PATCHES)):
        if "want=" not in calls[k]: bad.append("got() key %s has no SCRIPT_PATCHES entry (and no want=)" % k)
    for k in sorted(set(B.SCRIPT_PATCHES) - keys): bad.append("SCRIPT_PATCHES key %s is no got() call in patch_level" % k)
    print("static: %d rr_* modules in patch_level's script part, %d got() keys, %d SCRIPT_PATCHES entries; left out: %s; "
          "no expectation (want=()): %s" % (len(mods), len(keys), len(B.SCRIPT_PATCHES), ", ".join(LEFT_OUT.values()),
                                            ", ".join(k for k in sorted(keys) if "want=()" in calls[k])))
    return bad

def stub_non_script_steps():
    import rr_frisk_anim, rr_pickup_anim, rr_jungle_radio, rr_extra_sounds
    none = lambda *a, **k: None
    rr_frisk_anim.apply_zip = none; rr_pickup_anim.apply_zip = none
    rr_jungle_radio.apply_sounds = none; rr_extra_sounds.apply_snore = none
    B.armory_zip = none; B.voice_ready = lambda: True

def broken_copy(src, dst):
    """src with one rr_hunt_ai pathfinder anchor broken in its Guard.sdl (--stock)."""
    zi = zipfile.ZipFile(src); hit = 0
    with zipfile.ZipFile(dst, "w") as zo:
        for info in zi.infolist():
            d = zi.read(info.filename)
            if os.path.basename(info.filename).lower() == "guard.sdl":
                t = d.decode("latin-1"); hit += t.count(BREAK_OLD)
                d = t.replace(BREAK_OLD, BREAK_NEW).encode("latin-1")
            zo.writestr(info, d)
    zi.close()
    print("  --stock: %s's Guard.sdl with %r broken (%d found)" % (os.path.basename(src), BREAK_OLD, hit))

def run(levels, label, full):
    """patch_level on every level with build_mod.F as set; {tag: [problems]}, {tag: {key: changed files}}."""
    res = {}; table = {}
    for i, z in enumerate(levels):
        tag = os.path.basename(z)[:4]; src = z; t0 = time.time(); prob = []
        if STOCK and i == 0:
            src = os.path.join(OUT, "broken_" + tag + ".zip"); broken_copy(z, src)
        try:
            notes = B.patch_level(src, os.path.join(OUT, tag + ".zip"), tag, False)
        except (AssertionError, SystemExit, ValueError, KeyError) as e:
            notes = None; prob.append("a patcher stopped the build: %s: %s" % (type(e).__name__, str(e)[:200]))
        ch = B.SCRIPT_CHANGED.pop(tag, {}); table[tag] = ch
        prob += [n for n in notes or [] if n.startswith("NOT APPLIED")]
        if full and notes is not None:                 # every switch on: every listed patcher must have been called
            prob += ["%s is meant for %s but was not called" % (k, tag) for k, per in sorted(B.SCRIPT_PATCHES.items())
                     if tag in per and k not in ch]
        for key, files in sorted(ch.items()):
            if key not in B.SCRIPT_PATCHES: continue   # want=() (rr_talk_anims)
            extra = sorted(set(files) - set(B.SCRIPT_PATCHES[key].get(tag, ())))
            if extra: prob.append("%s changed %s, not in its SCRIPT_PATCHES entry for %s" % (key, " ".join(extra), tag))
        n_ok = sum(1 for f in ch.values() if f)
        print("  %-12s %s (%.1f s): %2d script patches applied, %2d called with nothing to do here%s" % (
            label, tag, time.time() - t0, n_ok, len(ch) - n_ok, "".join("\n     FAIL " + p for p in prob)))
        res[tag] = prob
    return res, table

def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    bad = static_checks()
    B.FRESH = FRESH; stub_non_script_steps(); force = switches()
    levels = [z for z in sorted(glob.glob(os.path.join(FRESH, "C[0-9]_*", "C?_?.zip"))) if B.is_mission(z)
              and (not want or os.path.basename(z)[:4] in want)]
    print("data: %s; %d levels; %d switches forced off (non-script steps + %s)%s" % (
        DATA, len(levels), len(force), ", ".join(LEFT_OUT), "  --stock: one anchor broken" if STOCK else ""))
    os.makedirs(OUT, exist_ok=True); fails = 0; n = 0
    try:
        # pass 1: every script feature on (the widest net); pass 2: this checkout's mod/features.ini (what a build does)
        ini = B.load_features(B.FEATURES)
        for label, F, full in (("all on", {}, True), ("features.ini", ini, False)):
            B.F = dict(F, **force); B.BIG_SCRIPTS = B.on("script_size_limit")
            res, table = run(levels, label, full)
            fails += sum(1 for p in res.values() if p); n = max(n, len(res))
            if full and "--table" in sys.argv:
                for k in sorted({k for ch in table.values() for k in ch}):
                    print("    %r: {%s}," % (k, ", ".join("%r: %r" % (t, tuple(table[t][k])) for t in sorted(table) if table[t].get(k))))
    finally:
        shutil.rmtree(OUT, ignore_errors=True)
    for b in bad: print("  FAIL static: " + b)
    ok = not bad and n >= (MIN_LEVELS if not want else len(want)) and not fails
    print("%s: %d levels x 2 passes, %d level runs with a dropped / unlisted / unrun script patch; %d static problems" % (
        "PASS" if ok else "FAIL", n, fails, len(bad)))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
