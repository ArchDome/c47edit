"""Probe (2026-11-29): play C1_4's free-the-CIA-agent cut sequence headless and see what happens / what Esc does.

Test copy: the CIA agent's WaitForHitman state starts PlayCutSequence after 2 s (no dialog); prints around it.
usage: cutseq_probe.py [--esc SECS] [--shots]   (--esc: press Esc that many seconds into the sequence)
"""
import os, sys, zipfile, shutil
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T)
import headless, testcopy
import numpy as np

MEMBER = "Scripts/C1_HongKong/C1_4_CIAAgent.sdl"
FRESH = os.path.join(T, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
OLD_WAIT = "\t\tTrackLinkObj.SetMovementControl( 0 );\n\t\t// WaitforEvent( CheckInsideEnter );\n\t\tSwitchState( DoNothing );"
NEW_WAIT = "\t\tSleep(5.0);\n\t\tSystem.print(\"RRCS start \" # System.GetTime());\n\t\tSwitchState( PlayCutSequence );"
OLD_END = "\t\tbFree = true;\n"
NEW_END = "\t\tbFree = true;\n\t\tSystem.print(\"RRCS end \" # System.GetTime());\n"

def source(extra=None):
    z = zipfile.ZipFile(FRESH); t = z.read(MEMBER).decode("latin-1").replace("\r\n", "\n"); z.close()
    if extra: t = extra(t)
    assert t.count(OLD_WAIT) == 1 and t.count(OLD_END) == 1
    return t.replace(OLD_WAIT, NEW_WAIT).replace(OLD_END, NEW_END, 1)

def build(p, t):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.make(p, p, drop=("",), scripts={MEMBER: t.replace("\n", "\r\n").encode("latin-1")})

def run(t, esc=None, shots=False, secs=40.0, tag="probe", plugins=(), key=None):
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, t), key=("cutseq_probe", t, tag),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
    out = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1"], plugins=list(plugins))
        try:
            g.capture_log(); g.advance(0.5)
            t0 = None; pressed = False; k = 0
            while g.time() < secs:
                g.advance(0.25); k += 1
                for l in g.take_log():
                    if "RRCS" in l or "rror" in l:
                        print("%6.2f  %s" % (g.time(), l.strip()))
                        if "RRCS start" in l: t0 = g.time()
                        if "RRCS end" in l: out["end"] = g.time() - (t0 or 0)
                if shots and k % 8 == 0: g.shot(os.path.join(T, "scratch", "cs_%s_%05.1f.png" % (tag, g.time())))
                if esc is not None and t0 is not None and not pressed and g.time() - t0 >= esc:
                    print("%6.2f  pressing %s" % (g.time(), key or "esc")); g.press(key or "esc"); pressed = True
                if "end" in out and g.time() - t0 > out["end"] + 2: break
            out["hero"] = g.hero_pos()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(out)
    return out

if __name__ == "__main__":
    esc = float(sys.argv[sys.argv.index("--esc") + 1]) if "--esc" in sys.argv else None
    key = sys.argv[sys.argv.index("--key") + 1] if "--key" in sys.argv else None
    run(source(), esc=esc, shots="--shots" in sys.argv, key=key)
