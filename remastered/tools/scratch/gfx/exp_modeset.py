"""Scratch: do what the renderer's set-mode (vf 0xc) does - si+0x21/0x25 = new size, si+0x38ed = 1 - at the main
menu, with or without the widescreen fix, and watch what the engine makes of it.
python exp_modeset.py [--wide] W H"""
import os, sys, ctypes, struct
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys
u32 = ctypes.windll.user32
wide = "--wide" in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith("--")]
W, H = int(args[0]), int(args[1])
plugins = test_menu_keys.wide_plugins() if wide else []
OUT = os.path.join(TOOLS, "test-results", "gfx_exp"); os.makedirs(OUT, exist_ok=True)
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=plugins)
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
    si = g.sysinterface(); h = find_win()
    if h: g.hwnd = h
    r = wintypes.RECT(); u32.GetClientRect(h, ctypes.byref(r))
    print("%-8s si 19/1d %dx%d  21/25 %dx%d  29/2d %d/%d  client %dx%d" % (tag, g.p.u32(si + 0x19), g.p.u32(si + 0x1d),
          g.p.u32(si + 0x21), g.p.u32(si + 0x25), g.p.u32(si + 0x29), g.p.u32(si + 0x2d), r.right, r.bottom))
try:
    test_menu_keys.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")
    state("menu")
    si = g.sysinterface()
    g.p.write(si + 0x21, struct.pack("<ii", W, H)); g.p.write(si + 0x38ed, b"\x01")
    g.advance(2); state("set")
    g.shot(os.path.join(OUT, "modeset_%s%dx%d.png" % ("wide_" if wide else "", W, H)))
finally:
    g.close()
