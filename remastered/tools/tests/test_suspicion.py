"""Automated headless test: the suspicion meter (switch suspicion, plugins/c47menu/src/suspicion.rs + meter.rs;
tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md section 6).

C1_4, the built level; 47 starts at the level's own spawn (out of every guard's sight) and is put, 3 s in (c47menu's
hook is in by then), on test_escort's spot in the VIP corridor's NoGo box, 1.5 m from
RedDragonMember_sf_vip_Corr01Elevator (a trespass zone). Lockstep; c47menu with Suspicion=1 and the difficulty below.
  normal  the meter starts within 1.8 s (0.6 s + room for the guard's idle turn: measured 1.14-1.66 s across runs of one build, 2026-12-01..19; 1.2 failed on that spread, not a bug) (fill > 0; the spec's 0.2 s counts from the guard's first sight, and the
          engine's own range / line-of-sight check takes 0.3-0.5 s after a teleport - stock reacts at 0.8 s), the guard's trespass warning (HUD C1_4/Info/RRTrespass) comes
          only after the meter is full (>= 1.5 s; full at 0.3/s standing still = ~3.3 s) and within 6 s; the meter is
          drawn (frames > 0) with the zone reason (1).
  easy    the same, slower: its rise rate is 0.6 x Normal's (c47menu_sus[7], same spot and action). The warning time
          ratio is printed, not judged: frames where 47 is outside the guard's 60-degree cone (his idle animation turns
          him) hold the meter without a rise, and they fall at other moments each run (merged main 2026-12-01: 1.14 and
          1.25 in two runs of the same build, 1.66 earlier; rates exact, no time lost to sample gaps).
  pro     the meter is not drawn (hidden-frames > 0, drawn 0) but the guard still waits for it (warning >= 1.5 s);
          rise rate 1.4 x Normal's.
  needle  (Normal) 47 turned to face 4 ways: the needle (degrees, + = right of ahead) matches the top watcher's
          (c47menu_sus[5]: two guards see him there) real bearing
          within 20 degrees (47's right = facing + 90 in atan2(z, x) terms, checked on screenshots).
          Also at least one direction arrow is drawn (c47menu_meter[6]) while his meter is below full, and none for HIM once
          it is full (his object not in c47menu_arrows; fill 1000: Q47, playtest 041 owner "Once detection happens, these arrows should go away too" - before Q47
          this check wanted an arrow at full too); facing 90: tools/test-results/suspicion_arrows.png.
          Screen side (2026-12-19, playtest 039/040 had every arrow mirrored): the same run is made first with
          DetectionArrows=0 (lockstep, same steps); at each facing where the watcher is clearly to one side (30-150
          degrees off ahead) the pixels that differ between the two screenshots near the arrow ring must lie on that
          side's half of the screen (count near the expected spot >= 3x the count at the mirrored spot, and >= 15).
`--stock`: no plugin - the warning comes at once (< 1.5 s); expected FAIL.
usage: python test_suspicion.py [--stock] [normal easy pro needle]
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import numpy as np

RUN_ALONE = True   # judges the direction arrow from screenshots: under nightly load it saw 1-2 px instead of ~250 (2026-12-21)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
if os.environ.get("C47_SUS_ASI"): ASI = os.environ["C47_SUS_ASI"]       # a private build under test
STOCK = "--stock" in sys.argv
# tests/mutate.py: c47menu lib.rs:494 Suspicion=0 (no hook: the warning comes at once) and lib.rs:497 DetectionArrows=0
# (needle part: no arrow). The private ini is edited after plugin_dir writes it.
MUTATE = [("ini", "c47menu", "Menu", "Suspicion", "0"), ("ini", "c47menu", "Menu", "DetectionArrows", "0")]
SPOT =(-2165.0, 214.0, 2782.0)                  # test_escort's spot (scratch/spot_probe.py), guard at (-2020, 200, 2733)
GUARD = "RedDragonMember_sf_vip_Corr01Elevator"
CASES = [a for a in sys.argv[1:] if a in ("normal", "easy", "pro", "needle")] or ["normal", "easy", "pro", "needle"]
DIFF = {"normal": 1, "easy": 0, "pro": 2, "needle": 1, "needle_off": 1}
OFF_SHOTS = {}                                   # facing -> screenshot of the DetectionArrows=0 control run

def plugin_dir(case):
    d = os.path.join(TOOLS, "test-results", "suspicion_%s" % case); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nSuspicion=1\nDifficulty=%d\nDifficultyFromProfile=0\nDetectionArrows=%d\n" % (DIFF[case], case != "needle_off"))   # forced, not the profile's
    return os.path.join(d, "c47menu.asi")

def place(g, pos, deg=None):
    """Put 47 at pos; deg = world facing in x/z (0 = +x, 90 = +z) or None to keep his matrix."""
    h = g.hero()
    if deg is None: m = g.p.read(h + 0x8c4, 36)
    else:
        yaw = math.radians(deg - 180.0); c, s = math.cos(yaw), math.sin(yaw)   # (test_water_walls: forward = 180 + yaw)
        m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)   # the game's own matrices are mirrored (det -1); -s,0,c stood 47 on his head
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def sym(g, asi, name):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    return g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\0")))

def run(case):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = None if STOCK else plugin_dir(case)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True, plugins=[] if STOCK else [asi])
        try:
            sus = None if STOCK else sym(g, asi, "c47menu_sus"); met = None if STOCK else sym(g, asi, "c47menu_meter")
            rd = lambda a, n, f: struct.unpack("<%d%s" % (n, f), g.p.read(a, 4 * n)) if a else (0,) * n
            g.advance(3.0); g.take_text()
            if case.startswith("needle"): return needle(g, sus, met, rd, control=case == "needle_off", arr=None if STOCK else sym(g, asi, "c47menu_arrows"))
            place(g, SPOT); t0 = g.time(); hud = []; first_fill = None; full_at = None; warned = None
            while g.time() - t0 < 10.0 and warned is None:
                g.advance(0.1); t = g.time() - t0
                hud.extend(k.rsplit("/", 1)[-1] for _, k, _ in g.take_text() if "/Info/RR" in k)
                s = rd(sus, 16, "I"); m = rd(met, 8, "i")
                if first_fill is None and s[1] > 0: first_fill = t                       # a held sample = rising
                if full_at is None and s[3] > 0: full_at = t
                if "RRTrespass" in hud: warned = t
            s = rd(sus, 16, "I"); m = rd(met, 8, "i")
            line = "  %s: rate %.3f/s, samples held %d, time lost to sample gaps %.2f s; first rise %s s, full %s s, warning %s s; meter drawn %d hidden %d reason %d" % (
                case, s[7] / 1000.0, s[1], s[15] / 1000.0,
                None if first_fill is None else "%.2f" % first_fill, None if full_at is None else "%.2f" % full_at,
                None if warned is None else "%.2f" % warned, m[0], m[4], m[3])
            if STOCK: good = warned is not None and warned >= 1.5
            else:
                good = (first_fill is not None and first_fill <= 1.8 and full_at is not None and warned is not None
                        and warned >= full_at - 0.15 and warned >= 1.5 and warned <= (6.0 if case == "normal" else 10.0))
                if case == "normal": good &= m[0] > 0 and m[3] == 1
                if case == "pro": good &= m[0] == 0 and m[4] > 0
            print(line + ("" if good else "   <- FAIL")); return good, warned, s[7] / 1000.0
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

def arrow_side(on, off, want):
    """Where the arrow is drawn: pixels that differ (sum of |RGB diff| > 60) between the arrows-on and arrows-off
    screenshots in a box around the spot the ring puts an arrow for bearing `want` (meter.rs: ring = 0.22 x height,
    wedge 0.03 x height, up = ahead, clockwise = right), and around its mirror image. Returns (expected, mirrored)."""
    h, w = on.shape[:2]; cx, cy = w / 2.0, h / 2.0
    d = np.abs(on.astype(int) - off.astype(int)).sum(axis=2) > 60
    r = h * 0.22 + h * 0.03 * 0.5; box = int(h * 0.06)
    def count(b):
        x, y = int(cx + r * math.sin(math.radians(b))), int(cy - r * math.cos(math.radians(b)))
        return int(d[max(0, y - box):y + box, max(0, x - box):x + box].sum())
    return count(want), count(-want)

def needle(g, sus, met, rd, control=False, arr=None):
    if STOCK: print("  needle: no plugin   <- FAIL"); return False, None, 0
    tg = [t for t in g.characters() if g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60) == GUARD]
    ok = bool(tg)
    if not ok: print("  needle: guard not found   <- FAIL"); return False, None, 0
    # 47's right = facing - 90 in atan2(z, x) terms: the world is mirrored (det -1). The owner saw every arrow on the wrong
    # side in playtests 039/040 with the opposite sign (2026-12-19), so the sign is fixed here to match the plugin's SUS_SIDE.
    side = -1
    place(g, SPOT, 0.0); g.advance(1.0)                                 # let the watcher start noticing (the old step check did this)
    for deg in (0.0, 90.0, 180.0, 270.0):
        place(g, SPOT, deg); g.advance(0.6)
        h = np.array(g.hero_pos())
        top = rd(sus, 16, "I")[5]                                        # the watcher the meter shows (two can see 47)
        gp = np.array(g.char_pos(top if top else tg[0]))
        who = g.p.cstr(g.p.u32(g.p.u32(top + 0x44) + 0x34), 60) if top else GUARD
        tgt = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
        want = ((tgt - deg + 180) % 360) - 180                          # + = counter-clockwise from his facing
        want *= side                                                     # + = to his right
        got = rd(met, 8, "i")[1]; fill = rd(met, 8, "i")[2]
        err = abs(((got - want + 180) % 360) - 180)
        arrows = rd(met, 8, "i")[6]                                      # playtest 038: per-watcher direction arrows
        shot = np.array(g.shot().convert("RGB"))
        if control: OFF_SHOTS[deg] = shot; continue
        full = fill >= 1000                                              # Q47: he spotted 47 - no arrow for him
        a = rd(arr, 32, "i"); his = top and any(a[1 + 3 * i] & 0xffffffff == top for i in range(min(a[0], 8)))
        good = fill > 0 and err < 20 and (bool(top) and not his if full else arrows >= 1)
        side_txt = ", full: no arrow wanted" if full else ""
        if 30 <= abs(want) <= 150 and not full:
            if deg not in OFF_SHOTS: side_txt = ", screen side: no control shot"; good = False
            else:
                e, mi = arrow_side(shot, OFF_SHOTS[deg], want)
                sgood = e >= 15 and e >= 3 * mi; good &= sgood
                side_txt = ", arrow drawn on the %s half: %d changed px at the expected spot, %d at the mirrored one%s" % (
                    "right" if want > 0 else "left", e, mi, "" if sgood else " (WRONG SIDE or not seen)")
        print("  needle facing %3.0f: top watcher %s at %+.0f deg (his right +), needle %+d, fill %d, arrows %d%s%s" % (
            deg, who, want, got, fill, arrows, side_txt, "" if good else "   <- FAIL"))
        if deg == 90.0 and not control:
            out = os.path.join(TOOLS, "test-results", "suspicion_arrows.png"); g.shot(out); print("  screenshot: " + out)
        ok &= good
    return ok, None, 0

if __name__ == "__main__":
    if "needle" in CASES and not STOCK: run("needle_off")               # the control screenshots for the screen-side check
    res = {c: run(c) for c in CASES}
    ok = all(r[0] for r in res.values())
    if not STOCK and "normal" in res:
        n = res["normal"]
        for c, k in (("easy", 0.6), ("pro", 1.4)):
            if c not in res or not res[c][2] or not n[2]: continue
            r = res[c][2] / n[2]
            good = abs(r - k) < 0.02
            print("  %s / normal rise rate: %.3f (want %.1f)%s; warning time %.1f / %.1f s (for information: the guard's idle"
                  " animation turns him away at times, so the time to full varies run to run)" % (
                      c, r, k, "" if good else "   <- FAIL", res[c][1], n[1]))
            ok &= good
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
