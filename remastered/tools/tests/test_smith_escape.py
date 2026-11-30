"""Automated headless test: C1_4 Agent Smith runs off before disappearing (switch smith_escape, tools/rr_smith_escape.py).

Test copy of the built C1_4 (the escape patch applied here if the build has it off; `--stock` = original script): the
CIA agent's WaitForHitman state is replaced by "wait 2 s, freed, Leaving" (test only - skips the dialog and the free-him
cut sequence). His position is sampled every 0.25 s: the farthest he gets from his cell before the teleport to the
exit point (~-7100, 0, -1800) is the visible run. Fixed: >= 15 m from the cell, up the far basement stairwell (highest
point above -100, the cell floor is -600) and he does reach the exit (RRSMITH gone printed); stock: he vanishes almost
on the spot (< 1.5 m). (Before 2026-11-29 evening the fix only reached the top of the cell block stairs: 4.6 m.)
"""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_smith_escape
import numpy as np, shutil

CELL = np.array([1791.0, -602.0, 1993.0])
OLD_WAIT = "\t\tTrackLinkObj.SetMovementControl( 0 );\n\t\t// WaitforEvent( CheckInsideEnter );\n\t\tSwitchState( DoNothing );"
NEW_WAIT = "\t\tSleep(2.0);\n\t\tbFree = true;\n\t\tSwitchState( Leaving );"

def build(p, stock):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    z = zipfile.ZipFile(p); t = z.read(rr_smith_escape.MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"
    if stock:
        if "R&R: run through the basement" in t: raise SystemExit("--stock needs a build with smith_escape off")
    elif "R&R: run through the basement" not in t:     # build without (this version of) the patch: patch the clean source
        z = zipfile.ZipFile(os.path.join(TOOLS, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
        t = rr_smith_escape.patch_text(z.read(rr_smith_escape.MEMBER).decode("latin-1")); z.close()
    assert t.count(OLD_WAIT.replace("\n", nl)) == 1
    t = t.replace(OLD_WAIT.replace("\n", nl), NEW_WAIT.replace("\n", nl))
    testcopy.make(p, p, drop=("",), scripts={rr_smith_escape.MEMBER: t.encode("latin-1")})

def main():
    stock = "--stock" in sys.argv
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("smith_escape", stock, rr_smith_escape.NEW, rr_smith_escape.FUNC, OLD_WAIT),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_smith_escape.py")])
    ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log(); g.advance(1.0)
            agent = min(g.characters(), key=lambda c: np.linalg.norm(np.array(g.char_pos(c)) - CELL))
            far = 0.0; top = -1e9; gone = None; log = []; start = np.array(g.char_pos(agent))
            for k in range(100):
                g.advance(0.25)
                p = np.array(g.char_pos(agent))
                if p[0] < -5000: gone = k * 0.25; break
                far = max(far, float(np.linalg.norm((p - start)[[0, 2]]))); top = max(top, float(p[1]))
            log = [l for l in g.take_log() if "RRSMITH" in l]
            print("%s: ran up to %.0f cm from where he stood, highest y %.0f, teleported away after %s s, RRSMITH gone printed: %s"
                  % ("stock" if stock else "fixed", far, top, gone, bool(log)))
            ok = (far < 150 and gone is not None) if stock else (far >= 1500 and top > -100 and gone is not None and bool(log))
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
