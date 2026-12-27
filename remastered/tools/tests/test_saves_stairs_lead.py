"""Automated headless test: F5 while 47 walks up a flight of stairs, then F9 (real menu route).

A save takes hero+0x8e8: x/z run ahead of his body by up to 67 cm walking, y is his body's own height, and the load (HitmanDlc
0xfde1b10) looks for a floor straight down from there, 400 cm. On stairs going up that point lies under the next steps, so on open
stairs the ray can meet the floor below them (tasks/notes/stairs-save.md).
--place backroom  C1_4, the VIP back room's stairs: a real floor under the steps, in the same room, 80-300 cm lower
        house     C1_4, the stairs in Lee Hong's house: no floor for the ray (only faces that look down): the save stays as it always was
        hotel     C3_1, a stairwell: 375 cm of air under the steps
        ledge     C1_1, the edge of a dock: a ramp, he goes down it (12-26: never the 220 cm drop looked for)
        deep      C1_1, the edge of a roof: no floor within 400 cm past it
        ladder    C1_4, the ladder behind Lei Ling's gate (switch lei_gate), five heights. Only for plugins from before 12-26, to see the
                  fault: now no save is taken there (test_saves_ladder.py). PASS = near the same spot along the floor, and he can move
Five starts each (back room two): he is put on the step, walks up with W for half a second, F5 with W down until the save is there, F9.
PASS: the point the game had for him was more than 35 cm ahead of his body, and 3 s after every load his body is within 1 m in height
and 1.5 m along the floor of where it was, health kept.
--stand: the same without W (the comparison). --crouch: he crouch-walks up (Space). --only N: only start N (0-4). RUN_ALONE (saves folder, menus).
env C47_PLUGIN_DIR: a folder with other builds of the plugins."""
import hashlib, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [TOOLS, os.path.join(TOOLS, "re"), HERE]
import numpy as np
import headless, foot_probe
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al

RUN_ALONE = True
DIR = os.environ.get("C47_PLUGIN_DIR", os.path.dirname(tc.ASI))
PLUGINS = [os.path.join(DIR, n + ".asi") for n in ("c47menu", "c47turn", "c47hud", "c47gfx")]; ASI = PLUGINS[0]
RUN_ALL_SPLIT = [["--place", "backroom"], ["--place", "house"], ["--place", "hotel"], ["--place", "hotel", "--crouch"], ["--place", "ledge"]]
PLACES = {   # level, the way up (0 = along +x, 90 = along +z), starts (x, floor, z)
    "backroom": ("C1_4", 90.0, [(-2890.0, y, z) for z, y in ((3735.0, 260.0), (3775.0, 300.0))]),   # lower down something holds him: no walk, nothing tested
    "house": ("C1_4", 0.0, [(x, y, 11340.0) for x, y in ((-340.0, 340.0), (-280.0, 380.0), (-200.0, 420.0), (-120.0, 460.0), (-40.0, 500.0))]),
    "hotel": ("C3_1", 90.0, [(1752.0, 350.0, z) for z in (3930.0, 3945.0, 3960.0, 3975.0, 3990.0)]),
    "ledge": ("C1_1", 90.0, [(-7490.0, 220.0, 600.0 - d) for d in (150.0, 140.0, 130.0, 120.0, 110.0)]),
    "deep": ("C1_1", 180.0, [(-9093.0 + d, 1900.0, 1388.0) for d in (150.0, 140.0, 130.0, 120.0, 110.0)]),
    "ladder": ("C1_4", 180.0, [(4330.0, 0.0, 4250.0)] * 5)}
CLIMB = [60, 90, 120, 160, 200]            # ladder: frames of W before F5
PLACE = sys.argv[sys.argv.index("--place") + 1] if "--place" in sys.argv else "backroom"
LEVEL, UP, STEPS = PLACES[PLACE]
STAND = "--stand" in sys.argv; CROUCH = "--crouch" in sys.argv
HP = 5000 if LEVEL == "C1_4" else 150      # C1_4's guards shoot him, god or not
ONLY = int(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else None


def body(g):
    """His body, y at the soles: [hero+0x44]+8 is 1 m up (his group has no turned or moved parent on these stairs)."""
    x, y, z = struct.unpack("<3f", g.p.read(g.p.u32(g.hero() + 0x44) + 8, 12)); return np.array((x, y - 100.0, z))


def hp(g): return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]


def facing(g): return (g.hero_yaw() + 180) % 360            # 0 = along +x, 90 = along +z


def off(a): return (a + 180) % 360 - 180


def into_the_level(g, call):
    al.to_level(g, al.ROW[LEVEL], al.has_laptop(LEVEL)); call("c47menu_sv_set_difficulty", 0)
    for _ in range(8):                                          # started = the engine keeps his place (0, 0, 0 under the laptop)
        if np.abs(g.hero_pos()).sum() > 1 and not (call("c47menu_sv_state") >> 1) & 1: tc.run(g, 5.0); return
        print("the mission has not started yet"); g.briefing_power(); tc.run(g, 4.0); g._hero = 0
    raise RuntimeError("the mission did not start")


def up(g):
    """Turned up the stairs with the mouse (the camera has to come along: W goes where it looks)."""
    k = 30.0
    for _ in range(12):
        e = off(facing(g) - UP)
        if abs(e) < 4: return
        y0 = facing(g); px = e * k; n = max(1, int(abs(px) // 300) + 1)
        for _ in range(n): g.turn(px / n, 0, steps=1); g.step(1)
        g.step(40); d = off(facing(g) - y0)
        if abs(off(facing(g) - UP)) > abs(e) + 1: k = -k
        elif abs(d) > 2: k = max(10.0, min(90.0, abs(px / d))) * (1 if k > 0 else -1)


def clear_the_room(g, x, z, home):
    """The back room's guard shoots 47 on sight (a first run: dead before the third load): everyone within 20 m to where 47 started."""
    n = 0
    for t in tc.chars(g).values():
        p = struct.unpack("<3f", g.p.read(g.p.u32(t + 0x44) + 8, 12))
        if np.hypot(p[0] - x, p[2] - z) < 2000 and np.hypot(p[0] - home[0], p[2] - home[2]) > 1500:
            foot_probe.place(g, t, (home[0] + 60.0 * (n % 5), home[1] + 20.0, home[2] + 60.0 * (n // 5)), 0.0); n += 1
    print("  %d people sent out" % n)


def one(g, call, i, x, y, z, home):
    c = {}; g._hero = 0; g.cmd("god 1"); g.cmd("invisible 1")     # both end with a load: C1_4's guards shot him dead before a later F9 (the game then waits for Enter)
    if HP > 150: g.p.write(g.hero() + 0x3024, struct.pack("<i", HP))
    if PLACE == "backroom": clear_the_room(g, x, z, home)
    foot_probe.place(g, g.hero(), (x, y + 12.0, z), (UP + 180.0) % 360); tc.run(g, 1.0); s = body(g)
    c["stands on the step"] = abs(s[1] - y - 14) < 25; up(g); s = body(g); h0 = hp(g); at = []
    if CROUCH: g.press("sneak"); g.step(30)
    if PLACE == "ladder" and STAND: g.key_down("forward"); g.step(CLIMB[i]); g.key_up("forward"); g.step(40)      # hangs still
    if not STAND: g.key_down("forward"); g.step(CLIMB[i] if PLACE == "ladder" else 28 if CROUCH else 14)
    old = set(ts.quick_saves()); g.press("f5"); new = []; pts = []
    for k in range(60):                                         # W stays down until the save is there: it comes frames after the key
        g.step(1); at.append(body(g)); pts.append(np.array(g.hero_pos())); time.sleep(0.02)
        new = [f for f in ts.quick_saves() if f not in old]
        if new: break
    if not STAND: g.key_up("forward")
    if CROUCH: g.press("sneak")
    c["walked up"] = STAND or PLACE == "ladder" or float(np.hypot(*(at[0] - s)[[0, 2]])) > 25; tc.run(g, 2.0); new = [f for f in ts.quick_saves() if f not in old]
    c["saved"] = len(new) == 1
    if not c["saved"]: print("  message", call("c47menu_sv_msg") & 0xff); return c
    pt = np.array(struct.unpack_from("<3f", open(new[0], "rb").read(), 72))      # Head, then Ck.valid, Ck.pos
    try: print("  saves that took his body's place so far:", call("c47menu_ck_body_used"))
    except Exception: pass                                      # an older plugin
    k = min(range(len(pts)), key=lambda i: float(np.abs(pts[i] - pt).sum())); ahead = float(np.hypot(pt[0] - at[k][0], pt[2] - at[k][2]))
    print("  from", s.round().tolist(), "saved %d frames after F5: body" % (k + 1), at[k].round().tolist(), "point in the file", pt.round().tolist(), "= %d cm from his body" % ahead)
    if np.abs(pts[k] - pt).sum() > 3: print("  (his point the frame after the save: %s)" % pts[k].round().tolist())
    lead = float(np.hypot(*(pts[k] - at[k])[[0, 2]])); c["the game's own point led his body (else nothing is tested)"] = STAND or PLACE == "ladder" or lead > (20 if CROUCH else 35)
    at = [at[k]]
    n = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); c["alive at F9"] = hp(g) > 0
    if not c["alive at F9"]: return c
    g.press("f9"); c["load done"] = al.wait_load(g, call, n, LEVEL, al.has_laptop(LEVEL), [0])
    if not c["load done"]:
        print("  F9: message %d, how far the key got %d, error %x, loads %x, state %x, F9s taken %x" % (call("c47menu_sv_msg") & 0xff, call("c47menu_sv_f5"),
              call("c47menu_sv_err"), call("c47menu_sv_dbg"), call("c47menu_sv_state"), call("c47menu_sv_f9_n")), "body", body(g).round().tolist(), "health", hp(g))
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True); g.shot(os.path.join(TOOLS, "test-results", "saves_stairs_lead_noload.png"), blank_ok=True)
        return c
    tc.run(g, 3.0); g._hero = 0; q = body(g)
    dy = min(abs(q[1] - p[1]) for p in at); dx = min(float(np.hypot(q[0] - p[0], q[2] - p[2])) for p in at)
    print("  after the load", q.round().tolist(), "health", hp(g), "-> %d cm %s, %d cm along" % (dy, "lower" if q[1] < at[-1][1] else "higher", dx))
    c["same height"] = dy < 100 or PLACE == "ladder"; c["same place"] = dx < 150; c["health kept"] = hp(g) == h0 or HP > 150 and hp(g) > HP - 1000
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True); g.shot(os.path.join(TOOLS, "test-results", "saves_stairs_lead_%s_%d.png" % (PLACE, i)))
    if PLACE == "ladder":
        c["was on the ladder"] = at[0][1] > 40; m = 0.0
        for k in ("back", "left", "right", "forward"):              # in the wall he goes nowhere, whatever the key
            a = body(g); g.hold(k, 1.5); tc.run(g, 1.0); d = body(g) - a; m = max(m, float(np.abs(d).max())); print("  then %s: moved" % k, d.round().tolist())
        c["can move again"] = m > 60
    return c


def main():
    print("c47menu sha1", hashlib.sha1(open(ASI, "rb").read()).hexdigest()[:8], ASI, PLACE, "standing" if STAND else "crouch-walking up" if CROUCH else "walking up")
    shutil.rmtree(ts.SAVES, ignore_errors=True); bad = []; g = None
    todo = [(i, s) for i, s in enumerate(STEPS) if ONLY in (None, i)]
    for i, (x, y, z) in todo:
        try:
            if g is None:
                g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=600, own_profile=True, plugins=PLUGINS)
                call = lambda n, *a: g.plugin_call(ASI, n, a); into_the_level(g, call); home = list(g.hero_pos())
            print("%s %d: (%d, %d, %d)" % (PLACE, i, x, y, z)); c = one(g, call, i, x, y, z, home)
        except Exception as e:                                     # a game that ended: the next step gets a new one
            c = {"the game goes on (%s: %s)" % (type(e).__name__, str(e)[:300]): False}
            if g: g.close(); g = None
        ok = all(c.values()) and "health kept" in c; bad += [] if ok else [i]
        print("%s  start %d%s" % ("ok  " if ok else "FAIL", i, "" if ok else ": " + ", ".join(k for k, v in c.items() if not v)), flush=True)
    if g: g.close()
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    print("%d of %d starts good" % (len(todo) - len(bad), len(todo))); print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
