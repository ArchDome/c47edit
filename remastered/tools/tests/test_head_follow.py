"""Test: 47 doesn't turn on a dime (owner playtest 020; c47turn.ini [Camera] HeadFollow=1 + [Turn] SteadyHead=0, both the
plugin's defaults now). In the classic camera, standing (unarmed, and with --armed a gun in hand: owner 021), the mouse
turns the camera; 47's chest and legs stay put and only his HEAD follows the camera, up to HeadFollowAngle (40 deg); past
it the body turns after the camera (in game time, at BodyTurnSpeed = 120 deg/s) with his own turn-in-place clips (feet
step), until he faces it, and stops - every turn the same (owner 022). The head never twists more than HeadNeckLimit
(60 deg) off the chest (Spine1 bone): past it the body keeps up with the camera.
C1_2, c47turn + c47menu with the plugins' built-in defaults (empty c47turn.ini), run at 30 fps AND 120 fps (lockstep;
the mouse moves the same degrees per second at both):
  1. camera turned ~20 deg: body stays (< 3 deg); head turned towards the camera (c47turn_head[1] within 6 deg of the gap)
  2. camera turned on to ~85 deg: the body turns after it, no faster than 140 deg/s (0.1 s windows), and ends with the
     head covering what is left (gap under 40 deg, head turn within 6 deg of it); while it turns, the turn slots
     +0x20a9 / +0x214d hold his own turn clips (not the standing pose)
  3. camera back ~20 deg: body stays; then W for 1.5 s: he faces the camera's way (< 8 deg)
  4. 30 fps vs 120 fps: the catch-up takes the same game time (within 25 %)
  6. (unarmed) camera turning on at 60 deg/s for 3.5 s (owner 022: "the next ones come faster"): at least 2 body turns, each
     taking the same time (within 15 %), and he stands still between them
  7. (unarmed) camera turning on at 150 deg/s for 1.5 s (owner 022: the neck "appears unnatural/impossible"): the head bone's yaw
     off the chest bone's (model space) stays under 63 deg on every frame
  5. (--armed only) camera ~25 deg round, body still; one shot (left click): within 0.3 s he faces the camera (< 6 deg)
`--shots`: screenshots instead of a judged run (a g.shot() makes one lockstep step ~87 ms, so it would spoil the rate
checks): tools/test-results/head_follow/<tag>_1_head.png (camera 20 deg round), _2_head35.png (camera
~35 deg round, just before the body turns); --armed adds _armed to the tag.
`--stock`: HeadFollow=0 SteadyHead=1 (playtest 020 ini: 47 snaps round with the camera) - expected FAIL on 1.
`--armed`: the same with the UZI out (giveall, quick key 3, a click), plus check 5.
`--fps N`: one run at N fps only.   exit 0 = pass
"""
import math, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

MUTATE = [("ini", "c47turn", "Camera", "HeadFollow", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results", "head_follow")

def wrap(a): return (a + 180) % 360 - 180
def f32(u): return struct.unpack("<f", struct.pack("<I", u))[0]

def plugins(ini):
    d = os.path.join(headless.RUNS, "headfollow_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write(ini)
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

class _Done(Exception): pass

def run(fps, stock, shots, gun=False):
    ini = "[Camera]\nHeadFollow=0\n[Turn]\nSteadyHead=1\n" if stock else ""
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"] + (["giveall"] if gun else []),
                      plugins=plugins(ini))
    res = {"fps": fps}
    try:
        g.advance(2)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        b = Bin(g.plugins[-1]); base = g.p.modules()["c47menu.asi"] - b.base
        view = lambda: struct.unpack("<16f", g.p.read(base + b.exports["c47menu_fpview"], 64))
        vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(view())
        armed = lambda: struct.unpack("<14I", g.p.read(base + b.exports["c47menu_cam"], 56))[13]
        cb = Bin(g.plugins[0]); cbase = g.p.modules()["c47turn.asi"] - cb.base
        th = lambda: struct.unpack("<4I", g.p.read(cbase + cb.exports["c47turn_head"], 16))
        hero = g.hero()
        u32 = lambda off: struct.unpack("<I", g.p.read(hero + off, 4))[0]
        px = max(1, round(40 * 30 / fps))                    # same mouse degrees per second at any fps
        def mouse(secs, sign, track=None):
            for _ in range(round(secs * fps)):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + sign * px) & 0xffff)); g.step(1)
                if track is not None:
                    track.append((g.hero_yaw(), u32(0x20a9), u32(0x214d)))
                    if shots and len(track) == round(0.4 * fps):     # camera ~35 deg round, body not turning yet
                        g.shot(os.path.join(OUT, "%s_2_head35.png" % shots))
            g.step(max(1, fps // 10))
        g.advance(1)
        click = lambda down: headless.u32.PostMessageW(g.hwnd, 0x0201 if down else 0x0202, 1 if down else 0, (cy << 16) | cx)
        if gun:
            g.press("3"); g.advance(1.0); click(True); g.step(2); click(False); g.advance(2.5)   # the gun out
        res["armed"] = armed()
        std = u32(0xae1)
        c0, h0 = vyaw(), g.hero_yaw()
        mouse(16 / 30, 1); g.advance(1.0)
        cam, body = wrap(vyaw() - c0), wrap(g.hero_yaw() - h0)
        head = f32(th()[1])
        res["1"] = (cam, body, head)
        if shots: g.shot(os.path.join(OUT, "%s_1_head.png" % shots))
        track = []
        mouse(50 / 30, 1, track)
        for _ in range(round(3.0 * fps)):
            g.step(1); track.append((g.hero_yaw(), u32(0x20a9), u32(0x214d)))
        cam, body = wrap(vyaw() - c0), wrap(g.hero_yaw() - h0)
        yaws = [t[0] for t in track]
        w = max(1, fps // 10)                                # 0.1 s windows
        rate = max(abs(wrap(yaws[i + w] - yaws[i])) * fps / w for i in range(len(yaws) - w))
        moving = [i for i in range(1, len(yaws)) if abs(wrap(yaws[i] - yaws[i - 1])) > 0.05]
        dur = (moving[-1] - moving[0] + 1) / fps if moving else 0.0
        turn_std = sum(1 for i in moving if track[i][1] == std or track[i][2] == std)
        res["2"] = (cam, body, wrap(cam - body), rate, dur, turn_std, len(moving))
        res["2h"] = f32(th()[1])
        c1, h1 = vyaw(), g.hero_yaw()
        mouse(16 / 30, -1); g.advance(1.0)
        res["3"] = (wrap(vyaw() - c1), wrap(g.hero_yaw() - h1))
        g.key_down("forward"); g.advance(1.5); g.key_up("forward"); g.advance(0.5)
        res["3w"] = wrap(vyaw() - 180 - g.hero_yaw())        # the view row points 180 deg from the camera heading
        if gun:
            g.advance(2.0); c2, h2 = vyaw(), g.hero_yaw()
            mouse(20 / 30, 1); g.advance(1.0)
            before = wrap(g.hero_yaw() - h2); cam5 = wrap(vyaw() - c2)
            click(True); g.step(1); click(False); g.advance(0.3)
            aim = struct.unpack("<d", g.p.read(hero + 0x2f80, 8))[0]
            res["5"] = (cam5, before, wrap(vyaw() - c2 - (g.hero_yaw() - h2)), aim)
        def bone_yaw(pz, i): m = pz[12 * i:12 * i + 12]; return math.degrees(math.atan2(m[8], m[6]))
        def pose():
            skin = g.p.u32(hero + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            return struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
        def sweep(dps, secs, rest):
            acc = 0.0; ys = []; neck = []
            for i in range(round((secs + rest) * fps)):
                if i < secs * fps:
                    acc += dps / fps / 0.03125; n = int(acc); acc -= n             # 0.03125 deg a mouse pixel
                    headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + n) & 0xffff))
                g.step(1); ys.append(g.hero_yaw()); pz = pose(); neck.append(abs(wrap(bone_yaw(pz, 6) - bone_yaw(pz, 4))))
            return ys, neck
        if gun:                                              # after check 5's shot the game holds the aim pose (he
            res["6"], res["7"] = None, None                  # follows the camera at once): 6 / 7 run unarmed only
            raise _Done
        g.advance(1.0)
        ys, _ = sweep(60, 3.5, 1.0)
        mv = [abs(wrap(ys[i] - ys[i - 1])) > 0.05 for i in range(1, len(ys))]
        eps = []; cur = None
        for i, m in enumerate(mv):
            if m and cur is None: cur = [i, i]
            elif m: cur[1] = i
            elif cur is not None and i - cur[1] > fps // 10: eps.append(cur); cur = None
        if cur: eps.append(cur)
        res["6"] = [(e - a + 1) / fps for a, e in eps]
        g.advance(1.0)
        _, neck = sweep(150, 1.5, 1.0)
        res["7"] = max(neck)
    except _Done:
        pass
    finally:
        g.close()
    r1, r2 = res["1"], res["2"]
    print("[%d fps] gun in hand flag %d (must be %d)" % (fps, res["armed"], gun))
    print("[%d fps] 1. camera %+.1f, body %+.1f, head %+.1f deg" % (fps, *r1))
    print("[%d fps] 2. camera %+.1f, body %+.1f, gap %.1f deg; peak body turn %.0f deg/s, turning %.2f s; "
          "turning frames with the standing pose in a turn slot %d of %d" % (fps, *r2))
    print("[%d fps] 3. camera %+.1f, body %+.1f deg; after walking the camera - body gap %.1f deg" % (fps, *res["3"], res["3w"]))
    ok1 = abs(r1[0]) > 10 and abs(r1[1]) < 3 and abs(abs(r1[2]) - abs(r1[0] - r1[1])) < 6
    head2 = res.get("2h", 0.0)
    ok2 = abs(r2[1]) > 50 and abs(r2[2]) < 40 and abs(abs(head2) - abs(r2[2])) < 6 and r2[3] < 140 and r2[5] == 0 and r2[6] > 0
    print("[%d fps] 2. head turn at the end %+.1f deg" % (fps, head2))
    ok6 = ok7 = True
    if res["6"] is not None:
        d6 = res["6"]; full = d6[:-1] if len(d6) > 2 else d6           # the last turn can be cut short by the camera stopping
        ok6 = len(d6) >= 2 and max(full) - min(full) <= 0.15 * max(full)
        print("[%d fps] 6. body turns at a steady 60 deg/s camera: %s s: %s" % (fps, ", ".join("%.2f" % d for d in d6), ok6))
        ok7 = res["7"] < 63
        print("[%d fps] 7. camera at 150 deg/s: max neck twist (head - chest bone) %.1f deg: %s" % (fps, res["7"], ok7))
    ok3 = abs(res["3"][1]) < 3 and abs(res["3w"]) < 8
    print("[%d fps] checks: 1 %s, 2 %s, 3 %s" % (fps, ok1, ok2, ok3))
    ok5 = True
    if gun:
        r5 = res["5"]; ok5 = abs(r5[0]) > 15 and abs(r5[1]) < 3 and abs(r5[2]) < 6
        print("[%d fps] 5. camera %+.1f, body before the shot %+.1f, gap 0.3 s after it %.1f deg (aim time %.2f): %s" % (fps, *r5, ok5))
    res["ok"] = ok1 and ok2 and ok3 and ok5 and ok6 and ok7 and res["armed"] == (1 if gun else 0)
    return res

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    gun = "--armed" in sys.argv
    tag = ("stock" if stock else "mod") + ("_armed" if gun else "")
    if "--fps" in sys.argv:
        fl = [int(sys.argv[sys.argv.index("--fps") + 1])]
    else:
        fl = [30] if stock else [30, 120]
    if "--shots" in sys.argv:
        run(30, stock, tag, gun); print("screenshots in", OUT); sys.exit(0)
    rs = [run(f, stock, None, gun) for f in fl]
    ok = all(r["ok"] for r in rs) and not stock
    if len(rs) == 2:
        d0, d1 = rs[0]["2"][4], rs[1]["2"][4]
        same = d0 > 0 and abs(d1 - d0) / d0 < 0.25
        print("4. catch-up %.2f s at %d fps, %.2f s at %d fps: %s" % (d0, rs[0]["fps"], d1, rs[1]["fps"], "same" if same else "DIFFERENT"))
        ok = ok and same
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
