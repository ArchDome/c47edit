# a3-ini - settings keys, help texts, defaults, ranges (account 3, 2026-12-24)

Branch a3-ini from swarm-next 5e5e1d9c. A helper read every Section/Key the build writes (main's release inis of 12-23
plus this branch's new keys) against the b"Key\0" readers in each plugin, the clamps, the settings window, the in-game
Options / keys pages, mod/features.ini and the README. Each finding was checked here before a change.
**No game was run.** Built with build_plugins.py (rc 0), lint_plugins clean (one WARN in saves.rs, owned elsewhere).

Found consistent: no dead keys, no section typos (every written key has a reader in the right section); c47gfx
[Window] / [Post] / [Render] / [Light] ranges match the clamps; c47hud Scale; [Saves], [Stungun], [Syringe], [Hunt],
[SlowMo], [Rating], [SecondWind], [Knives] / [Throw] clamps; no integer divide by zero on any setting.

## Fixed

| Commit | Where | Trigger | What went wrong | Test |
|---|---|---|---|---|
| 32125201 | c47menu lib.rs (key reads after the QuickItems block) | quick_items=no / [Menu] QuickItems=0 | DragKey, BulletTimeKey, DualKey, GradeToggleKey / GradeStrengthKey and FastForwardKey were only read inside the QuickItems block: drag B, bullet time F, dual Tab, F7 / F8 and fast forward were off too. Now read whenever NAV exists (MenuKeys / FirstPerson / QuickItems set it). TakeClothesKey stays inside: ctx_hold.rs needs the context-menu hook installed there (features.ini now says T needs quick_items) | not run yet: test_fast_forward with QuickItems=0 (new case) |
| 1ad66b31 | tools/launcher/c47_settings.py write_post_boxes, safe_defaults | CRT=2 / 3 (Ctrl+F8 in game), then Save or Play in the settings window | every box was written as 0 / 1, so Arcade / Old TV became Clean monitor. Now only a changed box is written. Reset to safe defaults also turns [Post] FocusLook off (it needs the OpenGL 2 path like the others) | test_settings_post_boxes.py (no game; PASS, `--old` FAIL) |
| 56520e0f | c47turn lib.rs init | a negative HeadFollowAngle / BodyTurnSpeed / DecalSeconds | GetPrivateProfileInt's u32 as f32 = about 4e9 (holes never fade, the body never catches up). Now 0-180, 10-2000, 0-86400 (negative DecalSeconds = off) | build only |
| c7a6aa4e | c47menu options.rs | an ini without the key | Options page fallback for Steady turning said 1 (c47turn reads 0) and for Steady turn / HeadFollow 0 (c47turn reads 1) | build only |
| 85076d55 | build_mod.py c47menu.ini text, mod/features.ini | - | CameraUnlockKey (F3) is shown and rebindable in game but was not in c47menu.ini: written as 114 with a comment. "F1 opens the laptop" -> I. "the camera view V picked" -> the camera key. DeadZone / RightDeadZone 0-32767 -> 1000-30000 and LTSneakAt 0-255 -> 1-254 as clamped. features.ini: first_person (F1 / F2 / V / H / F3 / I), quick_items (1-6, 0, 9; no "taken after 0.7 s"), cheats (close with Esc; letters there go to the box) | load_features() of the new and old features.ini compare equal (165 entries) |
| 07b5b2b6 | tasks/NEXUS PAGE DRAFT.txt | - | V cycles / 3-4-6 / hold T / F9 twice / F8 loads were all stale: F1 / F2 / V / H / F3 / I, 1-6 0 9, middle mouse, F11 twice, F9 loads | - |

## Open (owner choice, or a file outside git / owned elsewhere)
1. **README is not in git**: J:\GameDev\C47\mod\handmade\README - Remastered and Restored.txt (main checkout, Dec 1;
   not edited from a worktree). Stale lines: 48, 83 (V cycles -> F1 / F2 / V); 51-53, 85 (3/4/6 -> 1-6, 0, 9);
   54, 57, 88 (hold T -> middle mouse); 71, 90 (F9 twice -> F11 twice); 72, 91 (F8 loads -> F9); 39-41 (steady
   turning on, "SteadyHead=0 for the original" -> default is 0 now, 1 = the standing-pose spin); 75-77 controller list
   (pad_game.rs:163-190: RB runs with RunAt=0, LB tap holsters, B drops, D-pad lean / list, View camera, no laptop
   button); 87 (wheel takes "after a moment" -> WheelTakeMs=0 = click). Line 102 credits the owner by a personal
   first name: rule 3 says the handle only. Best: one key table generated from the [Menu] *Key values for README and
   the Nexus page.
2. **[Menu] FirstPerson=0 switches off more than first person**: cam_init (F2 / V / H / I / F3), CameraGround,
   ScopeWheel and ScopeMove all sit inside `if on(b"FirstPerson\0")` (lib.rs:419-487), and the settings window labels
   it only "First-person camera (F1)" (c47_settings.py:31). With KeyPresets=1 hiding the stock laptop row, unticking it
   may leave no laptop key (INV_KEY stays 0). Choice: move cam_init out, or relabel the box "Camera keys". Test:
   test_camera_keys with FirstPerson=0 (new case).
3. **[Controller] Gameplay needs Enabled (and MenuKeys)**: pad_init returns at input.rs:195 before padg_init (:215),
   but the settings window (c47_settings.py:32-33) and Options "Controller in missions" (options.rs:156) show them as
   independent. Choice: run padg_init when Gameplay=1 alone, or grey the second box. Test: test_pad_mission with
   Enabled=0.
4. **New-game screen (newgame.rs:182-187) promises suspicion effects** ("Guards notice you slowly (x0.6)", "Suspicion
   meter: shown") that only suspicion.rs gives, and it is off by default; "Respawns ... (soon)" looks stale
   (RespawnsNormal exists, saves.rs:187). Make the lines depend on SUS_ON. Test: test_newgame screenshot with Suspicion=0.
5. **Possible: [Knives] Key=84 (T) = [Menu] TakeClothesKey=84** (build_mod.py:1783 / 1593) with knives on: one T at a
   body with a knife can do both. Pick another knife default. Test: test_throwing_knives at a body.
6. features.ini: `gate_lines` and `no_swat_radio` (level patches) have no line, so the installer cannot show them
   (from the a3-levels review).
