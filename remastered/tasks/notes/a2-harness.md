# a2-harness: the "posted clicks / Esc don't reach the game" tests (2026-12-10)

FIXES.md item: 9 tests never passed, blamed on posted left clicks / Esc not reaching the game. Posted input is fine:
none of the 9 failed because of the harness's input. Re-run on this branch:

| test | was | cause | now |
|---|---|---|---|
| esc_menu | FAIL | started C1_2 from the command line: a level loaded that way has no front-end menus, so Esc has no pause menu to open (same for `--stock`). Through the menus (as test_ingame_graphics) Esc opens Options. | PASS |
| drop_sound | FAIL | sound=True brings the ASI loader, which loads the install's `scripts\c47menu.asi` BEFORE the test's own copy; the test's copy found the game already patched (state -1) and never installed its [Noise] counters. The shot itself fired (guards alerted). | PASS |
| noise_stance | (same double load) | same; its comment assumed the install's copy loads after | PASS |
| controller_rebind | FAIL | hard-coded menu rows: the Item keys panel went from 16 to 11 rows, the pages from 21-unit rows at 132 to 16-unit rows at 90, "Button pictures" moved | PASS (layout now read from options.rs) |
| graphics_resolution, first_launch, first_person_pitch, fp_always_aim, glass_gravity | FAIL earlier | pass here unchanged (flaky / fixed elsewhere since) | PASS |
| eax_variants | FAIL | environment: the test points OpenAL Soft at its `wave` backend (record to file); DSOAL opens the default Windows device BY NAME ("Speakers (...)"), the wave backend only knows its own device name -> 0xa004, nothing plays (log: `CreateDeviceShare Couldn't open device ... 0xa004`). Not input. | FAIL (known) |

## Changes
- `tools/re/headless.py`: `shadowed_scripts` + `skip_scripts_asi`: with sound=True, a plugin the test loads itself
  whose name is also in the install's `scripts\` -> the install's copy gets a no-op DllMain at its LOAD_DLL event
  (debugger callback, like unique_class's window-class tag): it stays mapped but never starts. `ini_set(text,
  section, values)` helper.
- `test_esc_menu`: the menu route. `test_drop_sound`: ini = the install's c47menu.ini with [Noise] Enabled=1
  (its own sparse ini had the item bar off: nothing in hand). `test_controller_rebind`: rows from options.rs.

## Tried, no effect (reverted)
- GetKeyboardState + the renderer's GetAsyncKeyState pointed at the harness key table (the Coordinator's attempt
  too): the renderer polls only Shift / Ctrl (its list at RenderOpenGL 0xfba6d14) into sysinterface +0xab7 + 15*vk.
- Esc as WM_CHAR / WM_SYSKEYDOWN / held 30 frames / after WM_ACTIVATE.

## eax_variants, if someone picks it up
Needs DSOAL to open a device the wave backend accepts (NULL / "No Output"), or a recording that isn't the wave
backend (e.g. WASAPI loopback of the game's own session, which the muter mutes). Not done.

## real_loader
Second pass: one "OSError: write failed" at lockstep setup (startup race, see gfx_common.start_early retry); 4 / 6 PASS with
this branch, 3 / 3 with the old headless.py. No plugins there, so the new code is not on its path: counted as the known race.
