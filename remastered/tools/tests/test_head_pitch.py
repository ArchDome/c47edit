"""Test: HeadPitch (owner 12-23: "when he looks up and down, 47 is also following the camera ... his body and chest stays
pointed forward, but his head is able to look around a little bit"; c47turn.ini [Camera] HeadPitch=1, HeadPitchUp=30,
HeadPitchDown=40, the plugin's defaults). In the classic camera, standing, the mouse pitches the camera inside the
HeadFollow dead zone: his HEAD bone tilts after it (clamped), the chest bone and his heading stay put.
C1_2, c47turn + c47menu with the plugins' built-in defaults (empty c47turn.ini), lockstep at 30 fps AND 120 fps (the
mouse moves the same counts per second at both). All angles from the bone poses themselves ([model+0x1f6] skin, 12
floats a bone; head = bone 6, chest = Spine1 bone 4; the FACE = input column 0: at rest (0.06, -0.09, -0.99), along the
foot -> toe vectors (bones 23 -> 24, 27 -> 28: -57 / -118 deg model yaw, his facing = model -z); column 1 is the side
axis), as the change from his pose before the camera moved (the idle clip's own face pitch is about -5 deg):
  1. camera up ~15 deg: head pitch change within 4 deg of the camera's; chest pitch change under 2 deg; heading under 2 deg
  2. camera up past the clamp (~45 deg, as far as the camera goes): head change within 4 deg of min(camera, 30)
  3. camera down ~20 deg: head change within 4 deg of the camera's (negative)
  4. camera down past the clamp (~55 deg): head change within 4 deg of max(camera, -40)
  5. camera ~25 deg round and ~20 deg up (yaw and pitch together): head pitch within 4 deg of the camera's, head yaw
     change within 6 deg of the camera's, and the head's side axis (input column 1) tilted under 4 deg off its tilt
     at rest (no roll / twist about the neck; every phase prints it)
  6. camera about level again (within 5 deg): head change within 4 deg of the camera's; chest under 2 deg all along
  7. every view the player can pick (F2 classic / cinematic / shoulder x V close / medium / far), the mouse untouched,
     the camera live (c47menu_fpview's frame counter moving): its pitch within REST_MAX of before (c47menu's views
     have no pitch of their own; review 12-23 asked), the head's tilt (c47turn_head_pitch[1]) under REST_MAX
  8. a stale camera: C1_2 has a stretch (about 19 - 33 s in, any input) where c47menu_fpview stops. There the test
     writes a camera 20 deg up: with the frame counter moving, the head within TOL of +20; 1 s after the counter
     stops, under REST_MAX (the plugin's VIEW_STALE guard; before it the head kept the last tilt)
  9. F3 unlocked: head tilt under REST_MAX
`--shots`: screenshots instead (tools/test-results/head_pitch/up.png, down.png, level.png, and from the front
front_level / front_up / front_down.png; a g.shot() spoils lockstep).
`--fps N`: one run at N fps only.   exit 0 = pass
"""
import math, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

MUTATE = [("ini", "c47turn", "Camera", "HeadPitch", "0"), ("const", "TOL", -1.0)]
RUN_ALONE = True
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results", "head_pitch")
TOL = 4.0           # deg: head pitch change vs the target
CHEST_MAX = 2.0     # deg: chest pitch change / heading change allowed
UP, DOWN = 30.0, 40.0   # the plugin's clamp (HeadPitchUp / HeadPitchDown defaults)
REST_MAX = 3.0      # deg: head tilt at rest in any view (the mouse untouched)
DEG_PX = 0.05       # camera pitch deg a mouse count, classic view (probe 12-23); only sizes the moves, never judged

def wrap(a): return (a + 180) % 360 - 180

def plugins():
    d = os.path.join(headless.RUNS, "headpitch_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("")
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def run(fps, shots):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"], plugins=plugins())
    res = {"fps": fps}
    try:
        g.advance(2)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        b = Bin(g.plugins[-1]); base = g.p.modules()["c47menu.asi"] - b.base
        view = lambda: struct.unpack("<16f", g.p.read(base + b.exports["c47menu_fpview"], 64))
        def vpitch(): v = view(); return math.degrees(math.atan2(v[1], math.hypot(v[0], v[2])))
        def vyaw(): v = view(); return math.degrees(math.atan2(v[2], v[0]))
        hero = g.hero()
        def pose():
            skin = g.p.u32(hero + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            return struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
        def bone(pz, i):
            m = pz[12 * i:12 * i + 12]
            return (math.degrees(math.atan2(m[4], math.hypot(m[3], m[5]))),       # face (column 0) pitch
                    math.degrees(math.atan2(m[8], m[6])),                          # yaw (side axis, model space)
                    math.degrees(math.asin(max(-1.0, min(1.0, m[7] / (math.sqrt(m[6] ** 2 + m[7] ** 2 + m[8] ** 2) or 1))))))  # side axis tilt (roll)
        def look():                                          # (head pitch, head yaw, head side tilt, chest pitch, heading)
            pz = pose(); h = bone(pz, 6); c = bone(pz, 4)
            return h[0], h[1], h[2], c[0], g.hero_yaw()
        def mouse(dx_deg, dy_deg, secs=0.5):                 # spread over secs; dy + = camera up (the mouse moves up)
            n = max(1, round(secs * fps)); ax = ay = 0.0
            for _ in range(n):
                ax += dx_deg / 0.03125 / n; ay += dy_deg / DEG_PX / n
                ix, iy = int(ax), int(ay); ax -= ix; ay -= iy
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy - iy) & 0xffff) << 16) | ((cx + ix) & 0xffff)); g.step(1)
            g.advance(0.8)                                   # the ease (10 / s) settles
        def level(dx_deg=0.0):                               # back to the rest pitch by the camera's own pitch (the
            mouse(dx_deg, p0 - vpitch())                     # counts a degree differ with the frame rate near the ends)
            for _ in range(3):
                if abs(vpitch() - p0) < 2: break
                mouse(0, p0 - vpitch(), 0.2)
        tb = Bin(g.plugins[0]); hp = g.p.modules()["c47turn.asi"] - tb.base + tb.exports["c47turn_head_pitch"]
        g.advance(1.0)
        g.advance(1.0)
        p0, y0 = vpitch(), vyaw()
        l0 = look(); res["rest"] = (p0,) + l0
        chest = []
        def meas(tag):
            l = look(); chest.append(abs(l[3] - l0[3]))
            res[tag] = (vpitch() - p0, l[0] - l0[0], l[3] - l0[3], wrap(l[4] - l0[4]), wrap(vyaw() - y0), wrap(l[1] - l0[1]), l[2] - l0[2])
        mouse(0, 15); meas("1")
        if shots: g.shot(os.path.join(OUT, "up.png"))
        mouse(0, 30); meas("2")
        mouse(0, -45 - 20); meas("3")
        if shots: g.shot(os.path.join(OUT, "down.png"))
        mouse(0, -35); meas("4")
        level(); meas("6a")                                  # about level
        mouse(25, 20); meas("5")
        level(-25); meas("6")
        if shots: g.shot(os.path.join(OUT, "level.png"))
        res["chest"] = max(chest)
        if not shots:
            cnt = lambda: view()[12]
            hpr = lambda: struct.unpack("<ff", g.p.read(hp, 8))
            va = base + b.exports["c47menu_fpview"]
            def wait(live, secs):                            # until c47menu's frame counter moves (live) / stops
                t = 0.0
                while t < secs:
                    c0 = cnt(); g.advance(0.5); t += 0.5
                    if (cnt() != c0) == live: return True
                return False
            # 8. a stale camera. C1_2 has a stretch (about 19 - 33 s into the level, measured 12-23 with no input at
            # all) where c47menu's camera hook isn't called and c47menu_fpview stops. There the test writes a camera
            # pitched up 20 deg: with the frame counter moving the head follows it (the plugin reads the export);
            # with the counter stopped again the head must ease back level, not keep the old tilt.
            if wait(False, 40.0):
                v = view(); h = math.hypot(v[0], v[2]); c, sn = math.cos(math.radians(20)), math.sin(math.radians(20))
                fake = (v[0] / h * c, sn, v[2] / h * c)
                g.p.write(va, struct.pack("<3f", *fake))
                for _ in range(round(1.0 * fps)):
                    g.p.write(va + 48, struct.pack("<f", cnt() + 1.0)); g.step(1)
                follow = hpr()[1]
                g.advance(1.0); stale = hpr()[1]
                ours = view()[:3] == tuple(struct.unpack("<3f", struct.pack("<3f", *fake)))   # c47menu didn't write meanwhile
                g.p.write(va, struct.pack("<3f", *v[:3]))
                res["stale"] = (follow, stale, ours)
            else:
                res["stale"] = None
            # 7. every view the player can pick (F2 mode: classic 1 -> cinematic 2 -> shoulder 0 -> classic; V distance
            # close 0 -> medium 1 -> far 2 -> close), the mouse untouched, the camera live: c47menu's views have no
            # pitch of their own - the camera keeps the player's pitch (about level here), the head stays about level
            wait(True, 30.0)
            p7 = vpitch(); views = []; mode = 1
            for _ in range(3):
                for dist in range(3):
                    g.advance(0.75); live = wait(True, 20.0); g.advance(0.75)
                    views.append(("%s/%s" % (("shoulder", "classic", "cinematic")[mode], ("close", "medium", "far")[dist]),
                                  live, vpitch() - p7, hpr()[1]))
                    g.press("v")
                g.press("f2"); mode = (mode + 1) % 3
            res["views"] = views
            # 9. F3 unlocked (the head doesn't follow the camera there): about level; F3 again back
            for k in range(2):
                headless.u32.PostMessageW(g.hwnd, 0x0100, 0x72, 0x003D0001); g.step(1)
                headless.u32.PostMessageW(g.hwnd, 0x0101, 0x72, 0xC03D0001); g.advance(1.5)
                if k == 0: res["unlocked"] = hpr()[1]
        res["dbg"] = struct.unpack("<ffIf", g.p.read(hp, 16))   # camera pitch, head tilt now, frames tilted, head pitch
        if shots:                                            # from the front (c47turn_cam_test: 180 deg round him)
            tb = Bin(g.plugins[0]); ct = g.p.modules()["c47turn.asi"] - tb.base + tb.exports["c47turn_cam_test"]
            g.p.write(ct, struct.pack("<f", 180.0)); g.p.write(ct + 8, struct.pack("<f", 0.8)); g.step(5); g.advance(1.0)
            g.shot(os.path.join(OUT, "front_level.png"))
            mouse(0, 25); print("front up: camera %+.1f, head %+.1f" % (vpitch() - p0, look()[0] - l0[0]))
            g.shot(os.path.join(OUT, "front_up.png"))
            mouse(0, -50); print("front down: camera %+.1f, head %+.1f" % (vpitch() - p0, look()[0] - l0[0]))
            g.shot(os.path.join(OUT, "front_down.png"))
    finally:
        g.close()
    return res

def judge(res):
    fps = res["fps"]; ok = True
    print("[%d fps] at rest: camera pitch %.1f, face pitch %.1f, head side tilt %.1f, chest pitch %.1f deg" %
          (fps, res["rest"][0], res["rest"][1], res["rest"][3], res["rest"][4]))
    for tag, what in (("1", "up ~15"), ("2", "up past the clamp"), ("3", "down ~20"), ("4", "down past the clamp"),
                      ("5", "round 25 + up 20"), ("6", "level again")):
        cam, head, ch, hd, cyaw, hyaw, roll = res[tag]
        want = max(-DOWN, min(UP, cam))
        good = abs(head - want) <= TOL and abs(ch) <= CHEST_MAX
        if tag != "5": good = good and abs(hd) <= CHEST_MAX
        if tag == "6": good = good and abs(cam) <= 5                             # the camera came back about level
        if tag in ("1", "3"): good = good and abs(cam) >= 8                      # the camera really pitched
        if tag in ("2", "4"): good = good and abs(cam) > (UP if tag == "2" else DOWN) - 2 if abs(cam) > 0 else False
        good = good and abs(roll) <= TOL
        if tag == "5": good = good and abs(abs(hyaw) - abs(cyaw - hd)) <= 6 and abs(cam) >= 8
        print("[%d fps] %s. %-20s camera pitch %+.1f (yaw %+.1f), head pitch %+.1f (want %+.1f), head yaw %+.1f, "
              "head side tilt %+.1f, chest %+.1f, heading %+.1f deg: %s" % (fps, tag, what, cam, cyaw, head, want, hyaw,
              roll, ch, hd, "ok" if good else "BAD"))
        ok = ok and good
    for name, live, cam, tilt in res["views"]:
        good = live and abs(cam) <= REST_MAX and abs(tilt) <= REST_MAX
        print("[%d fps] 7. view %-16s camera %s, pitch change %+.1f (max %.1f), head tilt %+.1f (max %.1f): %s"
              % (fps, name, "live" if live else "STALE", cam, REST_MAX, tilt, REST_MAX, "ok" if good else "BAD"))
        ok = ok and good
    st = res["stale"]
    if st is None:
        good = False; print("[%d fps] 8. stale camera: c47menu's camera never stopped within 40 s - not proven: BAD" % fps)
    else:
        follow, stale, ours = st
        good = ours and follow >= 20 - TOL and abs(stale) <= REST_MAX
        print("[%d fps] 8. camera written 20 up while c47menu's is stopped: head %+.1f (want +20.0) with the counter moving, "
              "%+.1f 1 s after it stopped (max %.1f)%s: %s" % (fps, follow, stale, REST_MAX,
              "" if ours else ", but c47menu wrote the camera meanwhile", "ok" if good else "BAD"))
    ok = ok and good
    good = abs(res["unlocked"]) <= REST_MAX
    print("[%d fps] 9. F3 unlocked: head tilt %+.1f (max %.1f): %s" % (fps, res["unlocked"], REST_MAX, "ok" if good else "BAD"))
    ok = ok and good
    print("[%d fps] plugin: camera pitch %.1f, head tilt %.1f, frames tilted %d, head forward pitch %.1f" % ((fps,) + res["dbg"]))
    print("[%d fps] chest pitch change at most %.1f deg (max %.1f)" % (fps, res["chest"], CHEST_MAX))
    return ok and res["chest"] <= CHEST_MAX

def main():
    os.makedirs(OUT, exist_ok=True)
    if "--shots" in sys.argv:
        run(30, True); print("screenshots in", OUT); sys.exit(0)
    fl = [int(sys.argv[sys.argv.index("--fps") + 1])] if "--fps" in sys.argv else [30, 120]
    ok = all([judge(run(f, False)) for f in fl])
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
