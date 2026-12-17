"""Automated headless test: first-person recoil (feature recoil, c47menu first_person.rs pitch_tick; FIXES "Gunplay":
"each shot kicks the camera up ... amount by difficulty").

C1_2, giveall, Silverballer drawn, first person (F1), looking level. Three real shots (left clicks, 1 s apart). Read
the view pitch from c47menu_fpview (as test_first_person_pitch) and c47menu_recoil (kicks applied).
  on  (Recoil=1, RecoilDeg=15, Normal): the view rises ~1.5 deg per shot (3 shots: 3.5..5.5 deg), 3 kicks counted;
  off (Recoil=0): the view stays within 0.5 deg.
exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from headless import u32, wintypes, ctypes
from test_fp_always_aim import plugin_dir

RUN_ALONE = True

def run(tag, extra, third=False):
    asi = plugin_dir(tag, extra)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[asi])
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        c = (cy << 16) | cx
        for _ in range(3): g.press("pagedown"); g.step(3)               # giveall list: Silverballer
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        if not third: g.press("f1"); g.advance(2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        from pe_util import Bin
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        va = base + b.exports["c47menu_fpview"]; rc = base + b.exports["c47menu_recoil"]
        shots = lambda: g.plugin_call(asi, "c47menu_shots", ()) >> 16
        pitch = lambda: math.degrees(math.asin(max(-1.0, min(1.0, struct.unpack("<16f", g.p.read(va, 64))[1]))))
        r3 = base + b.exports["c47menu_recoil3"]
        if third:                                                       # third person: the camera rises per shot, then settles
            k0 = struct.unpack("<2f", g.p.read(r3, 8)); peak = 0.0
            for _ in range(3):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(8)
                peak = max(peak, struct.unpack("<2f", g.p.read(r3, 8))[1])
            for _ in range(8):                                          # the worker ticks in wall time: give it a few
                g.advance(1.5); k1 = struct.unpack("<2f", g.p.read(r3, 8))
                if k1[1] < 0.2: break
            print("%s: third-person kicks %d, peak camera rise %.2f cm, after 1.5 s %.2f cm" % (tag, k1[0] - k0[0], peak, k1[1]))
            return k1[0] - k0[0], peak, k1[1]
        p0 = pitch(); s0 = shots(); k0 = struct.unpack("<2f", g.p.read(rc, 8))
        for _ in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.0)
        p1 = pitch(); s1 = shots(); k1 = struct.unpack("<2f", g.p.read(rc, 8))
        print("%s: pitch %.2f -> %.2f (%+.2f deg), 47's shot frames %d, kicks %d (last %.2f deg)" % (
            tag, p0, p1, p1 - p0, s1 - s0, k1[0] - k0[0], k1[1]))
        g.shot(os.path.join(TOOLS, "test-results", "recoil_%s.png" % tag))
        return p1 - p0, s1 - s0, k1[0] - k0[0]
    finally:
        g.close()

def main():
    d_on, s_on, k_on = run("recoil_on", [("Recoil", "1"), ("RecoilDeg", "15")])
    d_off, s_off, k_off = run("recoil_off", [("Recoil", "0")])
    k3, peak3, rest3 = run("recoil_tp", [("Recoil", "1"), ("RecoilDeg", "15")], third=True)
    checks = {"third person: 3 kicks, camera rises, settles": k3 >= 3 and peak3 > 1.0 and rest3 < 0.2,
              "shots fired (on run)": s_on >= 3, "view rose 3.5..5.5 deg": 3.5 <= d_on <= 5.5, "3 kicks": k_on == s_on,
              "off: view still": abs(d_off) < 0.5 and k_off == 0}
    for k, v in checks.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
