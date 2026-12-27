"""Automated headless test: with free look ([Camera] FreeLook=1, the default) 47 runs smoothly where the mouse steers him,
and his body doesn't jump when he starts to run after a long standing mouse turn (Q43; reported by q42-sneak-nan
2026-12-22 from the C1_3 bot's trace: "heading swings +-20-30 deg every frame while he runs and the mouse steers, his
position zig-zags 40-60 cm a frame; the first running frame after a 20 s standing turn jumped 124 cm").

C1_4 street (47 put back at his start before each phase), the default third-person view, shipped inis, lockstep at
165 fps (`--fps N`, `--mouse PX`). Every frame: his heading (hero+0x8c4 row 0), his DRAWN position ([hero+0x44]+8, what
the player and the camera see) and his logic position (hero+0x8e8, printed only). Phases:
  run_straight    run + W, no mouse (reference)
  run_steer       run + W, the mouse moving MOUSE_PX px every frame (a steady turn)
  run_steer_hard  the same at 8 x MOUSE_PX
  run_flick       run + W, one 300 px mouse move after 0.2 s, then still
  turn_then_run   standing, the mouse moving TURN_PX px every frame for TURN_S s, then run + W
  look_then_run   at LOOK_FPS (30): standing, the camera looked LOOK_DEG round (inside HeadFollowAngle: only his head
                  turns), then run + W - he turns to the camera as he starts (the q42 bot's run starts in C1_3)
Judged (rates in deg/s and cm/s: the same at any frame rate):
  - steering: his heading never turns back against the mouse by more than MAX_REV_DEG in one frame (no back-and-forth;
    in degrees, not deg/s: the engine turns him once per input tick, ~30 a second, so at 165 fps a 0.6 deg settle
    after a flick is 99 deg/s in one frame and 0 in the next five; the reported zig-zag was 20-30 deg a frame);
  - every phase: the drawn speed's largest frame <= MAX_STEP x the phase's median (no jump of the body);
  - turn_then_run: the largest drawn speed in the first RUN_LOOK_S s of the run <= MAX_STEP x the run's speed after
    it (RUN_LOOK_S .. 2 x RUN_LOOK_S). The body's heading snap at the run start (HeadFollow let the camera lead; moving,
    he follows it at once) is printed, not judged.
look_then_run, measured 2026-12-22 (main 09c8dee2) and in q42's C1_3 trace (lockstep 30 fps, the bot's run starts): his
heading swung -30 / -5 / +23 / +25 / +2 / -20 / -20 deg a frame towards and past the camera, the turn bits flipping every
2-3 frames - follow_input's gap used the camera's copy of his heading, which at <= 30 fps (every frame an input tick)
has not seen the last tick's turn yet: turning the whole gap again overshoots (camera.rs [Camera] FollowLive).
  C1_4, camera 35.6 deg round: FollowLive=0 (the old gap) -30 -30 -2.3 +24.6 +23.9 -0.7 -21.8 -18.7 +2.7 +19.0 deg a
  frame, 13 frames turning back (largest 24.6): ZIGZAG; fixed -30 -5.6 then 0: ok (9bfe6687).
Measured 2026-12-22 (main 09c8dee2): 165 fps and 30 fps both PASS - no reversal, steps 1.0-1.5 x, run start 0, 345, then
570 cm/s. The logic position leads the drawn body by 100-130 cm while running and moves 9-111 cm per logic tick when
he turns (133 cm in the run start's first frame): a trace of hero+0x8e8 shows jumps the player never sees.
Prints every number it judges. `--stats`: print only.  `--csv PATH`: every frame.  exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from test_fp_jitter import arg, plugin_set

RUN_ALONE = True
MUTATE = [("const", "MAX_STEP", 0.5), ("const", "MAX_REV_DEG", -1.0), ("ini", "c47turn", "Camera", "FollowLive", "0")]
MOUSE_PX = 4            # px a frame while steering
TURN_PX = 6             # px a frame for the standing turn
TURN_S = 6.0            # s of standing turn before the run
RUN_LOOK_S = 0.5        # s of the run start judged for a jump
MAX_STEP = 3.0          # largest drawn speed / the phase's median
MAX_REV_DEG = 2.0       # deg his heading may turn back against the steer in one frame
LOOK_FPS = 30.0         # look_then_run's frame rate (every frame an input tick)
LOOK_DEG = 35.0         # deg the camera looks round before that run (HeadFollowAngle is 40)
LOOK_PX = 12            # px a frame while looking round (C1_4: 600 px = 18 deg)

def wrap(a): return (a + 180.0) % 360.0 - 180.0

def main():
    global MOUSE_PX
    stats = "--stats" in sys.argv
    fps = float(arg("--fps", "165")); csv = arg("--csv"); MOUSE_PX = int(arg("--mouse", str(MOUSE_PX)))
    plugins, tmp = plugin_set(None)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    out = []; res = []; rate_now = fps
    phases = (("run_straight", 0), ("run_steer", MOUSE_PX), ("run_steer_hard", MOUSE_PX * 8), ("run_flick", -1),
              ("turn_then_run", 0), ("look_then_run", 0))
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        from headless import u32, wintypes, ctypes
        rc = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(rc)); cx, cy = rc.right // 2, rc.bottom // 2
        tb = Bin(plugins[0]); cam_at = g.p.modules()["c47turn.asi"] - tb.base + tb.exports["c47turn_cam"]
        orb = lambda: struct.unpack("<f", g.p.read(cam_at + 8, 4))[0]   # c47turn_cam[2]: his heading - the camera's (deg)
        def home():                                              # back to his start (as test_walk_feet)
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def frame(dx):
            if dx: u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | (cx + dx))
            g.p.write(g._vdt, struct.pack("<d", 1.0 / rate_now)); g.step(1)
            m = struct.unpack("<3f", g.p.read(h + 0x8c4, 12))
            geo = struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12)); lg = struct.unpack("<3f", g.p.read(h + 0x8e8, 12))
            return (math.degrees(math.atan2(m[2], m[0])),) + geo + lg + (g.p.u32(h + 0x3034),)
        def speeds(rows, k):                                     # cm/s of the drawn (k=1) or logic (k=4) position
            return [math.hypot(rows[i][k] - rows[i - 1][k], rows[i][k + 2] - rows[i - 1][k + 2]) * fps for i in range(1, len(rows))]
        for tag, dx in phases:
            home(); g.advance(0.5)
            pre = []
            if tag == "look_then_run":
                rate_now = LOOK_FPS
                for _ in range(int(5 * LOOK_FPS)):
                    if abs(orb()) >= LOOK_DEG: break
                    pre.append(frame(LOOK_PX))
                for _ in range(int(0.3 * LOOK_FPS)): pre.append(frame(0))
                gap0 = orb()
                g.key_down("run"); g.key_down("forward")
                rows = []; gaps = []
                for _ in range(int(1.0 * LOOK_FPS)): rows.append(frame(0)); gaps.append(orb())
                g.key_up("forward"); g.key_up("run"); g.advance(1.0)
                out += [(tag, i - len(pre)) + r for i, r in enumerate(pre + rows)]
                steps = [wrap(rows[i][0] - rows[i - 1][0]) for i in range(1, len(rows))]
                sgn = 1 if sum(steps) > 0 else -1
                rev = [x for x in steps if x * sgn < -MAX_REV_DEG]
                good = abs(gap0) >= LOOK_DEG - 5 and not rev
                print("%-14s %.0f fps, camera %.1f deg off his heading when he starts to run; heading per frame %s; gap %s; "
                      "frames turning back > %.1f deg: %d (largest %.1f): %s" % (tag, LOOK_FPS, gap0,
                      " ".join("%.1f" % x for x in steps[:12]), " ".join("%.1f" % x for x in gaps[:12]), MAX_REV_DEG,
                      len(rev), max((abs(x) for x in rev), default=0.0), "ok" if good else "ZIGZAG"))
                res.append(good); rate_now = fps
                continue
            if tag == "turn_then_run":
                for _ in range(int(TURN_S * fps)): pre.append(frame(TURN_PX))
            g.key_down("run"); g.key_down("forward")
            if tag != "turn_then_run":
                for _ in range(int(0.5 * fps)): frame(0)                                 # up to speed
            rows = [frame(300 if (dx == -1 and i == int(0.2 * fps)) else max(dx, 0)) for i in range(int(1.5 * fps))]
            g.key_up("forward"); g.key_up("run"); g.advance(1.0)
            out += [(tag, i - len(pre)) + r for i, r in enumerate(pre + rows)]
            sp = speeds(rows, 1); med = sorted(sp)[len(sp) // 2]; lsp = speeds(rows, 4)
            rate = [wrap(rows[i][0] - rows[i - 1][0]) * fps for i in range(1, len(rows))]     # deg/s
            if tag == "turn_then_run":
                k = int(RUN_LOOK_S * fps); big = max(sp[:k]); after = sorted(sp[k:2 * k])[k // 2]
                snap = max(abs(x) / fps for x in rate[:k])
                hd = sum(wrap(pre[i][0] - pre[i - 1][0]) for i in range(1, len(pre)))
                good = after > 0 and big <= MAX_STEP * after
                print("%-14s standing turn %.0f deg in %.1f s; run start: largest drawn speed %.0f cm/s, the run's %.0f after "
                      "%.1f s (%.1f x, max %.1f), first frames %s; heading snap at the start %.1f deg in one frame (printed "
                      "only); logic position's largest frame %.0f cm: %s" % (tag, hd, TURN_S, big, after, RUN_LOOK_S,
                      big / (after or 1), MAX_STEP, " ".join("%.0f" % x for x in sp[:6]), snap, max(lsp) / fps,
                      "ok" if good else "JUMP"))
            else:
                total = sum(rate); sgn = 1 if total > 0 else -1
                rev = sum(1 for x in rate if x / fps * sgn < -MAX_REV_DEG) if dx else 0
                jump = max(sp) / (med or 1)
                good = med > 0 and jump <= MAX_STEP and rev == 0
                print("%-14s drawn speed median %.0f cm/s, largest %.1f x (max %.1f); heading %.0f deg/s on average, largest "
                      "%.0f deg/s, frames turning back against the mouse > %.1f deg: %d; logic position's largest frame %.0f cm: %s"
                      % (tag, med, jump, MAX_STEP, total / len(rate), max(abs(x) for x in rate), MAX_REV_DEG, rev,
                         max(lsp) / fps, "ok" if good else "WOBBLE"))
            res.append(good)
    finally:
        g.close()
        if csv:
            with open(csv, "w") as f:
                f.write("phase,frame,yaw,geo_x,geo_y,geo_z,logic_x,logic_y,logic_z,state\n")
                for r in out: f.write(",".join(str(x) if isinstance(x, (str, int)) else "%.3f" % x for x in r) + "\n")
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
    ok = (len(res) == len(phases) and all(res)) or stats
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
