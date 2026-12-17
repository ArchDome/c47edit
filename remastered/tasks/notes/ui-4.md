# ui-4 (playtest 007 owner notes for the ui lane) - branch `ui-4`

One commit per item. Tests: `tools/tests/test_<name>.py`.

1. **Map shortcut crash** - playtest 007 log: the map key pushes the C1_2 laptop with ShowMapOnly, StateLocation logs "Unable to find
   room for Ground", stack overflow 0xc00000fd (HitmanDlc+0x1be54d). Mitigation (`lappage.rs map_redirect`, window hook): the
   ShowMap key (and the pad's D-pad down) in a mission becomes the ShowLaptop key, with sStateOverride = StateLocation written
   first (the same engine path as LaptopRemember), so ShowMapOnly is never set. NOT a verified fix: posted keys open no in-mission
   laptop in the harness, and a direct scene push hangs the lockstep game with or without ShowMapOnly (harness artifact), so
   no repro exists. `test_map_key` checks the redirect counter and that the game survives. The owner must try M in C1_2.
   No 'Ground' room guard added (cannot be evaluated without the repro).
2. **Alt-tab: busy cursor, nothing clickable** - `focus_hold.rs`. The game's own handling of the first (late-delivered)
   deactivation sends more deactivation messages from inside it (fullscreen window minimising / display mode). They were
   held again, and the real activation on the way back was then dropped as "back in time", so the game never woke up.
   Now: once the game has been told it lost the focus (`FH_SEEN`), later deactivations pass straight through and the first
   activation always reaches it; an activation while the delivery is only posted (state 2) drops both. Test
   `test_alttab_menu` (main menu, 3 s away + a nested deactivation, back, the level click still works; counters
   `c47menu_focus_pass`). Not reproducible with a real alt-tab headless (hidden desktop): the nested messages are posted by
   the test.
3. **Pointer in the screen centre, game paused** - NOT fixed, no trace in the playtest log (the pause is the engine's own
   reaction to a deactivation delivered after FocusGraceMs, the pointer is the menu pointer at the centre). Clicking = the
   window gets the focus back; the Windows key = Start opens and closes. Most likely something took the foreground for
   more than FocusGraceMs (1.5 s). Ask the owner which program popped up (Xbox Game Bar / notification / overlay), or raise
   `[Menu] FocusGraceMs`. Item 2's fix makes the way back reliable.
4. **More settings: pointer invisible** - `options.rs gl_arrow`: the page panel was drawn over the game's pointer (which is
   drawn earlier in the frame), so a page now draws its own arrow on top at the pointer's position. Test
   `test_options_pointer`.
5. **Esc to skip** - `skip_hint.rs`, `overlay.rs`: the prompt is at the bottom left now (small, white with a black edge). A key
   (also Alt = WM_SYSKEYDOWN) or button pressed while no sequence is counted yet is remembered 2 s and shows the prompt as
   soon as one plays (the "first press" was lost when it came before the sequence's first frame). Test
   `test_skip_prompt` (bottom-left pixels, nothing at the top centre). Videos / flashbacks pushed as their own scene are
   still not covered.
6. **Binoculars always gets the 9 bind** - not found. The default cfg binds Binoculars to numpad `*` (SCode 55), the
   owner's Hitman.cfg to the key `5` (SCode 6); no code of the mod writes the Binoculars action, and the quick-item slot of
   `?` (everything else, incl. binoculars) is key `0`. Needs the exact steps from the owner (which screen shows 9?).
7. **SA circle** - `rating.rs rt_draw`: with HUD auto-hide the circle shows 5 s at the level start (green) and 6 s after the
   loss (red), then hides; "Always on" keeps it; never drawn when the mission UI did not update in the last 300 ms, the
   laptop is up or a menu pointer shows. Test `test_sa_circle`.

## Ideas inbox batch (2026-12-03)
- **Y = bullet time** - `pad_game.rs` PG_SLOWMO: Y posts the engine's SlowMotion key (Scroll Lock) unless the player bound Y in
  [ControllerMap]. Test `test_pad_slowmo` (time scale 1.0 -> 0.1 -> 1.0).
- **Caps Lock = run** - new `caps_run.rs`: Caps Lock latches the game's Run key (scan of Hitman.cfg Run, vk Shift); a real Run key
  release is swallowed while latched; focus loss / a menu keeps it off the key. Test `test_caps_run` (walk 186 -> run 325 -> 180).
- **F3 = unlocked orbit camera** - `camera.rs` CAM_FREE_KEY, ini [Menu] CameraUnlockKey (default 0x72, 0 = off): toggles
  `c47menu_cam[0]` (c47turn's orbit) with the existing toasts. Not checked against Hitman.cfg for an F3 binding (stock cfg has none).
  Test `test_camera_unlock_key`.
- **Number squares over the laptop** - `inv_squares.rs sq_draw` returns while `laptop_up()`. Not testable headless.
- **Crash report** - `playtest.rs pt_crash_report`: the existing chained unhandled-exception filter now also writes
  `Feedback\crash_<hhmmss>.txt` (code, module+offset, registers, up to 24 return addresses from the stack, last 40 events), in
  static buffers (a stack overflow leaves only a few KB; NOT verified on a real 0xc00000fd). Needs PlaytestDebug=1 (as the log).
  Test `test_crash_report` uses the harmless export `c47menu_pt_fake_crash` (no real fault raised).

## Loading curtain + installer (2026-12-03)
- **loadscreen.rs** (feature, ini [Menu] `LoadScreen=0` default off, `LoadScreenTrack=` path, default `Sounds\LoadScreen.wav`):
  API for the saves session: `ls_show()`, `ls_hide()`, `ls_active()` (plain `pub fn`s, re-exported in the crate: `crate::ls_show()`).
  While up, ov_swap draws ONLY the curtain (overlay.rs: `ls_draw || ck_curtain`): black, a spinning Silverballer-like pistol
  (procedural quads, 2.4 s a turn) bottom right and "Loading". The mellow track loops through winmm PlaySoundA (stopped with
  SND_ASYNC: a synchronous stop from the harness' remote thread hung the game). Mute: OpenAL listener gain 0 (restored on hide)
  when the DSOAL layer's dsoal-aldrv.dll is loaded - UNTESTED (the test install has no DSOAL) and without DSOAL the laptop sounds /
  music are NOT muted (no master volume reachable on the stock DirectSound path). No track is shipped: the owner can point
  LoadScreenTrack at music-preview\Romania\Mellow Fighting.wav (the only "Mellow" file there). Test `test_loadscreen` (exports
  c47menu_ls_show / hide / ls; black outside the spinner and the text, the pistol turns, the level is back after hide). The F5/F9
  wiring (calling ls_show before the load, ls_hide when the mission runs) is the saves session's.
- **Installer**: `test_install_cli` skips Sounds\DeathJingle.wav (owner-only file; build_mod already skips a missing one).
  "not restored: Hitman.ini": first_launch_resolution / undo read Hitman.ini and h47.ini in text mode (CRLF -> LF) and the Resolution
  regex did not match CRLF lines; uninstall also undid the resolution AFTER putting INI_COPY back, writing the old
  max-graphics Resolution line over the player's file. Fixed (newline="" reads, `(?=\r?$)`, `restore_ini_files` = undo first);
  `test_first_resolution` F covers the whole install order. `test_install_cli` itself was not run (needs the packaged exe).

## Loading curtain, real F5/F9 test (2026-12-03)
- ui-4 = saves-007 (fast-forward; it already wires ls_show/ls_hide in saves.rs) + main. rating.rs conflict: kept the SA circle, raw NULs as \0.
- tools/tests/test_loadscreen_f5f9.py: real F5, F9 through the restart. Checks: curtain up then down (>30 frames), c47menu_ls_leak == 0 (no frame swapped during the saves / checkpoint / restart state machines without the curtain = no level-start flash), track started (c47menu_ls_tracks), 47 where saved. PASSES on the plain test install.
- Mute (OpenAL listener gain 0 during the load, restored after) is NOT verified: `--dsoal` builds a game copy with DSOAL + sound (tools/test-results/game_dsoal) but the headless game dies with Sound.dll + DSOAL (even in the level-list menus, before any curtain). Needs a real window. ls_show now restores the exact prior gain (was: 1.0 when the baseline read 0).

## Owner's UI playtest checklist (ui-4)
Format: switch (c47menu.ini [Menu] unless noted) / what to do / what to look at. All are in the default build except where "ini" says off.

| Feature | Switch | What to do | What to look at |
|---|---|---|---|
| Alt-tab | `FocusGraceMs=1500` (default; raise it if the pointer still jumps to the centre) | In a mission and in the Options pages: alt-tab away to another program, wait a few seconds, alt-tab back (also try a click on the taskbar) | No blue busy cursor, the menu buttons are clickable at once, the pointer does not appear in the screen centre, the game does not stay paused. If the pointer still jumps: note which program you switched to |
| Y = bullet time | default on with a controller | Controller connected, in a mission, tap Y (no control mapped to Y) | The same bullet time as the Scroll Lock key; tap again = back to normal speed |
| Caps Lock = run | default on (MenuKeys) | Mission: tap Caps Lock, walk with the movement keys; tap again | 47 keeps running without holding the Run key; the second tap (or alt-tab) stops it; the real Run key still works as before |
| F3 = orbit camera | `CameraUnlockKey=0x72` (F3; 0 = off; only when F3 is not bound in Hitman.cfg) | Mission: press F3, move the mouse; press F3 again | Toast "camera free"/"camera classic"; the camera orbits around 47 while unlocked |
| Quick-item number icons | default | Mission with items in quick slots: open the laptop (Tab/L) and the map (M) | The little number squares are NOT drawn over the laptop; they return when the laptop closes |
| Loading curtain | `LoadScreen=1` (default 0), `LoadScreenTrack=` (e.g. `music-preview\Romania\Mellow Fighting.wav`; default `Sounds\LoadScreen.wav`, none shipped); [Saves] AutoBriefing=1 | Mission: F5, play a bit, F9 (also die and respawn) | While loading: all black, a spinning pistol bottom right + "Loading", NO flash of the level start, NO laptop screens; the track plays; afterwards the mission is running. Sound mute needs the DSOAL layer (eax_reverb) - without it laptop sounds are not muted (UNTESTED either way) |
| Crash log | `PlaytestDebug=1` | Play normally; if the game dies | `<game>\Feedback\crash_<hhmmss>.txt` exists (code, module+offset, registers, last events); send it with the session log. Not verified on a real stack overflow |
| Map key (M) | default | Mission C1_2 (the crash level): press M, then Esc; repeat a few times, also right after loading | The laptop opens on its Map page, no crash. Report if it still crashes and what you pressed before |
