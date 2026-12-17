# alttab (playtest 013: "Windows key / Alt-Tab: I can't regain control of my mouse")

## Cause (from playtest 013 Feedback\focus_log.txt + RenderOpenGL decompile)
- Every switch away: the game is told it lost the focus (the held messages after FocusGraceMs = 1.5 s, or straight
  away once FH_SEEN), and right after that its window is activated AGAIN inside its own thread while the other program
  stays in front: WM_ACTIVATEAPP(1, lParam 0) -> WM_WINDOWPOSCHANGED with WS_EX_TOPMOST set -> WM_NCACTIVATE(0) ->
  WM_ACTIVATE(1) -> WM_SETFOCUS, all fg_is_game=NO (14:01:06, 14:01:19, 14:03:02, 14:04:50). A background
  (thread-local) activation also raises the window to the top of the z-order.
- focus_hold.rs let those activations through (FH_SEEN: "the game was told, it must be told it is back").
  RenderOpenGL's window procedure 0xfb9a050 calls its activate handler (vtable +0x1a0 = 0xfb99de0) on
  WM_ACTIVATEAPP(1) and WM_SETFOCUS: SetFocus, clip flag on (+299, ClipCursor via vtable +0x58), SetCursor(NULL).
  Its WM_SETCURSOR handler (vtable +0x19c, 0xfb99ea0) returns TRUE without setting a cursor in fullscreen, so the
  pointer stayed invisible over the game window.
- The window had WS_EX_TOPMOST again (stock fullscreen style 8, 0xfb9b8d0); borderless.rs then removed it with
  HWND_NOTOPMOST, which puts the window at the top of the non-topmost ones - above the program the player switched to.
  The game window (2560x1440, the whole primary monitor) covered that program; the pointer was invisible over it.
- The clip was NOT the cause: c47gfx's watcher released it to the whole virtual screen within ~10 ms every time.
- focus_log.txt's "cursor=HIDDEN handle=0 at=(0,0)" was meaningless: GetCursorInfo got cbSize 24 (32-bit
  CURSORINFO = 20) and failed. Fixed (playtest.rs).

## Fix (branch alttab)
- c47menu focus_hold.rs `bg_msg`: an activation (WM_ACTIVATEAPP(1) / WM_ACTIVATE(!=0) / WM_SETFOCUS) while a window
  of another process is in front is not given to the game (it stays "inactive": no SetFocus / clip / SetCursor(NULL));
  the activation is owed and handed over (through the hold rules) by WM_FH_ACT once the game is really in front - the
  worker checks every tick, and WM_NCACTIVATE(1) (all a click on the window sends: it is already its thread's active
  window) posts it at once. WM_SETCURSOR while away = the normal arrow. Test games (C47GFX_ASSUME_FOCUS=1) count as in
  front unless forced (export c47menu_focus_bg_force); counters c47menu_focus_bg.
- c47gfx focus.rs `keep_behind` (watcher, while another program is in front): the game window loses WS_EX_TOPMOST and
  goes right behind the foreground window (async SetWindowPos); `give_back_topmost` restores topmost for a stock
  fullscreen window when the game is in front again. borderless.rs no longer uses HWND_NOTOPMOST while behind
  (SWP_NOZORDER). Export c47gfx_zorder_state.
- Test `test_alttab_focus` (posts the playtest's sequence; checks the activation is kept away, no gate call, not
  topmost, arrow set, clip = whole virtual screen, 47 doesn't turn; back: activation handed over, topmost again, 47
  turns). PASS; `--stock` (main's plugins) FAILS on 8 checks.

## Owner, please try (PlaytestDebug on, so focus_log.txt records it) - both DisplayMode=0 (fullscreen) and 1 (borderless)
1. Windows key in a mission: Start opens over the game; the pointer is visible and moves onto BOTH monitors; Esc or a
   click on the game -> back in, the mouse turns 47, clicks work.
2. Alt-Tab to a program on the SAME monitor as the game: that program is in front of the game (not hidden behind it),
   the pointer is visible over the game too, you can click the program; Alt-Tab back -> the game works at once.
3. Alt-Tab to a program on the OTHER monitor: the pointer moves freely there and over the game; click the game ->
   one click brings it back (pointer / turning / clicks work).
4. Win+Shift+S: snip something (the game must not pause for a short snip); Esc -> back in the game normally.
5. Stay away for more than 2 s (past FocusGraceMs) each time - that is where the bug was.
If anything fails, send Feedback\focus_log.txt (cursor= is now real).
