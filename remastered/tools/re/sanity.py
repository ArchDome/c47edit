"""Pre-ship sanity check (~15 s): C1_4 in lockstep with every shipped plugin loaded and the crash catcher attached
(as C47_CRASHLOG=1 runs every suite game). Counts first-chance access violations and frame time per 25 frames.

python re/sanity.py [--level C1_4] [--windows 3] [--max-av 100] [--max-ms 250] [--plugin-dir DIR]
  --plugin-dir: the .asi files to load (default mod/assets/plugins)
FAIL when any 25-frame window has more than --max-av first-chance access violations, or frames slower than
--max-ms on average (a crawl, not load: lockstep C1_4 runs ~2 ms a frame). Catches plugin code that faults every
frame - e.g. 2026-12-02: rating.rs re-scanned the object table each frame and made every crash-logged game crawl.
Takes one game slot like any non-RUN_ALONE test.
"""
import glob, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
os.environ["C47_CRASHLOG"] = "1"            # before Game(): the catcher is what makes faulting code expensive
import headless

def opt(name, default, conv):
    return conv(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

def main():
    import lint_plugins                      # static first (2 s): bug classes that cost hours, before a game slot is used
    bad_lint = lint_plugins.lint()
    for p in bad_lint: print("LINT", p)
    if bad_lint: sys.exit("sanity: lint_plugins found %d problem(s)" % len(bad_lint))
    level = opt("--level", "C1_4", str); windows = opt("--windows", 3, int)
    max_av = opt("--max-av", 100, int); max_ms = opt("--max-ms", 250.0, float)
    pdir = opt("--plugin-dir", os.path.join(C47, "mod", "assets", "plugins"), str)
    asis = sorted(glob.glob(os.path.join(pdir, "*.asi")))
    t0 = time.time()
    try: g = headless.Game(level, lock=True, plugins=asis)
    except Exception as e:
        # one retry: the first game after a fresh build once timed out in LoadLibraryA (2026-12-02, 1 of 4 runs); a
        # plugin that really breaks startup fails twice
        print("start failed (%s: %s) - retrying once" % (type(e).__name__, e), flush=True)
        g = headless.Game(level, lock=True, plugins=asis)
    bad = []
    try:
        def avs(): return sum(1 for e in (g._crash or []) if isinstance(e, dict) and e.get("code") == 0xC0000005)
        g.step(25, timeout=60)                                   # settle: the first frames after load
        for w in range(windows):
            n0 = avs(); t = time.time()
            g.step(25, timeout=60)
            ms = (time.time() - t) * 1000 / 25; n = avs() - n0
            print("window %d: %4d access violations, %6.1f ms/frame" % (w + 1, n, ms), flush=True)
            if n > max_av: bad.append("%d first-chance access violations in 25 frames (max %d)" % (n, max_av))
            if ms > max_ms: bad.append("%.0f ms per frame (max %.0f)" % (ms, max_ms))
            if bad: break                                        # one bad window is enough (a crawl costs ~35 s each)
        if not g.alive(): bad.append("game died")
    finally:
        g.close()
    print("%s  %s with %d plugins, %.0f s%s" % ("FAIL" if bad else "OK", level, len(asis), time.time() - t0,
                                                   (": " + "; ".join(sorted(set(bad)))) if bad else ""))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
