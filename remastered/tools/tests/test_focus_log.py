r"""Automated headless test: the focus diagnostics log (c47menu playtest.rs pt_focus; playtest 010 alt-tab).

C1_2 with PlaytestDebug=1: the messages Windows sends for an alt-tab (deactivate: WM_ACTIVATE 0, WM_ACTIVATEAPP 0,
WM_KILLFOCUS; Alt+Tab as WM_SYSKEYDOWN; back: WM_ACTIVATEAPP 1, WM_ACTIVATE 1, WM_SETFOCUS) are posted to the game
window. <game>\Feedback\focus_log.txt must have a line for each with the state fields (fg_is_game, cursor, clip, win,
style, renderer_clip_flag, menu_pointer, mouse_msgs_since_activation ...); the first mouse move and click after the
activation get lines of their own.   `--stock`: PlaytestDebug=0 (expected FAIL: no file).   exit 0 = pass
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
u32 = headless.u32

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "focus_log_plugin")

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    pa = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI, pa)
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nPlaytestDebug=%d\n" % (0 if stock else 1))
    feed = os.path.join(headless.GAME, "Feedback"); log = os.path.join(feed, "focus_log.txt")
    # Feedback\ is shared: other games of the test install (PlaytestDebug on) write snapshots and logs there, and the plugin
    # appends to focus_log.txt - so nothing is deleted; only what this game appends (from the current size on) is judged
    start = os.path.getsize(log) if os.path.exists(log) else 0
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[pa], timeout=150)
    ok = False
    try:
        g.advance(3.0)
        post = lambda m, w=0, l=0: u32.PostMessageW(g.hwnd, m, w, l)
        post(0x0006, 0); post(0x001C, 0); post(0x0008); g.step(3)               # away
        post(0x0104, 0x09, (1 << 29) | (0x0f << 16)); g.step(3)                  # Alt+Tab
        g.advance(1.0)
        post(0x001C, 1); post(0x0006, 1); post(0x0007); g.step(3)                # back
        post(0x0200, 0, (240 << 16) | 320); g.step(3); post(0x0201, 1, (240 << 16) | 320); g.step(3)
        post(0x0200, 0, (250 << 16) | 330); g.step(3)                            # not a line of its own
        g.advance(0.5)
        txt = ""
        if os.path.exists(log):
            with open(log, "rb") as f: f.seek(start); txt = f.read().decode("latin-1")
        print(txt)
        lines = txt.splitlines()
        want = ["WM_ACTIVATE ", "WM_ACTIVATEAPP", "WM_KILLFOCUS", "WM_SYSKEYDOWN", "WM_SETFOCUS", "first WM_MOUSEMOVE", "first WM_LBUTTONDOWN"]
        have = [w for w in want if any(w in l for l in lines)]
        fields = all(f in txt for f in ("fg_is_game=", "cursor=", "clip=(", "win=(", "style=", "renderer_clip_flag=", "menu_pointer=", "mouse_msgs_since_activation="))
        moves = sum("first WM_MOUSEMOVE" in l for l in lines)
        print("messages logged %s; state fields %s; first-move lines %d" % (have, fields, moves))
        ok = len(have) == len(want) and fields and moves == 1 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
