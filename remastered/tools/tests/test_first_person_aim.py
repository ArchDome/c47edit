"""Automated headless test: first-person up/down look aims the shots (feature first_person, c47menu, key V).

C1_2, Silverballer drawn, first person (V twice). The bullets are projectiles whose per-frame raycast
(scene vfunc 0x3c0, called from HitmanDlc 0xfdd7123) carries their direction; traced with a breakpoint while
firing: level view -> |elevation| < 6 deg, mouse up -> > +10 deg, mouse down -> < -10 deg. Shots follow the view.
`--stock`: without the plugin (expected to FAIL: no first person, no pitch).
"""
import os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
from test_quick_items import to_row
os.environ["C47_CRASHLOG"] = "0"     # this test attaches its own debugger (watch.trace_calls): one per process
from headless import u32, wintypes, ctypes
import numpy as np

MUTATE = [("no_plugin", "c47menu"), ("feature_off", "first_person")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True      # mouse pitch timing: under other agents' game load the look-down move gets lost
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0)
        shot_ret = g.p.modules()["hitmandlc.dlc"] + (0xfdd7123 - 0xfcc0000)
        def elevation():
            res = []
            t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=3, secs=2.0, deref=(0, 24))))
            t.start(); time.sleep(0.6)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for _ in range(12): g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            t.join()
            dirs = [np.array(struct.unpack("<6f", ray)[3:]) for ret, a, e, ray in res if ret == shot_ret]
            if not dirs: return None
            d = dirs[0]; return float(np.degrees(np.arctan2(d[1], np.hypot(d[0], d[2]))))
        # the camera must really be first person (the stock orbit camera also tilts shots with vertical mouse)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        cpos = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
        gap = float(np.linalg.norm((cpos - h)[[0, 2]]))
        def look(dy):
            # another game window starting up can leave ours "inactive" (it then ignores the mouse): activate first
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
            g.turn(0, dy); g.step(10)
        level = elevation()
        look(-300); up = elevation()
        look(600); down = elevation()
        print("camera %.0f cm from 47; bullet elevation: level %s, up %s, down %s" % ((gap,) + tuple(
            ("%+.1f" % v) if v is not None else "-" for v in (level, up, down))))
        ok = gap < 40 and (None not in (level, up, down)) and abs(level) < 6 and up > 10 and down < -10
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
