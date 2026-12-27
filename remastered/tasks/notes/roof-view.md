# C1_4: the view from the roofs (switch `roof_view`, tools/rr_roof_view.py)

Owner 2026-12-25: "on this rooftop pass in c1_4, you can now see blank spots in the level. Could we extend the skybox and add more
buildings to fill in this view?" State: rough version, the look waits for the owner's word.

## Why it was blank
- The painted city (`C1-4_BackDrop/Backdrop`, Backdrop_06a, ring of radius 15600 round x 12 z 2807, y 382-3982) covers the south
  half; the north half is clouds (`Backdrop02_WaterSide`), joined with two fades (C1_BackdropBlend_01).
- Under y 382 there is nothing but the background colour (54, 62, 70), which is also the fog's.
- The street's, garden's and harbour's rooms are not drawn from the roofs; only the towers LowDetail_06 / _01 and one street house are.

## What is added (12 meshes, last in the room C1-4_BackDrop, in this order)
| piece | drawn | what |
|---|---|---|
| RR_Roof_City | no fog, no depth, room's lamps | the painted city over the north side, every second piece mirrored |
| RR_Roof_Far | no fog, no depth, no lamps | the harbour's water with haze growing outwards (WATER), two rows of houses on the far shore, their haze; order in the mesh = order of painting |
| RR_Roof_Near0..5 | depth + fog, solid faces | low houses before the towers (NEAR, with rim, vents, fan boxes, pipes, masts), town, the street's blocks (STREET, 90 cm inside the real ones and lower), ground, quay; one slice of 60 degrees each |
| RR_Roof_Again0..5 | see-through flag | the same houses once more over the painted sky; those past 85 m (ONCE) only here |

Slices without a house (EMPTY) are not made; if a change of the lists fills or empties one, the build stops and says so.
Where to turn: heights of the street's blocks = STREET (real ones 1400-3050; lowered so that the lit skyline stays free), near houses =
NEAR / THINGS / MASTS, far shore = SHORE / COAST, water = WATER.

Learned on the way:
- Faces are culled from behind; the stock ring's winding is "seen from inside".
- Order in the room: solid faces of all objects first, then the see-through ones (flag 0x200) object by object. See-through faces write no
  depth: a town of only those let the towers' feet show through. The stock sky ring is see-through and has no depth, so it paints over
  every solid house of the room that rises into it. Hence solid (writes the depth) + the same faces again after the ring.
- `RealtimeLight` 1 = tinted by the room's lamps (blue in the north, warm in the south-west). Haze must have 0 or it does not match the fog.
- Objects of that room without the routine ZSTDOBJ_DisableFogAndZBuffer do get depth and fog: water in the fog is plain grey long before the
  far shore, houses past about 90 m are flat grey boxes (kept low, left out past 135 m).
- The harbour's waves dip more than 25 cm: the added water lies at -1100 (the real sea, OceanWater, -687, is not touched).
- Frame time: each polygon is its own glBegin, each change of picture costs too. One mesh round the whole circle can never be skipped, so
  slices; faces nobody can see (`seen`: from EYES, under PIXELS) are left out at build time; sorted by picture. 2170 faces became about 830.
- Measuring it: in real time vsync holds every view at 6.06 ms (165 Hz), a difference cannot show. Lockstep + no_vsync, and pieces hidden and
  shown in turn inside one game (live flag 0x4000 at geom +0x3c): two games differ by more than the edit, other sessions' load.

There without the edit, left alone: a flat fog-coloured sheet at the west end of the mansion's outer wall (seen from the dock; a longer quay
and a stone corner before it did not cover it), an upright soft edge in the sky from the dock, the plain grey sky at the street's east end.

## Proofs (2026-12-26, with our plugin, DrawDistance 250)
- test_roof_view.py: data pass, `--stock` fails. view: bare background in the worst direction 17 % (roof way), 0 % (platform), 2 % (rooftop);
  without the edit 43 / 25 / 2 %. The limit was first a guess (12 %), set to 20 % after measuring: the mist at the far shore's foot stays.
- Switch off: all 54 files of the built C1_4.zip byte for byte as before the change. Patch chain: uv2_overruns 0. compile_check: 30 scripts OK.
- Frame time more, pieces hidden / shown in one game: roof 0.26 / 0.56 / 0.60 ms, platform 0.77 (0.63 and 0.84 in earlier runs), garden 0.44,
  street 0.46, dock 0.13. Before the slices it was up to 2.0.
- Saves: made without, loaded with, and the other way round: loaded, 47 where he was, the same men a few steps off their saved spot as in the
  control (without -> without).
- 47 let go over a new roof and over the new ground falls through; live flags as the level's own Backdrop (no ground, bullet, look). No guard
  or shot was tried against them.
- On step2-dry 9d9f3631 (garden_route, wide_sea): merge without conflict, 10474 other objects in the same order, 8117 meshes identical,
  OceanWater still at -687; on the rocks 47 stands at the same height with and without.
- Pictures: roof way, platform (one direction only, 47 cannot turn there), rooftop, yard, gate, helipad, street, street's east end, garden,
  west garden, dock, rocks.
