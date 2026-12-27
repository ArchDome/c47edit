# keyhole (branch `keyhole`) - peek through a keyhole (owner 12-23)

Newest first.

STATUS 12-23 (before the owner's reboot): done and committed, nothing running. Ready for the coordinator to merge
(test_keyhole PASS 15/15 on the merged build, mutate proven, test_signatures PASS). Nothing to resume unless main moves
again: then merge main, build_plugins + lint_plugins, run test_keyhole once. Open items: see "Open" below.

## 2026-12-23 evening: Antigravity nits (branch keyhole-nits)
- fp_record calls kh_view only outside first person (FP_DATA null or 0); in first person fp_clamp's call at its end is
  the only one, so [9] / [19] count once per frame. FpTwice=1 = the old double call (mutate). test_keyhole step 14:
  frames set per overlay frame 1.00 in the default view and in first person; first-person peek camera past the door.
- kh_start refuses when prompt_ok is false (cutscene, load / restart, 47 dead): no one-frame peek before kh_check
  ends it. Not covered by a headless step (no cutscene / death state that keeps the rest of the test usable).
- Proof: test_keyhole PASS 16/16; mutate FpTwice=1 red on once_per_frame only.

## 2026-12-23 review fixes (coordinator's blind review of 167002e2)
- Door normal: the door's own horizontal axes (both signs); the 45 deg diagonals only when the rows lie within ~6 deg
  of 45 deg in world space (DDoor12_03). Then the ~23 deg facing check against that one normal. (Diagonals=1 = the old
  always-8 snap, for the mutate.)
- kh_check (every camera frame and overlay frame while peeking): a load / restart / another 47 (CK_PHASE, SV_LOADING,
  RS_STATE, hero pointer) ends it QUIETLY (our crouch flag dropped, crouch_set not called: his slots belong to the old
  47) - reason 9; a cutscene (cs_playing) - 7; death - 4; health / armour (+0x3024 / +0x3028) below their value at the
  start - 8. kh_view skips cutscenes.
- Door scans back off after 4 empty scans in a row: then only a K press or every 30 s.
- Each listed door's vtable is checked (DOOR_VTS) before its geometry's 0x190 is called.
- Movement keys: Hitman.cfg's WalkForward / WalkBackWard / WalkLeft / WalkRight / TurnLeft / TurnRight, the last
  <Mapping> of each (all its keys, extended bit 8), read at every peek start; W A S D + arrows if unreadable.
- HUD: hidden while peeking through F4's switch (hud_hide.rs HUD_OFF / hud_key), restored after.
- Save screen: its key (SV_KEY) ends the peek. NOT saves.rs sv_menu_open(): it is a "may it open" check that shows
  messages (MSG_PRO), not a pure query. The mask draws after sv_swap + sm_frame (no mask in save thumbnails); it
  disables GL_ALPHA_TEST too.
- Wall ray: from 3, 8 ... 23 cm past the door plane along the normal for Past + 15 cm; a hit nearer the plane than 25 cm
  is the door's own panel / frame (DDoor12_03 stopped the first version's ray at 12 cm), so it tries further out; a
  real hit keeps the camera 15 cm in front of it. Test: Past 30 m in the meeting room -> hit 6.98 m, camera 6.83 m.
- Hitman.cfg: the folder of hitman.exe first (GetModuleFileNameA(NULL)), else two folders above the plugin ini (the
  test copies keep the ini in tools/test-results/..., where the old path found no cfg).
- Prompt (Antigravity review of b31f9392): CAN (door in range) is cleared whenever the prompt may not show - no 47,
  out of the mission (menu pointer, laptop, console), cutscene, load / restart, 47 dead. Before, it was only refreshed
  in the mission, so the last "in range" stayed and the prompt drew over the pause menu etc. [31] = prompt frames.
- test_keyhole steps 7-13 + MUTATE switches HideHud, MoveKeysFromCfg, EndOnHurt, WallCheck, Diagonals, PromptClear
  (EndOnLoad exists, but step 12 is informational: not judged).
- Proof (12-23, 7e935990, again on the merged build): test_keyhole PASS 15/15; mutate.py proven (Sabotage, HideHud,
  MoveKeysFromCfg, EndOnHurt, WallCheck, Diagonals, PromptClear each red, each on its own step); test_signatures PASS.
  Values: camera (-4799, 184, 4132) -> (-4746, 104, 4129), 30 cm past the
  door; hole std 18.7, differs from before by 122.2, mask edges 0.0; clamp +-25 / -15; TurnLeft (key 1, from
  Hitman.cfg: 6 actions read) ends it, reason 2; hp 150 -> 140 ends it, reason 8; patdown door (axis-aligned) 35 deg
  off = no door in range, 10 deg off = normal (0, 1); console: in range 0, prompt frames 785 -> 785, back after;
  F5 / peek / F9: the peek ended with reason 9 (load) - so the load end did run, though the step is not judged.
  Door geometry vtable 0x0febfe48 (test_signatures row added).
- Test notes: the prompt's 200 ms check runs on GetTickCount and lockstep runs faster than the wall clock, so after a
  teleport / turn the test waits on the wall clock (tc.run) before reading keyhole[12]. The street side of the patdown door is the pimp's frisk box (it turns 47 round); Esc has no pause
  menu in a level loaded from the command line (test_esc_menu), so the prompt step uses the console (scan 0x29).

## 2026-12-23 prototype
- `plugins/c47menu/src/keyhole.rs` (new). One call each in first_person.rs (fp_record + fp_clamp: `kh_view`),
  fov.rs (fv_setfov: the peek's angle), window.rs (`kh_msg`), overlay.rs (`kh_draw`), lib.rs (mod + `kh_init`).
  No change in c47turn (camera.rs untouched).
- ini `[Keyhole]` (build_mod.py), feature `keyhole` (features.ini, on): Enabled, Key (75 = K), Fov 40, YawMax 25,
  PitchMax 15, Past 30, Eye 100, Range 110, Side 160, Crouch 1, SpottedPercent 5, Sabotage (tests' MUTATE).
- Test: `tools/tests/test_keyhole.py` (C1_4 garden, meeting-room DDoor at x -4776). Probe: `tools/scratch/keyhole_probe.py`
  (lists a level's doors with world matrix).

### Proof
- test_keyhole PASS 9/9 (C1_4): door found in range; K starts the peek; the camera goes from 47's side
  (-4799, 184, 4132) to (-4746, 104, 4129), past the door plane (x -4776); the far room DRAWS (hole std 18.7, differs
  from the third-person view by 122; the room's carpet, chairs and drawer cabinet are in the shot); the mask's edges
  are black (0.6); the mouse clamps at yaw +-25.00 and pitch -15.00; 47's heading did not change; W ends it (reason 2)
  and the camera is back on 47's side; K twice toggles (reason 1). Shots: tools/test-results/keyhole/.
- mutate.py keyhole: proven ([Keyhole] Sabotage=1 -> 6/9, red).
- Room culling is NOT a problem: Glacier draws the far room from the camera position alone.

### Findings
- Door normal: NOT the door's own axes alone. C1_4's DDoor12_03 sits in a wall along z, but its matrix rows are at
  45 deg ((-0.71, 0, 0.71) / (0.71, 0, 0.71)). The normal is picked from 8 directions in the door's frame (axes and
  diagonals), whichever is closest to 47's facing, and he must face it within ~23 deg.
- Door geometry world matrix (vfunc 0x190): C1_4's doors are all axis-aligned; the 3x3 rows 0 / 2 are the two
  horizontal axes (row 1 = up), so the row-vs-column question does not matter for them. SafeDoor01_00 is rotated
  (row 0 vertical): skipped by the "horizontal axis" test, fine (it's a safe).
- The door's pivot sits near its TOP: C1_4 meeting-room door y 279 with the garden floor at 13 (266 cm). The height
  gate is 400 cm.
- 47 exists before the level's doors are registered: the first scan found 0 doors. An empty list rescans every 1 s and at once on a key press.
- Camera override: the camera set call (FP_HOOK 0xfce7ea1) sees every view, third person too; the view matrix is
  rows forward / up / right at [ebp-0x104], position at [ebp-0x68]. The right row's sign is taken from the engine's
  own matrix each frame (P_SIGN).
- Mouse: the WM_MOUSEMOVE delta of sysinterface +0xa95 / +0xa99 is taken and put back, so 47 and c47turn see no
  mouse while peeking.

### Open
- Context-menu entry "Peek through keyhole": the menu's entries come from the level's ZGEOM_Actions; adding one is
  its own RE task. For now: the key, and an on-screen "Peek through keyhole (K)" prompt while a door is in range (`c47menu_keyhole[12]`).
- Suspicion: the peek only ENDS when a watcher's suspicion of 47 passes SpottedPercent. Making the peek itself
  grounds for suspicion needs a factor in suspicion.rs rate() (owned by the suspicion work), e.g. "crouched at a
  door" like the crouch / sneak stance factors.
- (Done in the review fixes: the signature row, hiding the HUD, the wall ray.)
