"""Test: PickupHeadFollow (c47turn.ini [Camera], default off; owner's "head follow on pickup"): while 47 reaches down for an
item his head keeps looking where the camera looks.  C1_2, classic third person, 47 next to a world item, the pickup message
(MSG_PICKUPITEM, as test_fp_third_person).  During the pickup (c47menu_cam[14] = 1, ThirdPersonPickupMs) the mouse turns the
camera ~30 deg: the head turn (c47turn_head[1], deg) must follow it (> 10 deg) and be back under 3 deg a few seconds after
the pickup.  Before the pickup, with the mouse turned, the head must stay put (< 3 deg: HeadFollow itself is off; the
ini pins HeadFollow=0 because it defaults to 1 since playtest 023 - HeadFollow=1 is covered by test_head_follow*).
`--stock`: PickupHeadFollow=0 (expected FAIL).   exit 0 = pass
"""
import os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import numpy as np
from pe_util import Bin

RUN_ALONE = True
MUTATE = [("ini", "c47turn", "Camera", "PickupHeadFollow", "0")]    # c47turn lib.rs:1626; --stock is red by construction (`and not stock`)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def plugins(on):
    d = os.path.join(headless.RUNS, "pickhead_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), d)
    # HeadFollow pinned off (its default is 1 since playtest 023): this tests the pickup follow on its own
    open(os.path.join(d, "c47turn.ini"), "w").write("[Camera]\nHeadFollow=0\nPickupHeadFollow=%d\n" % on)
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins(0 if stock else 1))
    ok = False
    try:
        import test_checkpoint as tc
        from world_items_probe import wrappers
        from item_msg_probe import send
        g.advance(2); g.press("esc"); g.advance(1)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        mb = Bin(g.plugins[-1]); mbase = g.p.modules()["c47menu.asi"] - mb.base
        tb = Bin(g.plugins[0]); tbase = g.p.modules()["c47turn.asi"] - tb.base
        cam = lambda: struct.unpack("<15I", g.p.read(mbase + mb.exports["c47menu_cam"], 60))
        head = lambda: struct.unpack("<f", g.p.read(tbase + tb.exports["c47turn_head"] + 4, 4))[0]
        def mouse(dx, frames):
            for _ in range(frames):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(1)
        h = g.hero(); tgt = [w for w in wrappers(g) if w[3] != "ROOT"][0]
        tc.move(g, h, np.array(tgt[4], dtype=float) + np.array([0.0, 5.0, 60.0])); g.advance(1.0)
        mouse(40, 6); g.advance(0.3); mouse(-40, 6); g.advance(1.0)
        before = abs(head())
        send(g, "MSG_PICKUPITEM", tgt[8])
        g.step(20)
        pq = struct.unpack('<8I', g.p.read(mbase + mb.exports['c47menu_pq'], 32)); print('pq', pq, 'cam14', cam()[14], 'hero', hex(h))
        peak, flag = 0.0, 0
        for _ in range(10):                                    # the camera turns while the pickup runs
            mouse(40, 2); flag = max(flag, cam()[14]); peak = max(peak, abs(head()))
        mouse(40, 4); g.step(2); peak = max(peak, abs(head()))
        g.advance(4.0)
        after = abs(head())
        print("head turn before the pickup %.1f deg; pickup flag seen %d; peak during it %.1f deg; 4 s after %.1f deg" % (before, flag, peak, after))
        ok = before < 3 and flag == 1 and peak > 10 and after < 3 and not stock
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
