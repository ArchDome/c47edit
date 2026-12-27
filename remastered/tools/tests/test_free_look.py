"""Automated headless test: the mouse always moves the camera (playtest 004, the three "Camera" items).

C1_2, lockstep, c47menu + c47turn (no ini = defaults: FirstPerson, KeepMouseControl, [Camera] FreeLook=1).
The view is c47menu's exported c47menu_fpview (the matrix the camera set call gets, row 0 = forward), read from memory.
  1. first person, LONG: V twice, then 12 s. The follow camera eases its distance by x 0.909 per camera frame towards
     the first-person target; with the old target 0.0 it shrank until the look direction degenerated and the view froze
     (yaw +90 - the owner's "mouse can't look left / right, walking direction off": ~2 s after V at his 165 fps, here
     at 30 fps lockstep only ~45 s in, see --fp0). Pass: +1000 px across turns the view > 30 deg and 47 alike (< 3 deg
     apart) and, at the end of the run, walking 2 s goes < 3 deg off the view.
  2. bullet time (SlowMotion: sysinterface +0x398d = 0.1, what the key writes), still first person: deg per px across
     and up / down both within 15 % of the normal-speed rates (owner: left / right was much slower than up / down).
  3. (run first) classic view, 47's input switched off as the engine does during actions (player vfunc 0x6a8 / 0x6ac keep a counter
     at hero+0x8a6 and clear / set byte hero+0x8a1, which his input handler checks; the test sets the byte): +600 px
     turns the camera round him > 10 deg while he stays (< 1 deg); input on again -> within 1.5 s he has turned to
     face the camera's way (< 3 deg, the camera behind him again).
`--old`: c47turn.ini [Camera] FreeLook=0 (measures the stock behaviour of 2 and 3 - expected FAIL).
`--fp0`: first person with the old follow distance 0.0 (item 1 expected to FAIL: the view freezes).
`--stock`: without the plugins (expected FAIL: no first person).   exit 0 = pass
"""
import math, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

MUTATE = [("ini", "c47turn", "Camera", "FreeLook", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def wrap(a): return (a + 180) % 360 - 180

def plugins(old):     # HeadFollow=0: since 12/09 the standing body waits until the camera is 60 deg round (test_head_follow)
    d = os.path.join(headless.RUNS, "freelook_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("[Camera]\nHeadFollow=0\n" + ("FreeLook=0\n" if old else ""))
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def main():
    stock = "--stock" in sys.argv; old = "--old" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else plugins(old))
    ok = False
    res = {}
    try:
        g.advance(2)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        def mouse(dx, dy, frames):
            for _ in range(frames):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(1)
            g.step(5)
        hero = g.hero(); si = g.sysinterface()
        if not stock:
            asi = g.plugins[-1]
            b = Bin(asi); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
            view = lambda: struct.unpack("<16f", g.p.read(va, 64))
            vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(view())
            vpitch = lambda: (lambda v: math.degrees(math.asin(max(-1.0, min(1.0, v[1])))))(view())
            # (order: the 3 m walk of 1. starts a C1_2 script event that switches 47's input off and stops the camera
            # update a few seconds later (hero+0x8a6 = 1, state bit 0x200) - so the walk comes last)
            # 3. classic view, 47's input off as during an action
            g.p.write(hero + 0x8a1, bytes([0])); g.step(3)
            inp = g.p.read(hero + 0x8a1, 1)[0]
            c0, h0 = vyaw(), g.hero_yaw(); mouse(40, 0, 15)
            res["busy"] = (wrap(vyaw() - c0), wrap(g.hero_yaw() - h0), inp)
            g.p.write(hero + 0x8a1, bytes([1])); g.advance(1.5)
            res["after"] = (wrap(vyaw() - c0), wrap(g.hero_yaw() - h0))
            # 1. first person, long
            g.press("f1")
            if "--fp0" in sys.argv:                     # the old first-person distance 0.0 (c47menu FP_SITES)
                dlc = g.p.modules()["hitmandlc.dlc"]
                for site in (0x0fce7152, 0x0fce715b): g.patch_memory(dlc + site - 0x0fcc0000, bytes(4))
            g.advance(12.0)
            v0, h0 = vyaw(), g.hero_yaw(); mouse(40, 0, 25)
            res["fp"] = (wrap(vyaw() - v0), wrap(g.hero_yaw() - h0))
            # 2. bullet time, still first person: rates per px vs normal speed
            def rates():
                y0 = vyaw(); mouse(40, 0, 25); ry = abs(wrap(vyaw() - y0)) / 1000
                q0 = vpitch(); mouse(0, 10, 20); rp = abs(vpitch() - q0) / 200
                mouse(0, -10, 20)
                return ry, rp
            res["normal"] = rates()
            g.p.write(si + 0x398d, struct.pack("<f", 0.1)); g.step(2)
            res["slow"] = rates()
            g.p.write(si + 0x398d, struct.pack("<f", 1.0)); g.step(2)
            # 1b. walking in first person goes where the view looks
            p0 = g.hero_pos(); g.key_down("forward"); g.advance(2.0); g.key_up("forward"); g.step(5); p1 = g.hero_pos()
            walk = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0]))
            res["walk"] = (math.hypot(p1[0] - p0[0], p1[2] - p0[2]), wrap(walk - vyaw()))
    finally:
        g.close()
    if stock:
        print("stock: no first person"); print("FAIL"); sys.exit(1)
    fp, walk, nr, sl, busy, after = res["fp"], res["walk"], res["normal"], res["slow"], res["busy"], res["after"]
    print("1. first person after 12 s: +1000 px -> view %+.1f deg, 47 %+.1f deg; walked %.0f cm, %+.1f deg off the view"
          % (fp[0], fp[1], walk[0], walk[1]))
    print("2. deg/px across / up-down: normal %.4f / %.4f, bullet time %.4f / %.4f" % (nr[0], nr[1], sl[0], sl[1]))
    print("3. classic, 47's input off (hero+0x8a1 = %d): +600 px -> camera %+.1f deg, 47 %+.1f deg; input on, 1.5 s later:"
          " camera %+.1f, 47 %+.1f (off by %.1f)" % (busy[2], busy[0], busy[1], after[0], after[1], wrap(after[0] - after[1])))
    ok1 = abs(fp[0]) > 30 and abs(fp[0] - fp[1]) < 3 and walk[0] > 100 and abs(walk[1]) < 3
    ok2 = nr[0] > 0 and nr[1] > 0 and abs(sl[0] / nr[0] - 1) < 0.15 and abs(sl[1] / nr[1] - 1) < 0.15
    ok3 = busy[2] == 0 and abs(busy[0]) > 10 and abs(busy[1]) < 1 and abs(wrap(after[0] - after[1])) < 3
    print("item 1 %s, item 2 %s, item 3 %s" % tuple("ok" if x else "FAIL" for x in (ok1, ok2, ok3)))
    ok = ok1 and ok2 and ok3
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
