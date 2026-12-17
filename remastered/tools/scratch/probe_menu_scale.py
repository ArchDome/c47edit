"""Probe (A2, 2026-12-12): the menu click scale. Boots the main menu at 640x480 like test_menu_overlap, points at
the Options button and at Sound's spot, and prints where c47menu's pointer landed plus what could scale it:
the game process's DPI awareness, its window's DPI, client rect, the desktop mode. A bad run showed every 640x480
click landing at 1.25x (pointer 238,210 for target 190,168)."""
import ctypes, os, sys, shutil
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import gfx_common as G

RUN_ALONE = True
u32 = ctypes.windll.user32; k32 = ctypes.windll.kernel32

def facts(g):
    out = {}
    h = k32.OpenProcess(0x1000, False, g.pid)                    # QUERY_LIMITED_INFORMATION
    aw = ctypes.c_int(-1)
    try: ctypes.windll.shcore.GetProcessDpiAwareness(h, ctypes.byref(aw))
    except Exception: pass
    k32.CloseHandle(h)
    out["game awareness"] = aw.value                             # 0 unaware, 1 system, 2 per-monitor
    try: out["window dpi"] = u32.GetDpiForWindow(g.hwnd)
    except Exception: pass
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); out["client"] = (r.right, r.bottom)
    out["desktop mode"] = G.desktop()
    out["metrics"] = (u32.GetSystemMetrics(0), u32.GetSystemMetrics(1))
    try: out["system dpi"] = u32.GetDpiForSystem()
    except Exception: pass
    return out

def main():
    plug = os.path.join(TOOLS, "test-results", "probe_menu_scale"); os.makedirs(plug, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(plug, n))
    asi = os.path.join(plug, "c47menu.asi")
    os.environ.pop("C47_WIDE", None)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi, os.path.join(plug, "c47hud.asi")], res="640x480")
    try:
        G.boot(g)
        print("facts:", facts(g), "dpi_report:", g.dpi_report(), "c47 modules:", sorted(m for m in g.p.modules() if "c47" in m or m.endswith(".asi")))
        for tx, ty in ((190, 168), (100, 100), (400, 300)):
            g.menu_point(tx, ty); g.advance(0.3)
            pp = g.plugin_call(asi, "c47menu_pointer")
            x, y = pp >> 16, pp & 0xffff
            print("target %d,%d -> pointer %d,%d  (x %.3f, y %.3f)" % (tx, ty, x, y, x / tx, y / ty), flush=True)
    finally:
        g.close()

if __name__ == "__main__":
    main()
