# UI / menus / camera session notes (worktree menus-gfx)

Newest first.

## 2026-12-02 (007 ship failures)
- `b089971`:
  - The default view is classic centred again (`ThirdPersonMode=1`, the owner's call). From classic, F2 goes to
    cinematic, then over the shoulder.
  - Fixed six of the ship's failing tests:
    - test_take_menu_lock and test_controller_game failed because of the over-the-shoulder default. They pass
      again unchanged.
    - test_options_pages: the "More settings" row moved down under the 16 key rows.
    - test_messages: fast forward is Left Alt now, not T.
    - test_wheel_items: the row order depends on the installed gun choice.
    - test_disguise_drag: retimed for c47turn's DisguiseHold=50.
  - All pass.
- `ffdcc53`: test_first_person_run uses F1; test_take_clothes runs its plugin copy with ThirdPersonMode=1.

## 2026-12-01 night (playtest 007 batch)

### Done
- **A, respawn defaults** (`b697a2f`): Easy unlimited (ini `RespawnsEasy=-1` = a count of 9999 that the death line
  doesn't show), Normal 5. `Respawns=0` stays (engine bug). The new-game rules panel says "Respawns: unlimited" /
  "5 per mission" plus "Can be changed mid-campaign; trophies follow the lowest one". test_newgame passes.
- **B1 + B2, L/R modifier bindings and Ctrl+= / Ctrl+-** (`9e855e2`): bindings stored as L/R Shift/Ctrl/Alt (0xa0-0xa5)
  now fire for the quick-item slots, Take clothes, Drag, bullet time, dual key and Restart, including
  WM_SYSKEYDOWN (`window.rs key_hit`). keys.rs still keeps Ctrl from the game, but sets `c47menu_keys[3]` while it is
  held, and c47hud reads it, so Ctrl + = / - sizes the HUD again. test_lr_modkeys (new), test_action_keys,
  test_quick_restart, test_take_clothes pass.
- **B3, the centre dot Off → On from the in-mission Options** (`7f46f2f`): dropping the HUD pointers (a pause, or a new
  CUI) while we hid the dot marks it for recovery, and the next scan takes a hidden CrossHair as ours. Test export
  `c47menu_hud_dot`. Note: `c47menu_hud`'s bits stop updating once nothing is ours (hud_frame's early return), so
  tests read the dot through `c47menu_hud_dot`. test_options_ingame (now starts with CenterDot=0) passes.
- **B4, pad in missions** (`1b7a576`): the pad's posted keys carry `PAD_TAG` (lParam bit 26), and keys.rs passes
  them on, so D-pad Down's map key is no longer the DualKey's Ctrl and Back is no longer Drag. Tap key-ups now go out
  60 ms later. test_pad_game (new) passes. Posted keys open no in-mission laptop in the harness (F1 doesn't either),
  so whether the map and laptop actually open is up to the owner. In the test cfg ShowMap is SCode 50 (M) and
  ShowLaptop is 59 (F1) / 48 (B).
- **C, brief focus loss** (`bb73fbf`, `focus_hold.rs`): WM_ACTIVATEAPP(0) / WM_ACTIVATE(0) / WM_KILLFOCUS are held
  back after our own key releases. Back within `FocusGraceMs` (1500), they are dropped along with the matching
  activation. While a screenshot tool is in front (ScreenClippingHost / SnippingTool / ShareX / Greenshot /
  Lightshot / ScreenSketch) they wait up to 60 s. **Unverified**: which of those messages opens the pause menu. The
  hidden-desktop game opens no menu even when they are delivered, so the owner should check Win+Shift+S in
  playtest 007.
- **D, camera keys** (`099fe25`):
  - F1 = first person; F2 = over the shoulder (the default) → classic centred → cinematic; V = close / medium / far;
    H = the other shoulder (slides over ~110 ms); I = laptop.
  - Cinematic = the classic view plus tank controls (A / D post TurnLeft / TurnRight).
  - All five keys are in the Item keys panel (16 rows now) and in the ini.
  - Far is lowered (negative lift), because the view direction is set before the offset: a higher camera put 47's
    shoes at the screen edge. See test-results/camera_keys_far.png and camera_keys_classic_far.png.
  - Tests: test_camera_keys (new); test_camera_modes and test_first_person rewritten; the other first-person tests
    press F1 instead of V V.

### Open / findings
- **E, fire mode (X): not done.**
  - X = ToggleWeaponMode sends the item in hand (hero+0x4c) the state message 0xb (IS_ACTION; vfunc 0x4a8,
    HitmanDlc 0xfde7102).
  - It works: the UZI fires 14 shots in 1.5 s, then 1 after X, then 14 again (`scratch/firemode_probe2.py`).
  - Where the mode is stored is still unknown:
    - the item, the hero and two pointer levels from both show only ring-buffer indices and animation data;
    - the weapon template's `ENUM Operation={Manual,Semiauto,Fullauto,Fullauto3}` (property string 0xfeedecc) was
      not found changing in any heap block shaped `mag, Operation, ref, muzzle` (`scratch/firemode_probe4.py`).
  - Next: find the code reading Operation (the fire path near "AutoFireWeapon", 0xfdf408e), or hook the IS_ACTION
    handler.
  - Sound: the script native PlaySound is actor vfunc 0x8e4(name pattern) (0xfdff5d0); the click's name is still
    to find.
- **F2 was the stock ShowStatus key** (cfg SCode 60). The camera mode key now keeps it from the game in missions.
- The in-mission laptop has no inventory page that I could find (StateEquipment is the briefing's gear shop), so I
  only opens the laptop.
- The stock trigger cameras (`StaticActivationCamera`: `MSG Activate=StaticCamera_Activate`, `lPriority={LOW,HIGH}`,
  `lUseWhen={ALWAYS,CARRYINGBODY}`) are switched on by the level's own messages in every mode. There is no
  "ToggleCamera" action in HitmanDlc (the spec assumed one; the scripts' `Dialog.ToggleCamera` is the dialog camera).
- test_options_pad fails at "keys screen up" on main's sources too (not from today's changes).
- test_messages holds T for fast forward, which has been Left Alt since playtest 006 (a stale test).
- test_real_loader runs the test install's plugins (the 21:00 build), so it fails until that install is refreshed.
