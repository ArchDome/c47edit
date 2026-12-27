# Q48: guns still float on the water (owner, playtest 041, C2_2)

Owner: "The gun still floats on the water." (evening session in C2_2; the log is full of disarms, RRDISARM / RRFetchGun, and
throw_any was on: [Throw] Enabled=1 in 041's c47menu.ini.)

## Cause (measured)
- A woken item's rigid body (quasi-rigid, HitmanDlc step 0xfe69c30) collides with what its scene query returns: the query is made
  once per body (0xfe827b0(scene, margin 10 cm, **mask 0x800011**, 0) at +0x38) and refilled by 0xfe82950 / 0xfe82c20 (scene
  vfunc 0x3d8(box, mask, 0x200000, 0)) whenever the body leaves its cached box.
- Geom flag word +0x3c, read live (tools/scratch/water_sheet_flags.py): **0x1 = Background, 0x2 = Shot, 0x10 = BlockSight**
  (sheets Bg0 Shot1 BS1 = 0x..12, the pier curb Bg1 Shot1 BS1 = 0x..13, the backdrop grid Bg0 Shot0 BS0 = 0x..00). The mask
  0x800011 takes **BlockSight geoms as well as Background ones**.
- The flag word also carries 0x102000 on the geoms of the rooms being drawn (they change as 47 moves: WaterTop_03 of Pier_02 has
  it with 47 on Pier_02's edge, not with 47 on Pier_01). The query only meets geoms that have it.
- Every open water surface in the game is Background 0 (water_walls / water_splash opened them for 47 and bodies) but
  **BlockSight 1**: the C1_4 sea and garden stream, the C2_1 / C2_2 harbour tiles, the C4 river tiles. So a gun let go of on the
  quay or the bank lands on the water and stays at the surface (C2_2: y 409-428, water 415).
- Why test_weapons_sink (and my first drops over the water) never saw it: 47 is put 2-5 m over the water and lets go there; he
  falls into the water himself, and when the drop releases the gun (a moment after MSG_DROPITEM) he is metres down, the sheets
  are out of his drawn rooms, and the gun falls through. With 47 standing on the quay the sheets are drawn and hold the gun.
- Disproved on the way: the Background-1 ZBOUND room boxes of C2_2_Outside (drops inside them sank); the sheets' Shot flag
  (Shot 0 on all 28: still floats); the backdrop water grid (moved 10 km down: still floats); the throw code (a plain engine drop
  from the pier edge floats the same).
- Variants (C2_2, built level, 47 on the pier edges): sheets 10 km down -> throws sink; sheets **BlockSight 0** -> two edge drops
  and two throws all sink to y < -10000.

## Fix
`rr_water_walls.clear_water(lv, tag)` (build_mod, switch water_splash, every level): the water surfaces (`water_surface`:
C1_4 OceanWater + River Surface, C2_1 24 and C2_2 28 WaterTop_ / WaterBottom_ sheets, C4_1-C4_3 52 River_*Waves* tiles each)
get BlockSight 0, own DBL each. Shot stays (bullets still hit the water). Not touched: the garden stream's bed (a gun lies on
the bed under the water), the C1_4 waterfall and basement sewer water, C3_1's backdrop river, the small solid pools.
Side effect to watch: BlockSight is also the AI's sight blocker; a water surface no longer hides what is under it (a body that
sank metres down; 47 is dead under water anyway).

## Second fault found by the test: a disarmed guard fetched his gun from under the water
disarm.rs `pickup` measured only the distance across: a guard disarmed at the quay's edge walks to where his gun sank, stands
at the edge right over it and got it back from 15 m under the water (C2_2 Pier_01: the gun at y -1135, then in his hand at
895). Now `[Disarm] DeepCm` (default 250, build_mod writes it): a gun more than that under his feet is gone - he is told 23
and stays unarmed (RRUnarmed), as when 47 took it. The land notice (22 with the spot) is unchanged: answering 23 there would
make him draw a NEW gun (RRDisarmed's 23 = "there was no gun in your hand"). test_disarm passes with it.

## Tests
- `tools/tests/test_water_guns.py` (C2_2, C2_1) and `test_water_guns_banks.py` (C4_1 river, C1_4 garden stream; the same code,
  split for run_all's 900 s per test): 47 stands at quay / bank edges facing the water (spots from
  `tools/scratch/water_edges.py`, each ~25 cm from the lip) and drops (engine drop) and throws (G) guns; in C2_2 (2) and C2_1 (1)
  a guard at the edge is disarmed there; his body is reported. Pass: each gun ends > 3 m under the surface after 3.5 s (25 cm in
  the garden stream: its bed is 0.4-3.3 m under the surface and a gun lies on it; one held by the surface rests at ~-790). Sabotages (mutate.py): `UNFIX` = the copy with the surfaces' BlockSight 1 back;
  `DeepCm=100000` = no depth limit on the pickup (test_water_guns only).
- Probes: `tools/scratch/water_sheet_flags.py` (live flag words by 47's spot), `water_edges.py` (edge spots),
  `water_floor_survey.py` / `water_gun_probe.py` (the first, disproved bounds idea).
- test_weapons_sink is left as it is, but it cannot see this kind of floor (47 falls in before the gun does).

## Results (fixed build, worktree q48-water-gun, commit 9b324bb3)
- test_water_guns (run_all PASS, PC): C2_2 6 edge drops, 3 throws, 2 disarms; C2_1 4 edge drops, 3 throws, 1 disarm - every gun
  sank (y -9000 .. -12000 after 5 s). Before the fix the same C2_2 pier-edge drops and throws stopped at y 409-428.
- mutate.py test_water_guns: UNFIX red (verdict). DeepCm=100000: red in mutate only by its 900 s timeout, so run again alone
  (C47_MUTATE, C2_2 disarm part): red by verdict - the Pier_01 guard got his gun back from y -1135 into his hand (895).
- test_water_guns_banks (run_all PASS on the solo re-run; the first try timed out in the slot queue): C4_1 river 1 drop + 2
  throws, C1_4 garden stream 2 drops + 1 throw. The garden guns lie on the stream bed (River floor -839 / -884 at those spots).
  A C4_1 drop at the bridge 2 bank only slides slowly down the sloping bank under the water: not a check spot.
- mutate.py test_water_guns_banks: UNFIX red only by its 900 s timeout (slot queue), so run again directly with UNFIX:
  red by verdict, 6 of 6 guns stay on the surface (C4_1 y -19 .. -61, water -50; C1_4 y -793 .. -795, water -800).
- Bodies (report only, fixed build): a guard killed at the C2_2 pier edges falls in and sinks (y about -3150 after 5 s, slower
  than a gun); one shot at the C2_1 quay lip went in and sank to -4000. Not measured on the unfixed build (the sabotaged runs'
  output is not kept), so whether the sheets ever held bodies is unproven; nothing was changed for bodies.
- Regression (run_all): test_water_splash, test_water_walls, test_weapons_sink, test_c2_2_water_walk, test_disarm pass.
