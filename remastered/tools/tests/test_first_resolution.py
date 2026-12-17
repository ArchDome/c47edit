"""Automated test (no game needed): the first install sets the game's resolution from the desktop's (playtest 006 owner note
"First launch of the mod: set the resolution from the user's current desktop resolution"; tools/installer/c47rr_install.py
first_launch_resolution).

Fake game folders under tools/test-results (never C:):
  A  widescreen fix present (scripts\\h47.ini 1280x720, Hitman.ini 800x600), desktop 2560x1440: h47.ini Width/Height =
     2560 x 1440, Hitman.ini keeps a stock 4:3 mode (1600x1200 here - what the engine's fullscreen switch can use)
  B  no widescreen fix, desktop 1920x1080: Hitman.ini "Resolution 1920x1080" (Options > Graphics lists every display size)
  C  the player picks 1280x720 in Options (h47.ini / Hitman.ini changed), then the installer runs again (not the first
     install): nothing is overridden - the function is only called on a first install, and called again it refuses
     (its note file is there)
  D  uninstall puts both files back as they were
  E  install() calls it exactly on a first install (no backup folder yet): checked on the source
`--stock` = expected FAIL (the stock installer has no such function).   exit 0 = pass
"""
import os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "installer")); sys.path.insert(0, TOOLS)
import c47rr_install as I

ROOT = os.path.join(TOOLS, "test-results", "first_resolution")
INI = "[Display]\r\nDrawDll RenderOpenGL.dll\r\nResolution 800x600\r\nTextureResolution 0\r\n"
H47 = "[MAIN]\r\n\r\nWidth = 1280\t\r\nHeight = 720\r\n\r\n[MISC]\r\n\r\nDraw_Distance = 6.0\r\n"

def make(name, wide):
    d = os.path.join(ROOT, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(os.path.join(d, "scripts"))
    open(os.path.join(d, "Hitman.ini"), "w", newline="").write(INI)
    if wide: open(os.path.join(d, "scripts", "h47.ini"), "w", newline="").write(H47)
    return d

def res(d):
    ini = open(os.path.join(d, "Hitman.ini")).read()
    h = os.path.join(d, "scripts", "h47.ini")
    hv = None
    if os.path.exists(h):
        t = open(h).read(); hv = (int(re.search(r"Width\s*=\s*(\d+)", t).group(1)), int(re.search(r"Height\s*=\s*(\d+)", t).group(1)))
    return re.search(r"(?m)^Resolution (\d+x\d+)", ini).group(1), hv

def main():
    out = []
    a = make("a", True)
    I.first_launch_resolution(a, (2560, 1440)); ra = res(a)
    out.append(("A widescreen fix: Hitman.ini %s, h47.ini %s" % ra, ra == ("1600x1200", (2560, 1440))))
    b = make("b", False)
    I.first_launch_resolution(b, (1920, 1080)); rb = res(b)
    out.append(("B no widescreen fix: Hitman.ini %s" % rb[0], rb == ("1920x1080", None)))
    # C: the player picks another size, a second call must not touch it
    open(os.path.join(a, "scripts", "h47.ini"), "w", newline="").write(H47)
    again = I.first_launch_resolution(a, (3840, 2160)); rc = res(a)
    out.append(("C a second call changed nothing (%s, returned %s)" % (rc, again), again is None and rc == ("1600x1200", (1280, 720))))
    # D: uninstall
    I.undo_first_launch_resolution(a); I.undo_first_launch_resolution(b)
    out.append(("D uninstall: A %s, B %s" % (res(a), res(b)), res(a) == ("800x600", (1280, 720)) and res(b) == ("800x600", None)))
    # F: the whole install order - max_graphics keeps the player's Hitman.ini as INI_COPY and rewrites it (Resolution too), the
    # first-launch step then runs; uninstall (restore_ini_files) must give the player's own Hitman.ini and h47.ini back
    f = make("f", True)
    orig = open(os.path.join(f, "Hitman.ini"), newline="").read(); orig_h = open(os.path.join(f, "scripts", "h47.ini"), newline="").read()
    shutil.copy2(os.path.join(f, "Hitman.ini"), os.path.join(f, I.INI_COPY))
    open(os.path.join(f, "Hitman.ini"), "w", newline="").write(orig.replace("Resolution 800x600", "Resolution 1024x768").replace("TextureResolution 0", "TextureResolution 2"))
    I.first_launch_resolution(f, (2560, 1440)); I.restore_ini_files(f)
    back = open(os.path.join(f, "Hitman.ini"), newline="").read(); back_h = open(os.path.join(f, "scripts", "h47.ini"), newline="").read()
    out.append(("F uninstall after max_graphics + first launch: Hitman.ini and h47.ini = the player's own", back == orig and back_h == orig_h
                and not os.path.exists(os.path.join(f, I.INI_COPY))))
    src = open(os.path.join(TOOLS, "installer", "c47rr_install.py"), encoding="utf-8").read()
    out.append(("E install() calls it on a first install only; uninstall uses restore_ini_files", "restore_ini_files(game)" in src and "if first_install: first_launch_resolution(game)" in src
                and "first_install = not os.path.isdir(backup)" in src))
    for t, ok in out: print("%s: %s" % ("ok  " if ok else "FAIL", t))
    ok = all(o[1] for o in out)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    if "--stock" in sys.argv and not hasattr(I, "first_launch_resolution"): print("FAIL"); sys.exit(1)
    main()
