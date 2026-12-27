"""Automated headless test: taking clothes picked from the context menu can't be skipped by moving (playtest 006: "the
T hotkey works, the menu pick is still interruptible"). c47menu + c47turn (DisguiseNoSkip / DisguiseFull).

C1_2, test_hold_context's set-up (nearest NPC killed, 47 70 cm from the body facing it). argv: `menu` (default) =
right click opens the context menu, the wheel steps to "Take clothes", a left click chooses it; `t` = the T hotkey; `held` = the menu pick with forward already held; `holde` = the menu opened by holding E.
Then forward is held: 47 must stand still through the held half of the change (< 20 cm 1 s and 4 s into the change -
game time from its start, c47turn_disguise [0]; at most 0.5 s before the hold ends: c47turn DisguiseHold=50 lets a
move end it from 4.76 s on - 007 notes - and 47's position taken when it starts) and the outfit changes.
"""
import math, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_hold_context import ASI, setup, dress, cs, wall, wheel
u32 = headless.u32

RUN_ALONE = True
# tests/mutate.py: c47turn lib.rs:1614 [Move] DisguiseNoSkip=0 (CL_ON off: a move ends the change at once). The shared
# plugin is copied by the harness; plugin_handles[TURN] still works (headless.MUTATED).
MUTATE = [("ini", "c47turn", "Move", "DisguiseNoSkip", "0")]
os.environ["C47_CRASHLOG"] = "0"         # c47turn's counters stay 0 with the crash debugger attached (HEADLESS.md)
TURN = os.path.join(os.path.dirname(ASI), "c47turn.asi")
headless.Game.KEYS.setdefault("t", (0x54, 0x14))

def aim_camera(g, body, off):
    """Point the camera (the context menu picks along its ray) at the body on the floor.
    Q14 (nightly 12-22): setup() turns 47's BODY to the body with mouse moves; with c47turn's [Camera] HeadFollow the
    mouse turns the camera and the body only follows past 40 deg, so the camera was left up to ~26 deg off and the menu
    had no entry. Q14 then turned the camera onto 47's heading.
    Q60 (12-23): that still failed whenever setup() ended with HeadFollow's catch (camera.rs: past 40 deg the body
    turns at BodyTurnSpeed until it is within 3 deg of the camera) still on - setup() stops when the BODY passes within
    3 deg of the corpse, the latch keeps turning him toward the camera ('47 heading -0.4 -> 8.0'), and the camera put on
    his heading missed the corpse at 70 cm. Posted mouse moves are also scaled by the desktop's DPI (0.8 at the owner's
    125 %: Windows maps them into the DPI-unaware game), which made setup() swing further: the test failed at 125 %
    (game window read as 800x600) and passed at 100 % (640x480). So: wait until 47's heading holds still (the latch
    off), then turn the camera onto the bearing from 47 to the corpse with a gain measured from each move (any mouse
    scale), and again if that turn set the body going. c47turn_cam [6] = 47's heading, [7] = the camera's (f32 deg,
    hero_yaw's frame; 47 faces hero_yaw + off)."""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    ca = g.remote.call(k, (g.plugin_handles[TURN], g.remote.alloc(b"c47turn_cam\0")))
    wrap = lambda a: (a + 180) % 360 - 180
    cam = lambda: struct.unpack("<2f", g.p.read(ca + 24, 8))
    def settle():                                                    # 47's heading still for 0.45 s (6 s at most)
        last = cam()[0]; still = 0
        for _ in range(40):
            g.advance(0.15); h = cam()[0]
            still = still + 1 if abs(wrap(h - last)) < 0.2 else 0; last = h
            if still >= 3: return
    def target():
        hp = np.array(g.hero_pos())
        return wrap(math.degrees(math.atan2(body[2] - hp[2], body[0] - hp[0])) - off)
    settle(); h0, c0 = cam(); t0 = target()
    for _ in range(3):
        gap = wrap(cam()[1] - target()); gain = 4.0
        for _ in range(10):
            if abs(gap) < 1: break
            g.turn(gap * gain, 0); g.step(4)
            g2 = wrap(cam()[1] - target()); moved = g2 - gap
            if abs(moved) > 0.5: gain = -gap * gain / moved
            gap = g2
        h = cam()[0]; settle()
        if abs(wrap(cam()[0] - h)) < 0.5 and abs(wrap(cam()[1] - target())) < 1: break
    h1, c1 = cam()
    print("camera vs the corpse: %.1f deg off -> %.1f (47 heading %.1f -> %.1f, %.1f off the corpse)" % (
        wrap(c0 - t0), wrap(c1 - target()), h0, h1, wrap(h1 - target())))

def main():
    mode =sys.argv[1] if len(sys.argv) > 1 else "menu"
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI, TURN])
    ok = False
    try:
        wall(g, 1.5)
        body, off = setup(g); g.step(5)
        aim_camera(g, body, off)
        cui = g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff
        for _ in range(12):
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 120); g.step(4)
        d0 = dress(g)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        dis = g.remote.call(k, (g.plugin_handles[TURN], g.remote.alloc(b"c47turn_disguise\0")))
        n0 = g.p.u32(dis)                                                 # [0] changes started so far
        c = (240 << 16) | 320
        if mode == "t":
            g.key_down("t"); g.step(1); g.key_up("t")
        elif mode == "holde":                                             # hold E = the menu (ctx_hold.rs), wheel, click
            g.key_down("action"); wall(g, 0.6)
            for _ in range(8):
                if cs(g, cui)["text"].lower().startswith("take clothes"): break
                wheel(g, 1)
            print("menu entry: %r (open %d)" % (cs(g, cui)["text"], cs(g, cui)["open"]))
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(3)
            g.key_up("action"); g.step(3)
        else:
            u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
            for _ in range(8):
                if cs(g, cui)["text"].lower().startswith("take clothes"): break
                wheel(g, 1)
            print("menu entry: %r" % cs(g, cui)["text"])
            if mode == "held": g.key_down("forward"); g.step(3)          # already walking when the pick is made
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(3)
        # Q60b: every sample is timed from the change's start in game time (c47turn_disguise [0] counts starts; [5] =
        # the clip length used, ms) and 47's position is taken there: `t` used to wait 1.2 s (wall) before the
        # trace, so its "4 s" sample fell ~5.2 s into the change, past DisguiseHold (50 % of 9.52 s = 4.76 s) where a
        # move may end it; `held` counted the steps 47 walked before the pick (83 - 87 cm) against him
        t_end = g.time() + 5.0
        while g.p.u32(dis) == n0 and g.time() < t_end: g.step(1)
        started = g.p.u32(dis) != n0; t0 = g.time(); start = np.array(g.hero_pos())
        dist = lambda: float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        def until(t):
            while g.time() < t: g.step(1)
        trace = []
        for _ in range(6):
            trace.append((round(dist()), g.p.u32(dis), g.p.u32(dis + 8))); g.step(3)
        print("after the change started (cm moved, changes started, movement frames held):", trace)
        hold = (g.p.u32(dis + 20) / 1000.0 or 9.52) * 0.5                 # DisguiseHold 50 %: moving allowed after this
        late = min(4.0, hold - 0.5)                                       # inside the held half, 0.5 s before its end
        if os.environ.get("LOCK_RUN"): g.key_down("run")
        g.key_down("forward")
        until(t0 + 1.0); early = dist()
        until(t0 + late); mid = dist()
        g.key_up("forward"); g.step(2)
        if os.environ.get("LOCK_RUN"): g.key_up("run")
        g.advance(5.0); d1 = dress(g)
        print("%s: change started %s; moved %.0f cm 1 s into the change, %.0f cm %.1f s in (held to %.2f s); "
              "outfit %r -> %r; c47turn state %d" % (mode, "yes" if started else "NO", early, mid, late, hold,
              d0, d1, g.plugin_call(TURN, "c47turn_disguise_state")))
        ok = started and early < 20 and mid < 20 and d1 != d0 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
