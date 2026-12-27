"""Settings window (Setup.exe = tools/launcher/c47_settings.py, owner 2026-12-12): checks that "Reset to safe defaults"
gives settings the game boots with.

1. The test install's Setup.exe is the settings window (not the stock MFC one): `Setup.exe --selftest` builds the window
   hidden and reports what it read (C47Settings.log when there is no console); the 47 banner is found.
2. --reset on a scratch copy of the test install's settings files: Hitman.ini gets Window + 800x600 (+ h47.ini 800x600
   with the widescreen fix), c47gfx.ini Preset 0 and every effect off, a backup folder with the old files; a second
   --reset changes nothing.
3. Boot: the same reset applied to the test install itself (its files are put back afterwards), then C1_1 and the
   main menu boot headless at 800x600 in a window with the mod's plugins; 60 frames, alive, picture not black.
--stock: the stock Setup.exe (expected FAIL at 1: it is not the settings window).
"""
import hashlib, os, shutil, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "launcher"))
import headless
import c47_settings as L

RUN_ALONE = True      # part 3 resets the SHARED test install's Hitman.ini / Hitman.cfg / scripts\*.ini for its two boots:
                      # any game started meanwhile would read them (batch 11; was False)
STOCK = "--stock" in sys.argv   # the stock Setup.exe
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
OUT = os.path.join(TOOLS, "test-results", "settings_launcher")
GAME = headless.GAME
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
FILES = ["Hitman.ini", "Hitman.cfg"] + [os.path.join("scripts", f) for f in ("c47gfx.ini", "c47hud.ini", "c47menu.ini", "c47turn.ini", "h47.ini")]

def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()

def main():
    stock = STOCK
    os.makedirs(OUT, exist_ok=True); checks = {}
    exe = os.path.join(GAME, "Setup.exe")
    if stock: exe = os.path.join(FRESH, "Setup.exe")
    # 1. the window, from the exe, in a scratch game folder (never run the stock exe: its MFC window would open)
    scratch = os.path.join(OUT, "game"); shutil.rmtree(scratch, ignore_errors=True)
    for rel in FILES:
        if os.path.exists(os.path.join(GAME, rel)):
            os.makedirs(os.path.dirname(os.path.join(scratch, rel)), exist_ok=True); shutil.copy2(os.path.join(GAME, rel), os.path.join(scratch, rel))
    for n in ("RenderOpenGL.dll", "SetupFrench.dll"): shutil.copy2(os.path.join(GAME, n), os.path.join(scratch, n))
    is_window = os.path.exists(exe) and md5(exe) != md5(os.path.join(FRESH, "Setup.exe"))
    print("Setup.exe: %s" % ("settings window" if is_window else "STOCK"))
    if is_window:
        shutil.copy2(exe, os.path.join(scratch, "Setup.exe"))
        r = subprocess.run([os.path.join(scratch, "Setup.exe"), "--selftest"], capture_output=True, text=True, timeout=120)
        log = os.path.join(scratch, "C47Settings.log")
        rep = (r.stdout or "") + (open(log, encoding="utf-8").read() if os.path.exists(log) else "")
        print("  selftest rc %d: %s" % (r.returncode, rep.strip()))
        checks["window opens"] = r.returncode == 0 and "window ok" in rep
        checks["47 banner found"] = "art from" in rep
    else:
        checks["window opens"] = False
    # 2. reset on the scratch copy
    d, changes = L.safe_defaults(scratch)
    print("  reset changed: " + ("; ".join(changes) or "nothing"))
    s = L.Settings(scratch)
    checks["reset: 800x600 window"] = s.resolution() == (800, 600) and s.mode() == "Window" and s.ini.get("Resolution") == "800x600"
    checks["reset: effects off"] = s.gfx.text is None or (s.gfx.get("Post", "Preset") == "0" and all(s.gfx.get("Post", k) in (None, "0") for k, _ in L.POST))
    checks["reset: backup kept"] = all(md5(os.path.join(d, rel)) == md5(os.path.join(GAME, rel)) for rel in FILES if os.path.exists(os.path.join(GAME, rel)))
    checks["reset: second reset is a no-op"] = L.safe_defaults(scratch)[1] == []
    # 3. boot after a reset of the test install itself
    keep = os.path.join(OUT, "test_install_settings"); shutil.rmtree(keep, ignore_errors=True)
    for rel in FILES:
        if os.path.exists(os.path.join(GAME, rel)):
            os.makedirs(os.path.dirname(os.path.join(keep, rel)), exist_ok=True); shutil.copy2(os.path.join(GAME, rel), os.path.join(keep, rel))
    plugins = [os.path.join(GAME, "scripts", n) for n in ("c47gfx.asi", "c47menu.asi", "c47hud.asi", "c47turn.asi")
               if os.path.exists(os.path.join(GAME, "scripts", n))]
    try:
        bd, _ = L.safe_defaults(GAME); shutil.rmtree(bd, ignore_errors=True)     # only this run's backup (not other backups)
        try: os.rmdir(os.path.dirname(bd))                                          # the backups folder, if now empty
        except OSError: pass
        for level, tag in (("C1_HongKong/C1_1.zip", "C1_1"), (None, "menu")):
            try:
                g = headless.Game(level, res="800x600", lock=True, plugins=plugins, timeout=180)
            except Exception as e:
                print("  boot %s: START FAILED %r" % (tag, e)); checks["boots after reset: " + tag] = False; continue
            try:
                g.step(60); p = os.path.join(OUT, tag + ".png"); g.shot(p)
                lum = float(np.asarray(Image.open(p).convert("L")).mean()); alive = g.alive()
                print("  boot %s: alive %s, luminance %.1f, %s" % (tag, alive, lum, p))
                checks["boots after reset: " + tag] = alive and lum > 8
            finally:
                g.close()
    finally:
        for dp, dn, fs in os.walk(keep):
            for f in fs:
                q = os.path.join(dp, f); shutil.copy2(q, os.path.join(GAME, os.path.relpath(q, keep)))
    for k, v in checks.items(): print("  %-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
