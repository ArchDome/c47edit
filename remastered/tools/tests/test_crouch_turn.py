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
shipped plugins (c47turn + c47menu, like the ASI loader) with the test install's shipped c47turn.ini + c47menu.ini
(test_fp_jitter.plugin_set: a temp copy, removed afterwards). Three games:
  crouch: Ctrl held, 16 x (mouse 300 px, 3 frames): whenever a turn slot plays it must be RR_Crouch_Turn90_*.
  sneak:  Space (sneak toggle), the same mouse turns: RR_Sneak_Turn90_* plays.
  reload: quick key 4 (with giveall: a shotgun, Ub_Reload_Shotgun01), Ctrl held 40 frames, reload: the lower body's slot (+0x945) plays the crouch idle for 60 frames, never Std_Pose
          (test-results/crouch_reload.png = frame 12) - and 47 really stays down (2026-12-21, plan step 5): the reload
          really runs (the action bit hero+0x75e & 0x400000 on for >= MIN_RELOAD frames while the action clip
          hero+0x710 is a *Reload* one, as test_dual_reload reads them) and his head (pose bone 6, height above his lower toe; pose array as
          test_walk_feet) stays down: its highest point during the reload may rise at most MAX_RISE of the way from
          the crouch height (before the reload) to his standing height (gun out, before Ctrl); the crouch must be
          at least MIN_DROP cm below standing. Note (2026-12-21): with
          StayDown=0 the pose array read here stayed the same crouched pose (head ~78 cm above the toes) while
          +0x945 played Std_Pose, so the head check alone does not catch that bug - the slot check does (mutate:
          StayDown=0 -> reload WRONG, Std_Pose x60). The head check is a second guard for a stand-up the pose shows.
`--mode crouch|sneak|reload`: one part only (by hand).
47 must really turn (> 30 deg). `--stock`: without the plugins (expected FAIL).  exit 0 = pass"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, test_crouch
from test_fp_jitter import plugin_set
MUTATE = [("ini", "c47turn", "Turn", "StayDown", "0"), ("no_plugin", "c47menu")]

MAX_RISE = 0.25     # reload: head may rise this share of (stand - crouch) above the crouch height (StayDown=0: ~1.0)
MIN_DROP = 20.0     # cm: the crouch head height must be this far below standing (else the crouch never happened)
MIN_RELOAD = 10    # frames the reload action (hero+0x75e & 0x400000, test_dual_reload) must run, with a *Reload* clip
HEAD, TOES = 6, (24, 28)   # Pack.ANM bone order (test_walk_feet)
STOCK = "--stock" in sys.argv
u32 = headless.u32

def run(mode, rel, plugins):
    g = headless.Game(rel.replace(os.sep, "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=plugins)
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        name = lambda a: g.p.cstr(a, 30) if a > 0x10000 else "-"
        playing, slots, turned = {}, set(), 0.0
        if mode == "reload":
            g.press("4"); g.advance(2.5)                              # pistol (c47menu quick key 4), two shots
            for _ in range(2):
                u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4)
                u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.0)
            def head():                                               # head height above the lower toe (cm, model y)
                skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18)
                y = lambda b: struct.unpack("<f", g.p.read(arr + 0x30 * b + 4, 4))[0]
                return y(HEAD) - min(y(t) for t in TOES)
            busy = lambda: struct.unpack("<I", g.p.read(h + 0x75e, 4))[0] & 0x400000 != 0
            stand = []
            for _ in range(10): g.step(1); stand.append(head())
            g.key_down("ctrl"); g.step(40)                           # settled in the crouch (head ~95 cm; at 10 frames ~124)
            low = []
            for _ in range(5): g.step(1); low.append(head())
            g.press("reload"); during = []; seen = 0; anims = set()
            for f in range(60):
                g.step(1); cur = g.p.u32(h + 0x945)
                nm = name(g.p.u32(cur)) if cur > 0x10000 else "-"
                playing[nm] = playing.get(nm, 0) + 1
                during.append(head()); seen += busy()
                if busy(): anims.add(name(g.p.u32(h + 0x710)))         # the action's clip (test_dual_reload HERO_CLIP)
                if f % 10 == 0 and os.environ.get("CT_DBG"):
                    skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18)
                    print("dbg f%d" % f, " ".join("%d:%.0f" % (b, struct.unpack("<f", g.p.read(arr + 0x30 * b + 4, 4))[0]) for b in (0, 1, 2, 6, 21, 22, 23, 24, 28)))
                if f == 12: g.shot(os.path.join(TOOLS, "test-results", "crouch_reload.png"))
            for _ in range(60):                                       # let a long reload finish (Ctrl still held)
                if not busy(): break
                g.step(1); during.append(head()); seen += 1
            g.key_up("ctrl"); g.step(3)
            st, cr, top = sum(stand) / len(stand), sum(low) / len(low), max(during)
            rise = (top - cr) / (st - cr) if st - cr > 1e-3 else 9.9
            reloaded = seen >= MIN_RELOAD and any("reload" in a.lower() for a in anims)
            down = reloaded and st - cr >= MIN_DROP and rise <= MAX_RISE
            print("reload: action bit on %d frames (min %d), its clips %s; head above toes: standing %.1f, crouched %.1f "
                  "(drop %.1f cm, min %.0f), highest during the reload %.1f = %.0f %% of the way up (max %.0f %%)  %s"
                  % (seen, MIN_RELOAD, sorted(anims), st, cr, st - cr, MIN_DROP, top, 100 * rise, 100 * MAX_RISE,
                     "ok" if down else "WRONG (did not stay down / no reload)"))
            return playing, slots, 90.0 if down else 0.0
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
    only = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else None    # one mode (by hand)
    plugins, tmp = ([], None) if STOCK else plugin_set(None)   # c47turn + c47menu with the shipped inis
    try:
        for mode, want in (("crouch", "RR_Crouch_Turn90_"), ("sneak", "RR_Sneak_Turn90_"), ("reload", "RR_Crouch_Ambient")):
            if only and mode != only: continue
            playing, slots, turned = run(mode, rel, plugins)
            good = turned > 30 and bool(playing) and all(n.startswith(want) for n in playing)
            ok &= good
            print("%-6s turned %.0f deg; clips played (frames sampled): %s; turn slots seen: %s  %s"
                  % (mode, turned, playing, sorted(slots), "ok" if good else "WRONG (want only %s*)" % want))
    finally:
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
