"""Automated headless test: a lean / step-out shot cannot pass through a wall (lean.rs stage 2, the Hitman 2 rule:
[Menu] LeanWallCheck=1, LeanWallDist=75; tasks/notes/re-lean.md). C1_2, first person, god + invisible.

Set-up found with the gate's own scene ray (export c47menu_lean_ray): a standing character G with a wall 60-250 cm
from him; 47 stands 30 cm on the far side of that wall and 150 cm along it, facing G THROUGH the wall. A stock step-out
(double tap, ~55 cm sideways) would put the gun past the wall plane, so its shots could reach G.
1. gate on (LeanWallDist 75): step out to each side and fire 3 shots per side -> the wall side's lean is refused
   (refusals up) and G is still alive (no shot through the wall).  = PASS/FAIL
2. informational: gate off (LeanWallDist 10 cm, i.e. no wall check) at the same spot: does G die (stock leans shoot
   through walls)?
python tests/test_lean_wall_shot.py
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_lean as TL
import test_syringe as TS

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "LeanWallCheck", "0")]   # tests/mutate.py: lean.rs:55 (the test sets LeanWallDist live, not the check; batch 6 notes)
OUT = os.path.join(TOOLS, "test-results")

def main():
    asi = TL.plugin_dir(1)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi], timeout=150)
    u32 = headless.u32
    res = {}
    try:
        call = lambda n, *a: g.plugin_call(asi, n, a)
        def ray(p, d):
            return call("c47menu_lean_ray", g.remote.alloc(struct.pack("<3f", *p)), g.remote.alloc(struct.pack("<3f", *d))) & 1
        def wall_dist(p, u, reach):
            if not ray(p, u * reach): return None
            lo, hi = 0.0, reach
            for _ in range(10):
                m = (lo + hi) / 2
                if ray(p, u * m): hi = m
                else: lo = m
            return hi
        g.advance(2); g.press("esc"); g.advance(1)
        hp0 = np.array(g.hero_pos())
        cs = sorted(g.characters(), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp0))
        setup = None
        for t in cs[1:25]:
            p0 = np.array(g.char_pos(t)); time_still = p0.copy(); g.advance(0.5)
            if np.linalg.norm(np.array(g.char_pos(t)) - p0) > 5: continue          # walking: skip
            c = p0 + np.array([0, 120.0, 0])
            for a in range(0, 360, 15):
                u = np.array([math.cos(math.radians(a)), 0.0, math.sin(math.radians(a))])
                # start 45 cm out (not inside G himself); a hit near any character is a body, not a wall
                d1 = wall_dist(c + u * 45, u, 205.0)
                dw = None if d1 is None else d1 + 45
                if dw is None or dw < 60: continue
                hitp = c + u * dw
                if min(np.linalg.norm((np.array(g.char_pos(o)) - hitp)[[0, 2]]) for o in cs) < 80: continue
                P = c + u * (dw + 30)                                 # 30 cm past the wall
                if not ray(P, -u * 40) or ray(P, u * 60): continue     # the wall right behind, open space ahead
                for s in (1, -1):
                    f = np.array([-u[2], 0.0, u[0]]) * s                # along the wall
                    if ray(P, f * 190): continue                      # room to stand 150 cm along it
                    Q = P + f * 150
                    v = c - Q; L = float(np.linalg.norm(v))
                    if ray(Q, -u * 25) or not ray(Q, v * (1 - 60 / L)): continue   # not inside the wall; G only through it
                    # the gate's own ray (75 cm along his side, facing G) must meet the wall on one side: 2026-12-20 the
                    # found spots had the wall end before it (the lean went into open space past the wall's end, the gate
                    # rightly let it, and even stock step-out shots never reached G - 'never refuses' was the set-up)
                    sv = np.array([-v[2], 0.0, v[0]]) / L
                    if not (ray(Q, sv * 70) or ray(Q, -sv * 70)): continue
                    floor = lambda p: ray(p, np.array([0, -160.0, 0])) and not ray(p, np.array([0, -100.0, 0]))
                    if not floor(Q) or not floor(P) or not floor(c): continue   # a floor 1-1.6 m under the chest (not the void)
                    setup = (t, c, u, dw, Q); break
                if setup: break
            if setup: break
        if not setup: raise RuntimeError("no wall set-up found near the first 25 characters")
        t, c, u, dw, Q = setup
        nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        print("G = %s; wall %.0f cm from him; 47 30 cm past it and 150 cm along it" % (nm, dw))
        import test_quick_items as Q_
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        held = None
        for k in range(40):
            g.press("pagedown"); g.step(3)
            try: held = Q_.bar_row(g)[1]
            except Exception: held = None
            if held and held.lower().startswith("gun"): break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.0)
        print("in hand:", held)
        from pe_util import Bin
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        def eye_off():
            v = struct.unpack("<12f", g.p.read(base + b.exports["c47menu_fpview"], 48)); hp = np.array(g.hero_pos())
            return float(np.linalg.norm((np.array(v[9:12]) - hp)[[0, 2]]))
        for _ in range(3):                                        # first person (f1 toggles): the eye at 47
            if eye_off() < 40: break
            g.press("f1"); g.advance(1.5)
        print("first person: eye %.0f cm from 47" % eye_off())
        lean = lambda d: call("c47menu_lean", d & 0xffffffff)
        def place():
            v = c - Q; deg = math.degrees(math.atan2(v[2], v[0]))
            TS.place_live(g, tuple(float(x) for x in Q - np.array([0, 115.0, 0])), deg); g.advance(0.8)
        def round_(label):
            place()
            w0 = call("c47menu_lean_wall", 0); s0 = call("c47menu_shots") >> 16
            for d in (-1, 1):
                lean(d); g.advance(0.1); lean(0); g.advance(0.1); lean(d); g.advance(0.8)   # double tap: step out
                hs = g.p.u32(g.hero() + 0x3034); lr = lean(99); gw = call("c47menu_lean_wall", 0)
                print("   lean export %#x (held %d, hero bits %d, posts %d), gate reads %d, refusals %d" % (lr, lr & 3, (lr >> 2) & 3, (lr >> 8) & 0xfff, gw >> 16, gw & 0xffff))
                wy = call("c47menu_lean_why"); print("   gate exits: off %d, leaning %d, no clock %d, camera stale %d, ray clear %d, refused %d" % tuple((wy >> (5 * k)) & 31 for k in range(6)))
                ll = struct.unpack("<9f", g.p.read(base + b.exports["c47menu_lean_last"], 36)); hp = g.hero_pos()
                print("   last gate ray from %s reach %s cam right %s; 47 at %s, u %s, Q %s" % tuple(str(tuple(round(x, 2) for x in v)) for v in (ll[0:3], ll[3:6], ll[6:9], hp, u, Q)))
                for _ in range(3):
                    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(0.7)
                print("   %s, step-out %s: hero state %#x" % (label, "left" if d < 0 else "right", hs))
                g.shot(os.path.join(OUT, "lean_wall_%s_%s.png" % (label.split()[1], "l" if d < 0 else "r")))
                lean(0); g.advance(0.8)
            w1 = call("c47menu_lean_wall", 0); s1 = call("c47menu_shots") >> 16
            dead = g.p.read(t + 0x76e, 1)[0] == 1
            print("%s: refusals +%d, 47's shots %d, G dead %s" % (label, (w1 & 0xffff) - (w0 & 0xffff), s1 - s0, dead))
            return (w1 & 0xffff) - (w0 & 0xffff), s1 - s0, dead
        call("c47menu_lean_wall", 75)
        ref, shots, dead = round_("gate on")
        res["gate on: the wall side refused"] = ref >= 1
        res["gate on: 47 fired"] = shots >= 3
        res["gate on: no shot through the wall"] = not dead
        call("c47menu_lean_wall", 10)
        ref2, shots2, dead2 = round_("gate off")
        print("informational, gate off (stock lean): G dead = %s (True = stock step-out shots pass this wall)" % dead2)
        call("c47menu_lean_wall", 75)
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
