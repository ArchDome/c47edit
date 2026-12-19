# NPC collision: guards walk through what 47 cannot (research, phase 1; owner after playtest 038)

Owner: "anything 47 can't walk through, guards also can't" (exceptions: scripted entries through invisible walls, e.g. the
C1_3 target). Seen: guards standing INSIDE pillars and shooting out; guards stepping through tree trunks (C4_1).

## Answer: NPC movement uses NO world collision (yes/no: no)
Addresses are HitmanDlc at the preferred base 0x0fcc0000. Hero vtable 0x0fec9eb4, NPC (track-link) vtable 0x0feca998. The
two classes share slots up to ~0x7f0 and diverge from 0x7f0 on (all of 0x7f0..0x930 differs).

**Hero (collides):**
- 0x0fde9c60 (hero vfunc 0x8e0) is the per-frame move step; it calls vfunc 0x830 = `0x0fde5920` (move and slide: loops up to the
  hit planes, `*param_3` = current pos is advanced towards `param_5` = wanted pos; the very first test is byte +0x8a0 (`[0x228]`): 0 =
  collision off, position copied straight through).
- 0x830 asks vfunc 0x834 = `0x0fde56c0` for the hits. That builds a 20 x 60 x 20 cm box and sweeps it with `0x0fde5d30` (an
  oriented-box sweep in steps; every step queries the scene: scene vfunc **0x3d8** `(matrix[9], pos[3], extents[3], 1, mask 0x200000, 1)`
  returning an iterator whose vfunc 0x14 = "anything hit", released with scene vfunc 0x3dc; scene = `[[[g_pSysInterface]+0x59]+0x10a]`).
  Mask **0x200000** = the "solid for characters" class bit.
- 0x0fde7a00 (vfunc 0x8c0) = "can he stand here": the same 0x3d8 query tried at 10 offsets.
- 47 also owns 7 hit-zone bodies (+0x2ea1..0x2eb9, vtable 0x0feca82c family, built at 0x0fdde7a0) - those are for damage, not the world.

**NPCs (no collision):**
- Their moves are driven by the baked path grid (Pathfinder.PathInfo, 25 cm cells) + path straightening, plus animation root
  motion; `MoveToPositionAndDir` (native 0x0fdff3c0 -> TLO vfunc 0x894 = 0x0fdf81a0, then 0x198 / 0x1a0 = coordinate transforms
  only, 0x0fd61e50 / 0x0fd61fa0) just places. The NPC vtable has no sweep / slide counterpart of 0x830/0x834.
- Scene queries in the NPC range (0x0fdf2000-0x0fe04000) are line-of-sight rays (scene 0x3c0, masks 1 / 4 / 5) and two box tests
  with mask 0x200000 inside the path helpers `0x0fe024a0` and `0x0fe0af10` (path-block checks for route planning, not a
  per-frame push-back). `ZLIST_ActorCollision` (0x0fe0aa20) is the actor-vs-actor list.
- `TrackLinkObj.EnablePathFinder(0)` + `RunToAbsolute/WalkToAbsolute` = a straight line with nothing at all in the way.

## Measurement (tools/tests/test_npc_collision.py, headless lockstep, C1_4, no plugin involved)
Test setup: Zun's script patched to a walking test (`RRCol`); spawned in the garden, then legs along z = 5625 through the three
50 x 50 cm restaurant poles WoodPole_04 (-1325), 17 (-875), 15 (-475). Clearance = distance from his centre to the pole's
SURFACE (0 = on the face, -25 = at the pole's centre).
- Pathfinder ON, WalkToAbsolute to a free spot (-1500, 5625): he did not get there in 80 s (stayed in the garden: that target is
  off the baked grid / not reachable). So the grid itself refuses unreachable spots, but it never "sees" a pole as a wall (see
  Tzun: path hugged WoodPole_04, 14 cm inside; FIXES 2026-11-30).
- Pathfinder OFF, RunToAbsolute from the garden to (-1500, 5625): straight through the level, ended at (-1518, 5655) (he passed the
  restaurant wall / door line; nothing stopped him).
- Pathfinder OFF, WalkToAbsolute (-1509, 5625) -> (-384, 5625): x went -1509 .. -384 and the closest clearance was **-25.0 cm at
  WoodPole_15**, i.e. his centre went exactly through the centre of the poles; he ended at (-384, 5625), 83 cm past the last pole.
  So a guard walks THROUGH a solid pole completely, with the pathfinder off (the hunting AI's straight chase legs, C4_1 trunks).
- 47 against the same poles: NOT measured. A hero put into the restaurant with testcopy.place_hero gets no input at all (keys and
  turning do nothing; he sits at the placed spot) while the natural start works - the portal room is not updated by a data
  placement; a real walk (levelnav / walk_c1_4.py) would be needed. Indirect 47 data: he deflected at Tree_01-Trunk03 (C1_4 street
  start): slid within 22 cm of the group's pivot (-756, -5044) and on round it; and the hero is stopped by the 0x3d8 box tests above
  (20 cm half extents, so ~20 cm from a face). Next step if needed: walk_c1_4.py to the restaurant, then the pole row.

## Proposal
Smallest general fix = (a'): a per-frame "can he stand here" check for NPCs using the hero's OWN query, in c47menu (game thread,
like hunt.rs `hu_frame` from overlay.rs `ov_swap`, which already enumerates characters):
1. Per NPC keep the last position that was free. Each frame call scene vfunc 0x3d8 with the NPC's matrix / position, extents
   ~ (25, 60, 25) cm and mask 0x200000, then vfunc 0x14 (hit?) and 0x3dc (release). Same signature as 0x0fde7a00 (hero) and the
   path helper 0x0fe024a0 - test_signatures line needed.
2. Free: remember. Overlap: write back the last free position into the NPC's geometry position ([[tlo+0x44]+0x8]) - or, better, try the
   last free position + the component of the move along the free axis (cheap slide: test x then z separately). Then the script's
   move keeps asking for the same step each frame; a stuck guard is handled by the existing "stuck" logic (RRHuntGo gives up after 2.5 s).
3. Exemptions (stay unchecked): ragdoll / dead (state), dragged bodies, anyone in a cutscene or `SetAbsolutePosition`/spawn
   (position jump > 150 cm in one frame = a teleport: just accept it and restart remembering; this also covers scripted entries and
   elevators), characters with their script's "walk through" flags (the C1_3 target arriving through the boundary: his entry is a
   teleport / starts outside the grid - exempt while the position is NOT free at the time we first see it, i.e. only block a move
   from free to blocked).
   "Move from free to blocked only" is the key exemption rule: someone already inside a wall (a spawn, scripted) is never pulled around.
4. Option (a) "give NPCs the hero's slide" (call 0x0fde5920 with an NPC `this`) is not small: those are hero methods reading hero
   fields (+0x2eb9, 0x8a0, 0x838/0x840 vfuncs) - no.

Risks: (1) the 0x3d8 query is not free (20-40 guards x a box query per frame; the hero already does several per frame;
add a distance gate: only NPCs within ~60 m / in view / moving); (2) a guard blocked by thin geometry in a narrow doorway
(25 cm half extent vs a ~1 m door; the hero's box is 20 cm half width, so use the hero's size for parity); (3) NPCs standing on
stairs / lying objects: the box overlaps the floor-ish class 0x200000 objects (the hero's call passes the box lifted; copy the
y offset used at 0x0fde7a00: it adds ~+10 cm); (4) path following has no notion of "blocked": a guard pushed back every frame
keeps trying (a stuck-detect that re-issues the path); (5) fighting guards (cover, doors that open) - door objects must not be in
the 0x200000 class when open (hero passes them, so they should not be); (6) the exceptions list (C1_3 target, C5 sanitarium walls,
elevator riders) needs one real playtest, hence a features.ini switch default OFF.

## Bullets ("shooting out of pillars")
Not measured. The shot starts at the muzzle (shot 0xfdb0220, projectile launch 0xfdb080a, shot.rs hooks 0xfdb07fc). A guard whose
centre is merely outside a pole can still have the muzzle inside it (arm length ~40-60 cm), so a body-only push-out is not
enough: either keep NPCs >= ~55 cm from solids in their facing direction (bigger front extent in the box above), or add the
re-lean note's idea: a scene ray from chest to muzzle at fire time and start the bullet at the hit (re-lean.md "Not done").
A guard already INSIDE a pillar gets out of it only by a position fix; no shot-side fix needed once he cannot be there.

## Status
Prototype built, see "Prototype" below (the first sentence of this status is out of date). Test file `tools/tests/test_npc_collision.py` runs the guard side today (stock numbers
above); with a fix it should be run with `--fixed` (rule: clearance >= 20 cm on every leg, he still reaches the end).

## Prototype (built 2026-12-18; features.ini `npc_collision`, default OFF -> c47menu.ini [Npc] Collide=1)
Code: `plugins/c47menu/src/npc_collide.rs` (one call from overlay.rs `ov_swap`, one init line + `mod` line in lib.rs).
What it does, every frame (game thread): the object table is scanned every 30 frames for living characters (TLO vtable, +0x76e = 0:
bodies / dragged / ragdoll are skipped); per NPC the world position (vfunc 0x190) is compared with the last FREE position. Free test =
the hero's scene call `0x3d8(identity matrix, centre, half extents, 1, 0x200000, 1)` + iterator vfunc 0x14 + release 0x3dc, box half
extents 25 x 50 x 25 cm centred 60 cm above the feet (ini HalfX / HalfY / HalfZ / BoxY). A step is tested as a SWEEP (samples <= 8 cm
apart: the box is narrower than a 50 cm pole, so a 40 cm step would otherwise land in the pole's inside where no face is touched).
A step from free into blocked is undone: first the sliding moves (keep the x part / keep the z part), else a side step (the same
length, perpendicular, either side) so a dead-on push into a flat face walks round it, else back to the last free spot. The correction is
written as a delta into the group position (+8..+0x10 of [tlo+0x44]); the path / root-motion drivers carry on from there (no 0x5a0
placement: that stops the path movement). Left alone: anyone inside geometry when first seen (until he is free), steps > TeleportCm
(150) in one frame (spawn, scripted entry, elevator; the new spot becomes the free one), NPCs farther than FarCm (6000) from 47.
Cheap: a not-moving NPC costs a distance check; a walker one box query per frame. Measured (test_npc_collision --fixed, 110 NPCs
in the object list, hero static, FarCm huge so all were checked): ~570k cycles per frame on average (about 0.15-0.2 ms).
Test export `c47menu_npc` = [checks, blocked frames, pushed back, slid, teleports, cycles/frame, frames, NPCs]; `c47menu_npc_probe(float[6])`.

Measured facts (scene probes, tests/test_npc_collision.py helpers):
- The query hits FACES of the mesh, not the inside: a 3 cm probe at the centre of WoodPole_04 hits nothing, on the faces (x -1350 / -1300) it
  does. The pole is solid for 25 cm boxes from 3 cm above the floor up to > 3 m. The floor itself (y 100 in the restaurant) is hit by
  any box that dips to it: the box starts 10 cm above the feet.
- A 25 cm half-width box touching the pole face is blocked at centre-to-face 24 cm and free at 25 cm; a 20 cm one (the hero's) at 18 / 20.
- 47's reference: NOT measured by a real walk (walk_c1_4 + Walk.place into the restaurant killed the game twice during the first `face`,
  before any pole contact; the driver is marked "not yet run in the game"). From the code: the hero's box is 20 x 60 x 20 half extents
  (0x0fde56c0 `local_20`), so he stops ~20 cm from a face (centre to surface); the guards use 25 (the notes' proposal), so they keep >= 25.
- Tree trunks (C4_1): the same query finds them (BigTree_01/02, ThinTree_01/02, SmallTree_01/02 give face hits on rows through the pivot,
  trunk radius about 35-40 cm for the thin ones; TreeBig_01 showed none at those heights, TreeBig_02 only at y+150: not all trunks are
  in class 0x200000 / probes at pivot height miss some). A real guard-through-trunk run was NOT done (needs a scripted C4_1 guard leg).

Results, C1_4 restaurant poles (Zun, spawned in the garden; tools/tests/test_npc_collision.py; closest centre-to-pole-surface, cm):
| leg | stock (no plugin) | fixed ([Npc] Collide=1) |
| A pathfinder on, walk east along the row | -8.3 (through WoodPole_04) | 28.0, reaches x -366 (he goes round) |
| B pathfinder off, run west | -25.0 (dead centre of the pole) | 5.9 (one sample), ends x -1435 |
| C pathfinder off, walk east | -25.0 | 23.9, reaches x -329 (rounds WoodPole_15 by a side step) |
The test (--fixed) passes: walking legs >= 20 cm, run leg never inside (centre > 0), every leg reaches its end. The run leg's 6 cm sample is the
hook order: `nc_frame` runs in ov_swap (after the frame's render), the engine's run step (up to ~20 cm) lands first and is undone
after it was drawn; so a fast guard can be seen 5-20 cm into a face for one frame. Fix would need a hook before the render (not done).
(The test setup was wrong before: Zun's spawn y is 10 and the restaurant floor y is 100, so the "stock" legs walked 90 cm under the floor.
They now go to y 100; stock numbers above are from that corrected walk.)

Regression, switch ON (harness: tools/test-results/run_npc.py, scratch, not committed; c47menu with [Npc] Collide=1, FarCm huge):
- test_hunt_ai --refresh: PASS (a group attacks, flank slots, all guards lose / give up; nothing stuck).
- test_jungle_chase: PASS (guards alerted 8 of 8 directions, within firing range in 8 of 8).
- test_dinner_paths / test_dinner: these tests load NO plugin. With a bare c47menu loaded (switch ON or OFF!) test_dinner_paths
  already fails (Tzun is found 434 cm from his post and the herbalist's dinner message is never seen), so it cannot judge the switch;
  plain (no plugin): test_dinner_paths PASS, test_dinner FAIL already on this branch (dialogue lines differ, unrelated).
- test_signatures: PASS with the new 0x3d8 (6 args) / 0x3dc (1 arg) lines.
The coordinator's remark that hunting guards on pathfinder-off legs in C4_1 slow down and stop at trees (15-19 cm from a trunk centre):
consistent with these notes, not in conflict - the engine has no NPC world collision (Zun ran through the pole centres with the
pathfinder on AND off); a guard 15-19 cm from a trunk centre is INSIDE a trunk of ~35 cm radius. The stopping / slowing is the script
side (stuck logic, animation), not a collision. Not verified further.

Bullets: not measured. A guard whose body is kept 25 cm from a face can still have the muzzle (arm ~40-60 cm) inside a pole when he
stands right against it; the shot start then is inside the solid. Not handled (idea: the chest-to-muzzle ray at fire time from the
re-lean notes, or a bigger front extent).

Not handled / open: elevator riders and moving platforms (a 150 cm step is a teleport, slow movers are tested like walkers: unverified),
doors that are closed solid (class 0x200000 doors would block guards that the script opens them for: unverified), stairs / ramps
(the box is 10 cm off the floor; steep steps may count as blocked: unverified), the C1_3 target's boundary entry (he starts outside:
left alone until free, so he should be exempt; unverified in game), vehicles, NPCs sitting on chairs (seat geometry), cutscene
actors, one real playtest with the switch on.
