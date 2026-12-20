# C1_4 sea "bed" (2026-12-20)

Finding: there is no sea bed. 47 stopped at y -690 because the sheet `OceanWater`
(C1-4_TriadLeaderHQOutside, ZSTDOBJ, one flat plane at y -687, Background 0) has **NoWalk 1**; that held him at the
water surface (he stands on the water, not under it). The only other object near the spot, `Cliff-inna-water`
(Background 1), does not cover the walk path (tools/scratch/obj_at.py): opening it changed nothing.

Change: tools/rr_water_walls.py `sea_plane()`: OceanWater NoWalk 1 -> 0 (own_dbl, though it is the only user of its block).
Result: test_water_walls sea falls to y -2900..-3350 and drowns (drown x1); garden, river and data PASS.

Why safe: the sheet is purely the sea surface (x -8900..7039, z 8028..21250, nothing to walk on above it; the
quays/HQ grounds/escape-boat spot are other objects at y >= -580). Only NoWalk changes; position, mesh, Background untouched.
Not checked: a shot body in the sea (expected to sink like C2_1), the escape boat sequence in a full run.
