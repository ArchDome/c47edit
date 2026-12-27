"""Automated headless test: noise lure (feature noise_lure, tools/rr_lure.py). Needs sound=True: without Sound.dll the AI hears nothing.

C1_2 test copy: 47 starts 9 m from the door guard (RedDragonMember#door0), invisible to the AI ("invisible 1": the
guard cannot see him), Silverballer (silenced) drawn, first person (c47menu, V twice), turned to face the guard and
looking down so the shot hits the street ~4.5 m ahead - about 4.5 m from the guard. One shot. Expected: the guard's
script logs RRLURE and he walks toward the impact (gets >= 1.5 m closer to it within 8 s).
One investigator per sound: exactly one guard within 15 m walks over (not necessarily the nearest).
"""
import math, os, struct, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy, zipfile
from test_quick_items import to_row
sys.path.insert(0, TOOLS)
import rr_lure
from headless import u32, wintypes, ctypes
import numpy as np

RUN_ALONE = True      # mouse aiming: under the full parallel suite mouse input can be lost
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
POST = "RedDragonMember#door0"
STOCK = "--stock" in sys.argv   # the clean install's C1_2 (Guard.sdl without the lure, not patched here): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 7: tasks/notes/test-audit-antigravity.md)
CLEAN = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_2.zip")

def build_level():
    """The C1_2 test copy (47 9 m from the door guard, lure patch applied if the build has it off): (path, rel)."""
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", "900", "--dx", "0", "--dz", "-1", "--out", p] + (["--src", CLEAN] if STOCK else []), check=True, capture_output=True)
        # the lure patch on this copy's Guard.sdl (the feature may be switched off in the build)
        z = zipfile.ZipFile(p); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
        t = z.read(m).decode("latin-1"); z.close()
        if "R&R lure" not in t and not STOCK: t = rr_lure.patch_guard(t)
        testcopy.make(p, p, drop=("",), scripts={m: t.encode("latin-1")})
    src = CLEAN if STOCK else os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("lure", POST, 900, rr_lure.LURE, STOCK),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.join(TOOLS, "rr_lure.py")])

def aim(g):
    """Silenced pistol, first person, facing the guard, looking down at the street ~4.5 m ahead.
    Returns (guard, fire) - fire() shoots once."""
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
    to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
    g.press("f1"); g.advance(1.5)
    # the guard = the nearest scripted character; face him by turning until aligned
    h = np.array(g.hero_pos())
    others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]   # not 47 himself
    guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    def heading_err():
        h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
        want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
        return (want - (g.hero_yaw() + off) + 180) % 360 - 180      # 47's facing: yaw + offset measured below
    p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
    for _ in range(40):
        e = heading_err()
        if abs(e) < 3: break
        act(); g.turn(-e * 4, 0); g.step(4)
        if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
    act(); g.turn(0, int(os.environ.get("LURE_DY", "270"))); g.step(10)   # look down ~17 deg: impact ~4.5 m ahead
    aim.heading_err = heading_err
    def fire():
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    return guard, fire

def main():
    path, rel = build_level()
    ok = False
    try:
        cmds = ["god 1", "giveall"] + (["invisible 1"] if os.environ.get("LURE_INVISIBLE", "1") == "1" else [])
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=cmds, sound=True)   # sound events need Sound.dll (which also brings the ASI loader: the installed plugins load, no injection)
        try:
            g.capture_log(); g.advance(2)
            guard, fire = aim(g); heading_err = aim.heading_err
            gp0 = np.array(g.char_pos(guard)); h = np.array(g.hero_pos())
            print("47 %.0f cm from the guard, heading error %.0f deg" % (np.linalg.norm((gp0 - h)[[0, 2]]), heading_err()))
            g.take_log()
            fire()
            # where did the bullet hit? ~4.5 m ahead: estimate from 47 towards the guard
            fwd = (gp0 - h)[[0, 2]]; fwd /= np.linalg.norm(fwd)
            impact = h[[0, 2]] + fwd * 450
            # one investigator per sound (rr_lure RRLureFree): any one guard may take it, the others stay
            chars = [c for c in g.characters() if np.linalg.norm(np.array(g.char_pos(c)) - h) > 100]
            dist = lambda c: float(np.linalg.norm(np.array(g.char_pos(c))[[0, 2]] - impact))
            start = {c: dist(c) for c in chars}; best = dict(start); lured = False
            post = {c: np.array(g.char_pos(c)) for c in chars}
            for _ in range(16):
                g.advance(0.5)
                lured |= any("RRLURE" in l for l in g.take_log())
                for c in chars: best[c] = min(best[c], dist(c))
            walkers = [c for c in chars if start[c] < 1500 and start[c] - best[c] >= 150]
            if walkers: guard = max(walkers, key=lambda c: start[c] - best[c]); gp0 = post[guard]
            d0 = start.get(guard, float(np.linalg.norm(gp0[[0, 2]] - impact))); dmin = best.get(guard, d0)
            print("guards walking to the impact: %d" % len(walkers))
            g.shot(os.path.join(TOOLS, "test-results", "lure_at_spot.png"))
            # he stands down after ~10 s and goes back to his post
            back = None
            for _ in range(60):
                g.advance(0.5)
                d = float(np.linalg.norm((np.array(g.char_pos(guard)) - gp0)[[0, 2]]))
                if d < 150: back = d; break
            g.shot(os.path.join(TOOLS, "test-results", "lure_back.png"))
            print("guard to the impact: %.0f cm at the shot, closest %.0f cm; RRLURE logged %s; back at his post: %s"
                  % (d0, dmin, lured, "%.0f cm away" % back if back is not None else "NO (30 s)"))
            ok = lured and len(walkers) == 1 and d0 - dmin >= 150 and back is not None
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
