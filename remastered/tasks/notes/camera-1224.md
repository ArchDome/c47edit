# Camera floor, tower guards, third-person recoil (branch camera-1224, 2026-12-24)

Jobs 10, 14 and 11 (third-person half) of ready-jobs-1224.md. Tests: tests/test_camera_floor.py, tests/test_recoil.py.

## Job 10: the zoomed-out camera and the pavement (C1_4)
- **The fault as reported (camera under the pavement) does not happen on the current build.** Far zoom, fully up, 360 deg,
  6 spots at the kerb: the camera is 15 cm over the ground (lowest 6 cm). first_person.rs `fp_clamp_ray` (one ray from the
  game's camera spot to our lowered one, 15 cm margin) does that. With that ray blinded (`--red`,
  FirstPersonWallMask=0) the camera is 4..41 cm UNDER the ground in nearly every upward view.
- **What was left:** beside the kerb the one ray goes down past the edge. The camera ended 4 cm below the pavement's top
  and 1-3 cm from the kerb's face. The renderer draws from 5 cm on (RenderOpenGL 0xfb98a40 raises the level's 0.1), so
  the face is cut open there. Over the shoulder one view in a run could also end 10 cm under the pavement.
  4-5 of 368 views per run. On the two screenshots taken there no hole could be seen (only sky, trees and 47).
- **Fix:** camera.rs `cg_frame`, hook at HitmanDlc 0xfce7ea9 (behind the first-person hook, before the camera set call):
  five rays straight down (the spot and 8 cm round it) from the game's own camera height; the camera goes up to 12 cm
  over the highest ground, never above the game's height. ini `[Menu] CameraGround=1` (0 = before).
- An offline trap: a camera out over the road (y -20) can be lower than the pavement (y 0) with nothing wrong.

## Job 14: C1_4 tower guards don't fall off - NOT the pathfinder boxes, level left alone
- **What stops the body is the tower's own visible parapet** (GuardTower_01 / _02): floor y 400, wall 1 m high (top y 500),
  50 cm thick, on all four sides. Bodies come to rest against its inner face (toward +z: z 9294, face at 9300;
  toward +x one lay with an arm or leg up to 24 cm onto the wall top).
- **The boxes do nothing.** Test copies of the level with the two `pathfinder_pos` boxes 50 m up, with the room bound
  `InsideBound03` 50 m up, and with both: the same pushes end on the same spot within 1-3 cm (both guards, +x and +z).
- **A real shot can't throw him over.** The push the game hands to BecomeRagDoll (0xfe009f0, vec6: hit spot, push) is
  200 long for the Beretta 92 and for the R93 sniper rifle alike, nearly flat (36 / 17 up). In both shots the guard
  dropped inside the tower. Three times that push plus a strong lift (600 out, 500 up) still ends inside.
- Level data, rays out of the tower at y 520 / 570 / 620: +x and -x are open. Across the +z / -z openings lie the undrawn
  room bounds InsideBound03 / 04 and a `Gate14` face. No body cleared the parapet in any run, so whether those would stop
  one that does is NOT known: check it first if the fall is ever built.
- Only Tower1 was hit in the real-shot probe (Tower2: 12 shots, no hit, not looked into; the shotgun hit neither).
- **To make them fall is a design choice:** a stronger, upward push when a guard on a tower is shot (plugin), or a lower
  parapet (level art). Neither is built.
- Probes: tools/scratch/tower1224/ (not committed).

## Job 11, third person: recoil by kind of gun (switch `recoil = no` unchanged)
- recoil.rs: a table of 8 groups (pistols, heavy pistols, SMGs, assault rifles, sniper rifles, shotguns, machine guns,
  none), each an up and a sideways factor on RecoilDeg. `hand_group(hero)` = the group of the gun in 47's hand,
  `kick(group, deg)` = (up, side) for one shot, side random left or right. first_person.rs can call the same two.
- camera.rs: each shot adds the kick to the third-person camera's height and side offset; both settle back. The aim does not
  move. Limits: 8 deg up, 3 deg sideways. Also fixed: F1 during a kick could put back the wrong view's height.
- Measured (test_recoil, C1_2, RecoilDeg 15): silenced Beretta 1.50 deg up a shot, sideways -0.32..0.33 (7 left, 5 right);
  MP5 0.75 up, -0.61..0.60 (13 left, 7 right), a held burst moves the camera 5.7 cm sideways at most; Recoil=0: nothing.
- Old build, same shots: one kick (1.5 deg) for every gun and no sideways value; the camera rose 5.5 cm (Beretta) and
  20.9 cm (held MP5; now 16.5). Its export has 2 values, so test_recoil's other columns are meaningless there.
- The factors are guesses for the owner to judge. Only the Beretta and the MP5 were tried in the game.

## Test results (fresh build of this branch, 2026-12-24 08:00)
- camera_keys, free_look, camera_modes, freelook_run, garrote_camera, keyhole: 6 of 6 pass. compile_check C1_4: all OK
  (the level is unchanged by this branch).
- A rebuild in a worktree needs PYTHONPATH = the main checkout's sibling "mind palace/tools" (worktree_setup.py sets it).
