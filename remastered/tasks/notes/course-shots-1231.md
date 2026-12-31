# Why shots at the course's targets miss (builds 7, 8, 9; read 12-31)

Source: `course_real_shots_bend1.log` of b7, b8, b9 (join-11h2, tools/test-results/j11h2) and the pictures of the b9 run
(tools/test-results/course_real_bend1/run.mp4.frames; b7's and b8's are overwritten). Code read at 069e7023d. No game was run.

## Verdict
In build 9 no logged bullet left the line muzzle -> crosshair point (worst 0.48 deg). Its reds are mostly the test's own: it clicks with
the crosshair on a wall, or on a target that has just gone down. The test asks "is the target free?" with a ray from 47's body, 150 cm
up (`first`, test_course_real_shots.py:193), not from the eye; his eye is up to 60 cm away from there.

| build | misses | crosshair on a wall / frame (c) | target already gone (b) | bullet not to the crosshair (a) | not explained |
|---|---|---|---|---|---|
| b7 | 17 | 2 | 3 | 9 (6 sideways with a folded gun, 4 of them also covered; 1 off the point; 1 way blocked; 1 click lost) | 3 (A_01) |
| b8 | 21 | 8 | 2 | 9 (6 turned off by the learnt barrel; 3 way blocked) | 2 (B_01) |
| b9 | 20 | 14 | 5 | 0 proven | 1 (C_03) |

Dummies are counted too (b7 1, b8 2, b9 1). The crosshair point within 20 cm of the aim point: b7 26 of 30 hit, b8 30 of 37, b9 31 of 33.
Crosshair point more than 20 cm short of it: b9 1 of 12 hit.

## Proven by the numbers
- **c**: the plugin's crosshair point lies on the line of view (under 1 deg) but 20 to 450 cm before the target. B_01 / B_03 / B_04 / B_05: 47
  stands with his nose at WallProp_05 (face z = 800, eye 5 to 35 cm from it). The b9 pictures show a black wall filling the middle. A_02's first
  shot is always at WallProp_01's face (x -3150), C_05's at WallProp_08's (x -3840).
- **b**: the crosshair point lies 7 to 145 cm BEHIND the aim point, and the target's "missed" line comes with the shot. The b9 pictures show A_02
  lying down. A_02 is lost this way every time: first shot into the wall, the walk to the planned spot, 3.5 to 4.6 s later it is down.
- **a2**, only b8: own direction within 1.2 deg of the point, turned 4.8 to 6.1 deg away. Not seen again in b9 (first-bend-6).
- **a3**, still in b9's code: eye's way free, muzzle's way blocked. b8 D_02 at 181.53: crosshair point on the target, a crate 22 cm before the
  muzzle. b7 C_06 at 164.87: wall 34 cm before the point. b9 had it once (D_02, 180.00, crate at 12 cm), but the target was already down.
  first_bend.rs:334 (`Shot::Wall => return None`) leaves such a shot stock on purpose. b8 RRDummy4 (2 shots, C_03's panel 22 to 24 cm
  before the muzzle) looks the same; what stood there was measured 0.5 s after the shot, so that one is likely, not proven.
- **One click, two rounds**: b7 0, b8 3 (B_01, B_03, B_03), b9 6 (B_01, B_03, B_05, D_01, B_05, C_03). Every one with a bullet line had the gun
  20 deg or more off. It came with first-bend-4's "a tap that waited fires as our own click" (first_bend.rs:402). b7 instead lost a click (RRDummy2).

## Not proven
- b9 C_03 at 71.13: crosshair on the red X2 (picture), folded gun, bullet turned 46.7 deg to the point 25 cm away, the ray meets the panel, one round
  gone, no hit counted, none refused. The white puff on the panel's shoulder in the picture is at the muzzle's place, not at an impact. Guess:
  a bullet turned over 35 deg does not fly the turned way on its first step. No shot in the three logs proves that it does: the only
  hit of that kind (C_03, 165.20) fired two rounds.
- Why two rounds leave: the old press and our own click may both fire. Guess.
- Single shots with no bullet line: 8 / 14 / 10 per build. The plugin did not look at them or returned early; most hit. b7 A_01 x3 and b8 B_01 are among them.
- b9 B_04 (49.81) and D_01 (81.66) have no bullet line either: "covered" comes from the picture.

## Not in the logs
Time from click to bullet (only: the round is gone within 18 game frames), fps, and whether the target was up in the bullet's frame.
A second game: the master log names none running when each of the three runs started; later ones are not logged. The test steps the game
frame by frame, so load should not change the aim (read, not measured). The angle of 47 at the click was 1.2 deg or less off in every miss.

## Cures
1. Test: before the click, one ray from the eye along the view must meet the target, and the target must still be up in that frame; else step or
   go to the planned spot, no shot. Shoot A_02 from its planned spot only.
2. Mod, for the player's own shots (a3): at `Shot::Wall` in first person, start the bullet on the line eye -> point, as far ahead as the muzzle, and send it to
   the point. fp_gun.rs:388 `fg_start` already moves a start. Third person stays as it is. It changes a rule made on purpose: the owner's or
   coordinator's choice.
3. Mod: one click = one round. Log first (below), then cure.

## One log line that settles the rest
Per click: the differences of c47menu_fb [0] [1] [2] [3] [4] [5] [6] [23] [27] and c47menu_fb2 [0] [2] [4], fb [31], the target's +0x42 at the click and at
the bullet, and a new counter in crs_fire_msg (courses.rs:289) of 47's own hits that reached a target.
- C_03: counter +1 = the target ignored a real hit; 0 = the bullet never got there.
- Two rounds: [23] +2 with fb2 [0] +1 = the old press fired as well as our click.
- No bullet line: [23] +0 = the plugin never saw the bullet; [3] +1 = it left it alone.

## Every shot
short = aim point's distance minus the crosshair point's, from the eye, cm (+ = something stands before the target, - = the view goes past where it was).
vs xhair = bullet against muzzle -> crosshair point, deg. own = the game's own direction against the same line, before our turn. off = the test's aim
error at the click, across / up, deg. gap = s since the last click. folded is logged from b8 on. "-" = not logged. The targets do not
walk; whether one was going down is only known from "short" and the "missed" line.

| build | try | t s | target | result | dist cm | off | short | vs xhair | own | bent | folded | gap | rounds | cause of the miss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b7 | 1 | 18.81 | RRDummy1 | hit | 244 | 0.44/0.30 | - | - | - | - | - | 27.66 | 15>14 |  |
| b7 | 1 | 25.48 | A_01 | MISS | 337 | 0.26/0.32 | - | - | - | - | - | 6.21 | 14>13 | ? no bullet line logged |
| b7 | 1 | 27.41 | A_01 | MISS | 338 | -0.40/0.02 | - | - | - | - | - | 1.93 | 13>12 | ? no bullet line logged |
| b7 | 1 | 29.53 | A_01 | MISS | 293 | -0.10/0.18 | - | - | - | - | - | 2.12 | 12>11 | ? no bullet line logged |
| b7 | 1 | 30.68 | A_02 | hit | 180 | 0.15/-0.31 | - | - | - | - | - | 1.67 | 11>10 |  |
| b7 | 1 | 32.48 | A_03 | hit | 111 | 1.02/-0.46 | - | - | - | - | - | 1.80 | 10>9 |  |
| b7 | 1 | 34.13 | A_04 | hit | 221 | -0.19/-0.35 | +5 | 0.00 | 0.0 | 0.0 | - | 1.62 | 9>8 |  |
| b7 | 1 | 35.61 | A_05 | hit | 287 | 0.29/0.78 | +12 | 0.00 | 0.0 | 0.0 | - | 1.52 | 8>7 |  |
| b7 | 1 | 36.48 | RRDummy2 | hit | 259 | -0.14/-0.56 | +37 | 0.00 | 0.0 | 0.0 | - | 0.87 | 7>6 |  |
| b7 | 1 | 37.46 | B_01 | hit | 347 | 0.17/-0.06 | +4 | 0.00 | 0.0 | 0.0 | - | 0.95 | 6>5 |  |
| b7 | 1 | 38.48 | B_02 | hit | 229 | -0.41/-0.26 | +5 | 0.00 | 0.0 | 0.1 | - | 1.05 | 5>4 |  |
| b7 | 1 | 44.68 | B_03 | MISS | 309 | 0.19/-0.20 | +189 | 105.91 | 105.9 | 0.0 | - | 5.68 | 4>3 | a1 stock bullet sideways, gun folded (cured in b8) + c covered |
| b7 | 1 | 46.46 | B_04 | MISS | 322 | 0.11/-0.01 | +312 | 45.11 | 45.7 | 0.0 | - | 1.79 | 3>2 | a1 stock bullet sideways, gun folded (cured in b8) + c covered |
| b7 | 1 | 47.61 | B_04 | hit | 336 | 0.52/0.50 | +21 | 0.00 | 0.0 | 0.0 | - | 1.67 | 2>1 |  |
| b7 | 1 | 49.74 | B_05 | MISS | 458 | -0.09/-0.06 | +6 | 116.47 | 116.5 | 0.0 | - | 1.61 | 1>0 | a1 stock bullet sideways, gun folded (cured in b8) |
| b7 | 1 | 57.39 | B_06 | MISS | 669 | 0.34/-0.16 | +14 | 0.00 | 1.0 | 1.0 | - | 7.65 | 15>14 | b gone |
| b7 | 1 | 58.26 | B_07 | hit | 676 | 0.05/0.28 | +7 | 0.00 | 0.0 | 0.0 | - | 1.34 | 14>13 |  |
| b7 | 1 | 59.39 | B_08 | hit | 668 | -0.02/0.05 | +4 | 0.00 | 0.0 | 0.0 | - | 1.14 | 13>12 |  |
| b7 | 1 | 60.46 | B_09 | hit | 612 | 0.34/-0.02 | +5 | 0.00 | 1.0 | 1.0 | - | 1.05 | 12>11 |  |
| b7 | 1 | 64.61 | C_01 | hit | 381 | -0.64/0.01 | +329 | 176.01 | 176.0 | 0.0 | - | 4.20 | 11>10 |  |
| b7 | 1 | 66.01 | C_02 | hit | 396 | -0.71/-0.02 | +351 | 175.85 | 175.8 | 0.0 | - | 1.41 | 10>9 |  |
| b7 | 1 | 67.27 | C_03 | hit | 101 | -0.67/-0.42 | -154 | 28.53 | 28.5 | 0.0 | - | 1.21 | 9>8 |  |
| b7 | 1 | 68.59 | C_04 | hit | 205 | 0.14/-0.03 | +6 | 0.00 | 0.0 | 0.0 | - | 1.34 | 8>7 |  |
| b7 | 1 | 69.53 | RRDummy4 | hit | 711 | -0.71/0.00 | +6 | 0.00 | 1.0 | 1.0 | - | 0.91 | 7>6 |  |
| b7 | 1 | 70.34 | C_05 | hit | 391 | 0.46/0.46 | +7 | 0.00 | 0.0 | 0.0 | - | 0.87 | 6>5 |  |
| b7 | 1 | 71.81 | C_06 | hit | 367 | 0.30/0.51 | +7 | 0.00 | 0.0 | 0.0 | - | 1.47 | 5>4 |  |
| b7 | 1 | 73.73 | D_01 | hit | 491 | 0.14/0.07 | +6 | 0.00 | 0.1 | 0.1 | - | 1.88 | 4>3 |  |
| b7 | 1 | 74.66 | RRDummy3 | hit | 432 | 0.09/-0.03 | +39 | 0.00 | 0.0 | 0.0 | - | 0.93 | 3>2 |  |
| b7 | 1 | 75.48 | D_02 | hit | 117 | 0.04/-0.32 | -61 | 8.84 | 8.8 | 0.0 | - | 0.85 | 2>1 |  |
| b7 | 1 | 76.48 | D_03 | hit | 370 | -0.22/0.03 | +5 | 0.00 | 1.3 | 1.3 | - | 1.00 | 1>0 |  |
| b7 | 1 | 80.07 | D_04 | hit | 118 | 0.07/-0.29 | -39 | 0.00 | 0.4 | 0.4 | - | 3.55 | 15>14 |  |
| b7 | 2 | 106.87 | RRDummy1 | hit | 155 | 0.24/0.60 | - | - | - | - | - | 26.85 | 15>14 |  |
| b7 | 2 | 112.28 | A_01 | hit | 352 | 0.29/0.57 | - | - | - | - | - | 5.41 | 14>13 |  |
| b7 | 2 | 115.01 | A_02 | MISS | 190 | -0.37/-0.12 | +65 | 0.00 | 0.0 | 0.0 | - | 2.21 | 13>12 | c covered |
| b7 | 2 | 119.48 | A_02 | MISS | 139 | 0.08/-0.07 | -24 | 0.00 | 0.2 | 0.2 | - | 4.46 | 12>11 | b gone |
| b7 | 2 | 120.08 | A_03 | hit | 232 | -0.00/0.26 | +1 | 0.00 | 0.1 | 0.1 | - | 1.12 | 11>10 |  |
| b7 | 2 | 121.73 | RRDummy2 | MISS | 69 | 0.28/-0.03 | - | - | - | - | - | 1.13 | 10>10 | a4 click lost, no round left |
| b7 | 2 | 122.73 | A_04 | hit | 292 | 0.18/0.10 | +5 | 0.00 | 0.0 | 0.0 | - | 1.49 | 10>9 |  |
| b7 | 2 | 124.14 | A_05 | hit | 300 | 0.21/0.06 | +298 | 168.16 | 168.1 | 0.0 | - | 1.45 | 9>8 |  |
| b7 | 2 | 127.20 | B_01 | MISS | 459 | 0.27/-0.13 | +421 | 45.96 | 46.0 | 0.0 | - | 2.53 | 8>7 | a1 stock bullet sideways, gun folded (cured in b8) + c covered |
| b7 | 2 | 130.48 | B_02 | hit | 314 | -0.28/-0.18 | +5 | 0.00 | 0.0 | 0.0 | - | 3.80 | 7>6 |  |
| b7 | 2 | 132.88 | B_03 | MISS | 313 | -0.22/-0.58 | +179 | 143.07 | 143.1 | 0.0 | - | 1.88 | 6>5 | a1 stock bullet sideways, gun folded (cured in b8) + c covered |
| b7 | 2 | 134.53 | B_03 | hit | 299 | -0.29/-0.18 | +18 | 0.00 | 0.0 | 0.0 | - | 2.13 | 5>4 |  |
| b7 | 2 | 135.53 | RRDummy2 | hit | 174 | 0.36/-0.11 | +43 | 0.00 | 0.3 | 0.3 | - | 1.00 | 4>3 |  |
| b7 | 2 | 136.39 | B_04 | hit | 307 | -0.28/0.77 | +7 | 0.00 | 0.0 | 0.0 | - | 0.87 | 3>2 |  |
| b7 | 2 | 138.19 | B_05 | MISS | 472 | -0.41/-0.01 | +5 | 104.95 | 104.9 | 0.0 | - | 1.32 | 2>1 | a1 stock bullet sideways, gun folded (cured in b8) |
| b7 | 2 | 142.39 | B_06 | hit | 616 | -0.25/-0.10 | +4 | 0.00 | 1.0 | 1.0 | - | 4.67 | 1>0 |  |
| b7 | 2 | 145.53 | B_07 | hit | 621 | -0.18/0.10 | +6 | 0.00 | 0.1 | 0.0 | - | 3.15 | 15>14 |  |
| b7 | 2 | 146.79 | B_08 | hit | 632 | 0.10/0.28 | +3 | 0.00 | 1.0 | 1.0 | - | 1.25 | 14>13 |  |
| b7 | 2 | 147.66 | B_09 | hit | 594 | 0.82/-0.34 | +5 | 0.00 | 1.1 | 1.1 | - | 0.87 | 13>12 |  |
| b7 | 2 | 153.46 | C_01 | hit | 385 | -0.08/-0.14 | +5 | 0.00 | 0.1 | 0.1 | - | 5.81 | 12>11 |  |
| b7 | 2 | 154.61 | C_02 | hit | 399 | -0.52/-0.06 | +2 | 0.00 | 1.2 | 1.2 | - | 1.19 | 11>10 |  |
| b7 | 2 | 156.15 | C_03 | hit | 99 | -0.72/0.08 | -149 | 49.30 | 49.3 | 0.0 | - | 1.53 | 10>9 |  |
| b7 | 2 | 158.20 | C_04 | hit | 108 | -0.04/-0.10 | -161 | 6.78 | 6.8 | 0.0 | - | 2.01 | 9>8 |  |
| b7 | 2 | 159.07 | RRDummy3 | hit | 298 | 0.26/0.52 | +42 | 0.00 | 0.0 | 0.0 | - | 0.86 | 8>7 |  |
| b7 | 2 | 160.40 | C_05 | MISS | 281 | -0.03/0.93 | +47 | 0.00 | 0.0 | 0.0 | - | 0.86 | 7>6 | c covered |
| b7 | 2 | 162.21 | C_05 | MISS | 306 | -0.23/0.61 | +299 | 163.82 | 163.9 | 0.0 | - | 1.81 | 6>5 | a stock line, not on the crosshair's point (old point fault) |
| b7 | 2 | 162.61 | C_05 | hit | 300 | -1.01/0.31 | +272 | 177.20 | 177.3 | 0.0 | - | 0.92 | 5>4 |  |
| b7 | 2 | 163.53 | RRDummy4 | hit | 651 | 0.24/-0.79 | +1 | 0.00 | 0.0 | 0.0 | - | 0.86 | 4>3 |  |
| b7 | 2 | 164.87 | C_06 | MISS | 296 | 0.06/0.67 | +7 | 0.00 | 0.0 | 0.0 | - | 0.87 | 3>2 | a3 muzzle's way blocked, eye's way free |
| b7 | 2 | 165.28 | C_06 | hit | 294 | 0.92/-0.02 | +264 | 178.92 | 179.1 | 0.0 | - | 0.93 | 2>1 |  |
| b7 | 2 | 166.53 | D_01 | hit | 637 | 0.00/0.06 | +3 | 0.00 | 1.0 | 1.0 | - | 1.20 | 1>0 |  |
| b7 | 2 | 171.07 | D_02 | MISS | 125 | 0.66/0.16 | -71 | 0.00 | 0.2 | 0.2 | - | 4.07 | 15>14 | b gone |
| b7 | 2 | 171.73 | D_03 | hit | 344 | 0.01/0.49 | +3 | 0.00 | 0.0 | 0.0 | - | 1.14 | 14>13 |  |
| b7 | 2 | 173.14 | D_04 | hit | 118 | -0.45/-0.62 | +4 | 0.00 | 0.2 | 0.3 | - | 1.45 | 13>12 |  |
| b8 | 1 | 18.68 | RRDummy1 | hit | 243 | 0.36/0.28 | - | - | - | - | - | 27.53 | 15>14 |  |
| b8 | 1 | 24.74 | A_01 | hit | 335 | 0.03/0.14 | - | - | - | - | - | 6.07 | 14>13 |  |
| b8 | 1 | 27.68 | A_02 | MISS | 348 | -0.42/0.12 | +73 | 0.00 | 0.5 | 0.6 | no | 2.48 | 13>12 | c covered |
| b8 | 1 | 31.21 | A_02 | MISS | 287 | -0.54/0.31 | -26 | 0.00 | 97.3 | 97.3 | no | 3.53 | 12>11 | b gone |
| b8 | 1 | 32.74 | A_03 | hit | 229 | 0.03/-0.42 | +3 | 0.00 | 0.0 | 0.0 | no | 2.05 | 11>10 |  |
| b8 | 1 | 34.60 | RRDummy2 | hit | 65 | -0.51/-0.12 | - | - | - | - | - | 1.82 | 10>9 |  |
| b8 | 1 | 35.81 | A_04 | hit | 288 | -0.60/-0.16 | +18 | 0.00 | 0.1 | 0.1 | no | 1.25 | 9>8 |  |
| b8 | 1 | 36.68 | A_05 | hit | 318 | -0.02/0.61 | +7 | 0.00 | 0.0 | 0.0 | no | 0.87 | 8>7 |  |
| b8 | 1 | 38.75 | B_01 | MISS | 461 | 0.05/-0.04 | - | - | - | - | - | 1.55 | 7>5 | ? no bullet line logged |
| b8 | 1 | 42.94 | B_01 | MISS | 207 | 0.07/-0.52 | - | - | - | - | - | 4.19 | 5>4 | ? no bullet line logged |
| b8 | 1 | 43.93 | B_02 | hit | 142 | 0.07/0.67 | +6 | 0.00 | 0.1 | 0.0 | no | 1.48 | 4>3 |  |
| b8 | 1 | 47.55 | B_03 | MISS | 314 | 0.17/-0.71 | +304 | 0.00 | 21.9 | 21.9 | yes | 3.13 | 3>1 | c covered |
| b8 | 1 | 48.67 | B_03 | hit | 287 | 0.05/-0.23 | +18 | 0.00 | 0.0 | 0.0 | no | 1.60 | 1>0 |  |
| b8 | 1 | 52.15 | B_04 | MISS | 315 | -0.01/0.17 | +8 | 5.68 | 0.0 | 5.7 | no | 3.00 | 15>14 | a2 turned 5-6 deg off by the learnt barrel (cured in b9) |
| b8 | 1 | 52.54 | B_04 | hit | 337 | -0.02/-0.80 | +31 | 0.00 | 0.0 | 0.0 | no | 0.92 | 14>13 |  |
| b8 | 1 | 54.41 | B_05 | MISS | 479 | -0.05/-0.19 | +469 | 0.00 | 0.1 | 0.0 | yes | 1.35 | 13>12 | c covered |
| b8 | 1 | 59.60 | B_06 | MISS | 656 | 0.17/-0.52 | +14 | 5.87 | 0.0 | 5.9 | yes | 5.18 | 12>11 | a2 turned 5-6 deg off by the learnt barrel (cured in b9) |
| b8 | 1 | 60.33 | B_06 | hit | 646 | -0.25/-0.45 | +5 | 5.87 | 1.0 | 4.9 | no | 1.20 | 11>10 |  |
| b8 | 1 | 61.40 | B_07 | hit | 645 | 0.00/0.10 | +6 | 5.46 | 0.0 | 5.5 | no | 1.08 | 10>9 |  |
| b8 | 1 | 62.73 | B_08 | hit | 632 | 0.07/0.30 | +5 | 5.44 | 0.0 | 5.4 | no | 1.33 | 9>8 |  |
| b8 | 1 | 63.59 | B_09 | hit | 591 | 0.66/-0.24 | +5 | 5.90 | 1.0 | 4.9 | no | 0.86 | 8>7 |  |
| b8 | 1 | 70.07 | C_01 | MISS | 402 | 0.05/0.05 | +6 | 6.64 | 0.9 | 5.8 | no | 6.00 | 7>6 | a2 turned 5-6 deg off by the learnt barrel (cured in b9) |
| b8 | 1 | 70.53 | C_01 | hit | 402 | -0.12/0.19 | - | - | - | - | - | 0.95 | 6>5 |  |
| b8 | 1 | 71.59 | C_02 | hit | 423 | -0.08/-0.08 | - | - | - | - | - | 1.07 | 5>4 |  |
| b8 | 1 | 73.00 | C_03 | hit | 97 | -0.20/0.41 | +5 | 0.00 | 0.2 | 0.3 | yes | 1.40 | 4>3 |  |
| b8 | 1 | 75.21 | C_04 | hit | 115 | 0.13/0.28 | +12 | 0.00 | 0.1 | 0.0 | yes | 2.26 | 2>1 |  |
| b8 | 1 | 76.08 | RRDummy3 | hit | 290 | -0.00/0.62 | +12 | 0.00 | 0.0 | 0.0 | yes | 0.87 | 1>0 |  |
| b8 | 1 | 79.60 | C_05 | MISS | 282 | 0.05/0.97 | +46 | 3.23 | 0.0 | 3.2 | no | 3.00 | 15>14 | c covered |
| b8 | 1 | 81.61 | C_06 | hit | 437 | -1.15/0.10 | +8 | 0.00 | 0.0 | 0.0 | no | 2.53 | 14>13 |  |
| b8 | 1 | 84.14 | D_01 | hit | 493 | -0.09/0.48 | +4 | 5.32 | 1.0 | 4.3 | no | 2.54 | 13>12 |  |
| b8 | 1 | 85.13 | RRDummy4 | hit | 464 | 0.01/-0.08 | - | - | - | - | - | 0.95 | 12>11 |  |
| b8 | 1 | 86.33 | D_02 | hit | 124 | 0.20/0.27 | +10 | 0.00 | 0.0 | 0.0 | no | 1.20 | 11>10 |  |
| b8 | 1 | 87.20 | D_03 | hit | 374 | -0.25/0.09 | +5 | 5.91 | 0.0 | 5.9 | no | 0.86 | 10>9 |  |
| b8 | 1 | 88.87 | D_04 | hit | 134 | -0.01/0.59 | +27 | 0.00 | 0.2 | 0.1 | no | 1.67 | 9>8 |  |
| b8 | 2 | 115.28 | RRDummy1 | hit | 152 | -0.33/0.99 | - | - | - | - | - | 26.46 | 15>14 |  |
| b8 | 2 | 120.54 | A_01 | hit | 350 | -0.05/0.06 | - | - | - | - | - | 5.27 | 14>13 |  |
| b8 | 2 | 123.41 | A_02 | MISS | 165 | 0.05/-0.07 | +59 | 0.00 | 0.1 | 0.0 | no | 2.35 | 13>12 | c covered |
| b8 | 2 | 128.00 | A_02 | MISS | 112 | -1.20/-0.02 | -23 | 0.00 | 39.5 | 39.5 | no | 4.58 | 12>11 | b gone |
| b8 | 2 | 128.75 | A_03 | hit | 208 | -0.77/0.06 | +1 | 3.17 | 0.1 | 3.2 | no | 1.27 | 11>10 |  |
| b8 | 2 | 131.46 | RRDummy2 | hit | 64 | 0.76/-0.95 | -16 | 0.00 | 0.2 | 0.0 | yes | 2.69 | 10>9 |  |
| b8 | 2 | 133.19 | A_04 | hit | 299 | -0.33/-0.05 | +5 | 0.00 | 0.0 | 0.0 | yes | 1.73 | 9>8 |  |
| b8 | 2 | 134.61 | A_05 | hit | 294 | 0.20/0.14 | +6 | 0.00 | 0.0 | 0.0 | no | 1.45 | 8>7 |  |
| b8 | 2 | 136.53 | B_01 | MISS | 411 | -0.41/-0.04 | +6 | 5.93 | 1.1 | 4.8 | no | 1.40 | 7>6 | a2 turned 5-6 deg off by the learnt barrel (cured in b9) |
| b8 | 2 | 137.88 | B_01 | hit | 344 | -0.19/-1.47 | +6 | 0.00 | 0.0 | 0.0 | no | 1.86 | 6>5 |  |
| b8 | 2 | 138.81 | B_02 | hit | 237 | -0.45/-0.25 | +5 | 4.82 | 0.1 | 4.8 | no | 0.94 | 5>4 |  |
| b8 | 2 | 144.53 | B_03 | MISS | 312 | -0.21/-0.23 | +307 | 0.00 | 46.5 | 46.2 | yes | 5.20 | 4>2 | c covered |
| b8 | 2 | 146.34 | B_04 | hit | 313 | -0.49/0.57 | +7 | 0.00 | 0.0 | 0.0 | no | 2.33 | 2>1 |  |
| b8 | 2 | 148.28 | B_05 | MISS | 470 | -0.04/-0.08 | +465 | 0.00 | 14.2 | 14.1 | yes | 1.42 | 1>0 | c covered |
| b8 | 2 | 152.73 | B_06 | hit | 667 | -0.17/0.10 | - | - | - | - | - | 4.93 | 15>14 |  |
| b8 | 2 | 153.93 | B_07 | hit | 668 | -0.02/-0.02 | +5 | 0.00 | 0.0 | 0.0 | no | 1.18 | 14>13 |  |
| b8 | 2 | 154.99 | B_08 | hit | 660 | 0.12/0.08 | - | - | - | - | - | 1.09 | 13>12 |  |
| b8 | 2 | 156.46 | B_09 | hit | 589 | -0.30/0.02 | - | - | - | - | - | 1.47 | 12>11 |  |
| b8 | 2 | 161.13 | C_01 | MISS | 371 | 0.23/-0.16 | +5 | 5.95 | 1.2 | 4.8 | no | 4.19 | 11>10 | a2 turned 5-6 deg off by the learnt barrel (cured in b9) |
| b8 | 2 | 162.81 | C_01 | MISS | 371 | -0.09/-0.20 | -2 | 6.06 | 0.2 | 6.0 | no | 1.68 | 10>9 | a2 turned 5-6 deg off by the learnt barrel (cured in b9) |
| b8 | 2 | 164.13 | C_02 | hit | 386 | -0.70/-0.09 | - | - | - | - | - | 1.80 | 9>8 |  |
| b8 | 2 | 165.15 | C_03 | hit | 92 | 0.10/0.15 | +6 | 9.83 | 0.2 | 9.6 | no | 1.05 | 8>7 |  |
| b8 | 2 | 167.34 | C_04 | hit | 118 | -0.00/0.44 | +14 | 0.00 | 0.3 | 0.2 | yes | 2.15 | 7>6 |  |
| b8 | 2 | 168.15 | RRDummy3 | hit | 285 | -0.08/0.60 | +40 | 0.00 | 0.0 | 0.0 | yes | 0.85 | 6>5 |  |
| b8 | 2 | 169.53 | C_05 | MISS | 271 | 0.80/0.24 | +46 | 0.00 | 0.0 | 0.1 | no | 0.87 | 5>4 | c covered |
| b8 | 2 | 171.41 | C_05 | hit | 414 | -0.11/0.07 | +5 | 0.00 | 0.0 | 0.0 | no | 2.40 | 4>3 |  |
| b8 | 2 | 172.59 | C_06 | hit | 406 | -0.02/0.06 | +7 | 5.03 | 0.0 | 5.0 | no | 1.15 | 3>2 |  |
| b8 | 2 | 174.01 | RRDummy4 | MISS | 717 | 0.04/-0.10 | +46 | 0.00 | 0.0 | 0.0 | no | 0.93 | 2>1 | a3 muzzle's way blocked, eye's way free |
| b8 | 2 | 174.93 | RRDummy4 | MISS | 717 | 0.03/-0.56 | +49 | 0.00 | 0.0 | 0.0 | no | 0.91 | 1>0 | a3 muzzle's way blocked, eye's way free |
| b8 | 2 | 177.53 | RRDummy4 | hit | 716 | 0.12/-0.10 | - | - | - | - | - | 3.07 | 15>14 |  |
| b8 | 2 | 179.60 | D_01 | hit | 510 | 0.03/0.09 | +6 | 5.33 | 0.0 | 5.3 | no | 2.09 | 14>13 |  |
| b8 | 2 | 181.53 | D_02 | MISS | 164 | 0.74/0.29 | +12 | 0.53 | 0.5 | 0.0 | no | 1.45 | 13>12 | a3 muzzle's way blocked, eye's way free |
| b8 | 2 | 182.14 | D_02 | hit | 138 | -0.38/0.09 | +8 | 5.77 | 0.3 | 6.0 | no | 1.13 | 12>11 |  |
| b8 | 2 | 183.01 | D_03 | hit | 379 | 0.06/0.54 | +4 | 5.90 | 1.3 | 4.6 | no | 0.87 | 11>10 |  |
| b8 | 2 | 184.61 | D_04 | hit | 121 | -1.64/0.33 | +2 | 0.00 | 0.9 | 1.0 | no | 1.61 | 10>9 |  |
| b9 | 1 | 18.81 | RRDummy1 | hit | 254 | 0.50/0.21 | - | - | - | - | - | 27.66 | 15>14 |  |
| b9 | 1 | 24.06 | A_01 | hit | 466 | 0.50/0.24 | - | - | - | - | - | 5.21 | 14>13 |  |
| b9 | 1 | 26.81 | A_02 | MISS | 332 | -0.52/-0.04 | +64 | 0.40 | 0.4 | 0.0 | no | 2.34 | 13>12 | c covered |
| b9 | 1 | 30.48 | A_02 | MISS | 273 | -0.32/0.17 | -25 | 0.06 | 0.1 | 0.0 | no | 3.67 | 12>11 | b gone |
| b9 | 1 | 32.01 | A_03 | hit | 218 | 0.13/-0.47 | +3 | 0.01 | 0.0 | 0.0 | no | 2.05 | 11>10 |  |
| b9 | 1 | 33.33 | RRDummy2 | hit | 61 | -0.49/0.66 | - | - | - | - | - | 1.28 | 10>9 |  |
| b9 | 1 | 34.27 | A_04 | hit | 303 | -0.05/0.10 | +5 | 0.05 | 0.0 | 0.0 | no | 0.93 | 9>8 |  |
| b9 | 1 | 35.19 | A_05 | hit | 314 | 0.03/0.14 | +8 | 0.01 | 0.0 | 0.0 | no | 0.93 | 8>7 |  |
| b9 | 1 | 38.86 | B_01 | MISS | 446 | -0.48/-0.01 | +431 | 0.00 | 109.0 | 108.4 | yes | 3.18 | 7>5 | c covered |
| b9 | 1 | 42.08 | B_02 | hit | 195 | 0.62/-0.26 | +6 | 0.07 | 0.1 | 0.0 | no | 3.73 | 5>4 |  |
| b9 | 1 | 46.28 | B_03 | MISS | 323 | 0.14/-0.62 | +313 | 0.07 | 0.1 | 0.0 | yes | 3.68 | 4>3 | c covered |
| b9 | 1 | 48.07 | B_03 | MISS | 328 | 0.11/-0.16 | +318 | 0.00 | 20.9 | 20.8 | no | 1.79 | 3>1 | c covered |
| b9 | 1 | 49.81 | B_04 | MISS | 328 | -0.48/-0.06 | - | - | - | - | - | 1.74 | 1>0 | c covered (picture) |
| b9 | 1 | 52.19 | B_04 | hit | 325 | -0.09/0.08 | +21 | 0.00 | 0.0 | 0.0 | yes | 2.87 | 15>14 |  |
| b9 | 1 | 54.14 | B_05 | MISS | 461 | -0.00/-0.82 | +451 | 0.00 | 19.6 | 19.6 | yes | 1.47 | 14>12 | c covered |
| b9 | 1 | 58.53 | B_06 | hit | 532 | 0.17/-0.64 | +14 | 0.00 | 1.0 | 1.0 | no | 4.85 | 12>11 |  |
| b9 | 1 | 59.86 | B_07 | hit | 573 | -0.35/0.09 | +4 | 0.17 | 0.2 | 0.0 | no | 1.35 | 11>10 |  |
| b9 | 1 | 61.61 | B_08 | MISS | 588 | 0.29/0.08 | +25 | 0.00 | 0.0 | 0.0 | no | 1.26 | 10>9 | c covered |
| b9 | 1 | 62.13 | B_08 | hit | 594 | 0.69/-0.13 | +1 | 0.00 | 1.0 | 1.0 | no | 0.99 | 9>8 |  |
| b9 | 1 | 62.95 | B_09 | hit | 546 | 0.89/-0.21 | +4 | 0.00 | 1.1 | 1.1 | no | 0.87 | 8>7 |  |
| b9 | 1 | 67.73 | C_01 | hit | 376 | 0.18/-0.15 | - | - | - | - | - | 4.75 | 7>6 |  |
| b9 | 1 | 68.95 | C_02 | hit | 398 | -0.18/0.01 | +4 | 0.00 | 1.2 | 1.1 | no | 1.26 | 6>5 |  |
| b9 | 1 | 71.13 | C_03 | MISS | 85 | 0.02/0.07 | +6 | 0.00 | 46.7 | 46.7 | yes | 1.67 | 5>4 | ? right line, target up, not counted |
| b9 | 1 | 73.35 | C_03 | MISS | 87 | -0.18/0.07 | -127 | 0.00 | 0.0 | 0.0 | no | 2.21 | 4>3 | b gone |
| b9 | 1 | 74.13 | C_04 | hit | 253 | -0.03/0.16 | +5 | 0.00 | 0.0 | 0.0 | no | 1.26 | 3>2 |  |
| b9 | 1 | 75.27 | C_05 | hit | 413 | -0.29/0.10 | +6 | 0.00 | 0.0 | 0.0 | no | 1.13 | 2>1 |  |
| b9 | 1 | 76.67 | RRDummy4 | MISS | 685 | -0.24/0.01 | +617 | 0.00 | 0.1 | 0.0 | no | 0.92 | 1>0 | c covered |
| b9 | 1 | 80.13 | C_06 | MISS | 405 | 0.24/0.11 | -145 | 0.00 | 0.0 | 0.0 | no | 3.46 | 15>14 | b gone |
| b9 | 1 | 81.66 | D_01 | MISS | 682 | -0.18/0.23 | - | - | - | - | - | 1.53 | 14>12 | c covered (picture) |
| b9 | 1 | 84.94 | D_02 | hit | 113 | -0.08/0.38 | +16 | 0.00 | 3.0 | 3.1 | no | 3.80 | 12>11 |  |
| b9 | 1 | 85.81 | RRDummy4 | hit | 446 | -0.08/0.87 | +9 | 0.03 | 0.0 | 0.0 | no | 0.87 | 11>10 |  |
| b9 | 1 | 86.67 | D_03 | hit | 351 | -0.25/-0.13 | +4 | 0.02 | 0.0 | 0.0 | no | 0.87 | 10>9 |  |
| b9 | 1 | 87.61 | RRDummy3 | hit | 447 | -0.38/-0.03 | +47 | 0.00 | 1.8 | 1.8 | no | 0.93 | 9>8 |  |
| b9 | 1 | 88.55 | D_04 | hit | 114 | -0.01/-0.10 | +4 | 0.02 | 0.1 | 0.0 | no | 0.93 | 8>7 |  |
| b9 | 2 | 115.33 | RRDummy1 | hit | 140 | 0.16/0.24 | - | - | - | - | - | 26.75 | 15>14 |  |
| b9 | 2 | 120.75 | A_01 | hit | 343 | 0.00/0.65 | - | - | - | - | - | 5.45 | 14>13 |  |
| b9 | 2 | 123.53 | A_02 | MISS | 166 | 0.25/-0.05 | +66 | 0.02 | 0.1 | 0.0 | no | 2.27 | 13>12 | c covered |
| b9 | 2 | 127.93 | A_02 | MISS | 113 | -1.00/0.03 | -25 | 0.01 | 0.1 | 0.0 | no | 4.40 | 12>11 | b gone |
| b9 | 2 | 128.68 | A_03 | hit | 211 | -1.17/0.04 | +1 | 0.04 | 0.1 | 0.0 | no | 1.27 | 11>10 |  |
| b9 | 2 | 130.47 | RRDummy2 | hit | 76 | 0.70/0.00 | - | - | - | - | - | 1.75 | 10>9 |  |
| b9 | 2 | 131.74 | A_04 | hit | 303 | -0.45/0.07 | +5 | 0.07 | 0.1 | 0.0 | no | 1.31 | 9>8 |  |
| b9 | 2 | 132.61 | A_05 | hit | 315 | 0.04/0.61 | +8 | 0.00 | 0.0 | 0.0 | no | 0.87 | 8>7 |  |
| b9 | 2 | 135.60 | B_01 | MISS | 461 | 0.59/-0.13 | +429 | 0.00 | 47.3 | 47.2 | yes | 2.46 | 7>6 | c covered |
| b9 | 2 | 139.21 | B_02 | hit | 196 | 0.69/-0.16 | +6 | 0.08 | 0.1 | 0.0 | no | 4.14 | 6>5 |  |
| b9 | 2 | 143.07 | B_03 | MISS | 220 | -0.36/0.04 | +93 | 0.04 | 0.0 | 0.0 | no | 3.33 | 5>4 | c covered |
| b9 | 2 | 146.28 | B_04 | hit | 303 | -0.20/0.56 | +7 | 0.00 | 0.0 | 0.0 | no | 3.73 | 4>3 |  |
| b9 | 2 | 148.93 | B_05 | MISS | 456 | 0.04/-0.05 | +451 | 0.00 | 43.6 | 43.5 | yes | 2.13 | 3>1 | c covered |
| b9 | 2 | 150.40 | B_05 | hit | 313 | 0.04/-0.05 | +7 | 0.03 | 0.0 | 0.0 | no | 1.95 | 1>0 |  |
| b9 | 2 | 153.60 | B_06 | hit | 569 | -0.56/-0.12 | +4 | 0.00 | 1.0 | 1.0 | no | 3.19 | 15>14 |  |
| b9 | 2 | 154.59 | B_07 | hit | 586 | -0.18/0.30 | +3 | 0.00 | 1.0 | 1.0 | no | 0.99 | 14>13 |  |
| b9 | 2 | 155.66 | B_08 | hit | 605 | -0.04/0.06 | +4 | 0.11 | 0.1 | 0.0 | no | 1.09 | 13>12 |  |
| b9 | 2 | 156.59 | B_09 | hit | 549 | -0.10/-0.03 | - | - | - | - | - | 0.93 | 12>11 |  |
| b9 | 2 | 162.08 | C_01 | hit | 364 | 0.12/-1.14 | +6 | 0.00 | 1.2 | 1.2 | no | 5.52 | 11>10 |  |
| b9 | 2 | 163.20 | C_02 | hit | 378 | -0.04/-0.07 | - | - | - | - | - | 1.08 | 10>9 |  |
| b9 | 2 | 165.20 | C_03 | hit | 82 | 0.68/0.08 | +8 | 0.00 | 126.2 | 126.2 | yes | 1.72 | 9>7 |  |
| b9 | 2 | 167.41 | C_04 | hit | 112 | -0.73/0.17 | +14 | 0.48 | 0.4 | 0.0 | yes | 2.53 | 7>6 |  |
| b9 | 2 | 168.28 | RRDummy3 | hit | 284 | 0.12/0.63 | +45 | 0.00 | 0.0 | 0.0 | yes | 0.87 | 6>5 |  |
| b9 | 2 | 169.80 | C_05 | MISS | 269 | 0.05/0.91 | +46 | 0.00 | 0.0 | 0.0 | no | 1.00 | 5>4 | c covered |
| b9 | 2 | 171.68 | C_05 | hit | 397 | -0.20/0.04 | -2 | 0.01 | 0.0 | 0.0 | no | 2.41 | 4>3 |  |
| b9 | 2 | 172.60 | C_06 | hit | 404 | -0.05/0.08 | +4 | 0.02 | 0.0 | 0.0 | no | 0.87 | 3>2 |  |
| b9 | 2 | 173.46 | RRDummy4 | hit | 737 | -0.02/-0.46 | +17 | 0.00 | 0.9 | 0.9 | no | 0.85 | 2>1 |  |
| b9 | 2 | 175.60 | D_01 | hit | 503 | -0.01/0.08 | +6 | 0.04 | 0.0 | 0.0 | no | 2.15 | 1>0 |  |
| b9 | 2 | 180.00 | D_02 | MISS | 156 | -0.21/0.21 | -7 | 0.09 | 0.1 | 0.0 | no | 3.92 | 15>14 | b gone (muzzle's way blocked too) |
| b9 | 2 | 180.68 | D_03 | hit | 365 | -0.09/0.76 | +5 | 0.00 | 1.3 | 1.3 | no | 1.20 | 14>13 |  |
| b9 | 2 | 182.61 | D_04 | hit | 114 | 0.56/0.22 | +4 | 0.42 | 0.4 | 0.0 | no | 1.93 | 13>12 |  |
