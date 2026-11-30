"""Scratch: main menu -> Options -> Graphics, drag the Resolution knob to x, Ok; print what the engine/ini/window do.
python exp_res.py [--wide] [--hud] [--x 130] [--gfx path.asi]
--wide: widescreen fix (h1w + h47.ini 1280x720, private copy) + res 1280x720 ini line like the owner had 640x480?
"""
import os, sys, ctypes, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys
u32 = ctypes.windll.user32
PLUG = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
def arg(n, d):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
wide = "--wide" in sys.argv
plugins = test_menu_keys.wide_plugins() if wide else []
if "--hud" in sys.argv: plugins.append(os.path.join(PLUG, "c47hud.asi"))
if "--gfx" in sys.argv: plugins.append(arg("--gfx", ""))
plugins.append(os.path.join(PLUG, "c47menu.asi"))
res = arg("--res", "1280x720" if wide else "640x480")
x = int(arg("--x", "130")); x0 = int(arg("--from", "31"))
OX, OY = (320, 120) if wide else (0, 0)
OUT = os.path.join(TOOLS, "test-results", "gfx_exp"); os.makedirs(OUT, exist_ok=True)
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=plugins, res=res)
def find_win():
    found = []
    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def f(h, l):
        pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        buf = ctypes.create_unicode_buffer(64); u32.GetClassNameW(h, buf, 64)
        if pid.value == g.pid and buf.value.startswith("ZSystemClass"): found.append(h)
        return True
    u32.EnumWindows(cb(f), 0)
    return found[0] if found else None
def state(tag):
    si = g.sysinterface()
    h = find_win()
    if h and h != g.hwnd: g.hwnd = h
    r = wintypes.RECT(); u32.GetClientRect(h, ctypes.byref(r))
    print("%-8s si 19/1d %dx%d  21/25 %dx%d  depth %d  window client %dx%d  ini %s" % (tag,
          g.p.u32(si + 0x19), g.p.u32(si + 0x1d), g.p.u32(si + 0x21), g.p.u32(si + 0x25), g.p.u32(si + 0x29),
          r.right, r.bottom, [l for l in open(g.ini, encoding="latin-1").read().splitlines() if l.startswith("Resolution")]))
try:
    print(open(g.ini, encoding="latin-1").read())
    g.capture_log()
    test_menu_keys.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")
    state("menu")
    if "--gfx" in sys.argv:
        G = arg("--gfx", "")
        st = g.plugin_call(G, "c47gfx_state"); n = g.plugin_call(G, "c47gfx_modes"); t = g.plugin_call(G, "c47gfx_table")
        import struct as _s
        print("c47gfx state %#x modes %d:" % (st, n), [_s.unpack("<4i", g.p.read(t + 16 * i, 16))[:2] for i in range(n)])
    g.shot(os.path.join(OUT, "0_menu.png"))
    g.menu_click(497 + OX, 409 + OY); g.advance(1.5); g.shot(os.path.join(OUT, "1_options.png"))
    g.menu_click(165 + OX, 213 + OY); g.advance(1.5); g.menu_click(165 + OX, 213 + OY); g.advance(1.5); g.shot(os.path.join(OUT, "2_graphics.png"))
    if x:
        g.menu_drag(x0 + OX, 147 + OY, x + OX, 147 + OY); g.advance(0.5); g.shot(os.path.join(OUT, "3_dragged.png"))
    g.menu_click(567 + OX, 387 + OY); g.advance(3)
    state("after ok")
    g.shot(os.path.join(OUT, "4_after.png"))
    g.advance(2); state("later")
    g.press("esc"); g.advance(2); state("esc")
    print(open(g.ini, encoding="latin-1").read())
    g.shot(os.path.join(OUT, "5_esc.png"))
    for l in g.take_log():
        if any(k in l for k in ("isplay", "esolution", "Changed", "Scene")): print("  log:", l[:150])
    if wide:
        print("h47.ini:", open(os.path.join(os.path.dirname(plugins[0]), "h47.ini")).read().replace("\n", " | "))
finally:
    g.close()
