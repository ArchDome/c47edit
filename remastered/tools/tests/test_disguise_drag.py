"""Automated headless test: taking the clothes of a body 47 is DRAGGING plays the whole change (playtest 003: "while
dragging a body, taking its clothes is instant").

Measured 2026-11-30 (scratch/mv_drag_clothes.py): with a body in hand the action key starts Change_Clothes as usual
(suit swap at clip frame 60, ~65 game frames later) but 47 keeps dragging (state bit 0x200000) the whole time - the
drag pose covers the clothes animation, so in game the suit just changes. Now c47turn's start stub lets go of the
body first (hero vfunc 0x934(0) = the engine's drag toggle, MSG_DRAGEND) and DisguiseFull holds 47 for the whole clip.

Set-up: the real fibre-wire kill of garrote_setup.py (its test-only drag set-up), 47 dragging the victim. Action key,
forward held from then on. Pass = within 10 frames 47 no longer drags, the plugin reports one body let go and the suit
swap not before frame 50, 47 moves < 20 cm in the first 4 s (DisguiseHold=50: a move ends the 9.5 s clip from its half on, c3bc873)
and walks off afterwards (> 100 cm at 13 s).
`--stock`: without c47turn (expected FAIL: he keeps dragging and walks off with the body).  exit 0 = pass"""
import os, re, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, garrote_setup as T
RUN_ALONE = "timing"  # timing-sensitive under the full suite's load (2026-11-30): runs after the parallel batch
os.environ["C47_CRASHLOG"] = "0"   # with the crash-catching debugger attached c47turn's counters stay 0 (2026-11-30, cause open: HEADLESS.md)
from pe_util import Bin

STOCK = "--stock" in sys.argv
# DisguiseFull=0: no let-go of the body at the start of a change (c47turn cl_start); STOCK: no c47turn at all
MUTATE = [("ini", "c47turn", "Move", "DisguiseFull", "0"), ("const", "STOCK", True)]
TURN = os.path.join(C47, "mod", "assets", "plugins", "c47turn.asi")

def main():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        shutil.copy2(src, p); T.place_behind(p, 60.0, True); T.add_check(p)
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_real", 60.0, True, False, T.CHECK),
        depends=[src, os.path.abspath(T.__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    b = Bin(TURN); exp = b.exports["c47turn_disguise"] - b.base
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True,
                      plugins=[] if STOCK else [TURN])
    ok = False
    try:
        u32 = headless.u32; lines = []
        g.capture_log(); g.advance(1.0)
        T.to_wire(g)
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        g.advance(0.8)
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre)                       # strangle: hold fire 4 s, release
        for _ in range(8): g.advance(0.5); lines += g.take_log()
        u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        for _ in range(16):
            g.advance(0.5); lines += g.take_log()
            if any("RRDRAGGING" in l for l in lines): break
        g.advance(1.2); lines += g.take_log()
        h = g.hero(); st = lambda: g.p.u32(h + 0x3034)
        counters = lambda: struct.unpack("<6I", g.p.read(g.p.modules()["c47turn.asi"] + exp, 24)) if not STOCK else (0,) * 6
        dragging0 = st() & 0x200000 != 0
        print("set-up: strangle + drag %s, dragging %s" % (any("RRDRAGGING 1" in l for l in lines), dragging0))
        start = np.array(g.hero_pos()); dist = lambda: float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        # under the full suite's load one 5-frame press was sometimes not taken (changes 0) - press again (up to 3
        # times) until the plugin counts the clothes change; a real failure never counts one
        for attempt in range(3):
            g.key_down("action"); g.step(8); g.key_up("action"); g.step(2)
            if STOCK or counters()[0] >= 1: break
        g.key_down("forward"); g.step(5)
        dragging10 = st() & 0x200000 != 0
        swap_frame = None
        for f in range(10, 120):
            g.step(1)
            if swap_frame is None and counters()[1] >= 1: swap_frame = f
        mid = dist()                                    # ~4 s: before the clip's half (c47turn DisguiseHold=50, c3bc873)
        g.advance(9.0); late = dist()
        g.key_up("forward"); g.step(2)
        c = counters()
        print("after the action key: dragging at frame 10 %s; plugin: changes %d, swaps %d (first at frame %s), bodies let go %d,"
              " clip %.2f s; forward held: %.0f cm at 4 s, %.0f cm at 13 s" % (dragging10, c[0], c[1], swap_frame, c[3],
              c[5] / 1000.0, mid, late))
        ok = (dragging0 and not dragging10 and c[0] == 1 and c[3] == 1 and swap_frame is not None and swap_frame >= 50
              and mid < 20 and late > 100)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
