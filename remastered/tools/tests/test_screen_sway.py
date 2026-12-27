"""Automated headless test: the camera sway ("screen shake") is half its old size by default, runs at the same speed
at any frame rate, and ScreenSway=0 stops it (c47gfx sway.rs; playtest 004, owner 2026-12-01: reduce it + off switch).

The follow camera MouseConCam (vtable 0xfeb1748) adds (sin a + sin b, sin c + sin d) to its position; stock, the
phases (floats +0x65 / +0x69 / +0x6d / +0x71) grow 0.01 / 0.02 / 0.005 / 0.015 rad PER FRAME. Lockstep C1_2, 47
standing still, the camera object found by its vtable.
  speed: phase a is read over 2 s of game time with 1/30 s frames, then with 1/120 s frames (lockstep's own dt = the
         frame rate): it must grow 0.3 rad per game second at both rates (+-10 %).
  size:  the view position (the vector at [camera +8] +8, measured: it moves only with the sway while 47 stands) is
         fitted over 120 frames of 1/30 s to the sway terms of the phases; the fitted gain with the default SwayStrength (50)
         must be 0.5 x that of SwayStrength=100 (env C47GFX_SWAY_PCT, = the stock size) +-15 %, and with
         ScreenSway=0 (env C47GFX_SWAY=0) under 5 % of it.
`--stock`: no plugin (expected to FAIL: 0.3 at 30 fps, 1.2 at 120 fps).
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
from gfx_common import GFX

RUN_ALONE = "timing"              # the plugin reads frame time on a 10 ms tick: drifts under parallel load
VT = 0x0feb1748 - 0x0fcc0000
MUTATE = [("ini", "c47gfx", "Window", "SwayStrength", "100"), ("env", "C47GFX_SWAY", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def cams(g):
    pat = np.uint32(g.p.modules()["hitmandlc.dlc"] + VT); out = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 64 << 20: continue
        try: raw = np.frombuffer(g.p.read(base, size), dtype="<u4")
        except OSError: continue
        out += [base + 4 * int(i) for i in np.nonzero(raw == pat)[0]]
    return out

def phase(g, c): return struct.unpack("<f", g.p.read(c + 0x65, 4))[0]

def rate(g, c, dt):
    g.lockstep(True, dt); g.step(3)
    p0, t0 = phase(g, c), g.time()
    g.step(int(round(2.0 / dt)))
    p1, t1 = phase(g, c), g.time()
    return (p1 - p0) / (t1 - t0)

def spread(g, c):
    """How strongly the view position follows the sway: 120 frames of 1/30 s, position (x, y, z) fitted to
    [1, sin a + sin b, sin c + sin d] (the phases the frame used); the norm of the fitted 3x2 gain = the sway's size
    (independent of where in its cycle the run happens to be)."""
    g.lockstep(True, 1 / 30); g.step(3)
    node = struct.unpack("<I", g.p.read(c + 8, 4))[0]
    X, Y = [], []
    for _ in range(120):
        a, b, cc, d = struct.unpack("<4f", g.p.read(c + 0x65, 16))
        g.step(1)
        X.append((1.0, np.sin(a) + np.sin(b), np.sin(cc) + np.sin(d)))
        Y.append(struct.unpack("<3f", g.p.read(node + 8, 12)))
    coef, *_ = np.linalg.lstsq(np.array(X), np.array(Y), rcond=None)
    return float(np.linalg.norm(coef[1:]))

def run(stock, env, speed):
    os.environ.update(env)
    try: g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [GFX])
    finally:
        for k in env: os.environ.pop(k, None)
    try:
        g.step(10)
        cs = cams(g)
        live = [c for c in cs if (lambda a: (g.step(2), phase(g, c) != a)[1])(phase(g, c))] or cs
        c = live[0]
        st = g.plugin_call(GFX, "c47gfx_sway") if not stock else 0
        sd = spread(g, c)
        r30, r120 = (rate(g, c, 1 / 30), rate(g, c, 1 / 120)) if speed else (0.0, 0.0)
        name = "stock" if stock else " ".join("%s=%s" % kv for kv in env.items()) or "default"
        print("%-20s cameras %d (moving %d), speed sites %d, size sites %d, on %d, strength %d%%: view gain %.4f%s" % (
            name, len(cs), len(live), st & 0xf, (st >> 4) & 0xf, (st >> 8) & 1, st >> 16, sd,
            ", phase a %.3f rad/s at 30 fps, %.3f at 120 fps" % (r30, r120) if speed else ""))
        return st, sd, r30, r120
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    st, sd, r30, r120 = run(stock, {}, True)
    ok = abs(r30 - 0.3) < 0.03 and abs(r120 - 0.3) < 0.03
    if not stock:
        ok = ok and st & 0xff == 0x6c and st >> 16 == 50
        _, full, _, _ = run(False, {"C47GFX_SWAY_PCT": "100"}, False)
        _, off, _, _ = run(False, {"C47GFX_SWAY": "0"}, False)
        print("default / full = %.3f (want 0.5), off / full = %.3f (want 0)" % (sd / full, off / full))
        ok = ok and full > 0.05 and abs(sd / full - 0.5) < 0.075 and off / full < 0.05
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
