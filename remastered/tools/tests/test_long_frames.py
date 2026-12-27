r"""No search of c47menu stops the picture: 47 stands still for 60 s, no frame over 60 ms after the first 10 s of the mission.

Default level C4_1, started directly: the plugin then never hears the level's name, and the level has no doors - both used
to be searched for again and again on the game thread (12-25: ~0.4 s every 1.5 s, and 73-87 ms every 30 s for the player).
Real time, standing, no input. Another game on the PC can cause a single long frame, so a level with some is measured a second time
and fails only if both have them; the searches that ran meanwhile are printed (c47menu_scan_by).
python tests/test_long_frames.py [C4_1 C1_4 ... | all] [--asi path of another c47menu.asi | --install]
--install: the game folder (C47_GAME) as it is installed, all its plugins and its sound. That is the run that shows the fault: with
c47menu alone the same scans take ~40 ms instead of ~400 (82975e80, 12-26: passes alone).
MUTATE by hand: --install with C47_GAME = a preset install of 82975e80 must fail.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path[:0] = [os.path.join(TOOLS, "re"), TOOLS]
import headless
RUN_ALONE = True
A = sys.argv[1:]; ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
if "--asi" in A: i = A.index("--asi"); ASI = A[i + 1]; del A[i:i + 2]
ALL = ["C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C2_1", "C2_2", "C3_1", "C4_1", "C4_2", "C4_3", "C5_1", "C5_2"]
INSTALL = "--install" in A; A = [a for a in A if a != "--install"]
LEVELS = ALL if A == ["all"] else A or ["C4_1"]
SETTLE, SECS, LIMIT = 10, 60, 60.0

def scans(g, asi):
    from pe_util import Bin
    b = Bin(asi); m = {k.lower(): v for k, v in g.p.modules().items()}; by = m["c47menu.asi"] + b.exports["c47menu_scan_by"] - b.base
    out = {}; buf = g.remote.alloc(bytes(16))
    for i in range(48):
        if not g.remote.call(by, (i, buf)): break
        fp, fl, ln, n = struct.unpack("<4I", g.p.read(buf, 16)); out["%s:%d" % (g.p.read(fp, min(fl, 120)).decode("latin-1").replace("\\", "/").split("/")[-1], ln)] = n
    return out

def level(lv):
    d = os.path.join(TOOLS, "test-results", "long_frames"); os.makedirs(d, exist_ok=True); asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    t = open(os.path.join(os.path.dirname(TOOLS), "build", "Hitman Codename 47 TEST", "scripts", "c47menu.ini"), encoding="latin-1", newline="").read()
    n = t.count("PlaytestDebug=0") + t.count("PlaytestDebug=1")      # on, as in every playtest: with its error handler a scan over unreadable names takes 0.4 s, without it ~0.04
    assert n >= 1, "no PlaytestDebug in c47menu.ini"
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1", newline="").write(t.replace("PlaytestDebug=0", "PlaytestDebug=1"))
    if INSTALL: asi = os.path.join(headless.GAME, "scripts", "c47menu.asi")
    g = headless.Game(lv, lock=False, cmds=["god 1", "invisible 1"], plugins=[] if INSTALL else [asi], sound=INSTALL, timeout=240)
    try:
        for _ in range(90):                              # the level's own opening: 47 lies at 0, 0, 0
            try:
                if any(abs(v) > 1 for v in g.hero_pos()): break
            except Exception: pass
            g.press("esc"); time.sleep(1)
        time.sleep(SETTLE); g.frame_clock(); a = scans(g, asi); best = None
        for t in range(2):
            g.frames(); fr = []; end = time.time() + SECS
            while time.time() < end: time.sleep(0.5); fr += g.frames()
            dt = [(y[0] - x[0]) * 1000 for x, y in zip(fr, fr[1:])]; long = [round(x) for x in dt if x > LIMIT]
            b = scans(g, asi); up = sorted(((b[k] - a.get(k, 0), k) for k in b if b[k] != a.get(k, 0)), reverse=True); a = b
            print("%s run %d: %d frames, longest %.0f ms, over %d ms: %d %s" % (lv, t + 1, len(dt), max(dt or [9999]), LIMIT, len(long), long[:12]), flush=True)
            print("     searches of all objects in %d s: %s" % (SECS, ", ".join("%s %d" % (k, n) for n, k in up) or "none"), flush=True)
            best = len(long) if best is None else min(best, len(long))
            if len(dt) > 100 and best == 0: return True
        return False
    finally: g.close()

bad = [lv for lv in LEVELS if not level(lv)]
print("long frames in:", bad or "none"); print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
