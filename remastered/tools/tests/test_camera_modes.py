"""Automated headless test: camera modes and distances (playtest 003 "Camera / view"; c47menu camera.rs, V = distance,
c47turn camera.rs orbit).

C1_2 with c47turn + c47menu copied with their own ini (ThirdPersonMode=1: the classic centred view; V cycles the
distance 150 / 260 / 420 cm). The unlocked orbit (ini CameraMode=1; no key since 007) is switched through c47menu's
export c47menu_cam[0], as the ini would set it. The gameplay camera (MouseConCam, found by name in the object table, world position at
+8) is measured relative to 47:
  classic   - the mouse turns 47 (stock behaviour);
  unlocked  - the mouse orbits the camera round 47 (bearing changes > 25 deg) while 47 does not turn;
  W         - 47 turns to the camera's heading and walks "into the screen" (walk direction within 10 deg of the view);
  V, V      - the camera backs off: medium > 190 cm, far at least 30 cm further (walls may stop it short of 400);
  classic   - again: the mouse turns 47, the camera swings back behind him; V - near (~150 cm) again.
`--stock`: without the plugins (expected to FAIL: V does nothing, the mouse always turns 47).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

MUTATE = [("no_plugin", "c47turn"), ("ini", "c47menu", "Menu", "CameraDistanceKey", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
PLUG = os.path.join(TOOLS, "test-results", "camera_modes_plugins")

def wrap(a): return (a + 180) % 360 - 180

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(SRC, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nThirdPersonMode=1\n")
    with open(os.path.join(PLUG, "c47turn.ini"), "w") as f: f.write("[Camera]\nHeadFollow=0\n")   # body waits until 60 deg since 12/09 (test_head_follow)
    plugins = [] if stock else [os.path.join(PLUG, "c47turn.asi"), os.path.join(PLUG, "c47menu.asi")]   # c47menu last
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=plugins)
    ok = False
    try:
        g.advance(2)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        def rel():                         # camera bearing seen from 47 (deg, world) and horizontal distance
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            o = c - h; return math.degrees(math.atan2(o[2], o[0])), math.hypot(o[0], o[2])
        def mouse(dx, frames):
            for _ in range(frames):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + dx) & 0xffff)); g.step(1)
            g.step(5)
        def turn(dx, frames):              # -> (47 turned, camera bearing turned relative to 47's own turn)
            y0, (b0, _) = g.hero_yaw(), rel(); mouse(dx, frames)
            y1, (b1, _) = g.hero_yaw(), rel()
            return wrap(y1 - y0), wrap((b1 - b0) - (y1 - y0))
        if not stock:
            from pe_util import Bin
            b = Bin(plugins[1]); mc = g.p.modules()["c47menu.asi"] + b.exports["c47menu_cam"] - b.base
        unlock = lambda on: None if stock else g.p.write(mc, struct.pack("<I", on))
        c_turn = turn(20, 30)
        unlock(1); g.step(3)
        u_turn = turn(40, 30)
        p0 = np.array(g.hero_pos()); b_before = rel()[0]; g.hold("forward", 1.5)
        p1 = np.array(g.hero_pos()); g.hold("forward", 0.5); p2 = np.array(g.hero_pos()); g.step(5)
        walk = math.degrees(math.atan2(p2[2] - p1[2], p2[0] - p1[0]))
        look = wrap(rel()[0] + 180)                                     # the camera looks from its bearing at 47
        walk_off = wrap(walk - look)
        walked = float(np.linalg.norm((p2 - p0)[[0, 2]]))
        g.shot(os.path.join(TOOLS, "test-results", "camera_modes_unlocked.png"))
        d_near = rel()[1]
        g.press("v"); g.advance(2.5); d_med = rel()[1]
        g.press("v"); g.advance(2.5); d_far = rel()[1]
        g.shot(os.path.join(TOOLS, "test-results", "camera_modes_far.png"))
        unlock(0); g.advance(1.5)
        behind = wrap(rel()[0] - b_before)                              # not used to judge; printed
        c2_turn = turn(20, 30)
        g.press("v"); g.advance(2.5); d_back = rel()[1]
        print("classic: mouse +600 px -> 47 %+.1f deg, camera %+.1f deg round him" % c_turn)
        print("unlocked: mouse +1200 px -> 47 %+.1f deg, camera %+.1f deg round him" % u_turn)
        print("unlocked W: walked %.0f cm, %+.1f deg off the camera's view" % (walked, walk_off))
        print("distance near %.0f, medium %.0f, far %.0f cm; classic again: mouse -> 47 %+.1f deg, camera %+.1f; near %.0f"
              % (d_near, d_med, d_far, c2_turn[0], c2_turn[1], d_back))
        ok = (abs(c_turn[0]) > 10 and abs(u_turn[0]) < 1 and abs(u_turn[1]) > 25 and walked > 100 and abs(walk_off) < 10
              and d_med > 190 and d_far > d_med + 30 and abs(c2_turn[0]) > 10 and abs(c2_turn[1]) < 3 and d_back < 175)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
