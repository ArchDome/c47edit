"""Automated headless test: the camera sway ("screen shake") runs at the same speed at any frame rate, and
ScreenSway=0 stops it (c47gfx sway.rs; playtest 004).

The follow camera MouseConCam (vtable 0xfeb1748) adds (sin a + sin b, sin c + sin d) to its position; stock, the
phases (floats +0x65 / +0x69 / +0x6d / +0x71) grow 0.01 / 0.02 / 0.005 / 0.015 rad PER FRAME. Lockstep C1_2, the
camera object found by its vtable; phase a is read over 2 s of game time with 1/30 s frames, then with 1/120 s
frames (lockstep's own dt = the frame rate).
  pass = phase a grows 0.3 rad per game second at both rates (+-10 %), and with env C47GFX_SWAY=0 (= ScreenSway=0)
  it does not grow at all.
`--stock`: no plugin (expected to FAIL: 0.3 at 30 fps, 1.2 at 120 fps).
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
from gfx_common import GFX

RUN_ALONE = False
VT = 0x0feb1748 - 0x0fcc0000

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

def run(stock, off):
    if off: os.environ["C47GFX_SWAY"] = "0"
    try: g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [GFX])
    finally: os.environ.pop("C47GFX_SWAY", None)
    try:
        g.step(10)
        cs = cams(g)
        live = [c for c in cs if (lambda a: (g.step(2), phase(g, c) != a)[1])(phase(g, c))] or cs
        c = live[0]
        st = g.plugin_call(GFX, "c47gfx_sway") if not stock else 0
        r30, r120 = rate(g, c, 1 / 30), rate(g, c, 1 / 120)
        print("%-22s cameras %d (moving %d), sites %d: phase a %.3f rad/s at 30 fps, %.3f at 120 fps" % (
            "stock" if stock else ("ScreenSway=0" if off else "ScreenSway=1"), len(cs), len(live), st & 0xff, r30, r120))
        return r30, r120
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    r30, r120 = run(stock, False)
    ok = abs(r30 - 0.3) < 0.03 and abs(r120 - 0.3) < 0.03
    if not stock:
        o30, o120 = run(False, True)
        ok = ok and abs(o30) < 1e-4 and abs(o120) < 1e-4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
