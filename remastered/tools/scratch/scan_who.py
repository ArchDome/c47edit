r"""Probe (a3-clock 12-24): WHO asks c47menu for full object-table scans (menu.rs for_objects, c47menu_scan_by: the
calling line, #[track_caller]) in the main menu and in a mission, with the shipped ini (as tools/re/scan_rate.py).

python tools/scratch/scan_who.py [--secs 10] [--mission]
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc

ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "scan_who")
SECS = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 10.0

def table(g, asi):
    buf = g.remote.alloc(b"\0" * 16); out = {}
    for i in range(48):
        if not g.plugin_call(asi, "c47menu_scan_by", (i, buf)): break
        fp, fl, ln, n = struct.unpack("<4I", g.p.read(buf, 16))
        name = g.p.read(fp, min(fl, 120)).decode("latin-1").replace("\\", "/").split("/")[-1]
        out["%s:%d" % (name, ln)] = n
    return out

def phase(g, asi, name):
    a = table(g, asi); t0 = time.time(); end = t0 + SECS
    while time.time() < end: g.advance(0.1); time.sleep(0.03)
    b = table(g, asi); dt = time.time() - t0
    rows = sorted(((b[k] - a.get(k, 0), k) for k in b), reverse=True)
    print("%s, %.1f s: %d scans = %.1f /s" % (name, dt, sum(r[0] for r in rows), sum(r[0] for r in rows) / dt))
    for n, k in rows:
        if n: print("   %-28s %6d  %6.1f /s" % (k, n, n / dt))
    sys.stdout.flush()

def main():
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI, asi)
    shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), os.path.join(PLUG, "c47menu.ini"))
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    try:
        g.advance(6); phase(g, asi, "main menu")
        if "--mission" in sys.argv:
            tc.to_mission(g); phase(g, asi, "mission")
    finally:
        g.close()

if __name__ == "__main__":
    main()
