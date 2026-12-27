"""Automated headless test: the camera keys (tasks/SPEC_CAMERA_MODES.md, playtest 007; c47menu camera.rs).

C1_2 with a c47menu copy (ini ThirdPersonMode=0: start over the shoulder, right; the default is classic centred). The gameplay camera (MouseConCam, world position at
+8) is measured in 47's walking frame (behind, right, up):
1. start: over the right shoulder (right 20..50 cm).
2. H: the left shoulder - the side slides (c47menu_cam[10] seen between the two sides) and ends left (-50..-20).
3. V, V: medium then far - the camera backs off (medium > close + 50, far > medium + 60 where walls allow).
   Screenshot test-results/camera_keys_far.png (far: all of 47 with room).
4. F2: classic centred (sideways < 8 % of the distance + 5 cm), mode 1 (c47menu_cam[9]); test-results/camera_keys_classic_far.png.
Before 2-4 (C1_2's intro cut-scene takes 47 some 30 s in): F2, F2 = cinematic (mode 2): A held 1 s turns 47
(> 30 deg) and he hardly moves (< 60 cm) - tank controls; F2: over the shoulder again (mode 0), A (or D, if a wall
blocks) held: he side-steps (> 60 cm) and keeps his heading (< 10 deg).
--stock: without the plugin (expected to FAIL).
--fp-off: [Menu] FirstPerson=0 (a3-camkeys): every check above must still pass (the camera keys used to be set up only
with FirstPerson on), and at the end F1 must change nothing: the view stays third person (c47menu_cam[1] != 2) and the
camera stays where it was (< 20 cm).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from pe_util import Bin

MUTATE = [("ini", "c47menu", "Menu", "CameraModeKey", "0"), ("ini", "c47menu", "Menu", "ShoulderSwapKey", "0"), ("ini", "c47menu", "Menu", "CameraDistanceKey", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(os.path.dirname(HERE), "test-results", "camera_keys_plugins")
ASI = os.path.join(PLUG, "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results")

def wrap(a): return (a + 180) % 360 - 180

def main():
    stock = "--stock" in sys.argv
    fp_off = "--fp-off" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC, ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nThirdPersonMode=0\n" + ("FirstPerson=0\n" if fp_off else ""))
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    res = {}
    try:
        g.advance(2)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        mc = None
        if not stock:
            b = Bin(ASI); mc = g.p.modules()["c47menu.asi"] + b.exports["c47menu_cam"] - b.base
        slot = lambda i: g.p.u32(mc + 4 * i) if mc else 0
        fslot = lambda i: struct.unpack("<f", struct.pack("<I", slot(i)))[0]
        fr = {}
        def frame():                      # 47's walking frame (forward, right): walk a moment
            h0 = np.array(g.hero_pos()); g.hold("forward", 0.5); h1 = np.array(g.hero_pos())
            f = (h1 - h0)[[0, 2]]; f /= np.linalg.norm(f) + 1e-9
            fr["f"], fr["r"] = f, np.array([f[1], -f[0]])
        frame()
        def where():
            f, right = fr["f"], fr["r"]
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            o = (c - h)[[0, 2]]
            return float(-(o @ f)), float(o @ right), float(c[1] - h[1])
        fmt = lambda v: "(behind %.0f, right %.0f, up %.0f)" % v
        start = where(); res["start: right shoulder"] = 20 < start[1] < 50
        # movement first: C1_2's intro cut-scene (the limousine driver) takes 47 over some 30 s in
        def hold_a(key="left"):
            y0, p0 = g.hero_yaw(), np.array(g.hero_pos()); g.hold(key, 1.0); g.step(5)
            return wrap(g.hero_yaw() - y0), float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        g.press("f2"); g.advance(0.5); g.press("f2"); g.advance(0.5); m2 = slot(9) & 0xff
        tank = hold_a()
        g.press("f2"); g.advance(0.5); m0 = slot(9) & 0xff
        strafe = hold_a()
        if strafe[1] < 60: strafe = hold_a("right")                    # (a wall or the car on his left)
        print("A held 1 s: cinematic (mode %d) turned %+.0f deg, moved %.0f cm; over the shoulder (mode %d) turned %+.0f deg, moved %.0f cm"
              % (m2, tank[0], tank[1], m0, strafe[0], strafe[1]))
        res["cinematic: A turns 47"] = m2 == 2 and abs(tank[0]) > 30 and tank[1] < 60
        res["over the shoulder: A side-steps"] = m0 == 0 and abs(strafe[0]) < 10 and strafe[1] > 60
        frame(); g.advance(1.0)
        g.press("h"); sides = []
        for _ in range(12): g.step(1); sides.append(fslot(10))
        g.advance(1.0); left = where()
        mid = [s for s in sides if -30 < s < 30]
        print("H: side %s; slide %s" % (fmt(left), ["%.0f" % s for s in sides]))
        res["H: left shoulder, slid"] = -50 < left[1] < -20 and len(mid) >= 1
        g.press("h"); g.advance(1.0)
        close = where()
        g.press("v"); g.advance(2.0); med = where()
        g.press("v"); g.advance(2.0); far = where()
        g.shot(os.path.join(OUT, "camera_keys_far.png"))
        print("distances: close %s, medium %s, far %s" % (fmt(close), fmt(med), fmt(far)))
        res["V: medium, far"] = med[0] > close[0] + 50 and far[0] > med[0] + 60
        g.press("f2"); g.advance(2.0); old = where()
        frame(); g.advance(1.0); classic = where(); m1 = slot(9) & 0xff
        print("F2: in the walking frame from before H / V: %s; walked again: %s" % (fmt(old), fmt(classic)))
        g.shot(os.path.join(OUT, "camera_keys_classic_far.png"))
        print("F2: classic far %s mode %d" % (fmt(classic), m1))
        res["F2: classic centred"] = abs(classic[1]) < 0.08 * classic[0] + 5 and m1 == 1   # (far: the walking frame is a few deg off)
        if fp_off:                        # FirstPerson=0: F1 is taken but does nothing
            before = where(); g.press("f1"); g.advance(1.5); after = where(); view = slot(1)
            moved = math.dist(before, after)
            print("FirstPerson=0, F1: view %d, camera moved %.0f cm %s -> %s" % (view, moved, fmt(before), fmt(after)))
            res["FirstPerson=0: F1 does nothing"] = view != 2 and moved < 20
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == (8 if fp_off else 7)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
