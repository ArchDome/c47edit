# minigun-c14 - playtest 042: "C1_4 ... the minigun is invisible and it shoots invisible bullets" (newest first)

## 2026-12-23 evening (after the reboot; main 40e2d8a0 merged)

- rr_armory_groups.WHOLE_DEP_GROUPS (default True) switches the fix; tools/tests/test_armory_traces.py: static checks
  on clean C1_4 / C1_1 / C2_1 / C2_2 through apply_zip (no null refs, C1_4 muzzle exit -> MiniGunFire01 with its
  Impacts / BulletHoles refs, C1_1 flash, Blowpipe dart traces) + game (C1_4 loads, minigun taken, fires, ammo down).
  MUTATE const FIX=False. Static part: 9 of 9 passed (46 s). After build_plugins + build_mod: run_all
  armory_traces 1 of 1 passed (74 s, laptop); mutate.py armory_traces: baseline PASS 199 s, FIX=False red (verdict:
  C1_1 flash, C1_1 / C2_2 dart traces) 157 s -> proven.
- NEXT (not done): the model vanishing while it fires in C1_4 (below). NOT spot-dependent: same at the owner's 042
  spot (-2942, -7.5, -246, indoors; scratch/c14_probe.py with SPOT=..., hero placed by place_hero_live). Next ideas:
  diff C1_4 against C4_1 (armory minigun that works) object by object for whatever the fire path touches (lights,
  WeaponCartridges, Impacts / BulletHoles, the Hitman group), or swap C4_1's Items.zip subtree into C1_4 and bisect.

## 2026-12-23 (branch minigun-c14 from main baff3435)

Cause (not HeavyWalk, not the hi-res M60):
- Stock C1_4 has no minigun. The playtest build's armory (rr_armory_groups, build_mod armory_zip) imports RifleMinigun
  from C2_2 with its deps. The minigun's `PosBox_MuzzleExit` refers to `Items.zip/WeaponBulletTrace_06/MiniGunFire01`
  (the bullet trace, a ZSHOTOBJ); stock C1_4 has no `WeaponBulletTrace_06` group, and import_with_deps only imported
  the referred object itself under its parent's counterpart: no parent -> "skipped", the ref left NULL.
  So the C1_4 minigun fires with no trace object at the muzzle exit.
- Same hole elsewhere (static run of the old code on the clean install): RifleMinigun in C1_1 (WeaponFlash_06 Flame
  + WeaponBulletTrace_06), C1_4 (trace), C2_1 (WeaponFlash_06 Flame); RifleBlowgun in C1_1 and C2_2 (DartTrace_01).
- The C1_4 minigun's mesh and texture are byte-identical to C2_2's (verts/tris/quads/uvs; texture 3677 = C2_2's 76).
- The flash / trace groups are NOT found by name (no such strings in the binaries) and nothing else refers to them:
  the PosBox refs are the only link.

Game probes (scratch/c14_probe.py: giveall, item menu -> RifleMinigun, c47menu far camera, hold fire ~27 rounds;
042 build's level zips through cached_level; 800x600 shots, strips of hold + 5 fire frames):
- 042 C1_4: the minigun is DRAWN while held (at the right hip), and VANISHES as soon as it fires (no model, no muzzle
  flash), for as long as the trigger is held. 47's pose is the same as in C2_2.
- Same with c47turn left out (HeavyWalk not loaded) -> not HeavyWalk / HeavyDiagonal. The M60 step does not touch
  the minigun.
- Same on clean C1_4 + the FIXED armory only (all refs resolved) -> the null trace ref is not what hides the model.
- 042 C2_2 (native minigun) and 042 C4_1 (armory minigun, like C1_4) and C4_3: the model stays drawn while firing,
  flash shows. So it is something in C1_4's own data.
- Identical in C1_4 and C2_2 (ruled out): mesh + texture bytes; Hitman_MiniGun.anm clips (UB_Aim_MiniGun /
  UB_Hold_Minigun / Ub_Aim_Minigun_New decoded tracks); the hero's clip slots while holding / firing (slot dump of
  hero+0..0x4000); WeaponFlash_06 subtrees; the hand item (c47menu_disarm_handitem), its +0x3c flags (no 0x400) and
  hero +0x75e while firing; the item's first 128 bytes (only a few floats change). Moving Hitman_MiniGun.anm from set
  15 to set 2 (C1_4 is the only level where it is >= 15) changed nothing.
- Still open: what in C1_4 stops the held minigun drawing while it fires. Ideas not tried: spot / room dependence
  (fire it indoors and at the owner's spot), C1_4's other WeaponFlash / light objects, the PosBox_Light ->
  WeaponFlash_01 -Magnum/Spot01 dynamic light in C1_4's lighting, a C1_4 built from another level's Items.zip.

Fix (the trace only): import_with_deps - a dep whose parent group the target lacks brings the whole parent group (which brings the dep
and its own refs: MiniGunFire01 -> Impacts, BulletHoles). Static: the old code leaves 11 skip / null lines over the
13 missions, the new code none.
