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
Prototype NOT built (the check's behaviour with the 0x3d8 box on NPC-sized extents is unverified; and the 47 reference numbers
need a real walk to the restaurant). Test file `tools/tests/test_npc_collision.py` runs the guard side today (stock numbers
above); with a fix it should be run with `--fixed` (rule: clearance >= 20 cm on every leg, he still reaches the end).
