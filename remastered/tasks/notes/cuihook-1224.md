# cuihook-1224 (from swarm-next 618e8108, 2026-12-24) - second shift stopped 17:30

## Done in code (item 1 proven in game; item 2: see Results)
1. **quick_items = no:** items.rs cui_hook (CUI_PTR / CUI_FRAMES) is installed in lib.rs whenever NAV is set, no longer inside the
   QuickItems block. By reading: without it checkpoint.rs waited for 10 mission frames that never came (F9), the play time and the
   slow-motion meter stood still, F4 did nothing. checkpoint.rs is not edited.
2. **[Menu] CameraHooks=1** (build_mod.py ini + comment), 0 = stock camera: skips the whole camera block in lib.rs, the SetFov hook
   (fov.rs, with its two Graphics rows) and the keyhole. c47turn reads the same key from the c47menu.ini beside it and leaves out its
   follow-camera hook (fibre-wire camera, unlocked orbit, free look). F4 (HUD) and I (laptop) keep working: window.rs / lappage.rs no
   longer ask for FP_READY. With 0 these ini keys of the block are not read (defaults apply): FireModeLabel, HolsterDirect,
   HolsterTwoHanded; ScopeMove and BinoDistance are off.

## Results, 16:02-17:30 (swarm-next merged, plugins and test install rebuilt; all runs with C47_ALONE=0)
- test_quick_items_off: RED with c47menu built from swarm-next (UI object, meter, F4, F9 fail; the mission time counts there
  too, so that check proves nothing), GREEN with this branch.
- PASS: test_camera_keys --fp-off, test_controller_game --menus-off and --no-menukeys, test_pad_mission, test_second_wind.
- test_camera_hooks_off: 9 of 10 checks ok, one FAIL: with CameraHooks=0 the code at 0xfd9b030 is patched. By reading (not
  traced in game) that is c47turn's NoActionBreak (GP_SITE, fibre wire), not a camera hook; c47menu's camera hook FPQ_SITE
  uses the same address. The test now sets [Garrote] NoActionBreak=0. NOT GREEN YET after that change.
  Its first run died on copying over plugins Windows still had mapped: each run has its own folder now.
- NEVER RUN (game slots were full): test_keyhole, test_crouch, test_death_grace, test_settings_launcher, test_first_launch.

## Next steps
1. test_camera_hooks_off. If 0xfd9b030 is still patched with 0, the reading above is wrong: find the owner before merging.
2. The five tests never run. A failure counts only after a second run without C47_ALONE.
