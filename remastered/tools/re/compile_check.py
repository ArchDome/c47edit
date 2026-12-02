"""Check that every AI script of a built level actually compiles when the game loads it.

python re/compile_check.py C1_HongKong/C1_4.zip [more levels ... | all] [--errors] [--jobs 4]

For each level (paths relative to build/release; the TEST install must have the same build): boots it headless
(tools/re/headless.py: off-screen, no focus, several levels at once), reads the script compiler's map count and
compares it with the number of scripts in the original level's PSCR. "MISSING n" = n scripts failed to compile at
load (those NPCs have no AI).
  --errors: for levels with missing scripts, recompile each dropped script in that game with tools/re/gsc.py and
            print the compiler's error lines.
"""
import glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import c47spk as S, pscr, gsc
from headless import Game

def entries(path):
    return [e[0] for e in pscr.split(S.Level(path).root.find("RCSP").maindata)[1]]

def check(rel, errors=False):
    src = os.path.join(C47, "mod", "handmade", rel)
    if not os.path.exists(src): src = os.path.join(C47, "Hitman Codename 47 GOG FRESH", rel)
    orig = entries(src); now = set(entries(os.path.join(C47, "build", "release", rel)))
    lv = os.path.basename(rel)[:-4]
    g = Game(rel, lock=True)             # lockstep: frame-exact, uncapped startup
    try:
        n = g.scripts
        ok = n >= len(orig)          # more is fine: C4_2 compiles one script at load that is not in its PSCR at all
        lines = ["%-6s scripts %d, precompiled %d, compiled at load %d -> %s" % (lv, len(orig), len(now), n - len(now),
                 ("OK" + (" (+%d not in PSCR)" % (n - len(orig)) if n > len(orig) else "")) if ok else "MISSING %d" % (len(orig) - n))]
        if errors and not ok:
            c = gsc.GSC(g.p); c.set_interfaces(c.find_interfaces(("TrackLinkObj", "GeomObj", "Ctrl")))
            for name in [x for x in orig if x not in now]:
                r = c.compile(name)
                bad = [l for l in r["log"] if "rror" in l or "abort" in l or "line " in l]
                if r["errors"] or bad: lines.append("    %s errors %d" % (name, r["errors"])); lines += ["       " + l[:240] for l in bad[:6]]
            c.restore()
    finally:
        g.close()
    return ok, lines

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    if "--jobs" in sys.argv: args.remove(str(jobs))
    if args == ["all"]:
        rel = os.path.join(C47, "build", "release")
        args = sorted(os.path.relpath(p, rel).replace("\\", "/") for p in glob.glob(os.path.join(rel, "C*", "C?_?.zip")))
    t0 = time.time()
    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(lambda l: check(l, "--errors" in sys.argv), args))
    for ok, lines in res: print("\n".join(lines))
    print(("all OK" if all(ok for ok, _ in res) else "FAILURES: %d of %d levels" % (sum(1 for ok, _ in res if not ok), len(res)))
          + "  (%.0f s, %d at a time)" % (time.time() - t0, jobs))
    # exit code (2026-12-02: there was none, so run_all / ship counted a level with MISSING scripts as a pass)
    sys.exit(0 if all(ok for ok, _ in res) else 1)

if __name__ == "__main__":
    main()
