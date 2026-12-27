r"""Measuring script (a3-frame, 2026-12-24; WRITTEN, NOT RUN YET): how often c47menu scans the whole object table, and
what that costs, in a few steady scenes. Uses the c47menu_scan_stats export (menu.rs for_objects: 0 = full scans so far,
1 = their rdtsc cycles / 1024, 2 = rdtsc now / 1024). The rdtsc rate is measured against wall time in the same run.

python tools/re/scan_rate.py [--secs 10] [--ini Section.Key=value ...]      (the mission: test_checkpoint.to_mission's)

Scenes, each --secs long with real time passing (most plugin gates are GetTickCount based):
  menu     the main menu, idle
  mission  the level reached through the menus (test_checkpoint.to_mission), 47 standing
  pause    the same mission with Esc up
Prints scans/s and ms of scanning per second for each, and writes tools/test-results/scan_rate/<stamp>.txt.
Before / after a change: run it on both builds and compare the lines. --ini sets c47menu.ini keys for the run
(e.g. --ini Controller.Enabled=0 to see the pad's share, Menu.PointerSweep=0 for the old pointer scan).
The plugin runs from a private copy (tools/test-results/scan_rate/plugin) with the test install's scripts\c47menu.ini
plus the --ini keys next to it, so the shipped settings are measured. Not a test: it judges nothing. One game, silent,
c47menu alone.
"""
import argparse, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc

ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "scan_rate")

PLUG_ASI = os.path.join(OUT, "plugin", "c47menu.asi")

def stats(g):
    return [g.plugin_call(PLUG_ASI, "c47menu_scan_stats", (i,)) for i in range(3)]

def scene(g, name, secs, lines):
    a = stats(g); t0 = time.time(); end = t0 + secs
    while time.time() < end:
        g.advance(0.1); time.sleep(0.03)
    b = stats(g); dt = time.time() - t0
    khz = ((b[2] - a[2]) & 0xffffffff) * 1024 / dt / 1000.0        # rdtsc kHz (cycles per ms)
    n = (b[0] - a[0]) & 0xffffffff
    ms = ((b[1] - a[1]) & 0xffffffff) * 1024 / khz if khz > 0 else 0.0
    line = "%-8s %6.1f s  %5d scans = %6.1f /s   %8.1f ms scanning = %6.2f ms/s   (rdtsc %.0f MHz)" % (
        name, dt, n, n / dt, ms, ms / dt, khz / 1000.0)
    print(line); lines.append(line)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=10.0)
    ap.add_argument("--ini", nargs="*", default=[])
    a = ap.parse_args()
    plug = os.path.join(OUT, "plugin"); os.makedirs(plug, exist_ok=True)
    shutil.copy2(ASI, os.path.join(plug, "c47menu.asi"))
    ini = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    for kv in a.ini:
        k, v = kv.split("=", 1); sec, key = k.split(".", 1)
        ini = headless.ini_set(ini, sec, {key: v})
    with open(os.path.join(plug, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[PLUG_ASI])
    lines = ["scan_rate %s  ini %s" % (time.strftime("%Y-%m-%d %H:%M"), " ".join(a.ini) or "(defaults)")]
    try:
        g.advance(6)
        scene(g, "menu", a.secs, lines)
        tc.to_mission(g)
        scene(g, "mission", a.secs, lines)
        g.press("esc"); g.advance(1.0)
        scene(g, "pause", a.secs, lines)
    finally:
        g.close()
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, time.strftime("%Y%m%d-%H%M%S") + ".txt")
    with open(p, "w") as f: f.write("\n".join(lines) + "\n")
    print("written", p)

if __name__ == "__main__":
    main()
