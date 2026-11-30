"""Probe: Options > Graphics, tick Direct3D, click Ok WITHOUT waiting on frames; then list the game's windows and
renderer modules for 15 s (does c47gfx's "Restart now?" box appear, or does the game hang elsewhere?).
"""
import ctypes, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import gfx_common as G
from test_graphics_restart import D3D_BOX, find_box
u32 = ctypes.windll.user32

os.environ["C47GFX_RELAUNCH_DRY"] = "1"
out = os.path.join(TOOLS, "test-results", "graphics_restart"); os.makedirs(out, exist_ok=True)
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[G.GFX])
try:
    G.boot(g)
    obj = G.open_graphics(g); print("screen", bool(obj))
    p = os.path.join(out, "probe_screen.png")
    G.click_until(g, D3D_BOX, lambda: (g.shot(p), G.red_at(p, *D3D_BOX))[1], wait=0.5)
    print("d3d ticked", G.red_at(p, *D3D_BOX))
    g.menu_point(*G.OK); g.step(6)
    r = ctypes.wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    # let frames run freely (lockstep would block on a modal box)
    g.lockstep(False)
    for i in range(15):
        time.sleep(1)
        mods = [m for m in g.p.modules() if m.startswith("render")]
        print(i, "alive", g.alive(), "windows", headless.windows_of(g.pid, g.desk), "renderers", mods, "box", find_box(g))
        b = find_box(g)
        if b: u32.PostMessageW(b[0], 0x0111, 7, 0); print("answered No"); break
    time.sleep(2)
    print("after: alive", g.alive(), "restart export", hex(g.plugin_call(G.GFX, "c47gfx_restart")) if g.alive() else "-")
finally:
    g.close()
