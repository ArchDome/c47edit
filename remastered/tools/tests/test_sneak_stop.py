"""Automated headless test: Space (sneak) right after a standing turn or a run keeps 47's position a number (QUEUE Q42).

The C1_3 play-through bot (2026-12-22) lost 47: his x / z went NaN on the 3rd frame after Space (y kept, then he fell
through the world). The bot had let go of W + run and pressed Space in the same frame, after a long standing turn.
Cause (tasks/notes/q42-sneak-nan.md): c47turn [Turn] StayDown copied 47's sneak idle slot (+0x1001) over his Std_Pose
slot (+0xae1) while the sneak bit is set. Only that slot's first dword (the clip handle) is ever set up - the engine never
runs its step analysis on an idle slot - so the rest is leftover heap bytes. Std_Pose is also the slot a run-stop slide
plays (he still moves ~19 cm a frame for ~15 frames), and the position step (HitmanDlc 0xfde3120) scales the move by that
slot's step length (+0x34 / +0x3c): garbage there made the position NaN (seen when the level was reached through the menus:
step lengths 1e101 / 1e168) or stopped the slide dead (DefaultScene load: 7e-304). Fix: the Std_Pose slot keeps its own,
analysed data and only takes the sneak idle's handle.

Lockstep, C1_3 (the test install's, unported: C47's own Sneak_Ambient), c47turn + c47menu with the shipped inis
(test_fp_jitter.plugin_set). Two parts in one game:
  slide: run (W + run) 1 s from the start (open street ahead), let go of both: the reference slide. Turn round (mouse) and
         run back the same way, letting go with Space in the same frame. 40 frames each: every position a number;
         while sneaking, the Std_Pose slot plays the sneak
         idle's clip (StayDown) with Std_Pose's own step data (bytes 4..0xa4 as before Space: frames +0x24 = 1, step
         lengths +0x34 / +0x3c the same finite numbers); and the slide with Space covers at least 60 % of the reference
         slide. (In this DefaultScene load the leftover bytes are tiny - frames 0x00ff0000, step lengths 7e-304 - and the
         old copy still slid 96 %: the slot-data check is what goes red here. Through the menus the same copy gave NaN.)
  turn:  mouse 300 px a frame for 10 frames (HeadFollow turns his body on the spot with the turn clip), Space on the 8th
         frame of it; 45 frames: his position stays a number and stays put (steady turn) - drift at most 5 cm.
`--stock`: no plugins (expected FAIL: Std_Pose keeps its own clip while sneaking).  exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_fp_jitter import plugin_set

RUN_ALONE = False
MUTATE = [("ini", "c47turn", "Turn", "StayDownSlot", "0"), ("ini", "c47turn", "Turn", "StayDown", "0")]
LEVEL = "C1_HongKong/C1_3.zip"
SLOT_STD, SLOT_IDLE = 0xae1, 0x1001
TURN_PX, TURN_FRAMES, TURN_SPACE = 300, 10, 8   # mouse px a frame, frames of mouse, Space on this frame of the turn
MAX_DRIFT = 5.0      # cm: the turn on the spot (c47turn's steady turn holds x / z)
RUN_S = 1.0          # s of W + run before letting go
MIN_SLIDE = 0.6      # the slide with Space / the reference slide (fix 1.30; the old copy here 0.96 - garbage-dependent)
STOCK = "--stock" in sys.argv
u32 = headless.u32

def finite(p): return all(math.isfinite(v) for v in p)

def repost(g, names):
    for k in names:
        vk, sc = g.KEYS[k]; u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))

def sneaking(g, h): return g.p.u32(h + 0x3034) & 0x40000 != 0

def unsneak(g, h):
    for _ in range(3):
        if not sneaking(g, h): return
        g.press("sneak"); g.step(10)

def turn_part(g, h):
    p0 = g.obj_pos(h); y0 = g.hero_yaw(); drift = 0.0; bad = None; turn_frames = 0
    for f in range(TURN_FRAMES + 45):
        if f < TURN_FRAMES: g.turn(TURN_PX, steps=1)
        if f == TURN_SPACE: g.key_down("sneak")
        if f == TURN_SPACE + 5: g.key_up("sneak")
        g.step(1)
        q = g.obj_pos(h); slot = g.p.u32(h + 0x945)
        if slot - h in (0x20a9, 0x214d): turn_frames += 1
        if not finite(q):
            bad = f; break
        drift = max(drift, math.hypot(q[0] - p0[0], q[2] - p0[2]))
    turned = abs((g.hero_yaw() - y0 + 180) % 360 - 180) if bad is None else float("nan")
    ok = bad is None and drift <= MAX_DRIFT and turn_frames > 0
    print("turn:  body turned %.0f deg, turn-clip frames %d, Space on frame %d: drift %.2f cm (max %.0f), NaN %s  %s" % (
        turned, turn_frames, TURN_SPACE, drift, MAX_DRIFT, "frame %d" % bad if bad is not None else "none", "ok" if ok else "WRONG"))
    unsneak(g, h); g.step(30)
    return ok

def slide(g, h, space):
    """Run RUN_S, let go (+ Space in the same frame); (slide distance, NaN frame or None, Std_Pose slot rows while sneaking)."""
    g.key_down("run"); g.key_down("forward")
    for i in range(int(RUN_S * 30)):
        g.step(1)
        if i % 3 == 2: repost(g, ("forward", "run"))
    p0 = g.obj_pos(h)
    g.key_up("forward"); g.key_up("run")
    if space: g.key_down("sneak")
    bad = None; rows = []; q = p0
    for f in range(40):
        if space and f == 5: g.key_up("sneak")
        g.step(1)
        q = g.obj_pos(h)
        if not finite(q):
            bad = f; break
        if sneaking(g, h): rows.append(g.p.read(h + SLOT_STD, 0xa4) + struct.pack("<I", g.p.u32(h + SLOT_IDLE)))
    d = math.hypot(q[0] - p0[0], q[2] - p0[2]) if bad is None else float("nan")
    return d, bad, rows

def slide_part(g, h):
    std0 = g.p.read(h + SLOT_STD, 0xa4)                     # Std_Pose's own slot (standing, not sneaking)
    st = lambda b: (struct.unpack("<d", b[0x1c:0x24])[0], struct.unpack("<I", b[0x24:0x28])[0],
                    struct.unpack("<d", b[0x34:0x3c])[0], struct.unpack("<d", b[0x3c:0x44])[0])
    ref, bad0, _ = slide(g, h, False); g.step(30)
    y0 = g.hero_yaw()                                          # turn round (mouse, HeadFollow): back the way he came
    for _ in range(200):
        if abs((g.hero_yaw() - y0 + 180) % 360 - 180) >= 170: break
        g.turn(200, steps=1); g.step(1)
    g.step(30)
    d, bad, rows = slide(g, h, True)
    unsneak(g, h)
    idle = sum(1 for r in rows if r[:4] == r[0xa4:])           # Std_Pose slot plays the sneak idle's clip
    own = sum(1 for r in rows if r[4:0xa4] == std0[4:])        # ... with Std_Pose's own step data
    last = st(rows[-1]) if rows else (0, 0, 0, 0)
    print("slide: Std_Pose slot standing: speed %.3g, frames %d, step lengths %.4g / %.4g" % st(std0))
    print("slide: while sneaking (%d frames): playing the sneak idle %d, own step data %d; last: speed %.3g, frames %d, "
          "step lengths %.4g / %.4g" % ((len(rows), idle, own) + last))
    ratio = d / ref if ref > 1 and math.isfinite(d) else 0.0
    ok = (bad0 is None and bad is None and rows and idle == len(rows) and own == len(rows) and ratio >= MIN_SLIDE)
    print("slide: reference slide %.1f cm (NaN %s); with Space %.1f cm (NaN %s) = %.0f %% (min %.0f %%)  %s" % (
        ref, bad0, d, "frame %d" % bad if bad is not None else "none", 100 * ratio, 100 * MIN_SLIDE, "ok" if ok else "WRONG"))
    return ok

def main():
    plugins, tmp = ([], None) if STOCK else plugin_set(None)
    ok = False
    try:
        g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
        try:
            g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
            b = slide_part(g, h)
            a = turn_part(g, h)
            ok = a and b and g.alive()
        finally:
            g.close()
    finally:
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
