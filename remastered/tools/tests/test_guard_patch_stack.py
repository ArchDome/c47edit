"""Static test (no game): the guard-script edits stack. build_mod.patch_level runs on every mission level with EVERY
feature on (build_mod.on() is true for a key the feature map lacks, so an empty map = all on, disarm included) and
script_size_limit's big scripts, exactly as a build or the installer does; no patch may assert, and the built
Guard.sdl / Armed.sdl / man.sdl / being.sdl must hold the marks of the patches that edit them (disarm, rating stats,
...). Why: playtest 017's install failed with disarm = yes - rr_disarm's edit at the top of AttackTarget broke
rr_stats' anchor ("guard AttackTarget" asserted). Now disarm runs last in patch_level.
python tests/test_guard_patch_stack.py [level ...]   (default: every mission level, ~25 min; e.g. C1_2). Output in a temp folder
on J: (tools/test-results/guard_patch_stack), removed afterwards. Prints the notes per level. exit 0 = pass."""
import os, shutil, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import build_mod

RUN_ALONE = False
# One patch_level takes 40-120 s on the early levels and ~7 min on the C4 ones (all 13 = 25+ min in one process: over run_all's
# 900 s test timeout, which is how this became a "known fail" in 2026-12). run_all runs one job per level instead.
RUN_ALL_SPLIT = [["C0_1"], ["C1_1"], ["C1_2"], ["C1_3"], ["C1_4"], ["C2_1"], ["C2_2"], ["C3_1"], ["C4_1"], ["C4_2"], ["C4_3"], ["C5_1"], ["C5_2"]]
_WANT = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = os.path.join(TOOLS, "test-results", "guard_patch_stack" + ("_" + "_".join(_WANT) if _WANT else ""))   # own folder per job (each removes it)
# script -> marks that must be in it when every feature is on (rr_disarm + rr_stats at least)
MARKS = {"guard.sdl": ["R&R disarm", "RRStatEvery"], "armed.sdl": ["RRDisarmHit", "state RRFetchGun"],
         "man.sdl": ["RRDisarmHit()"], "being.sdl": ["iRRDisarmed"]}

def levels(want):
    fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    out = []
    for ch in sorted(os.listdir(fresh)):
        d = os.path.join(fresh, ch)
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            if build_mod.is_mission(f) and (not want or f[:-4] in want):
                hm = os.path.join(C47, "mod", "handmade", ch, f)
                out.append((f[:-4], hm if os.path.exists(hm) else os.path.join(d, f), os.path.exists(hm)))
    return out

def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    build_mod.F = {}                                   # every feature on
    build_mod.BIG_SCRIPTS = True                       # what script_size_limit's patched gsc.dll allows
    os.makedirs(OUT, exist_ok=True)
    res = {}
    try:
        for tag, src, hm in levels(want):
            dst = os.path.join(OUT, tag + ".zip"); t0 = time.time()
            try:
                notes = build_mod.patch_level(src, dst, tag, hm)
            except AssertionError as e:
                print("%s: ASSERT %s" % (tag, e)); res[tag] = False; continue
            z = zipfile.ZipFile(dst); miss = []
            for n in z.namelist():
                b = os.path.basename(n).lower()
                if b in MARKS:
                    t = z.read(n).decode("latin-1")
                    miss += ["%s: %s" % (b, m) for m in MARKS[b] if m not in t]
            z.close()
            print("%s (%.0f s): %s%s" % (tag, time.time() - t0, ", ".join(notes)[:300], ("\n   MISSING " + "; ".join(miss)) if miss else ""))
            res[tag] = not miss and "disarm" in notes
    finally:
        shutil.rmtree(OUT, ignore_errors=True)
    ok = bool(res) and all(res.values())
    print("RESULT", "PASS" if ok else "FAIL", "(%d levels)" % len(res))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
