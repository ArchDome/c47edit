# Clean scene: casings, blood and damage in the report (owner, 2026-12-27 01:10)
Owner: "What if every bullet casing fired was an actual physics object and if left on the crime scene it is found in the report and docked against your score. Can we leave every casing on the floor? Limits of memory? Clusters grouped into a static object." "Level damage also fully tracked and docked. Being a clean assassin means fully cleaning up after your messes. Blood and casings."

## What is known
- ShellDrop (0xfe20160, 0x9c bytes) is an engine casing with real bouncing: up to 4 rays a frame, reflects, slows by [+0x5c], [+0x8c] = 0 when it lies still; place +0x18, turn +0x24.
- BUT measured 12-27 (C1_2, Uzi, CasingLifeMul=12, 96 rounds): its counter 0xff05ef0 stays at 0 and nothing lies on the street. One casing is seen flying. So the Uzi there does not use ShellDrop, and CasingLife (whats-new-041 "stay 4x longer") probably does nothing. Its test only read the patched bytes back. Frame time 2.0 ms before / after: says nothing about lying casings, there were none.
- To find: what makes the flying casing (Items: WeaponCartridges, PosBox_CartridgeEject) and what removes it.
- Report today counts shots, hits, bodies found, witnesses; no casings, blood or damage.

## Limits (calculated, not measured)
- Memory: ours = 32 bytes a casing. 1,000 (an Uzi's whole ammo in the test) = 32 KB, 10,000 = 320 KB. No limit.
- As engine objects: each has its own frame code and is walked by the draw list. Keep the moving ones at 24 or fewer.
- Drawing: about 12 triangles each. 2,000 near = 24,000 triangles in a few batches. Not drawn beyond 15 m.
- Saves: 128 scene values are nearly full (detect-clear, footprints), so NOT there. A file of our own beside the save (it already has a .json and .bmp): 12 bytes each, 2,000 = 24 KB.
- Cap 4,000 per mission; beyond it the oldest are only counted.

## System
1. Flying: the newest 24 bounce (ShellDrop's own motion, or the same sums in the plugin).
2. Lying: place, turn, kind, gun, whose -> our table; the engine object goes.
3. Piles: casings within 1.5 m = one pile. Drawn as one batch, one entry in the report, one thing to pick up. Looks the same: every casing keeps its place.
4. Pick up: E at a pile, short kneel, whole pile. Never while seen without a rise in suspicion.
5. Guards: a pile of 47's is something odd to look at (as a dropped gun, weaker).

## Score: "Clean scene" (one block in the report)
| | counts | can be cleaned |
|---|---|---|
| Casings | piles of 47's own | yes, pick up |
| Blood | pools, wall stains, footprints from 47's victims | yes, napkin (limited uses) |
| Damage | bullet holes, broken glass, furniture broken by 47 | no: fixed cost |
| Bodies / guns left | as today | hide / take along |
- Only 47's own mess. Guards' bullets never count.
- A cost per PLACE, not per casing: one Uzi burst = 1 pile, not 30 penalties. Easy / Mom: shown, costs nothing.
- Money: share of the pay, as every mistake (economy-stakes). Cleaners (owner's notoriety idea): pay them afterwards to wipe what was left.
- Skill it rewards: one shot, one casing to pick up. Revolvers drop none: a reason to choose one.
- Bonus instead of only punishment: spotless = "Clean scene" stamp + bonus pay.
- OPEN (owner): does a dirty scene also cost Silent Assassin?

## Order
A find the real casing -> B table + drawing + saves -> C piles, pick up, report rows -> D blood and damage counters -> E guards notice, cleaners. All behind clean_scene = no.
