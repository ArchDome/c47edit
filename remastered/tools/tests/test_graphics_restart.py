"""Automated headless test: Options > Graphics asks "Restart now?" when a setting needs a restart (scripts\\c47gfx.asi).

Playtest 003. A new display driver only takes effect at the next start. Main menu -> Options -> Graphics:
  1. the OpenGL driver box is labelled "OpenGL (recommended)" (the label string the screen built - read from the
     game's memory through the push the plugin repointed)
  2. tick Direct3D -> Ok: Hitman.ini gets "DrawDll RenderD3D.dll" and a Windows Yes/No box "...Restart the game
     now?" appears (a watcher thread finds it on the test desktop, reads its text and answers No): the game keeps
     running, the plugin records No. Playtest 004: the box must be owned by the game window and lie above it in
     the z-order (it opened behind the game). The box is modal on the game thread, so frames run freely from the Ok on
     (a lockstep frame holding it would never end).
  3. a second game, answer Yes with env C47GFX_RELAUNCH_DRY=1: the plugin records "Yes" instead of starting a new copy
  4. the relaunch helper itself (no game): 32-bit rundll32 runs c47gfx_relaunch "<pid> <command>" for a process
     that ends after 2 s; the command (cmd writing a marker file) must run only after that process is gone.
  5. Playtest 005: the box also appears on Apply (not only Ok), and in real fullscreen it came up BEHIND the game
     (the game window is WS_EX_TOPMOST there; the display mode may be switched). The plugin now steps the game aside
     for the box: window non-topmost + minimised, display mode back to the desktop's, box without owner. Headless
     can't switch the display mode, but a game window made topmost (made topmost from inside the process: c47gfx_test_topmost) takes the same path:
     the box has no owner, is topmost, lies above the game, the game window is minimised meanwhile, and after "No"
     it is restored and topmost again (plugin answer bit 8 = it left fullscreen). A real fullscreen run needs the
     owner's eye.
`--stock`: without the plugin (expected to FAIL: no question, plain "OpenGL" label).
"""
import ctypes, os, subprocess, sys, threading, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True      # menu clicks (see HEADLESS.md)
APPLY = (553, 358)                # Options > Graphics: Apply (Ok is G.OK)
D3D_BOX = (G.BOX_X, 164)          # display driver boxes: Direct3D, OpenGL (184), 3DFX/Glide (204)
u32 = ctypes.windll.user32
PUSH_SITE = 0x0fd2a2db - 0x0fcc0000   # push <OpenGL label> in StateConfigDisplay's setup

def find_box(g):
    """The game's message box (#32770) on the test desktop: (hwnd, its text) or None."""
    found = []
    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def f(h, l):
        pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        buf = ctypes.create_unicode_buffer(64); u32.GetClassNameW(h, buf, 64)
        if pid.value == g.pid and buf.value == "#32770": found.append(h)
        return True
    if getattr(g, "desk", None): u32.EnumDesktopWindows(wintypes.HANDLE(g.desk), cb(f), 0)
    else: u32.EnumWindows(cb(f), 0)
    if not found: return None
    h = found[0]; texts = []
    def c(ch, l):
        b = ctypes.create_unicode_buffer(512); u32.GetWindowTextW(ch, b, 512)
        if b.value: texts.append(b.value)
        return True
    u32.EnumChildWindows(h, cb(c), 0)
    return h, " | ".join(texts)

def watcher(g, answer, seen, stop):
    """Answer the first message box: IDYES 6 / IDNO 7 (WM_COMMAND to the box)."""
    while not stop.is_set():
        b = find_box(g)
        if b:
            time.sleep(0.4); b = find_box(g) or b            # the text child can appear a moment after the box
            seen.append(b[1])
            # playtest 004: the box opened behind the game. It must be owned by the game window and above it
            owner = u32.GetWindow(b[0], 4)                      # GW_OWNER
            h, above = b[0], False
            for _ in range(500):                                # walk the z-order down from the box (GW_HWNDNEXT)
                h = u32.GetWindow(h, 2)
                if not h: break
                if h == g.hwnd: above = True; break
            g._box_info = (owner or 0, above)
            g._box_state = (bool(u32.IsIconic(g.hwnd)), bool(u32.GetWindowLongW(b[0], -20) & 8))   # game minimised, box topmost
            u32.PostMessageW(b[0], 0x0111, answer, 0)
            return
        time.sleep(0.1)

def driver_round(g, answer, tag, out, via=None, topmost=False):
    obj = G.open_graphics(g)
    if not obj: g.shot(os.path.join(out, tag + "_not_opened.png")); return None, []
    p = os.path.join(out, tag + "_screen.png")
    G.click_until(g, D3D_BOX, lambda: (g.shot(p), G.red_at(p, *D3D_BOX))[1], wait=0.5)
    # Ok by hand: the question box is modal on the game thread, and a lockstep frame that holds it never ends (the
    # harness deadlocks) - so press, release, then let frames run freely while the watcher answers
    seen, stop = [], threading.Event()
    t = threading.Thread(target=watcher, args=(g, answer, seen, stop), daemon=True); t.start()
    if topmost:
        g.plugin_call(G.GFX, 'c47gfx_test_topmost'); g.step(4)
        print('  topmost now: ex style %#x' % (u32.GetWindowLongW(g.hwnd, -20) & 0xffffffff))       # like the fullscreen game: WS_EX_TOPMOST
    g.menu_point(*(via or G.OK)); g.step(6)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    g.lockstep(False)
    t.join(15); stop.set()
    time.sleep(3)                                      # frames keep running freely from here (no lockstep again:
    return G.ini_lines(g.ini), seen                    # re-entering it after a free-run stretch hangs the harness)

def relaunch_helper(out):
    """c47gfx_relaunch: waits for the pid, then runs the command."""
    marker = os.path.join(out, "relaunch_marker.txt")
    if os.path.exists(marker): os.remove(marker)
    victim = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2)"])
    rundll = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "rundll32.exe")
    cmd = 'cmd.exe /c type nul > "%s"' % marker
    t0 = time.time()                                   # one string: list quoting would escape the inner quotes
    subprocess.Popen('"%s" "%s",c47gfx_relaunch %d %s' % (rundll, G.GFX, victim.pid, cmd))
    victim.wait(); t_end = time.time() - t0
    early = os.path.exists(marker)
    for _ in range(100):
        if os.path.exists(marker): break
        time.sleep(0.1)
    t_mark = time.time() - t0
    print("  relaunch helper: waited process ended at %.1f s, command ran: %s (%.1f s), not before: %s" % (
        t_end, os.path.exists(marker), t_mark, not early))
    return os.path.exists(marker) and not early

def one_game(stock, answer, tag, out, checks, first, via=None, topmost=False):
    """Boot, Options > Graphics, tick Direct3D, Ok, answer the box (6 Yes / 7 No). One answer per game."""
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True,
                      plugins=[] if stock else [G.GFX])
    try:
        G.boot(g)
        if first:
            dlc = g.p.modules()["hitmandlc.dlc"]
            label = g.p.cstr(g.p.u32(dlc + PUSH_SITE + 1), 40)
            print("  OpenGL driver label:", repr(label))
            checks["OpenGL (recommended)"] = label == "OpenGL (recommended)"
        ini, seen = driver_round(g, answer, tag, out, via, topmost)
        ans_full = g.plugin_call(G.GFX, "c47gfx_restart") & 0xff if not stock and g.alive() else 0   # after all input
        ans = ans_full & 3
        word = "Yes" if answer == 6 else "No"
        print("  %s: DrawDll lines %s, box %r, answered %s, recorded %d, game alive %s" % (tag, [l for l in (ini or [])
              if l.lower().startswith("drawdll")], seen, word, ans, g.alive()))
        if first: checks["driver saved"] = ini is not None and "DrawDll RenderD3D.dll" in ini
        owner, above = getattr(g, "_box_info", (0, False))
        if not stock and g.alive(): print("  plugin's box owner: %#x" % (g.plugin_call(G.GFX, "c47gfx_box_owner") & 0xffffffff))
        print("  %s: box owner %#x (game window %#x), box above the game in z-order: %s" % (tag, owner, g.hwnd or 0, above))
        if topmost:
            iconic, box_top = getattr(g, "_box_state", (False, False))
            ex = u32.GetWindowLongW(g.hwnd, -20) if g.alive() else 0
            back = bool(ans_full & 16)
            print("  %s: after No: iconic %s, ex style %#x" % (tag, bool(u32.IsIconic(g.hwnd)), ex & 0xffffffff))
            print("  %s: fullscreen-like: box owner %#x, box topmost %s, game minimised meanwhile %s, plugin bit8 %s, "
                  "game back (topmost, not minimised, as the plugin saw it) %s" % (tag, owner, box_top, iconic, bool(ans_full & 8), back))
            checks["box on top, " + word] = (bool(seen) and owner == 0 and above and box_top and iconic and bool(ans_full & 8)
                                             and (back or answer == 6))
        else:
            checks["box on top, " + word] = bool(seen) and owner == g.hwnd and above
        checks["asked, " + word] = (bool(seen) and "Restart the game now?" in seen[0] and g.alive()
                                    and ans == (1 if answer == 7 else 2))
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    out = os.path.join(TOOLS, "test-results", "graphics_restart"); os.makedirs(out, exist_ok=True)
    tag = "stock_" if stock else ""
    os.environ["C47GFX_RELAUNCH_DRY"] = "1"                  # inherited by the game: a Yes starts nothing
    checks = {}
    one_game(stock, 7, tag + "1_no", out, checks, True)
    one_game(stock, 6, tag + "2_yes", out, checks, False)
    for k in [k for k in checks if k.startswith("box on top") or k.startswith("asked")]:
        checks[k + " (Ok, windowed)"] = checks.pop(k)
    one_game(stock, 7, tag + "3_apply", out, checks, False, via=APPLY)
    for k in [k for k in ("box on top, No", "asked, No")]:
        checks[k + " (Apply)"] = checks.pop(k)
    one_game(stock, 7, tag + "4_fullscreen", out, checks, False, topmost=True)
    for k in [k for k in ("box on top, No", "asked, No")]:
        checks[k + " (fullscreen-like)"] = checks.pop(k)
    checks["relaunch helper"] = (not stock) and relaunch_helper(out)
    for k, v in checks.items(): print("%-24s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
