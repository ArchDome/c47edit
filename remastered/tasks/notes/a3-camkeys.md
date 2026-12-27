# a3-camkeys - FirstPerson=0 and Controller in missions (account 3, 2026-12-24)

Branch a3-camkeys from swarm-next 1de3c24a. Items 2 and 3 of "Open" in tasks/notes/a3-ini.md.
**No game was run** (game slots reserved today). Built with build_plugins.py (rc 0), lint_plugins clean (only the
old Q55 warnings in other files).

## Fixed

| Commit | What | Test |
|---|---|---|
| fd01aabe | c47menu lib.rs / camera.rs: [Menu] FirstPerson=0 skipped the whole camera set-up (lib.rs `if on(FirstPerson) && FP_SITES ok`): fp_hook, cam_init (F2 / V / H / F3 / I), CameraGround, ScopeWheel, ScopeMove, FP_READY. Now that block runs whenever the FP_SITES bytes match, and FirstPerson only sets camera.rs `FP_ALLOWED`. F1 with 0: still taken (window.rs swallows it, else it reaches the game as ToggleMouseControl / ShowLaptop) but does nothing; the pad's View cycle goes far -> close. INV_KEY gets its default 73 (I) again, so KeyPresets=1 hiding ShowLaptop never leaves no laptop key | not run yet: `test_camera_keys.py --fp-off` |
| fb682f7b | c47menu.ini comment (build_mod.py), mod/features.ini first_person note, installer label "Camera views" -> "First person (F1)". test_camera_keys `--fp-off`: FirstPerson=0, every existing check plus "F1 does nothing" (view != 2, camera moved < 20 cm) | test_features_help PASS, test_installer_window PASS (static); --fp-off not run yet |
| af18d353 | c47menu input.rs: pad_init returned at once with [Controller] Enabled=0 or MenuKeys off, so Gameplay=1 alone did nothing. Now: menus need Enabled=1 + MenuKeys (`PAD_MENUS`), missions need only Gameplay=1. Without MenuKeys NAV is set up lookup-only (`nav_lookup`, with the vtable check; pad_game.rs posts through NAV and reads the mouse accumulators). pad_tick with PAD_MENUS=0 posts no menu presses and does no laptop map panning; the Controller buttons capture still works. The NO_PAD_TICKS early return is untouched (PAD_POSTED stays 0, PAD_HELD cleared in the new branch) | not run yet: `test_controller_game.py --menus-off` / `--no-menukeys` |
| 4c14e2d5 | test_controller_game `--menus-off` (Enabled=0) / `--no-menukeys` (MenuKeys=0): the 4 mission checks, then the pause menu + D-pad down = no menu press (`c47menu_paddbg >> 8 == 0`, bit 0 on). test_controller_hints: its Enabled=0 sabotage removed (the mission hints now rightly follow the pad with Gameplay=1; the pad off takes two keys). c47menu.ini comment: Gameplay plays with Enabled=0 too | py_compile; game runs not run yet |

Why the camera hook is not "first-person code": fp_hook (first_person.rs) runs for every view (its own comment: "every
view (also the stock one)"); over the shoulder, the classic distances / lifts, KeepMouseControl and DrawDistance all go
through FP_DATA / FP_SITES (fp_set). Without it F2 / V / H cannot work. fpq_install feeds c47turn's PickupHeadFollow
(cam_slot 14) in third person too; ca_install is the cinematic cursor. Only view 2 (first person) is first person, and
it is entered only by F1, the pad's View cycle and fp3_tick (which only RETURNS to first person, so never with 0).
No first_person.rs / fp*.rs edit was needed.

Settings window (c47_settings.py:31-33) and Options: "First-person camera (F1)" is now true as written; "Controller in
menus" / "Controller in missions" are now independent as shown. options.rs has no FirstPerson row (only "First-person
eye back"); its "Controller in missions" row (:156) is now right. No settings-window change, so no settings test.

## Static tests run
- test_features_help.py PASS (165 switches), test_installer_window.py PASS (new label fits), py_compile of the edited tests.
- The Rust side has no static test: only a game run shows it (the gates are ini reads in the worker; test_plugin_units
  only covers pure helper files).

## Needs a game run (not run yet)
- `python tests/run_all.py camera_keys` with `--fp-off` (and the normal run: unchanged path with FirstPerson=1).
  Old c47menu.asi + --fp-off = FAIL (F2 / H / V do nothing).
- `test_controller_game.py --menus-off` and `--no-menukeys` (old asi: FAIL, 47 does not walk); the normal run too.
- Re-prove the sabotages that set Enabled=0 still go red with the new asi: controller_menus, controller_rebind
  ("B back to Mod & controller"), map_pad, options_pad, options_pages (each hits menu-only code by reading; not run).
- Worth a look in game: test_pad_mission and test_camera_modes / test_first_person with the default ini (FirstPerson=1:
  same code path as before, only the condition moved).

## Open
1. With FirstPerson=0 the key pages (native_keys.rs, keys_page.rs, options.rs item-keys panel) still list "First person
   F1": nk_init shows a row when its key static is non-zero, and FP_KEY keeps F1 so the key stays swallowed. Hiding the
   row would need FP_KEY = 0 and a separate swallow of F1. Small; left as is.
2. FirstPerson=0 no longer gives a fully stock camera (no hook at all). Nothing else switches the camera hook off now,
   except an unknown game version. If a player needs that for troubleshooting, a [Menu] CameraKeys=1 switch around
   the camera block would do it (not added: not asked).
3. With "Controller in menus" off the pad cannot close the pause menu it opened with Start (Back / Menu are menu
   actions): the keyboard / mouse is needed there. That is what the two boxes mean; the Options / settings texts do not
   spell it out.
4. Stale comment, not touched: input.rs:124 "Stage 1: only while a menu pointer is shown ... gameplay never sees the pad".
5. The README (main checkout, outside git) controller lines: see a3-ini Open 1.
6. AGENTS asks for a LOCKS.md row before editing mod/features.ini / tools/installer/c47rr_labels.py; LOCKS.md lives
   outside this worktree (helper rules: work only in W), so no row was added.
