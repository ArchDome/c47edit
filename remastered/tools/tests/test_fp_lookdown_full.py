"""Automated headless test: first person, looking down with empty hands, full turns both ways (owner, playtest 043: "I
should be able to look down in first person and do full 360s without any problems ... 47's chest facing one direction but his
head trying to look too far to one side"; c47turn camera.rs fp_look_down, [Camera] LookDownBody).

Cause: with nothing in his hands the body held still until the view was 40 deg round and then followed at 120 deg/s, so the
view ran up to 41 deg off his chest and his shoulder, shirt and arm swept through the picture.
C1_4 street, first person, 60 deg down, 400 deg right then 400 deg left at ~3 deg a frame.
Pass: both turns done; the body within 12 deg of the view all the way; the view a clean rotation (skew < 0.01); level again,
the lock is off and the body waits for the view as before (a 25 deg look to the side leaves him standing still).
Pictures: tools/test-results/fp_lookdown_full/.   `--stock`: without the plugins (expected FAIL).   exit 0 = pass
"""
import math, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

MUTATE = [("ini", "c47turn", "Camera", "LookDownBody", "0")]     # tests/mutate.py: the body waits again: must FAIL
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results", "fp_lookdown_full")
wrap = lambda a: (a + 180) % 360 - 180

def plugins():
    r = os.path.join(headless.RUNS, "fplookfull_" + uuid.uuid4().hex[:6]); d = os.path.join(r, "scripts"); os.makedirs(d, exist_ok=True)
    shutil.copy2(os.path.join(headless.GAME, "Hitman.cfg"), r)                 # lean.rs reads the lean keys from ..\\Hitman.cfg
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nLean=1\nLeanWallCheck=0\nFirstPersonFov=125\nFirstPersonAnchor=0\nFirstPersonBack=15\n")
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    pl = [] if stock else plugins(); ok = False
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=pl, timeout=200)
    try:
        g.advance(3); g.press("f1"); g.advance(1.5)
        if stock: print("no plugins: no first person"); return
        from pe_util import Bin
        def exp(i, name):
            b = Bin(pl[i]); return g.p.modules()[os.path.basename(pl[i]).lower()] - b.base + b.exports[name]
        va, lk = exp(1, "c47menu_fpview"), exp(0, "c47turn_look_down")
        def now():
            v = struct.unpack("<9f", g.p.read(va, 36)); f, u, r = v[0:3], v[3:6], v[6:9]; m = struct.unpack("<9f", g.p.read(g.hero() + 0x8c4, 36))
            d = lambda a, b: sum(x * y for x, y in zip(a, b))
            return (math.degrees(math.atan2(f[2], f[0])), math.degrees(math.atan2(-m[2], -m[0])), math.degrees(math.asin(max(-1, min(1, f[1])))),
                    max(abs(d(f, u)), abs(d(f, r)), abs(d(u, r)), abs(d(f, f) - 1), abs(d(r, r) - 1)))
        for _ in range(20): g.turn(0, 90); g.step(1)
        g.advance(0.6); pitch = now()[2]; gap = skew = 0.0; turned = []; locks = 0; n = 0
        for way in (1, -1):
            last = now()[0]; tot = 0.0; shot = 45
            for _ in range(400):
                g.turn(45 * way, 0); g.step(1); y, b, _, k = now(); tot += wrap(y - last); last = y; n += 1
                gap = max(gap, abs(wrap(y - b))); skew = max(skew, k); locks += g.p.u32(lk)
                if abs(tot) >= shot and way > 0: g.shot(os.path.join(OUT, "t%03d.png" % shot)); shot += 45
                if abs(tot) > 400: break
            turned.append(tot); g.advance(0.5)
        # on a ladder (its state bit, set by the test) and in a real lean the body is left alone, also looking down (review 12-25)
        h = g.hero(); free = {}; lean = exp(1, "c47menu_lean"); st = lambda: g.p.u32(h + 0x3034)
        on = g.p.u32(lk)
        for _ in range(6): g.p.write(h + 0x3034, struct.pack("<I", st() | 0x400)); g.step(1)
        free["ladder"] = (on, g.p.u32(lk)); g.p.write(h + 0x3034, struct.pack("<I", st() & ~0x400)); g.advance(1.0)
        on = g.p.u32(lk); g.game_thread_call(lean, 0xffffffff); g.advance(0.6); leaning = st() & 0x1800000 != 0
        free["lean"] = (on, g.p.u32(lk) if leaning else "NO LEAN"); g.game_thread_call(lean, 0); g.advance(1.0)
        print("lock before -> with the state bit:", free)
        for _ in range(20): g.turn(0, -90); g.step(1)
        g.advance(1.0); up = now(); off = g.p.u32(lk)
        while abs(wrap(now()[0] - up[0])) < 25 and n < 2000: g.turn(20, 0); g.step(1); n += 1
        after = now(); still = abs(wrap(after[1] - up[1]))
        print("pitch %.1f; turned %.0f / %.0f deg; body off the view by at most %.1f deg; skew %.4f; locked in %d of %d frames" % (pitch, turned[0], turned[1], gap, skew, locks, n))
        print("level again: pitch %.1f, lock %d; the view 25 deg aside turned the body %.1f deg" % (up[2], off, still))
        res = {"looking down": pitch < -50, "both full turns": min(map(abs, turned)) > 395, "body with the view (12 deg)": gap < 12,
               "clean view": skew < 0.01, "level: no lock, body waits": off == 0 and still < 5,
               "ladder, lean: no lock": all(v == (1, 0) for v in free.values())}
        for k, v in res.items(): print("  %-32s %s" % (k, "ok" if v else "FAIL"))
        ok = all(res.values())
    finally:
        g.close(); print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
