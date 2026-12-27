"""Automated headless test: first person, looking fully down and then turning left / right turns the view on the spot - the
eye stays where it was, the view stays a clean rotation at the same angle (owner 12-22: "when you look too far down and then
try to look to the left and to the right, the world distorts and the camera zooms in"; c47menu first_person.rs
fp_down_pin, [Menu] FirstPersonDownPin).

Cause (tools/scratch/fp_lookdown_probe.py --owner --armed): with FirstPersonAnchor=0 (the default) the eye is the stock
follow camera's point, and with a gun drawn that camera takes the vertical mouse as its own tilt. fp_level takes the tilt
out of the view, but the camera's POINT still moved: 12.4 cm ahead of 47 looking level, then from -40 deg on it slid forward
with every count down - on past the -60 deg limit - to 57.5 cm. Turning then swung the eye round 47 on that radius (the
floor slid sideways, the car in front loomed: "distorts", "zooms in"), and back at level it stayed 22 cm ahead. The view
matrix stayed orthonormal and Camera01's angle constant - only the eye moved. Fix: looking down past 30 deg the eye rides
the anchor point (47's ground point + the same offsets), until the stock point agrees again.
C1_2, Silverballer drawn, first person, the owner's camera keys (FirstPersonFov 125, FirstPersonAnchor 0, FirstPersonBack
15). All inside the first ~20 s of game time (C1_2's opening cutscene starts at 0:26). The mouse goes 1800 counts down (past the limit), sweeps left 1200, right 2400, left 1200, then 1800 up. c47menu_fpview
(rows forward / up / right, eye) every 2 frames, Camera01's view angle (+0x16e), 47's position.
Pass: the sweep turns the view > 60 deg each way at the down limit (pitch within 2 deg of -60); the eye's ground distance
from 47's body (his geometry node, [hero+0x44]+8: the mesh hangs on it, ~4 cm off his position - since playtest 043 the eye is
pinned to it, first_person.rs FP_DOWN_NODE) changes by at most 2 cm through the sweep and is never more than 10 cm over the level
view's (4 cm between the two points + 4 cm further ahead + 2); its distance from his position is back within 4 cm after looking up again; every matrix is orthonormal (lengths / dots within 0.01, det within 0.01 of the level view's) and the view
angle stays within 0.05 deg of the level view's.
Screenshots: tools/test-results/fp_lookdown_yaw_{down,left}.png.
`--stock`: without the plugin (expected to FAIL: no first person).   exit 0 = pass
"""
import math, os, struct, sys, shutil, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_quick_items import to_row
from headless import u32, wintypes, ctypes

MUTATE = [("ini", "c47menu", "Menu", "FirstPersonDownPin", "0"),   # tests/mutate.py: the old eye must FAIL
          ("ini", "c47menu", "Menu", "FirstPersonDownNode", "0")]  # pinned to his position, not his body (playtest 043)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results")
DOWN = 60.0

def plugins():
    d = os.path.join(headless.RUNS, "fplookdown_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47menu.ini"), "w").write("[Menu]\nFirstPersonFov=125\nFirstPersonAnchor=0\nFirstPersonBack=15\n")
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    pl = [] if stock else plugins()
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=pl)
    ok = False; rows = []
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        c = (cy << 16) | cx
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        asi = pl[-1]; b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base; va = base + b.exports["c47menu_fpview"]
        pin = (lambda: struct.unpack("<3f", g.p.read(base + b.exports["c47menu_fp_pin"], 12))) if "c47menu_fp_pin" in b.exports \
            else (lambda: (float("nan"),) * 3)
        objs = [v for v in struct.unpack("<%dI" % 0x40000, g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4)) if v and v != 0xffffffff]
        def name(o):
            try: return g.p.read(g.p.u32(o + 0x34), 12).split(b"\0")[0]
            except Exception: return b""
        cam = [o for o in objs if name(o) == b"Camera01"]
        fov = lambda: math.degrees(struct.unpack("<d", g.p.read(cam[0] + 0x16e, 8))[0]) if cam else float("nan")
        def sample(ph):
            v = struct.unpack("<16f", g.p.read(va, 64)); h = g.hero_pos(); nd = struct.unpack("<3f", g.p.read(g.p.u32(g.hero() + 0x44) + 8, 12))
            f, u, rr = v[0:3], v[3:6], v[6:9]
            dot = lambda a, b: sum(x * y for x, y in zip(a, b))
            det = (f[0] * (u[1] * rr[2] - u[2] * rr[1]) - f[1] * (u[0] * rr[2] - u[2] * rr[0]) + f[2] * (u[0] * rr[1] - u[1] * rr[0]))
            skew = max(abs(dot(f, u)), abs(dot(f, rr)), abs(dot(u, rr)), abs(math.sqrt(dot(f, f)) - 1), abs(math.sqrt(dot(u, u)) - 1),
                       abs(math.sqrt(dot(rr, rr)) - 1))
            lf = math.sqrt(dot(f, f)) or 1.0
            rows.append(dict(ph=ph, yaw=math.degrees(math.atan2(f[2], f[0])), pitch=math.degrees(math.asin(max(-1, min(1, f[1] / lf)))),
                             skew=skew, det=det, fov=fov(), eye=math.hypot(v[9] - h[0], v[11] - h[2]),
                             body=math.hypot(v[9] - nd[0], v[11] - nd[2])))
        def mouse(dx, dy, n, ph):
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(2); sample(ph)
        sample("level")
        mouse(0, 60, 30, "down"); g.shot(os.path.join(OUT, "fp_lookdown_yaw_down.png"))   # 1800 counts: past the limit
        mouse(-80, 0, 15, "sweep"); g.shot(os.path.join(OUT, "fp_lookdown_yaw_left.png"))
        for dx, n in ((80, 30), (-80, 15)): mouse(dx, 0, n, "sweep")
        pn = pin()
        mouse(0, -60, 30, "up"); g.step(10); sample("end")
        lv = rows[0]; sw = [x for x in rows if x["ph"] == "sweep"]; dn = [x for x in rows if x["ph"] in ("down", "sweep")]
        ys = [sw[0]["yaw"]]                                             # the sweep's yaw, unwrapped
        for x in sw[1:]: ys.append(ys[-1] + (x["yaw"] - ys[-1] + 180) % 360 - 180)
        left, right = min(ys) - ys[0], max(ys) - ys[0]
        pmin, pmax = min(x["pitch"] for x in sw), max(x["pitch"] for x in sw)
        worst = max(rows, key=lambda x: x["skew"])
        dfov = max(abs(x["fov"] - lv["fov"]) for x in rows); ddet = max(abs(x["det"] - lv["det"]) for x in rows)
        emin, emax = min(x["body"] for x in sw), max(x["body"] for x in dn); end = rows[-1]
        print("level view: eye %.1f cm from 47 (ground), fov %.2f deg, det %+.3f" % (lv["eye"], lv["fov"], lv["det"]))
        print("looking down + sweep: eye %.1f .. %.1f cm from his body; sweep at pitch %+.1f .. %+.1f deg turned %+.1f .. %+.1f deg; "
              "pin export %s" % (emin, emax, pmin, pmax, left, right, "/".join("%.2f" % x for x in pn)))
        print("all samples: worst skew %.4f (pitch %+.1f), det off by at most %.4f, fov off by at most %.3f deg; after looking up "
              "(pitch %+.1f): eye %.1f cm (%d samples)" % (worst["skew"], worst["pitch"], ddet, dfov, end["pitch"], end["eye"], len(rows)))
        res = {"turned both ways at the down limit": left < -60 and right > 60 and -DOWN - 2 < pmin and pmax < -DOWN + 2,
               "eye stays put looking down + turning (2 cm)": max(x["body"] for x in sw) - emin < 2 and emax - lv["body"] < 10,
               "eye back after looking up (4 cm)": abs(end["eye"] - lv["eye"]) < 4,
               "orthonormal view": worst["skew"] < 0.01 and ddet < 0.01,
               "constant view angle": dfov < 0.05}
        for k, v in res.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
        ok = all(res.values())
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
