"""Probe: Agent Smith's route after the stock escape legs. usage: smith_route_probe.py x y z [x y z ...] [--seg 12]
Each RunToAbsolute target gets --seg seconds; prints his position every second (game units, cm, Y up)."""
import os, sys, zipfile, shutil
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T)
import headless, testcopy, rr_smith_escape
import numpy as np

CELL = np.array([1791.0, -602.0, 1993.0])
OLD_WAIT = "\t\tTrackLinkObj.SetMovementControl( 0 );\n\t\t// WaitforEvent( CheckInsideEnter );\n\t\tSwitchState( DoNothing );"
NEW_WAIT = "\t\tSleep(2.0);\n\t\tbFree = true;\n\t\tSwitchState( Leaving );"
OLD = rr_smith_escape.OLD

def build(p, pts, seg):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    z = zipfile.ZipFile(os.path.join(T, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
    t = z.read(rr_smith_escape.MEMBER).decode("latin-1"); z.close()
    t = t.replace("\r\n", "\n")
    body = ""
    for (x, y, z_) in pts:
        body += "\t\tTrackLinkObj.RunToAbsolute(%.1f, %.1f, %.1f);\n\t\tSleep(%s);\n" % (x, y, z_, seg)
    body += "\t\tSleep(100);\n"
    t = t.replace(OLD, body).replace(OLD_WAIT, NEW_WAIT)
    testcopy.make(p, p, drop=("",), scripts={rr_smith_escape.MEMBER: t.replace("\n", "\r\n").encode("latin-1")})

def main():
    args = sys.argv[1:]; seg = 12.0
    if "--seg" in args:
        i = args.index("--seg"); seg = float(args[i + 1]); del args[i:i + 2]
    a = [float(v) for v in args]
    pts = [tuple(a[i:i + 3]) for i in range(0, len(a) - len(a) % 3, 3)]
    secs = seg * len(pts)
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, pts, seg), key=("smith_route", tuple(pts), seg),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log(); g.advance(1.0)
            agent = min(g.characters(), key=lambda c: np.linalg.norm(np.array(g.char_pos(c)) - CELL))
            for k in range(int(secs) + 2):
                g.advance(1.0)
                print("%5.1f s  %s" % (k + 1, np.round(g.char_pos(agent))))
            print([l for l in g.take_log() if "rror" in l][:5])
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
