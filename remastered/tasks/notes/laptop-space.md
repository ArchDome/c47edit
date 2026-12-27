# laptop-space (12-25): Space starts the mission from the briefing laptop, Esc does nothing there

Owner: "if esc is too much of a conflict with the laptop briefing menu why dont we make it so space bar or another key skips
the menu?" Feature `laptop_space` (needs `laptop_keys`), c47menu.ini [Menu] LaptopSpace (missing key = 0). Not in 044.

## What it does (laptop.rs LaptopSpace, ls_pure.rs key_verdict)
- Briefing laptop = a laptop up that the player did not open with a key (coordinator 12-26). The window hook notes a
  key-down of ShowLaptop / ShowMap / LaptopInventoryKey (lappage.rs opens_laptop: the scan codes map_redirect uses; the
  pad's posts carry the same codes) while no laptop and no menu are up. The press is kept until that laptop closes, or
  dropped after 3 s if it opened none (ls_pure::key_after, KEY_MS). The laptop the player opens and the main menu (the
  stub skips it) are unchanged.
- Why not read it from the game (12-25 runs, all failed): "no living 47", "game time < 1 s" and the scene name. From
  the menu the briefing sits on "C1_2_Laptop" over a living 47 and a 13.9 s clock; the I key pushes the same scene.
- Not covered: the pad's laptop button (not run in a game).
- Space down: the stub's own power request (data d+4 -> StateExit inside the laptop's next frame). No synthetic click,
  so a frame-less moment cannot lose it (the lead's trace). A request left once the laptop is gone is dropped
  (lap_request_expire, cea18ef4). Space's repeats and release are eaten.
- Esc on the briefing: eaten, down and up, unless it is one of the plugin's own presses (load_lock lk_own_key: lk_press
  holding it, or a post still due). Load / QuickRestart / respawn / AutoBriefing / pad_game Start keep working.
- Passes untouched: the engine console open; a cut sequence playing over the laptop (C1_1's arrival sits on its
  briefing laptop: Esc skips it as before).
- Space held on into the mission: the key polls (load_lock lk_gaks / lk_gks) read it up until the player lets go, and
  its repeats / release messages are eaten. A fresh press is the player's again. Needs the InputLock import hooks
  ([Saves] InputLock=1, default); with them off only the messages are masked.
- The hint "Space: start the mission", small, bottom left (like "Esc to skip"), while the briefing laptop is up and no
  other message shows.
- The pad: unchanged (its menu actions are WM_PAD: Start = Menu = the power button click, B = back).
- The cheat box: letters only (0x41-0x5a) and only in a mission with 47 (cheats.rs), so it never sees Space and is
  never on the briefing.

## The laptop clicks (Esc = power, Backspace = back, the pad's Menu / Back)
lap_tick posted the button's up 30 ms after its down. With no frame drawn between, the click was lost and the laptop stayed
up (lead's trace). The stub now counts laptop frames (inc dword [d+12]); the up waits for 2 frames since the down,
at least 30 ms, at most 1 s (the cap for a laptop that went away; counted: c47menu_laptop_space_dbg low 16 bits).

## Tests that pressed Esc on a briefing laptop (Game.briefing_power() now: Space if the install's LaptopSpace=1, else Esc)
| test | what changed |
|---|---|
| test_laptop_stale_power | the C1_2 start press -> briefing_power |
| test_pause_clock | the non-C1_2 start press -> briefing_power |
| test_playthrough_messy | the C5_1 start press -> briefing_power (the next Esc = the intro, unchanged) |
| test_saves_c5_1_load | the same |
| test_syringe_sleep_saves | the C5_1 start press -> briefing_power |
| test_rating_level_tag | the paced presses (and --unpaced) -> briefing_power |
| test_laptop_keys, test_laptop_buttons | test Esc = power itself: they switch LaptopSpace off first (c47menu_laptop_space 3) |
Left alone: the Esc of re/menu_smoke.py (a cut sequence over C1_1's laptop: passes) and c47_ttfont_probe.py (the intro);
tests that click the laptop's Start (503, 413) or reach a pause menu after the mission started. The plugin's own route
presses (checkpoint.rs, restart.rs, saves.rs respawn) pass as its own.

## Tests
- ls_pure unit tests (test_plugin_units.py): PASS.
- test_laptop_space.py (game) 12-26: PASS 9/9. --stock (switch off): FAIL at Esc does nothing / Space starts / held
  Space, as meant. It also fails "Esc closes the mission laptop" (4 presses, laptop opened 0.9 s into the mission):
  the stock game's, not this feature's. The fix run needed 3 presses.
- test_inventory_key, test_laptop_keys, test_laptop_buttons, test_laptop_remember: PASS on this build.
- Static: lint_tests 0 unexplained, test_lint_plugins PASS, cargo build clean (no new warnings in the touched code).
