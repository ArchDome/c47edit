"""Smoke test of the REAL route into every mission: Game(None) -> main menu -> level list -> click the level ->
its briefing laptop -> click the laptop's power button (skips straight to the mission) -> the mission must be
running with 47 in it.  Catches broken laptop -> mission transitions that direct-boot smoke runs never see.

python re/menu_smoke.py [C1_2 C4_3 ...] [--jobs 1] [--plugin X.asi ... | --shipped]      (default: every level in the list but Training and C5_1)
Serial by default: with several menu games at once some clicks land a row short or miss (cursor moves lost under
load; the check below catches it). Each game uses a private profile copy (own_profile). C5_1 "The Setup" can't be selected in the list with the test profile (clicking its row keeps the
previous highlight), so it is left out unless named.
Screens -> test-results/menu_smoke/<level>.png"""
import os, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import headless

OUT = os.path.join(TOOLS, "test-results", "menu_smoke")
POWER = (503, 413)                                     # laptop power button, 640x480 screenshot pixels
PLUGINS = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--plugin"]   # e.g. the shipped .asi files
if "--shipped" in sys.argv:                                  # all shipped plugins, c47menu last (harness loader lock)
    PLUGINS += [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "mod", "assets", "plugins", n)
                for n in ("c47hud.asi", "c47turn.asi", "c47menu.asi")]

def run(level):
    t0 = time.time()
    try:
        g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=PLUGINS)
    except Exception as e:
        return level, "FAIL", "start: %s" % e, time.time() - t0
    try:
        g.capture_log()
        g.menu_start_level(level)
        pushed = [l.split(")")[-1].strip() for l in g.take_log() if "Push Scene" in l]
        laptop = any("Laptop" in p for p in pushed); popped = True
        if laptop:
            if any("CutScenes" in p for p in pushed[pushed.index(next(p for p in pushed if "Laptop" in p)):]):
                g.press("esc"); g.advance(2); g.take_log()           # C1_1: the arrival cutscene sits on the laptop
            g.menu_click(*POWER); g.advance(10)
            popped = any("Pop Scene" in l for l in g.take_log())       # the laptop closed -> mission runs
        else:
            g.advance(5)
        g.shot(os.path.join(OUT, level + ".png"))
        def where():
            try: return [round(v) for v in g.hero_pos()]
            except Exception: return [0, 0, 0]
        pos = where()
        for _ in range(2):                                             # a mission intro cutscene (C4_1): skip it
            if pos != [0, 0, 0]: break
            g.press("esc"); g.advance(4); pos = where()
        hero = pos != [0, 0, 0]                                        # 47 in the world (0,0,0 = still on the laptop)
        t1 = g.time(); g.advance(1); running = g.time() > t1 + 0.5     # game time moves (frozen under the laptop)
        alive = g.alive()
        right = any(level.lower() in p.lower().replace("\\", "/").split("/")[-1] for p in pushed)   # the level we clicked
        ok = alive and hero and running and popped and right
        status = ("OK" if ok else "CRASH" if not alive else "WRONG" if not right else "NO HERO" if not hero
                  else "FROZEN" if not running else "LAPTOP")
        return level, status, " -> ".join(p.replace("Execute Push Scene ", "") for p in pushed[-2:]), time.time() - t0
    except Exception as e:
        return level, "FAIL", "%s: %s" % (type(e).__name__, str(e)[:80]), time.time() - t0
    finally:
        g.close()

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in PLUGINS]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 1
    if "--jobs" in sys.argv: args = [a for a in args if a != str(jobs)]
    levels = args or [l for l in headless.Game.LEVEL_ROWS[1:] if l != "C5_1"]
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrsmoke"     # leaving a laptop rewrites the profile
    shutil.copy2(sav, bak)
    try:
        with ThreadPoolExecutor(jobs) as ex:
            res = list(ex.map(run, levels))
    finally:
        os.replace(bak, sav)
    bad = 0
    for level, status, note, dt in res:
        bad += status != "OK"
        print("%-6s %-8s %4.0f s  %s" % (level, status, dt, note))
    print("all OK" if not bad else "%d problem(s)" % bad, " (%.0f s total, %d at a time)" % (time.time() - t0, jobs))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
