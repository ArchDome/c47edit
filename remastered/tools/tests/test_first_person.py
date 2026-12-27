"""Automated headless test: camera views (features first_person / over-the-shoulder, scripts\\c47menu.asi; F1 / F2 since 007).

C1_2 with c47menu loaded (defaults). The gameplay camera (MouseConCam, found by name in the engine's object table,
world position at +8) sits ~1.5 m behind 47 stock. The mission starts classic centred (> 100 cm behind, within
15 cm sideways; F2 typed into the in-game console does nothing); F2, F2 (cinematic, then) -> over the shoulder (camera
80-140 cm behind, 20-50 cm to his right); F1 -> first person (camera within 40 cm of 47 horizontally, 120-170 cm up;
47 still walks); F1 -> back to the shoulder view it left. Screens: test-results/fps/view_<n>.png. `--stock`: without the plugin
(expected to FAIL: the camera stays the stock one).
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

def wrap(a): return (a + 180) % 360 - 180

MUTATE = [("feature_off", "first_person"), ("no_plugin", "c47menu")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "fps")

def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        # 47's facing: walk a moment first, then measure the camera in his walking frame (behind, right, up)
        h0 = np.array(g.hero_pos()); g.hold("forward", 0.5); h1 = np.array(g.hero_pos())
        f = (h1 - h0)[[0, 2]]; f /= np.linalg.norm(f) + 1e-9
        right = np.array([f[1], -f[0]])                   # left-handed, Y up: right of the walking direction
        def where(tag):
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            o = (c - h)[[0, 2]]
            g.shot(os.path.join(OUT, "view_%s.png" % tag))
            return float(-(o @ f)), float(o @ right), float(c[1] - h[1])
        g.advance(1.5); classic = where("0_classic")                   # (the camera trails the walk above)
        # typing F2 into the in-game console must not switch the camera
        g.press("tilde"); g.advance(0.3); g.press("f2"); g.advance(0.3); g.press("tilde"); g.advance(2.0)
        console = where("0_console")
        g.press("f2"); g.advance(0.5); g.press("f2"); g.advance(2.0); shoulder = where("1_shoulder")
        g.press("f1"); g.advance(2.0); first = where("2_first")
        # first person look left / right (playtest 2026-11-29): mouse X must turn the view, as much as 47, and the
        # view must point where he walks. The view is read from c47menu's exported c47menu_fpview block (the matrix
        # the camera set call gets: row 0 = forward) straight from memory, no remote call between inputs.
        yaw_ok = True; turned = (float("nan"),) * 2; walk_off = float("nan")
        have = not stock and "c47menu.asi" in g.p.modules()       # (a missing plugin = a FAIL below, not a KeyError)
        if not stock and not have: print("c47menu.asi is not loaded: no first person"); yaw_ok = False
        if have:
            from pe_util import Bin
            b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
            vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(struct.unpack("<16f", g.p.read(va, 64)))
            r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            # a game window starting next to ours can leave it "inactive", and an inactive game ignores the mouse
            # (seen in run_all: 0.0 deg) - WM_ACTIVATEAPP + WM_ACTIVATE first, as headless.menu_point does
            headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
            # mouse control off, as the ToggleMouseControl key (F1 in the playtest Hitman.cfg) leaves it: hero+0x900.
            # Stock, nothing would turn in any view; first person keeps it on.
            g.p.write(g.hero() + 0x900, b"\0"); g.step(3)
            mouse_ctl = g.p.read(g.hero() + 0x900, 1)[0]
            v0, h0 = vyaw(), g.hero_yaw()
            for _ in range(10):                   # +100 px a frame for 10 frames (lockstep: one move per frame; 64 deg at FirstPersonTurnSpeed 8 -
                                                  # at 128 deg the C1_2 street turns his walk 3 deg off the view by collision)
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((r.bottom // 2) << 16) | (r.right // 2 + 100)); g.step(1)
            g.step(5)
            turned = (wrap(vyaw() - v0), wrap(g.hero_yaw() - h0))
        p0 = np.array(g.hero_pos()); g.hold("forward", 1.0); p1 = np.array(g.hero_pos())
        walked = float(np.linalg.norm(p1 - p0))
        if have:
            walk_off = wrap(math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0])) - vyaw())
            yaw_ok = abs(turned[0]) > 30 and abs(turned[0] - turned[1]) < 3 and abs(walk_off) < 3
            for _ in range(10):                   # turn back, so the stock view below is judged in his walking frame
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((r.bottom // 2) << 16) | (r.right // 2 - 100)); g.step(1)
            g.step(5)
        g.press("f1"); g.advance(2.0); back = where("3_back")
        fmt = lambda v: "(behind %.0f, right %.0f, up %.0f)" % v
        print("start (classic) %s, after F2 in the console %s, shoulder %s, first %s, back %s; walked %.0f cm in first person"
              % (fmt(classic), fmt(console), fmt(shoulder), fmt(first), fmt(back), walked))
        print("first person: mouse control switched off -> %s 3 frames later; mouse +1000 px turned the view %+.1f deg, "
              "47 %+.1f deg; walking %+.1f deg off the view" % ("on again" if have and mouse_ctl else "off",
              turned[0], turned[1], walk_off))
        ok = (80 < shoulder[0] < 140 and 20 < shoulder[1] < 50 and 110 < shoulder[2] < 170 and abs(console[1]) < 15
              and classic[0] > 100 and abs(classic[1]) < 15 and 20 < back[1] < 50
              and abs(first[0]) < 40 and 120 < first[2] < 170 and back[0] > 100 and walked > 50 and yaw_ok)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
