"""Automated headless test: switching away (Windows key / Alt-Tab) leaves the mouse free and the game window behind the
program in front; coming back works (playtest 013: "when I hit the windows key or alt tab out of the game, I can't regain
control of my mouse"). c47menu focus_hold.rs (bg_msg) + c47gfx focus.rs (keep_behind / give_back_topmost).

What playtest 013's Feedback\\focus_log.txt showed after every switch away: the game was told it lost the focus, then its
window was activated AGAIN inside its own thread while the other program stayed in front (WM_ACTIVATEAPP(1, lParam 0),
WS_EX_TOPMOST back on, WM_ACTIVATE(1), WM_SETFOCUS, all with fg_is_game=NO). RenderOpenGL's activate handler then
SetFocus()ed, armed its cursor clip and SetCursor(NULL)ed, and the window sat above the other program.

The real Alt-Tab cannot happen on the harness's hidden desktop (the game is never in front there), so the test posts
the same message sequence and plays "in front" / "behind" with the plugins' force exports (c47gfx_focus_force,
c47menu_focus_bg_force). C1_2, lockstep, c47menu + c47gfx; the harness's user32 no-ops stay in.
  0  in front: the window is made topmost like a stock fullscreen window (c47gfx_test_topmost)
  1  away: deactivation (held, then delivered after FocusGraceMs), then the playtest's background re-activation + mouse
     moves + WM_SETCURSOR  -> the activation is kept from the game (c47menu_focus_bg), no SetFocus / ClipCursor /
     SetCursorPos call even reaches the c47gfx gates, the window lost WS_EX_TOPMOST (c47gfx_zorder_state), the arrow
     was set, the clip was released (c47gfx_focus_count 10) and no ClipCursor(rect) passed (GetClipCursor is only
     printed: the clip is global, another game may hold it), 47 does not turn
  2  back: WM_NCACTIVATE(1) (what a click on the window sends)  -> the owed activation is handed to the game, the window
     is topmost again, mouse moves turn 47
`--stock`: the main checkout's built plugins (before this fix) - expected to FAIL (no exports / the activation passes).
"""
import ctypes, os, sys, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

MUTATE = [("no_plugin", "c47menu"), ("ini", "c47gfx", "Window", "FocusFix", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True                     # wall-clock timing (FocusGraceMs)
u32 = ctypes.windll.user32
REPO = os.path.dirname(TOOLS)

def plugin_dir(stock):
    if not stock: return os.path.join(REPO, "mod", "assets", "plugins")
    out = subprocess_main()
    return os.path.join(out, "mod", "assets", "plugins")

def subprocess_main():
    import subprocess
    c = subprocess.run(["git", "-C", REPO, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       capture_output=True, text=True).stdout.strip()
    return os.path.dirname(c)

def main():
    stock = "--stock" in sys.argv
    pd = plugin_dir(stock)
    MENU, GFX = os.path.join(pd, "c47menu.asi"), os.path.join(pd, "c47gfx.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[MENU, GFX], timeout=150)
    ok = False
    def call(path, name, args=()):
        try: return g.plugin_call(path, name, args)
        except KeyError: return None
    def run(secs):
        t = time.time()
        while time.time() - t < secs: g.step(2); time.sleep(0.02)
    def counts():
        return [call(GFX, "c47gfx_focus_count", (i,)) or 0 for i in range(10)]
    def exstyle():
        return u32.GetWindowLongW(g.hwnd, -20) & 0xffffffff
    def moves(sign):
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        for _ in range(12):
            u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + 40 * sign) & 0xFFFF)); g.step(1)
        g.step(4)
    def yaw_delta(a, b): return (b - a + 180) % 360 - 180
    try:
        g.step(10)
        # 0: in front, topmost like the stock fullscreen window
        call(GFX, "c47gfx_focus_force", (1,)); call(MENU, "c47menu_focus_bg_force", (1,))
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(3)
        call(GFX, "c47gfx_test_topmost"); run(0.3)
        top0 = exstyle() & 8
        print("0 in front: exstyle %#x (topmost %s)" % (exstyle(), bool(top0)))
        # 1: away
        call(GFX, "c47gfx_focus_force", (2,)); call(MENU, "c47menu_focus_bg_force", (2,)); run(0.2)
        u32.PostMessageW(g.hwnd, 0x0086, 0, 0); u32.PostMessageW(g.hwnd, 0x0006, 0, 0)
        u32.PostMessageW(g.hwnd, 0x001C, 0, 0); u32.PostMessageW(g.hwnd, 0x0008, 0, 0)
        run(2.2)                                                    # > FocusGraceMs: the held messages reach the game
        c0 = counts(); bg0 = call(MENU, "c47menu_focus_bg") or 0; y0 = g.hero_yaw()
        # the playtest's background re-activation (fg_is_game=NO), then what the mouse does over the window
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0086, 0, 0)
        u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0007, 0, 0); run(0.3)
        moves(1)
        u32.PostMessageW(g.hwnd, 0x0020, g.hwnd, (0x0200 << 16) | 1); run(0.3)   # WM_SETCURSOR, HTCLIENT, mouse move
        c1 = counts(); bg1 = call(MENU, "c47menu_focus_bg") or 0; y1 = g.hero_yaw()
        zs1 = call(GFX, "c47gfx_zorder_state") or 0
        ex1 = exstyle()
        u32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        old_ctx = u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))   # per-monitor v2: physical pixels for both
        clip = wintypes.RECT(); u32.GetClipCursor(ctypes.byref(clip))
        vs = (u32.GetSystemMetrics(76), u32.GetSystemMetrics(77), u32.GetSystemMetrics(78), u32.GetSystemMetrics(79))
        if old_ctx: u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(old_ctx))
        full = (clip.left, clip.top, clip.right - clip.left, clip.bottom - clip.top) == vs   # info only: the clip is global
        # (the owner's own game or a parallel test game may hold it) - judged by our game's own calls instead
        releases = call(GFX, "c47gfx_focus_count", (10,)) or 0
        d_calls = [b - a for a, b in zip(c0, c1)]
        print("1 away: focus_bg %#x -> %#x  gate calls (passed SFW SF SC CC SCP | blocked) %s  zorder %#x  exstyle %#x"
              "  clip releases %d  global clip (%d,%d,%d,%d) virtual screen %s (info: %s)  47 turned %+.1f" % (bg0, bg1, d_calls, zs1, ex1,
              releases, clip.left, clip.top, clip.right, clip.bottom, vs, "whole" if full else "NOT whole - another program?", yaw_delta(y0, y1)))
        # 2: back (a click on the window: WM_NCACTIVATE(1) only - it is already its thread's active window)
        call(GFX, "c47gfx_focus_force", (1,)); call(MENU, "c47menu_focus_bg_force", (1,))
        u32.PostMessageW(g.hwnd, 0x0086, 1, 0); run(0.5)
        bg2 = call(MENU, "c47menu_focus_bg") or 0; zs2 = call(GFX, "c47gfx_zorder_state") or 0; ex2 = exstyle()
        y2 = g.hero_yaw(); moves(1); y3 = g.hero_yaw()
        u32.PostMessageW(g.hwnd, 0x0020, g.hwnd, (0x0200 << 16) | 1); run(0.3)  # WM_SETCURSOR, HTCLIENT, in front again
        cur = call(MENU, "c47menu_focus_cur") or 0
        print("2 back: pointer hidden again %d, owed %d" % (cur & 0xff, cur >> 8 & 1))
        print("2 back: focus_bg %#x  zorder %#x  exstyle %#x  47 turned %+.1f" % (bg2, zs2, ex2, yaw_delta(y2, y3)))
        checks = [("0: the window was topmost in front (test setup)", top0 != 0),
                  ("1: the background activation was kept from the game (3 messages)", (bg1 & 0xff) - (bg0 & 0xff) >= 3),
                  ("1: an activation is owed", bg1 >> 24 & 1 == 1),
                  ("1: the renderer's activate handler did not run (no gate call at all)", sum(d_calls[1:4]) + sum(d_calls[6:9]) == 0),
                  ("1: no call reached Windows", sum(d_calls[0:5]) == 0),
                  ("1: the window is no longer topmost", ex1 & 8 == 0 and zs1 >> 16 & 1 == 1),
                  ("1: WM_SETCURSOR over the game set the arrow", (bg1 >> 16 & 0xff) >= 1),
                  ("1: our clip was released on switching away and no ClipCursor(rect) reached Windows", releases >= 1 and d_calls[3] == 0),
                  ("1: 47 does not turn while away", abs(yaw_delta(y0, y1)) < 0.5),
                  ("2: the owed activation was handed to the game", (bg2 >> 8 & 0xff) >= 1 and bg2 >> 24 & 1 == 0),
                  ("2: topmost again (stock fullscreen)", ex2 & 8 != 0 and (zs2 >> 24 & 0xff) >= 1),
                  ("2: mouse moves turn 47 again", abs(yaw_delta(y2, y3)) > 2),
                  ("2: the arrow set while away was hidden again on return (playtest 031)", (cur & 0xff) >= 1 and cur >> 8 == 0),
                  ("game alive", g.alive())]
        for name, c in checks: print("  %-72s %s" % (name, "ok" if c else "FAIL"))
        ok = all(c for _, c in checks)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
