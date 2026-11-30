"""Shared helpers for the Options > Graphics tests (test_graphics_menu.py, test_graphics_resolution.py).

The screen is HitmanDlc's StateConfigDisplay (vtable 0xfeb5b88): its settings live at +0x11f (w, h, depth,
fullscreen, shadows, texture) and bytes +0x137.. (anisotropy, antialias/trilinear, DisableDXT, DisablePAL,
DisableLight); +0xe7 = the Resolution slider's position in the renderer's mode table (RenderOpenGL vfunc 0x10:
`mov eax, table` at 0xfb9be70 - stock 0xfba6d28, with c47gfx the plugin's table). The object is found by scanning the
game's private memory for its vtable, so the tests work the same with and without the plugin.
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
import numpy as np
from PIL import Image

PLUGINS = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
GFX = os.path.join(PLUGINS, "c47gfx.asi")
MENU = os.path.join(PLUGINS, "c47menu.asi")
VT_CFG = 0x0feb5b88 - 0x0fcc0000            # RVAs
RGL_MODES_FN = 0x0fb9be70 - 0x0fb70000
OPTIONS, GRAPHICS, OK, CANCEL, LOAD_DEFAULT = (497, 409), (165, 213), (567, 387), (551, 417), (310, 417)
KNOB_Y, TRACK = 147, (31, 229)              # Resolution slider (640x480 menu coordinates)
BOX_X, BOX_ROWS = 267, (245, 265, 285, 305, 325, 345)
BOX_NAMES = ("anisotropic", "antialias/trilinear", "texture comp./uncompressed", "palette comp./full-colour",
             "vertex light/light maps", "full screen")

def offset(wide):
    """Menu coordinates in a 1280x720 widescreen-fix run are the stock ones moved by (320, 120) (measured:
    scratch/gfx/wide_cursor.py - the cursor and the screenshot agree)."""
    return (320, 120) if wide else (0, 0)

def img_offset(a):
    """Pixel offset of the centred 640x480 menu in a screenshot array: (0, 0) at stock, (320, 120) in a 1280x720
    shot (widescreen fix, both C47_WIDE runs and test_graphics_resolution part B)."""
    return max(0, (a.shape[1] - 640) // 2), max(0, (a.shape[0] - 480) // 2)

def find_screen(g):
    """The open StateConfigDisplay object, or None."""
    vt = g.p.modules()["hitmandlc.dlc"] + VT_CFG
    si = g.sysinterface(); render = g.p.u32(si + 0x37e5)
    pat = np.uint32(vt); found = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 64 << 20: continue
        try: raw = np.frombuffer(g.p.read(base, size), dtype="<u4")
        except OSError: continue
        for i in np.nonzero(raw == pat)[0]:
            obj = base + 4 * int(i)
            try:
                if g.p.u32(obj + 0xf3) == render and 0 < g.p.u32(obj + 0x11f) < 20000: found.append(obj)
            except OSError: pass
    return found[-1] if found else None

def screen_state(g, obj):
    r = g.p.read(obj + 0x11f, 0x1d)
    w, h, depth, full, shadows, tex = struct.unpack("<6i", r[:24])
    return {"w": w, "h": h, "depth": depth, "full": full, "shadows": shadows, "tex": tex,
            "bytes": list(r[24:29]), "index": struct.unpack("<i", g.p.read(obj + 0xe7, 4))[0]}

def mode_table(g):
    rgl = g.p.modules()["renderopengl.dll"]
    table = g.p.u32(rgl + RGL_MODES_FN + 1)
    out = []
    for i in range(80):
        w, h = struct.unpack("<2i", g.p.read(table + 16 * i, 8))
        if w == 0: break
        out.append((w, h))
    return out

def ticks(png, wide=False):
    """Which of the six checkboxes show a red tick in a screenshot (wide: unused, the shot's size decides)."""
    a = np.asarray(Image.open(png).convert("RGB")).astype(int); ox, oy = img_offset(a)
    out = []
    for y in BOX_ROWS:
        box = a[oy + y - 8:oy + y + 8, ox + BOX_X - 9:ox + BOX_X + 9]
        red = (box[..., 0] > 140) & (box[..., 1] < 100) & (box[..., 2] < 100)
        out.append(bool(red.sum() >= 6))
    return out

def red_at(png, x, y, wide=False):
    a = np.asarray(Image.open(png).convert("RGB")).astype(int); ox, oy = img_offset(a)
    box = a[oy + y - 8:oy + y + 8, ox + x - 9:ox + x + 9]
    return int(((box[..., 0] > 140) & (box[..., 1] < 100) & (box[..., 2] < 100)).sum()) >= 6

def refresh_hwnd(g):
    """A resolution switch recreates the game window: point the harness at the current one."""
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.windll.user32; found = []
    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def f(h, l):
        pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        buf = ctypes.create_unicode_buffer(64); u32.GetClassNameW(h, buf, 64)
        if pid.value == g.pid and buf.value.startswith("ZSystemClass"): found.append(h)
        return True
    if getattr(g, "desk", None): u32.EnumDesktopWindows(wintypes.HANDLE(g.desk), cb(f), 0)   # games run on the test desktop
    else: u32.EnumWindows(cb(f), 0)
    if found and found[0] != g.hwnd: g.hwnd = found[0]

def on_graphics(g, wide=False):
    """The Graphics screen is showing (the OpenGL display-driver box is ticked)."""
    refresh_hwnd(g)
    p = os.path.join(headless.RUNS, "gfx_probe_%s.png" % g.id); g.shot(p)
    try: return red_at(p, BOX_X, 184, wide)
    finally: os.remove(p)

def click_until(g, xy, done, wide=False, tries=3, wait=1.5):
    """Click (menu coordinates) until done() is true; the menu sometimes misses a click under load."""
    ox, oy = offset(wide)
    for _ in range(tries):
        g.menu_click(xy[0] + ox, xy[1] + oy); g.advance(wait)
        if done(): return True
    return False

def keys(g, seq):
    for s in seq.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)

def open_graphics(g, wide=False, tries=4):
    """Main menu (after boot) -> Options -> Graphics; returns the screen object (None if it never opened)."""
    ox, oy = offset(wide)
    for _ in range(tries):
        g.menu_click(OPTIONS[0] + ox, OPTIONS[1] + oy); g.advance(1.5)
        for _ in range(2):
            g.menu_click(GRAPHICS[0] + ox, GRAPHICS[1] + oy); g.advance(1.5)
            obj = find_screen(g)
            if obj: return obj
    return None

def boot(g):
    keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")

def desktop():
    """The desktop size (EnumDisplaySettingsA, ENUM_CURRENT_SETTINGS), like the plugin sees it."""
    import ctypes
    dm = ctypes.create_string_buffer(220); struct.pack_into("<H", dm, 36, 156)
    ctypes.windll.user32.EnumDisplaySettingsA(None, 0xFFFFFFFF, dm)
    return struct.unpack_from("<2i", dm, 108)

def ini_lines(path):
    return [l.strip() for l in open(path, encoding="latin-1").read().splitlines() if l.strip()]

def drag_resolution(g, obj, target, wide=False, tries=3):
    """Drag the Resolution knob to the entry `target` (w, h) of the current mode table; True when the screen's
    slider position reached it."""
    ox, oy = offset(wide)
    modes = mode_table(g)
    if target not in modes: return False
    want = modes.index(target); n = len(modes) - 1
    xs = lambda i: TRACK[0] + (TRACK[1] - TRACK[0]) * i / max(1, n)
    for _ in range(tries):
        cur = screen_state(g, obj)["index"]
        if cur == want: return True
        g.menu_drag(int(round(xs(cur))) + ox, KNOB_Y + oy, int(round(xs(want))) + ox, KNOB_Y + oy); g.advance(0.5)
    return screen_state(g, obj)["index"] == want
