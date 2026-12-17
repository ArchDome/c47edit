"""Probe (A2, a2-gfxres): test_graphics_resolution part A only - after the Ok click that applies 1280x720, how does
the game process end? Prints alive / exit code / every debug event the crash catcher saw (C47_CRASHLOG=1 needed)."""
import os, sys, time, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import gfx_common as G

k32 = ctypes.WinDLL("kernel32")

def main():
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[G.GFX])
    try:
        G.boot(g); obj = G.open_graphics(g)
        print("screen opened", bool(obj))
        if not obj: return
        print("picked", G.drag_resolution(g, obj, (1280, 720)))
        ox, oy = G.offset(False)
        try:
            g.menu_click(G.OK[0] + ox, G.OK[1] + oy)
            print("click returned; alive", g.alive())
        except Exception as ex:
            print("click raised:", ex)
        for _ in range(10):
            if not g.alive(): break
            time.sleep(0.5)
        code = wintypes.DWORD(); k32.GetExitCodeProcess(g.hproc, ctypes.byref(code))
        print("alive", g.alive(), "exit code %#x" % code.value)
        ev = getattr(g, "_crash", None)
        print("debug events:", None if ev is None else len(ev))
        for e in (ev or [])[-12:]:
            if isinstance(e, dict):
                print("  ", {k: (hex(v) if isinstance(v, int) else v) for k, v in e.items() if k in ("code", "addr", "first_chance", "exit", "error")})
        mods = sorted((b, n) for n, b in (getattr(g, "_modmap", None) or {}).items())
        for e in (ev or []):
            if isinstance(e, dict) and "addr" in e and not e.get("first_chance", True):
                a = e["addr"]; best = max(((b, n) for b, n in mods if b <= a), default=None)
                print("  second-chance at", best[1] if best else "?", hex(a - best[0]) if best else hex(a))
    finally:
        g.close()

if __name__ == "__main__":
    main()
