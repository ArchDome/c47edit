"""Automated headless test: omnidirectional sprint (playtest 003) - run + back / back diagonals / straight sideways play
Contracts' run animations (c47turn Sprint section `run_clips`, clips ported by tools/anm_crouch_port.py like crouch).

Needs the owner's own Hitman: Contracts install (other hitman titles/Hitman Contracts) - without it SKIP (exit 0).
Lockstep, a crouch-ported private C1_4 (open street, as test_sprint_modifier); before every combo 47 is put back at his start with his
start facing (vfunc 0x5a0, as test_disguise_noskip). Measured over 12 frames after a 12-frame start, as
test_sprint_modifier: speed, direction from his facing (+90 = left), and the clip in the slot the picker chose (+0x945).
  back+run        -> RR_Run_Backward, > 300 cm/s straight back (measured 360; C47 back-pedal 176)
  back+left+run   -> RR_Run_Back45_Left,  > 300 cm/s at +135 deg (355)
  back+right+run  -> RR_Run_Back45_Right, > 300 cm/s at -135 deg (351)
  left+run        -> RR_Run_Strafe_Left,  300..520 cm/s at +90 deg (399; before: C47 45-deg-forward clip)
  right+run       -> RR_Run_Strafe_Right, 300..520 cm/s at -90 deg (400)
  Playtest 004 ("all 3 sprint-backwards animations play too slowly"): the slot's +0x1c (root motion per frame, what the
  picker scales 47's speed to) kept the stock clip's value - back runs moved at the back-pedal's 215-227 cm/s with the
  legs at about half rate, the strafes at 611 (too fast for their clip). Now every RR clip runs at its own rate.
  forward+left+run -> still C47's Run_Strafe_Left (the forward diagonal it was made for), ~45 deg
  back (walk)     -> unchanged (C47's own walk back, not a run clip)
--stock: without c47turn (expected FAIL).   exit 0 = pass"""
import math, os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.append(TOOLS)
import headless, test_crouch, rr_own_car

PL = os.path.join(C47, "mod", "assets", "plugins")
STOCK = "--stock" in sys.argv
PLUGINS = ([] if STOCK else [os.path.join(PL, "c47turn.asi")]) + [os.path.join(PL, "c47menu.asi")]
# tests/mutate.py: c47turn SprintModifier=0 (lib.rs:457: run_clips only runs with it) and RunRateFix=0 (lib.rs:1591: the
# playtest 004 slot rate fix). SKIP (exit 0) without Contracts: prove it on a machine that has the Contracts install.
MUTATE = [("ini", "c47turn", "Move", "SprintModifier", "0"), ("ini", "c47turn", "Move", "RunRateFix", "0")]
WANT = {   # keys: (clip name, min speed, max speed, direction, tolerance)
    "back+run":         ("RR_Run_Backward", 300, 1e9, 180, 20),
    "back+left+run":    ("RR_Run_Back45_Left", 300, 1e9, 135, 25),
    "back+right+run":   ("RR_Run_Back45_Right", 300, 1e9, -135, 25),
    "left+run":         ("RR_Run_Strafe_Left", 300, 520, 90, 15),
    "right+run":        ("RR_Run_Strafe_Right", 300, 520, -90, 15),
    "forward+left+run": ("Run_Strafe_Left", 300, 1e9, 45, 20),
    "back":             (None, 50, 250, 180, 20),
}

def wrap(a): return (a + 180) % 360 - 180

def main():
    if not os.path.exists(test_crouch.CONTRACTS):
        print("SKIP: no Hitman: Contracts install to port the run clips from (%s)" % test_crouch.CONTRACTS); sys.exit(0)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")   # open street at 47's start (C1_2's has walls)
    def build(p):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(p): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    path, rel = headless.cached_level("C1_HongKong", build, key=("crouch_c14", 1),
        depends=[src, os.path.join(TOOLS, "anm_crouch_port.py")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=PLUGINS)
    res = {}
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        m0 = g.p.read(h + 0x8c4, 36); p_start = np.array(g.hero_pos())
        # own_car_exit (12-26) parks 47's car by the kerb 3.9 m on from his start, across his strafe path: the strafes
        # (both run to that side, one of them turned round) reached its end inside the window (150 cm/s, Std_Pose). So
        # every run starts 3 m further back along that kerb (rr_own_car.KERB), the car 6.9 m away.
        (ka, kb) = rr_own_car.KERB; ku = np.array([kb[0] - ka[0], 0.0, kb[1] - ka[1]]); ku /= np.linalg.norm(ku)
        p_start = p_start - 300.0 * ku
        # 47 turned round (yaw + 180) for the back and left runs: at playtest 004's speeds (back ~350 cm/s) the street's
        # wall behind / left of his start was reached inside the measuring window
        r = struct.unpack("<9f", m0)
        m180 = struct.pack("<9f", *[(-v if k % 3 != 1 else v) for k, v in enumerate(r)])
        def home(flip=False):
            bm = g.remote.alloc((m180 if flip else m0) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(p_start + np.array([0, 10.0, 0]))) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        for name in WANT:
            home(name.startswith("back") or name == "left+run")
            keys = name.split("+"); h0 = g.hero_yaw() + 180
            for k in keys: g.key_down(k); g.step(1)
            g.step(12 - len(keys)); p0 = np.array(g.hero_pos())
            clips = set()
            for _ in range(12):
                g.step(1); cur = g.p.u32(h + 0x945)
                if cur > 0x10000 and g.p.u32(cur) > 0x10000: clips.add(g.p.cstr(g.p.u32(cur), 30))
            p1 = np.array(g.hero_pos())
            for k in keys: g.key_up(k)
            g.step(10)
            d = (p1 - p0)[[0, 2]]; sp = float(np.linalg.norm(d)) * 30 / 12
            res[name] = (sp, wrap(math.degrees(math.atan2(d[1], d[0])) - h0) if sp > 20 else float("nan"), clips)
    finally:
        g.close()
    ok = True
    for name, (clip, lo, hi, ang, tol) in WANT.items():
        sp, dr, clips = res[name]
        good = lo <= sp <= hi and abs(wrap(dr - ang)) <= tol and (clip is None and not any(c.startswith("RR_Run") for c in clips)
                                                                 or clip in clips)
        ok &= good
        print("%-17s %4.0f cm/s at %+6.1f deg, clips %s  want %s %d..%s cm/s at %+d+-%d  %s" % (name, sp, dr, sorted(clips),
              clip or "no RR_Run clip", lo, "" if hi > 1e8 else int(hi), ang, tol, "ok" if good else "WRONG"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
