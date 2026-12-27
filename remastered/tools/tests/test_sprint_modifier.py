"""Automated headless test: the run key is a modifier (c47turn Sprint section, c47turn.ini [Move] SprintModifier=1).

Each key combo runs in a fresh C1_4 game (lockstep, c47turn + c47menu loaded like the ASI loader would) so walls met
by an earlier combo can't spoil a later one. Measured: 47's direction relative to his facing and his speed over 12
frames after a 12-frame start (the run-strafe ~3.5 m to his left meets something in C1_4, so keep it short).
  run alone           -> stands (stock: runs forward 573 cm/s)
  run + forward       -> runs forward (stock: walks, 152 cm/s - the walk bit wins in the picker)
  run + left / right  -> runs straight sideways (stock: diagonally, 44 deg, the picker adds "forward")
  run + forward+left  -> runs diagonally (as stock)
  run + back          -> the game's own run backward (its back-pedal animation; no faster backward run exists)
Dragging (the real fibre-wire kill + test-only drag of garrote_setup.py): left alone keeps the body in hand; run + left lets
go of it (playtest 007: "holding sprint breaks out of dragging a body"; c47turn [Move] SprintBreaksDrag, 10 frames of
run) and the body stays put instead of sliding along (stock: 47 at 560 cm/s, the body sliding along at 267 cm/s).
--stock: without c47turn (expected FAIL).   exit 0 = pass
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

NO_CRASHLOG = True      # run_all's crash catcher (a debugger on the game) changes the start frames: the run-strafe then hits a wall
PL = os.path.join(C47, "mod", "assets", "plugins")
STOCK = "--stock" in sys.argv
# tests/mutate.py: c47turn lib.rs:1590 SprintModifier=0 (run alone runs, stock input) and lib.rs:1613 SprintBreaksDrag=0 (drag part)
MUTATE = [("ini", "c47turn", "Move", "SprintModifier", "0"), ("ini", "c47turn", "Move", "SprintBreaksDrag", "0")]
PLUGINS = [os.path.join(PL, "c47menu.asi")] if STOCK else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]

def wrap(a): return (a + 180) % 360 - 180

def move(g, keys, start=12, frames=12):
    """Hold keys; returns (speed cm/s, direction deg from 47's facing, state word) over `frames` after `start`."""
    h0 = g.hero_yaw() + 180
    for k in keys: g.key_down(k); g.step(1)
    g.step(start - len(keys)); p0 = np.array(g.hero_pos())
    g.step(frames); p1 = np.array(g.hero_pos())
    st = struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0]
    for k in keys: g.key_up(k)
    g.step(15)
    d = (p1 - p0)[[0, 2]]; sp = float(np.linalg.norm(d)) * 30 / frames
    return sp, (wrap(math.degrees(math.atan2(d[1], d[0])) - h0) if sp > 20 else float("nan")), st

def combo(keys):
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=PLUGINS)
    try:
        g.advance(2); return move(g, keys)
    finally: g.close()

def drag(keys):
    import garrote_setup as T, shutil, re
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        shutil.copy2(src, p); T.place_behind(p, 60.0, True); T.add_check(p)
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_real", 60.0, True, False, T.CHECK),
        depends=[src, os.path.abspath(T.__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True, plugins=PLUGINS)
        try:
            u32 = headless.u32; lines = []
            g.capture_log(); g.advance(1.0)
            T.to_wire(g)
            r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            centre = ((r.bottom // 2) << 16) | (r.right // 2)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            g.advance(0.8)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre)                  # strangle: hold fire 4 s, release
            for _ in range(8): g.advance(0.5); lines += g.take_log()
            u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            for _ in range(16):
                g.advance(0.5); lines += g.take_log()
                if any("RRDRAGGING" in l for l in lines): break
            g.advance(1.2); lines += g.take_log()
            refs = [int(m.group(1)) for m in (re.search(r"RRDRAG (\d+)", l) for l in lines) if m]
            if not refs or not any("RRDRAGGING 1" in l for l in lines): return None
            body = g.obj(refs[0]); b0 = np.array(g.char_pos(body))
            for k in keys: g.key_down(k); g.step(1)
            g.step(9); p0 = np.array(g.hero_pos()); b0 = np.array(g.char_pos(body))
            g.step(30); p1 = np.array(g.hero_pos()); b1 = np.array(g.char_pos(body))
            for k in keys: g.key_up(k)
            g.step(10)
            still = struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0] & 0x200000 != 0
            return float(np.linalg.norm((p1 - p0)[[0, 2]])), float(np.linalg.norm((b1 - b0)[[0, 2]])), still
        finally: g.close()
    finally:
        if os.path.exists(path): os.remove(path)

def main():
    want = {                                  # keys: (min speed, max speed, direction, tolerance)
        "run":              (0, 30, None, None),
        "forward+run":      (400, 1e9, 0, 15),
        "left+run":         (400, 1e9, 90, 15),
        "right+run":        (400, 1e9, -90, 15),
        "forward+left+run": (400, 1e9, 45, 20),
        "back+run":         (100, 1e9, 180, 25),
    }
    ok = True; wrong = []
    for name, (lo, hi, ang, tol) in want.items():
        sp, d, st = combo(name.split("+"))
        good = lo <= sp <= hi and (ang is None or abs(wrap(d - ang)) <= tol)
        ok &= good
        if not good: wrong.append("%s %.0f cm/s %+.0f deg" % (name, sp, d))
        print("%-17s %4.0f cm/s at %+6.1f deg from facing (state %08x)  want %s%s  %s" % (
            name, sp, d, st, "%d..%s cm/s" % (lo, "" if hi > 1e8 else int(hi)), "" if ang is None else " at %+d+-%d" % (ang, tol),
            "ok" if good else "WRONG"))
    dl = drag(["left"]); dr = drag(["left", "run"])
    if dl is None or dr is None:
        print("drag set-up failed (no strangle / drag)"); ok = False; wrong.append("drag set-up")
    else:
        print("dragging, 30 frames: left 47 %.0f cm body %.0f cm, still dragging %s; left+run 47 %.0f cm body %.0f cm, still dragging %s"
              % (dl[0], dl[1], dl[2], dr[0], dr[1], dr[2]))
        if not dl[2]: ok = False; wrong.append("drag alone let go of the body")
        if dr[2] or dr[1] > 60: ok = False; wrong.append("drag+run: still dragging %s, body slid %.0f cm" % (dr[2], dr[1]))
    print("PASS" if ok else "FAIL: " + ", ".join(wrong))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
