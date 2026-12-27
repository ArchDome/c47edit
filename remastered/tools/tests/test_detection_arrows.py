"""Automated test: the detection arrows point where each watcher is ON SCREEN, and go once he has spotted 47 (Q47).

Owner, playtest 041: "The detection arrows aren't quite pointing exactly at the person when I look at the screen ...
Make sure its pointing to the character relative to the screen position ... Once detection happens, these arrows should
go away too, unless its a new person that hasn't spotted 47 yet."
Before (playtest 038 arrows, meter.rs): each arrow's angle was the watcher's bearing from 47's FACING, so whenever the
camera was not straight behind 47 it was off by the camera's turn; a watcher whose meter was full kept a solid red arrow.
Now: meter.rs aims each arrow by playtest.rs pt_screen_dir (the watcher's chest, pos + 120 cm, in the camera's view:
right / up rows of c47menu_fpview, scaled by the frame's glFrustum) and skips full watchers.

Live (headless, muted, god 1; the TEST install's C4_1; c47menu + c47turn (HeadFollow=0, as test_free_look); 47 in his
jungle suit, [Spotting] StillPercent=PeripheryPercent=100, Level=C4_1):
  1. 47 is put 1200 cm in front of a Colombian soldier A, facing him (the next soldier if A doesn't see him in 4 s).
     Once A's meter rises, 47's input is switched off (hero+0x8a1 = 0, as during an action: test_free_look item 3) and
     the mouse turns the camera round him, up to 140 deg, while he stays put. Every frame A has an arrow, its angle
     (c47menu_arrows) must be within 3 deg of the direction the test computes from that frame's c47menu_fpview
     (atan2(right . d x pixel ratio, up . d), d = A's chest - the camera). Judged: >= 10 such frames with the expected
     angle >= 20 deg away from where it was before the turn (47 turned < 1 deg), all within 3 deg; the turn reached
     >= 30 deg.
  2. Once A's meter is full (c47menu_sus[3] rises), A has no arrow for the next 1 s (checked every frame).
     (If he looks away first, the next soldier who sees 47 is A from here on, up to 8 times in 90 s.)
  3. 47 is put 1200 cm in front of another soldier B (> 25 m from A, the next one if B doesn't see him): while B's meter
     fills, B has an arrow in all but at most 2 of the frames checked, and A has none in any.
  4. (Q47b) Still while B fills: first person (F1), the mouse turns 47 round until B is behind the camera, then looks
     up, so B's chest is behind the camera AND above its level (forward . d < 0, up . d > 0: like a standing guard
     behind a crouched 47, or one uphill / on a balcony behind him). Judged: >= 5 such frames, and in every one B's
     arrow points into the bottom half (|angle| > 90 deg); every frame of the phase within 3 deg of the test's own
     direction (behind the camera: (right . d x pixel ratio, -(|up . d| + |forward . d|))).
  The test's [Spotting] StillPercent=40 (fills 2.5 x slower than the curve) leaves the turns time before a meter is full.
`--stock`: [Menu] DetectionArrows=2 (the playtest 038 arrows: 47's facing, full watchers kept) - expected FAIL.
`--nofold`: DetectionArrows=3 (the first Q47 arrows: behind the camera not folded down) - expected FAIL (item 4).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import detection_rig as R

STOCK = "--stock" in sys.argv
NOFOLD = "--nofold" in sys.argv
MUTATE = [("ini", "c47menu", "Menu", "DetectionArrows", "2"),    # the old arrows (= --stock)
          ("ini", "c47menu", "Menu", "DetectionArrows", "3")]    # the first Q47 arrows, behind not folded (= --nofold)
GUARDS = ("ColumbianSoldier", "ColumbianOfficer")
D = 1200
TOL = 3.0
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))
def wrap(a): return (a + 180.0) % 360.0 - 180.0

def main():
    sp = {"StillPercent": 40, "PeripheryPercent": 100, "Level": "C4_1"}
    asi = R.plugin_dir("arrows", sp, "DetectionArrows=2\n" if STOCK else "DetectionArrows=3\n" if NOFOLD else "")
    d = os.path.dirname(asi)
    shutil.copy2(os.path.join(C47, "mod", "assets", "plugins", "c47turn.asi"), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("[Camera]\nHeadFollow=0\n")
    turn = os.path.join(d, "c47turn.asi")
    g = headless.Game(R.C4_1, cmds=["god 1"], lock=True, timeout=180, plugins=[turn, asi])
    try:
        a_sus, a_arr, a_fp = (R.sym(g, asi, n) for n in ("c47menu_sus", "c47menu_arrows", "c47menu_fpview"))
        sus = lambda: struct.unpack("<16I", g.p.read(a_sus, 64))
        arrows = lambda: struct.unpack("<32i", g.p.read(a_arr, 128))
        view = lambda: struct.unpack("<16f", g.p.read(a_fp, 64))
        def arrow_of(arr, t):
            for i in range(min(arr[0], 8)):
                if arr[1 + 3 * i] & 0xffffffff == t: return arr[2 + 3 * i] / 10.0
            return None
        def cam_space(t):
            v = view(); p = g.char_pos(t)
            dd = (p[0] - v[9], p[1] + 120.0 - v[10], p[2] - v[11])
            return tuple(v[3 * r] * dd[0] + v[3 * r + 1] * dd[1] + v[3 * r + 2] * dd[2] for r in range(3))   # forward, up, right
        def expected(t, arr):
            zf, yu, xr = cam_space(t)
            k = arr[31] / 10000.0
            dy = yu if zf > 0 else -(abs(yu) - zf)              # behind the camera: the bottom half
            return math.degrees(math.atan2(xr * k, dy)), k
        cam_yaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(view())

        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        hero = g.hero()
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        suit = R.outfit(g, hero)
        cands = [t for t in g.characters() if t != hero and (R.name_of(g, t) or "").startswith(GUARDS)
                 and "Heli" not in R.state(g, t)]
        if suit != "Jungle" or not cands:
            check("47 in the jungle suit + soldiers found", False, "%r, %d" % (suit, len(cands))); return

        def put_before(A):
            """47 D cm in front of A, facing him; wait up to 4 s for A's meter to rise. True if it did."""
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A)
            pos = (gp[0] + fx * D, gp[1] + 150.0, gp[2] + fz * D)
            if any(R.hdist(g.char_pos(o), pos) < D - 50 for o in cands if o != A): return False
            R.place(g, pos, math.degrees(math.atan2(-fz, -fx))); g.step(2)
            t0 = g.time()
            while g.time() - t0 < 4.0:
                g.step(1)
                if arrow_of(arrows(), A) is not None: return True
            return False
        def away(t):                                      # out of everyone's sight: high above him (test_detection_warning)
            gp = g.char_pos(t); R.place(g, (gp[0], gp[1] + 3000, gp[2])); g.advance(1.0)

        # 1. the camera turns round 47 while A's meter fills
        A = None
        for t in cands[:12]:
            if put_before(t): A = t; break
            away(t)
        if A is None:
            check("a soldier who sees 47 (arrow up) found", False); return
        s0 = sus(); arr = arrows()
        e0, k = expected(A, arr); a0 = arrow_of(arr, A)
        print("watcher A %s: arrow %.1f deg, expected %.1f (pixel ratio %.3f) before the turn" % (R.name_of(g, A), a0, e0, k))
        g.p.write(hero + 0x8a1, bytes([0])); g.step(2)
        y0, h0 = cam_yaw(), g.hero_yaw()
        judged = []; errs = []; full_at = None; turned = 0.0
        for i in range(90):
            if abs(turned) < 140:
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + 50) & 0xffff))
            g.step(1)
            turned = wrap(cam_yaw() - y0)
            s = sus(); arr = arrows()
            if s[3] > s0[3]: full_at = i; break
            a = arrow_of(arr, A)
            if a is None: continue
            e, k = expected(A, arr)
            errs.append(abs(wrap(a - e)))
            if abs(wrap(e - e0)) >= 20: judged.append((round(a, 1), round(e, 1)))
        hturn = wrap(g.hero_yaw() - h0)
        worst = max(errs) if errs else None
        print("1. camera turned %+.1f deg (47 %+.1f); %d frames with A's arrow, worst error %s deg; frames >= 20 deg from the start: %d %s"
              % (turned, hturn, len(errs), "-" if worst is None else "%.1f" % worst, len(judged), judged[:: max(1, len(judged) // 6)]))
        check("1. the camera turned round 47 (>= 30 deg, 47 < 1 deg)", abs(turned) >= 30 and abs(hturn) < 1, "%+.1f / %+.1f" % (turned, hturn))
        check("1. arrow on the watcher's screen direction (all within %.0f deg)" % TOL, errs and worst <= TOL, "worst %s" % worst)
        check("1. >= 10 frames with the arrow >= 20 deg from where it started", len(judged) >= 10, "%d" % len(judged))

        # 2. A full: no arrow for him
        a_spot = R.sym(g, asi, "c47menu_spot")
        def fill_state(when):                             # what the meter does: a fill that stalls must say why
            s = sus(); p = struct.unpack("<20I", g.p.read(a_spot, 80))
            print("   %s: held %d, no grounds %d, meter %.2f, rate %.3f/s at %d cm / %d deg, reason %d; cover x%.2f (tree %d, leaves %d); A %s, arrow %s, 47 at %s"
                  % (when, s[1], s[2], s[4] / 1000.0, s[7] / 1000.0, s[8], s[9], s[6], p[2] / 1000.0, p[3], p[4],
                     R.state(g, A), arrow_of(arrows(), A), [round(v) for v in g.hero_pos()]))
        if full_at is None:
            # A may turn away before he is full (12-24: ColumbianSoldier_02 turned to his partner for a chat, 47 then 67 deg
            # off his view; no record, the meter ran down: the game is right). Then the next soldier who sees 47 takes his place.
            t0 = g.time(); held = (sus()[1], t0); again = 0; rest = [t for t in cands if t != A]
            while g.time() - t0 < 90.0 and sus()[3] <= s0[3]:
                g.step(1); h = sus()[1]
                if h != held[0]: held = (h, g.time())
                elif g.time() - held[1] > 1.5 and again < 8:
                    again += 1; fill_state("A lost sight %d" % again); away(A)
                    while rest:
                        t = rest.pop(0)
                        if put_before(t): A = t; break
                        away(t)
                    print("   next watcher A %s (%#x)" % (R.name_of(g, A), A)); held = (sus()[1], g.time())
            fill_state("end")
        if sus()[3] <= s0[3]:
            check("2. A's meter filled", False); return
        seen = 0; n = 0; t0 = g.time()
        while g.time() - t0 < 1.0:
            g.step(1); n += 1
            if arrow_of(arrows(), A) is not None: seen += 1
        print("2. A full: his arrow in %d of %d frames" % (seen, n))
        check("2. no arrow for a watcher who has spotted 47", n > 5 and seen == 0, "%d/%d" % (seen, n))

        # 3. a new watcher B gets his arrow; A still has none
        g.p.write(hero + 0x8a1, bytes([1])); g.step(2)
        pa = g.char_pos(A); B = None
        for t in cands:
            if t == A or R.hdist(g.char_pos(t), pa) < 2500: continue
            if put_before(t): B = t; break
            away(t)
        if B is None:
            check("3. a second soldier who sees 47 found", False); return
        bf = af = n = 0
        for _ in range(15):
            g.step(1); arr = arrows(); n += 1
            if arrow_of(arr, B) is not None: bf += 1
            if arrow_of(arr, A) is not None: af += 1
        print("3. new watcher B %s (%#x; A %#x, %.0f m away): his arrow in %d of %d frames, A's in %d"
              % (R.name_of(g, B), B, A, R.hdist(g.char_pos(B), pa) / 100, bf, n, af))
        check("3. the new watcher has an arrow, the one who spotted 47 none", bf >= n - 2 and af == 0, "%d/%d, A %d" % (bf, n, af))

        # 4. B behind the camera and above its level: first person, turn round, look up
        g.press("f1"); g.step(10)
        v = view(); hp = g.hero_pos()
        print("4. first person: camera %.0f cm from 47's feet" % math.dist(v[9:12], hp))
        errs = []; above = []; phase = "turn"; sgn = -1; frames = 0; y_prev = None
        for i in range(200):
            zf, yu, xr = cam_space(B)
            if phase == "turn" and zf < 0 and abs(xr) < 0.25 * -zf: phase = "look up"; y_prev = yu; frames = 0
            if phase == "turn": headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + 120) & 0xffff))
            elif view()[1] < 0.8:                               # look up (sign found from the first frames)
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + sgn * 30) & 0xffff) << 16) | (cx & 0xffff))
            g.step(1); frames += 1
            if phase == "look up" and frames == 4:
                if cam_space(B)[1] < y_prev: sgn = -sgn       # yu fell: that was looking down
            arr = arrows(); a = arrow_of(arr, B)
            if a is None:
                if sus()[3] > s0[3] + 1 or (phase == "look up" and frames > 60): break
                continue
            e, k = expected(B, arr); errs.append(abs(wrap(a - e)))
            zf, yu, xr = cam_space(B)
            if zf < 0 and yu > 0: above.append((round(a, 1), round(e, 1), round(zf), round(yu)))
            if phase == "look up" and frames > 60: break
        worst = max(errs) if errs else None
        bad = [x for x in above if abs(x[0]) <= 90]
        print("4. %s; %d frames with B's arrow, worst error %s deg; behind + above the camera: %d frames, %d pointing into the top half %s"
              % (phase, len(errs), "-" if worst is None else "%.1f" % worst, len(above), len(bad), (bad or above)[:6]))
        check("4. B behind and above the camera in >= 5 frames", len(above) >= 5, "%d" % len(above))
        check("4. arrow in the bottom half in every such frame", above and not bad, "%d up" % len(bad))
        check("4. arrow on the expected direction (all within %.0f deg)" % TOL, errs and worst <= TOL, "worst %s" % worst)
    finally:
        g.close()

if __name__ == "__main__":
    main()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
