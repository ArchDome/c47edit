# menu-route (12-23): the main-menu load reached only the profile's current mission - FIXED

## Cause and fix
checkpoint.rs menu_screen picks "the row first, then Ok" by the clicks made on the screen (CK_MR_N & 0xff), but
menu_route resets CK_MR_N for a new screen only AFTER calling menu_screen: on the profile screen and on the level
list the count still held the screen before's clicks, so each got its Ok first. The list's Ok started its
highlighted mission (the profile's current one), whatever row the save wanted. Found by logging the pointer and the
target at each route click (pointer on target every time; targets: Start game, Ok (618, 407), Ok (618, 407)).
Fix: menu_screen counts CK_MR_N's clicks only when its kind is the screen's (clicks_on). The route's clicks,
mouse moves, input lock: unchanged.
Proof: test_saves_main_menu_load with the clean test-setup profile (current mission C1_1): PASS (5 clicks, 4 cm,
hp 70, Uzi, ck_end 1); before the fix it started C1_1 (guard: sv_err 0x90a).

Second bug (C5_2): menu_screen's row test was y < 395; the level list's last row (C5_2, centre y ~401) was never
a row, so a C5_2 load clicked Ok (the highlighted mission). Now y < 420 (rows stay left of x 300; the bottom
buttons are right of it). Proof (clean profile): C5_2 PASS (5 clicks, 4 cm, hp 70, ck_end 1); C1_2 PASS again;
guard PASS - the route now really reaches C1_3 (c1_3_pre) and the replay is refused there (sv_err 0x90a).

## History (wrong guesses, kept for the record)
Branch from saves-fix a4c9ddae.

## The bug (on main since Q52)
Main menu -> Load game -> a save: checkpoint.rs menu_route clicks Start game, the profile row, the save's row in the
level list. Button log every 0.4 s (probe in the helper's scratchpad, test_saves_main_menu_load + a wait_load
wrapper that prints the shown ZBUTTON ids): only 3 clicks happen. The profile-row click opens the list at once;
the mission-row click starts the HIGHLIGHTED mission at once (the profile's current one). Clean test profile:
C1_1 starts. Main's drifted install profile (current mission C1_2): C1_2 starts, so test_saves_main_menu_load
passes on main by luck; C5_2 lands in C1_2. saves-fix's guard (CK_END_LEVEL) refuses the replay there.
A headless menu_click (cursor walked by posted WM_MOUSEMOVEs) does select a row (probe: C1_4 highlighted).

## Tried
- 1 px and 31 px posted WM_MOUSEMOVE after put_cursor (load_lock letting the plugin's moves through): no change.
- Keys (this branch): Enter on the profile screen opens the list (1 press). Level list: Down x row, Enter x4 ->
  the list stays up, nothing starts (CK_END_SCREEN). With Down sent as scan 0x50 (NumPad 2: lk_press dropped the
  extended bit, fixed here) the first Enter started the highlighted mission - so Enter works, the real Downs move
  the focus somewhere Enter does not start.
- Screenshots during the route are black: the load curtain; c47menu_ls_hide does not keep it down.

## Next
- See the list: run the probe with the load screen off ([Menu] LoadScreen=0 in a c47menu.ini the headless plugin
  dir reads), shots after each key.
- Or read the list's selected entry from memory around each key.
- Test profile: the menu-load tests should bring their own profile with campaign progress (coordinator 12-23).
