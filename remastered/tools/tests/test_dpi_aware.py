"""Automated headless test: the game is DPI aware (scripts\\c47gfx.asi, feature graphics_menu).

Playtest 003: at 1440p with Windows display scaling the game window was stretched by the scale factor (everything
too big, the window spilled onto the second monitor) - hitman.exe has no DPI manifest, so Windows scales it as a
DPI-unaware program. c47gfx declares the process per-monitor DPI aware while it loads.
Started through the real ASI loader (the widescreen fix's dsound.dll, pulled in by Sound.dll - the owner's setup:
every scripts\\*.asi of the test install), then read from outside:
  - the process's DPI awareness (user32 GetDpiAwarenessContextForProcess) and
  - the GAME WINDOW's own awareness (GetWindowDpiAwarenessContext) - what decides whether Windows scales it.
Pass = both per-monitor aware (2). `--stock`: c47gfx.asi's DllMain skipped (expected to FAIL: 0 = unaware).
"""
import ctypes, os, sys
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = False
u32 = ctypes.windll.user32
u32.GetDpiAwarenessContextForProcess.restype = ctypes.c_void_p
u32.GetDpiAwarenessContextForProcess.argtypes = [wintypes.HANDLE]
u32.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
u32.GetWindowDpiAwarenessContext.argtypes = [wintypes.HWND]
u32.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
# the module switch (tests/mutate.py const; c47gfx comes in through the install's ASI loader, so no_plugin can't
# drop it and the test pops C47GFX_NO_DPI): c47gfx.asi hidden (= --stock)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
NAMES = {-1: "invalid", 0: "unaware", 1: "system aware", 2: "per-monitor aware"}

def main():
    stock = STOCK
    os.environ.pop("C47GFX_NO_DPI", None)          # headless keeps test games unaware (menu clicks); not here
    # stock: the install's c47gfx.asi is mapped but its DllMain made a no-op (headless.SKIP_SCRIPTS). It used to be
    # renamed in the SHARED test install for the start, so any other game starting meanwhile lost it too (audit batch 3)
    if stock: headless.SKIP_SCRIPTS.add("c47gfx.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, sound=True)
    ok = False
    try:
        g.advance(2)
        k32 = ctypes.windll.kernel32; k32.OpenProcess.restype = wintypes.HANDLE
        h = k32.OpenProcess(0x1000, False, g.pid)                    # PROCESS_QUERY_LIMITED_INFORMATION
        proc = u32.GetAwarenessFromDpiAwarenessContext(u32.GetDpiAwarenessContextForProcess(h))
        k32.CloseHandle(h)
        win = u32.GetAwarenessFromDpiAwarenessContext(u32.GetWindowDpiAwarenessContext(g.hwnd))
        loaded = "c47gfx.asi" in g.p.modules()
        print("c47gfx mapped: %s (its DllMain skipped: %s); process: %s (%d); game window: %s (%d)" % (loaded, stock, NAMES.get(proc, proc), proc,
              NAMES.get(win, win), win))
        ok = proc == 2 and win == 2 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
