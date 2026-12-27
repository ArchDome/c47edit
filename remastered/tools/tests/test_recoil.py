"""Automated headless test: first-person recoil (feature recoil, c47menu first_person.rs pitch_tick; FIXES "Gunplay":
"each shot kicks the camera up ... amount by difficulty").

C1_2, giveall, Silverballer drawn, first person (F1), looking level. Three real shots (left clicks, 1 s apart). Read
the view pitch from c47menu_fpview (as test_first_person_pitch) and c47menu_recoil (kicks applied).
  on  (Recoil=1, RecoilDeg=15, Normal): the view rises ~1.5 deg per shot (3 shots: 3.5..5.5 deg), 3 kicks counted;
  off (Recoil=0): the view stays within 0.5 deg;
  by gun (recoil.rs, as in third person): the silenced pistol 12 times and the MP5 held: each kick is its group's, the
  view really turns by the sum of the sideways kicks (within 0.35 deg) and both ways, the pistol lifts higher than the MP5.
Third person (camera.rs rc3_tick, table recoil.rs), read shot by shot from c47menu_recoil3 (the kick each shot got, and the
camera's shift now): a silenced pistol fired 12 times, an MP5 with the trigger held (12+ shots):
  - every shot kicks up; the camera rises and comes back to rest (< 0.2 cm up and sideways);
  - the sideways kicks go both ways and none is bigger than its group's reach (SIDE below), the camera's own shift too stays
    under 3 deg x the distance (CameraDistance 150: 7.9 cm);
  - the two guns differ: the pistol kicks higher per shot, the MP5 further sideways than up;
  - Recoil=0: no kick, no shift.
exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import to_row
from headless import u32, wintypes, ctypes
from test_fp_always_aim import plugin_dir

RUN_ALONE = True
MUTATE = [("feature_off", "recoil"), ("ini", "c47menu", "Menu", "RecoilDeg", "0")]   # tests/mutate.py: each must FAIL

if "--asi" in sys.argv:                                           # another build of c47menu.asi (red runs)
    import test_fp_always_aim; test_fp_always_aim.ASI = sys.argv[sys.argv.index("--asi") + 1]
# recoil.rs KICKS x RecoilDeg 1.5, Normal: (up, furthest sideways) in degrees
WANT = {"GunBeretta92Silenced": (0, 1.5, 0.375), "SubHKMP5": (2, 0.75, 0.675)}   # group, up, side
MAX_SIDE_CM = 150 * math.radians(3.0) + 0.1

def start(tag, extra, gun):
    asi = plugin_dir(tag, extra)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[asi])
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        to_row(g, gun)                        # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    except BaseException:
        g.close(); raise
    return g, asi, c

def exports(g, asi):
    from pe_util import Bin
    b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
    return lambda n: base + b.exports[n]

def run_third(tag, extra, gun, hold):
    """The kicks of 12 single shots (or of a held trigger): dict of what the camera did."""
    g, asi, c = start(tag, extra, gun)
    try:
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        r3 = exports(g, asi)("c47menu_recoil3")
        rd = lambda: struct.unpack("<6f", g.p.read(r3, 24))
        shots = lambda: g.plugin_call(asi, "c47menu_shots", ()) >> 16
        k0 = last = rd()[0]; s0 = shots(); kicks = []; rise = side = 0.0; both = [0.0, 0.0]; group = None
        def look():
            nonlocal last, rise, side, group
            v = rd()
            if v[0] != last: kicks.append((v[4], v[5])); last = v[0]; group = int(v[3])
            rise = max(rise, v[1]); side = max(side, abs(v[2])); both[0] = min(both[0], v[2]); both[1] = max(both[1], v[2])
        if hold:
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for _ in range(240):
                g.step(1); look()
                if len(kicks) >= 20: break
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
        else:
            for _ in range(12):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); look(); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
                for _ in range(12): g.step(1); look()
        for _ in range(8):                                              # the worker ticks in wall time: give it a few
            g.advance(1.5); v = rd()
            if v[1] < 0.2 and abs(v[2]) < 0.2: break
        res = dict(shots=shots() - s0, count=v[0] - k0, kicks=kicks, rise=rise, side=side, both=both, group=group,
                   rest=max(v[1], abs(v[2])))
        n = max(len(kicks), 1)
        print("%s: %s group %s, %d shot frames, %d kicks; up %.2f deg a shot, sideways %.2f..%.2f deg (%d left, %d right); camera up "
              "%.1f cm, sideways %.1f..%.1f cm, at rest %.2f cm" % (tag, gun, group, res["shots"], res["count"], sum(k[0] for k in kicks) / n,
              min([k[1] for k in kicks] or [0]), max([k[1] for k in kicks] or [0]), sum(k[1] < 0 for k in kicks),
              sum(k[1] > 0 for k in kicks), rise, both[0], both[1], res["rest"]))
        return res
    finally:
        g.close()

def run(tag, extra, gun="GunBeretta92Silenced", hold=None):
    """First person: 3 shots 1 s apart, or (hold given) 12 single shots / a held trigger, read shot by shot."""
    g, asi, c = start(tag, extra, gun)
    try:
        g.press("f1"); g.advance(2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        ex = exports(g, asi); va, rc = ex("c47menu_fpview"), ex("c47menu_recoil")
        shots = lambda: g.plugin_call(asi, "c47menu_shots", ()) >> 16
        view = lambda: struct.unpack("<16f", g.p.read(va, 64))
        pitch = lambda: math.degrees(math.asin(max(-1.0, min(1.0, view()[1]))))
        yaw = lambda: math.degrees(math.atan2(*(lambda v: (v[0], v[2]))(view())))      # (+ = to the right: checked by the test's sign)
        rd = lambda: struct.unpack("<6f", g.p.read(rc, 24))
        p0 = pitch(); y0 = yaw(); s0 = shots(); k0 = last = rd(); kicks = []; top = p0; turn = [0.0, 0.0]
        def look():
            nonlocal last, top
            v = rd()
            if v[0] != last[0]: kicks.append((v[1], v[2])); last = v
            top = max(top, pitch()); d = (yaw() - y0 + 180) % 360 - 180; turn[0] = min(turn[0], d); turn[1] = max(turn[1], d)
        if hold is None:
            for _ in range(3):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.0)
        elif hold:
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for _ in range(240):
                g.step(1); look()
                if len(kicks) >= 20: break
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
        else:
            for _ in range(12):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); look(); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
                for _ in range(12): g.step(1); look()
        g.advance(1.0); p1 = pitch(); s1 = shots(); k1 = rd(); dy = (yaw() - y0 + 180) % 360 - 180
        print("%s: %s group %.0f, pitch %.2f -> %.2f (%+.2f deg), 47's shot frames %d, kicks %d (last %.2f deg up); turned %+.2f deg (%.2f..%.2f on "
              "the way), sideways kicks add up to %+.2f, handed over %+.2f; singles %s" % (tag, gun, k1[3], p0, p1, p1 - p0, s1 - s0, k1[0] - k0[0], k1[1],
              dy, turn[0], turn[1], k1[4] - k0[4], k1[5] - k0[5], ["%.2f" % k[1] for k in kicks]))
        g.shot(os.path.join(TOOLS, "test-results", "recoil_%s.png" % tag))
        return dict(up=p1 - p0, shots=s1 - s0, count=k1[0] - k0[0], kicks=kicks, turn=dy, side=k1[4] - k0[4], group=int(k1[3]))
    finally:
        g.close()

def main():
    a, b = run("recoil_on", [("Recoil", "1"), ("RecoilDeg", "15")]), run("recoil_off", [("Recoil", "0")])
    d_on, s_on, k_on, d_off, k_off = a["up"], a["shots"], a["count"], b["up"], b["count"]
    on = [("Recoil", "1"), ("RecoilDeg", "15")]
    tp = {gun: run_third("recoil_tp_" + gun, on, gun, hold) for gun, hold in (("GunBeretta92Silenced", False), ("SubHKMP5", True))}
    fp = {gun: run("recoil_fp_" + gun, on, gun, hold) for gun, hold in (("GunBeretta92Silenced", False), ("SubHKMP5", True))}
    none = run_third("recoil_tp_off", [("Recoil", "0")], "GunBeretta92Silenced", False)
    checks = {}
    for gun, t in tp.items():
        grp, up, side = WANT[gun]; ks = t["kicks"]
        checks[gun + ": 10+ kicks of its group"] = len(ks) >= 10 and t["group"] == grp
        checks[gun + ": up every shot"] = bool(ks) and all(abs(k[0] - up) < 0.01 for k in ks) and t["rise"] > 1.0
        checks[gun + ": sideways both ways"] = min([k[1] for k in ks] or [0]) < -0.1 and max([k[1] for k in ks] or [0]) > 0.1 \
            and t["both"][0] < -0.2 and t["both"][1] > 0.2
        checks[gun + ": sideways under the limit"] = bool(ks) and all(abs(k[1]) <= side + 0.001 for k in ks) and t["side"] <= MAX_SIDE_CM
        checks[gun + ": settles"] = t["rest"] < 0.2
    for gun, t in fp.items():
        grp, up, side = WANT[gun]; ks = t["kicks"]
        checks["fp " + gun + ": 10+ kicks of its group"] = len(ks) >= 10 and t["group"] == grp and all(abs(k[0] - up) < 0.01 for k in ks)
        checks["fp " + gun + ": sideways both ways, under the limit"] = min([k[1] for k in ks] or [0]) < -0.1 and max([k[1] for k in ks] or [0]) > 0.1 \
            and all(abs(k[1]) <= side + 0.001 for k in ks)
        checks["fp " + gun + ": the view turned by their sum"] = abs(t["side"]) > 0.05 and abs(t["turn"] - t["side"]) < 0.35
    checks["fp off: nothing sideways"] = b["side"] == 0 and abs(b["turn"]) < 0.05
    a, b = (tp[k]["kicks"] for k in ("GunBeretta92Silenced", "SubHKMP5"))
    checks["the pistol kicks higher than the MP5"] = bool(a) and bool(b) and a[0][0] > 1.5 * b[0][0]
    checks["Recoil=0, third person: nothing"] = none["shots"] >= 3 and none["count"] == 0 and none["rise"] == 0 and none["side"] == 0
    checks |= {"shots fired (on run)": s_on >= 3, "view rose 3.5..5.5 deg": 3.5 <= d_on <= 5.5, "3 kicks": k_on == s_on,
              "off: view still": abs(d_off) < 0.5 and k_off == 0}
    for k, v in checks.items(): print("%-62s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
