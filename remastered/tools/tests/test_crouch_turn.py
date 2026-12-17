"""Automated headless test: crouching (hold Ctrl) or sneaking, 47 stays down when he turns on the spot and when he
reloads (playtest 003: "moving the mouse makes 47 pop up into a standing pose", "crouch while reloading").

Causes found 2026-11-30 (tools/scratch/mv_turn_probe.py, mv_reload_probe.py):
  - c47turn SteadyHead copied the standing-pose slot (Std_Pose, +0xae1) over the two turn-in-place slots
    (+0x20a9 / +0x214d) whenever they differed - which overwrote the crouch turns c47menu crouch.rs writes there on
    Ctrl at once; sneaking had no turn of its own (the stock turn is a standing turn). Mouse turns play the turn slots
    only on some frames (no turn bit is set; the picker's slot +0x945 shows them briefly), so they are sampled every
    frame. Now SteadyHead leaves a foreign handle alone and, while the sneak bit is set, puts RR_Sneak_Turn90_*
    (Contracts' sneak turns, tools/anm_crouch_port.py) in the turn slots (fallback: 47's Sneak_Ambient).
  - Reloading plays the reload on the upper body and Std_Pose (+0xae1) underneath: he stood up for it (screenshot).
    Now c47turn [Turn] StayDown copies the sneak / crouch idle slot (+0x1001) over the Std_Pose slot while the sneak bit
    is set and puts the real one back afterwards (writing only the handle there changed nothing on screen).

Needs the owner's own Hitman: Contracts install (as test_crouch) - SKIP otherwise. Lockstep, crouch-ported C1_2, both
shipped plugins (c47turn + c47menu, like the ASI loader). Three games:
  crouch: Ctrl held, 16 x (mouse 300 px, 3 frames): whenever a turn slot plays it must be RR_Crouch_Turn90_*.
  sneak:  Space (sneak toggle), the same mouse turns: RR_Sneak_Turn90_* plays.
  reload: pistol, Ctrl held, reload: the lower body's slot (+0x945) plays the crouch idle for 60 frames, never Std_Pose
          (test-results/crouch_reload.png = frame 12).
47 must really turn (> 30 deg). `--stock`: without the plugins (expected FAIL).  exit 0 = pass"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, test_crouch

PL = os.path.join(C47, "mod", "assets", "plugins")
STOCK = "--stock" in sys.argv
PLUGINS = [] if STOCK else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
u32 = headless.u32

def run(mode, rel):
    g = headless.Game(rel.replace(os.sep, "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=PLUGINS)
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        name = lambda a: g.p.cstr(a, 30) if a > 0x10000 else "-"
        playing, slots, turned = {}, set(), 0.0
        if mode == "reload":
            g.press("4"); g.advance(2.5)                              # pistol (c47menu quick key 4), two shots
            for _ in range(2):
                u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4)
                u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.0)
            g.key_down("ctrl"); g.step(10); g.press("reload")
            for f in range(60):
                g.step(1); cur = g.p.u32(h + 0x945)
                nm = name(g.p.u32(cur)) if cur > 0x10000 else "-"
                playing[nm] = playing.get(nm, 0) + 1
                if f == 12: g.shot(os.path.join(TOOLS, "test-results", "crouch_reload.png"))
            g.key_up("ctrl"); g.step(3)
            return playing, slots, 90.0
        if mode == "crouch": g.key_down("ctrl")
        else: g.press("sneak")
        g.step(10); y0 = g.hero_yaw()
        for k in range(16):
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(1)
            g.turn(300 if k < 8 else -300)
            for _ in range(3):
                g.step(1); cur = g.p.u32(h + 0x945)
                if h <= cur < h + 0x4000 and cur - h in (0x20a9, 0x214d):
                    nm = name(g.p.u32(cur)); playing[nm] = playing.get(nm, 0) + 1
            slots.add((name(g.p.u32(h + 0x20a9)), name(g.p.u32(h + 0x214d))))
            if k == 7:                                                 # HeadFollow (owner 020): the body turns after
                for _ in range(45):                                    # the camera at <= 120 deg/s - let it catch up
                    g.step(1); cur = g.p.u32(h + 0x945)
                    if h <= cur < h + 0x4000 and cur - h in (0x20a9, 0x214d):
                        nm = name(g.p.u32(cur)); playing[nm] = playing.get(nm, 0) + 1
                turned = abs((g.hero_yaw() - y0 + 180) % 360 - 180)
        if mode == "crouch": g.key_up("ctrl")
        g.step(3)
    finally:
        g.close()
    return playing, slots, turned

def main():
    if not os.path.exists(test_crouch.CONTRACTS):
        print("SKIP: no Hitman: Contracts install to port the clips from (%s)" % test_crouch.CONTRACTS); sys.exit(0)
    path, rel = headless.cached_level("C1_HongKong", test_crouch.build, key=("crouch", 1),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
    ok = True
    for mode, want in (("crouch", "RR_Crouch_Turn90_"), ("sneak", "RR_Sneak_Turn90_"), ("reload", "RR_Crouch_Ambient")):
        playing, slots, turned = run(mode, rel)
        good = turned > 30 and bool(playing) and all(n.startswith(want) for n in playing)
        ok &= good
        print("%-6s turned %.0f deg; clips played (frames sampled): %s; turn slots seen: %s  %s"
              % (mode, turned, playing, sorted(slots), "ok" if good else "WRONG (want only %s*)" % want))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
