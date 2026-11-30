"""Probe (2026-11-29, playtest bug "a body can be dragged by sideways sprint running"): real fibre-wire kill in C1_4
(the garrote_real set-up), then while dragging: speed / direction of each key combo with and without the run key,
and 47's movement state word (+0x3034) and +0x77a."""
import math, os, struct, sys, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, shutil
import test_garrote_real as T

PL = os.path.join(C47, "mod", "assets", "plugins")

def start_drag(plugins):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        shutil.copy2(src, p); T.place_behind(p, 60.0, True); T.add_check(p)
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_real", 60.0, True, False, T.CHECK),
        depends=[src, os.path.abspath(T.__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True, plugins=plugins)
    u32 = headless.u32; lines = []
    g.capture_log(); g.advance(1.0)
    for k in range(T.WIRE_INDEX): g.press("pagedown"); g.step(3)
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    centre = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
    g.advance(0.8)
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre)
    for _ in range(8): g.advance(0.5); lines += g.take_log()
    u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
    for _ in range(16):
        g.advance(0.5); lines += g.take_log()
        if any("RRDRAGGING" in l for l in lines): break
    g.advance(1.2); lines += g.take_log()
    refs = [int(m.group(1)) for m in (re.search(r"RRDRAG (\d+)", l) for l in lines) if m]
    body = g.obj(refs[0]) if refs else 0
    return g, body, path, any("RRDRAGGING 1" in l for l in lines)

def measure(g, body, keys, frames=30):
    h = g.hero()
    for k in keys: g.key_down(k); g.step(1)
    g.step(8)
    st = struct.unpack("<I", g.p.read(h + 0x3034, 4))[0]; f77a = g.p.read(h + 0x77a, 1)[0]
    p0 = np.array(g.hero_pos()); b0 = np.array(g.char_pos(body)) if body else p0; y0 = g.hero_yaw() + 180
    g.step(frames)
    p1 = np.array(g.hero_pos()); b1 = np.array(g.char_pos(body)) if body else p1
    for k in keys: g.key_up(k)
    g.step(20)
    d = (p1 - p0)[[0, 2]]; sp = np.linalg.norm(d) * 30 / frames
    ang = (math.degrees(math.atan2(d[1], d[0])) - y0 + 180) % 360 - 180 if sp > 5 else float("nan")
    return sp, ang, float(np.linalg.norm((b1 - b0)[[0, 2]]) * 30 / frames), st, f77a

def one(keys, plugins):
    g, body, path, dragging = start_drag(plugins)
    try:
        sp, ang, bsp, st, f = measure(g, body, keys)
        st2 = struct.unpack("<I", g.p.read(g.hero() + 0x3034, 4))[0]
        return "%-14s dragging %d: 47 %4.0f cm/s at %+6.1f deg, body %4.0f cm/s, state %08x (after %08x)" % ("+".join(keys), dragging, sp, ang, bsp, st, st2)
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)

def main():
    from concurrent.futures import ThreadPoolExecutor
    plugins = [] if "--stock" in sys.argv else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
    combos = [a.split("+") for a in sys.argv[1:] if not a.startswith("--")] or [["left", "run"], ["right", "run"], ["forward", "run"], ["back", "run"], ["run"], ["left"]]
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(lambda k: one(k, plugins), combos): print(r)

if __name__ == "__main__":
    main()
