"""Test: UNLOCKED camera = camera-relative movement (owner 020 / 023, tasks/FIXES.md: "F3 unlocked camera =
camera-relative movement: A/D turn 47's body and walk straight that way (no strafe); the camera can face 47's front;
S walks him towards the camera"). c47turn camera.rs rel_keys / orbit_input, [Camera] UnlockedMove=1.

The crouch-ported C1_4 street (as the playtest builds), c47turn + c47menu with the test install's inis, lockstep at
--fps (60). The unlocked mode is switched on through c47menu's export c47menu_cam[0] (as CameraMode=1 / F3 would).
The mouse orbits the camera round to 47's FRONT (camera within 30 deg of his facing), then for each of W, S, A, D,
from his start with the camera as it is, the key is held 2.5 s:
  1. direction: over the last second he walks within TOL deg of the camera-relative direction (W away from the
     camera, S towards it, A to the camera's left, D to its right)
  2. no strafe / back-pedal: over the last second his body faces within TOL deg of where he walks
  3. no snapping: 47's heading never changes more than MAX_DPS x 0.1 s (+ one 12 deg input step) in any 0.1 s (the
     engine turns him once per 30 Hz input frame, sometimes two in one drawn frame)
`--classic`: [Camera] UnlockedMove=0 (the Blood Money strafe) - expected FAIL on 1 for S / A / D (he strafes and
back-pedals, so 2 fails).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
from pe_util import Bin
from test_fp_jitter import arg, plugin_set
from test_walk_feet import ported_level
from capture_gif import ini_set

RUN_ALONE = True
MUTATE = [("ini", "c47turn", "Camera", "UnlockedMove", "0")]   # = --classic; tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
TOL = 15.0
MAX_DPS = 450.0          # UnlockedTurnSpeed 360 + margin (the engine steps the turn at its 30 Hz input rate)


def wrap(a): return (a + 180.0) % 360.0 - 180.0


def main():
    fps = int(arg("--fps", "60"))
    plugins, tmp = plugin_set(None)
    if "--classic" in sys.argv: ini_set(tmp, "Camera", "UnlockedMove", "0")
    g = headless.Game(ported_level(), lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"], plugins=plugins)
    res = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        mb = Bin(plugins[1]); mc = g.p.modules()["c47menu.asi"] + mb.exports["c47menu_cam"] - mb.base
        tb = Bin(plugins[0]); tbase = g.p.modules()["c47turn.asi"] - tb.base
        cam = lambda: struct.unpack("<12I", g.p.read(tbase + tb.exports["c47turn_cam"], 48))
        f32 = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
        rc = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(rc)); cx, cy = rc.right // 2, rc.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        def home():
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def yaw():
            m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36)); return math.degrees(math.atan2(m[2], m[0]))
        g.p.write(mc, struct.pack("<I", 1)); g.step(10)
        # orbit the camera to his front: ORB (47's heading - the camera's) near 180
        for _ in range(600):
            orb = f32(cam()[2])
            if abs(wrap(orb - 180.0)) < 20.0: break
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + 30) & 0xffff)); g.step(1)
        g.step(10)
        print("camera mode %d, ORB %.0f deg (camera in front of 47 at 180)" % (cam()[0], f32(cam()[2])))
        for key, off in (("forward", 0.0), ("back", 180.0), ("left", 90.0), ("right", -90.0)):   # left: + (a classic A strafe)
            home(); g.step(10)
            ch = f32(cam()[7])                                   # the camera's heading (his heading's terms)
            want = wrap(ch + off)
            g.key_down(key); ys = [yaw()]; ps = [g.hero_pos()]
            if "--dump" in sys.argv:
                g.step(3); sp = struct.unpack("<4I", g.p.read(tbase + tb.exports["c47turn_sprint"], 16)); print("  state %08x -> %08x" % sp[:2])
            for _ in range(int(2.5 * fps)): g.step(1); ys.append(yaw()); ps.append(g.hero_pos())
            g.key_up(key); g.step(int(0.5 * fps))
            if "--dump" in sys.argv: print("  yaw steps", " ".join("%.1f" % wrap(ys[i] - ys[i - 1]) for i in range(1, 40)))
            a, b = ps[-fps - 1], ps[-1]
            walk = wrap(math.degrees(math.atan2(b[2] - a[2], b[0] - a[0])) + 180.0)   # forward = -row0
            dist = math.hypot(b[0] - a[0], b[2] - a[2])
            face = sum(wrap(y - ys[-1]) for y in ys[-fps:]) / fps + ys[-1]
            w = max(1, round(0.1 * fps)); jump = max(abs(wrap(ys[i] - ys[i - w])) for i in range(w, len(ys)))
            ok1 = dist > 50 and abs(wrap(walk - want)) < TOL
            ok2 = abs(wrap(face - walk)) < TOL
            ok3 = jump <= MAX_DPS * 0.1 + 12.5      # + one 30 Hz input step: the engine sometimes runs two in a frame
            print("%-7s camera %.0f -> want %.0f: walks %.0f (%.0f cm/s) %s | faces %.0f %s | biggest turn in 0.1 s %.1f deg %s"
                  % (key, ch, want, walk, dist, "ok" if ok1 else "FAIL", face, "ok" if ok2 else "FAIL (strafe / back-pedal)",
                     jump, "ok" if ok3 else "FAIL (snap)"))
            res += [ok1, ok2, ok3]
    finally:
        g.close()
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
    ok = bool(res) and all(res)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
