# C1_4, playtest 045 rows 6 and 39: the gate (011) and the see-through grass by the river (032)

Read-only research, 2026-12-28. No game was run and nothing was built. Read from: the worktree join-11e (tools, rr_*.py, c47gfx
rast.rs), the clean C1_4.zip, and the C1_4.zip built for playtest 045 (read where it lies, not copied). The scratch scripts are in
`J:\GameDev\C47-wt\join-11e\tools\_tmp_c14_045\` (git-ignored): `near.py` (meshes near a point, world box, texture and face
flags), `faces.py` (world corners and uv of every face), `alpha_faces.py` (alpha-tested textures of a level, ranked by their
soft alpha), `proj.py` (rough projection into picture 032).
World: cm, y up, +x east, +z north. Yaw in the snapshot: -90 = north (picture 012, the binoculars' compass, says so).

## Row 39 (worse): "sort of see-through geometry" by the river (picture 032, 20:22:08)

**Object:** `C1_HongKong/C1_4-Garden.zip/C1-4_GardenBalcony/RiverEdge_06` (clean C1_4.zip header 0x4f9ac, built 045 file
0x5c938). It is a strip of 8 quads that softens the edge between grass and riverbank, texture `C1_Grass_01a`, face flags 0x2a0
(texture + lightmap + bit 0x200 = alpha test, no blend; re-lighting.md has the table of these bits). Its siblings RiverEdge_01..05
and _07.. use the same texture: 88 faces in C1_4. Nothing else in the level uses that texture. The river here runs north into the
drain under the gateway between GuardTower_01 and GuardTower_02. That drop into the sea is the "waterfall".

**Evidence**
- 47 at (-3110, -560, 8662), facing WNW (yaw -37.4). `near.py`: RiverEdge_06 lies 77 cm from him: box x -3481..-3187,
  y -779..-526, z 8380..9101. It is the only alpha-tested sheet within 2 m. Branches_01-NoColi (0x2a7) is 2 m south, behind the
  camera.
- The mod does not change the strip: it has the same 8 faces and flags 0x2a0 in the clean file and in the 045 build.
- `faces.py`: v runs from 0 at the bank's top edge to 1 at the water. The texture's alpha by eighths of its height is
  42, 163, 250, 255 | 255, 234, 149, 31. The HD pack's 512 px copy has exactly the same profile, so the hd_textures switch
  makes no difference. `alpha_faces.py`: 21 % of its texels lie between the engine's cut (0.5) and 0.95. They are two soft
  bands, one along the bank and one along the water.
- The strip floats above the ground: 16-28 cm above Ground_06 along its top edge, and 58-60 cm above it in its middle row
  near the tower (z 8906 and 9100). Its last two quads (z 8905..9100) run into GuardTower_01 (x -3300..-2900, z 8950..9350).
- `proj.py` (camera guessed 110-150 cm behind the right shoulder): the strip's top edge projects as a diagonal from lower left
  to upper right. Its last quads land at about x 1370-1830, y 250-740 of the picture. That is where the tower's stone shows
  through a green film in picture 032.
- c47gfx `plugins/c47gfx/src/rast.rs`, P3b `a2c_draw` (commit 3d194574a, "Leaves: alpha-to-coverage", playtest 022): with MSAA
  live, every polygon with key bit 0x200 is drawn with GL_SAMPLE_ALPHA_TO_COVERAGE, and the engine's cut stays at GREATER 0.5.
  The 045 install had `MSAA=4` and `AlphaCoverage=1` (snapshot `mods.c47gfx_ini`).

**Cause:** in the stock game a texel above 0.5 is fully opaque and one below is cut, so the strip is solid grass with a hard
edge. With alpha-to-coverage a texel between 0.5 and 1 covers only 2 to 4 of the 4 samples, so it is drawn 50-95 % opaque.
In C1_Grass_01a that is not a thin edge but two broad bands (about a fifth of the picture). They become half-transparent film,
and because the strip floats up to 60 cm over the slope and runs into the tower, the ground and the stone below show through
it with parallax. The mod's over-the-shoulder camera stands right above it. The cure for the playtest 022 tree flicker causes
this. The level data is stock.

**Smallest cure:** snap C1_Grass_01a's alpha to 0 / 255 at the engine's own cut (>= 128 becomes 255, below becomes 0) in
C1_4's packs when the mod is built. Do it in the RGBA texture in Pack.PAL (all mips), in the DXT3 copy in Pack.DXT, and in the
HD pack's PNG in case hd_textures is turned back on. The 045 build already writes full Pack.PAL / Pack.DXT for C1_4, and the
texture is used in C1_4 only. The result looks exactly like the stock alpha test, and A2C still softens the cut line (filtered
texels at the edge) without leaving a see-through band. No plugin change and no new switch: it can ride on an existing C1_4
level step. Proof: a headless shot from 47's spot, C47GFX_A2C=1 against =0, before and after the snap. The band must be gone and
the edge must not flicker.
- A wider follow-up for the owner's eye: the same softness is in other alpha-tested, unblended textures (`alpha_faces.py`,
  share of soft texels: bottle_00 0.67, AquaGlass 0.62, C1_Window_01/02 0.5, C1_Window_03 0.28, Bush_02a 0.14, CliffWall_01b
  0.08). Since playtest 022 they are all part see-through under A2C. The windows may even look better that way. Snapping all of
  them would bring back the stock look everywhere. The other general option is a texture-env alpha ramp (4a - 1.5) around the
  A2C draw in rast.rs. It is heavier and touches the engine's two-pass lightmap state.
- Not a cure: AlphaCoverage=0 brings the 022 tree flicker back. Lowering the strip onto the slope does not remove the film.

**How sure:** object fairly sure (the only alpha-tested sheet at the spot, and the projection lines up with the green film over
the stone). Cause fairly sure from the code, the texture's alpha and the 045 ini, but not yet seen in a game with A2C off.

## Row 6: "It is weird that you can see this gate" (picture 011, 20:04:25)

**Object:** the backyard's north gate, a static double gate in the yard's north wall:
`C1_HongKong/C1_4-Facade.zip/C1-4_Backyard/Dooxr_01` (both wings with handles, x 4650..5150, z 5818..5864; clean header 0x39490)
and `porten_muggup04` (a second copy of the left wing), with `port_wall01` / `port_wall02` (side pillars), `port_top_pole_01` /
`_02` (the beam roof) and `Wall_02` / `Wall_03` (the wall, 4 m high, barbed wire `Object08..11`). Dooxr_01 has no routine: it is
a picture of a gate and never opens. It is not Lei's gate (IronFenceDoor_01/_02, the south gate that lei_gate makes openable).

**Evidence**
- 47 at (4146, 719, 4398) on `FireStairPlatform`, the landing at the top of the yard's fire ladder (y 705), facing north.
  Pictures 012 and 013 were taken 10-20 s later from the same spot. The binoculars' compass in 012 points north, over open
  water.
- Behind the gate, in the clean level: only `Ground_04`, an asphalt strip x 4148..5548, z 5800..6900, y 0. North of z 6900
  there is nothing until the sea sheet (OceanWater starts at z 8028, y -687). There is no quay wall, no house and no road. The
  mod touches none of these objects (no tool or note names Dooxr_01, porten_muggup04, port_* or Ground_04).
- From the yard's floor the 4-4.5 m wall hides all this. From the landing (eye about y 880) the view passes over the wall: it
  reaches the ground out to about z 8800, so the whole space behind the gate is in view.
- In stock nobody stood there: the ladder ended 1.8 m above the ground and could not be climbed (rr_lei_gate.py `ladder()`),
  and the landing was only a spot in Lei's cut sequence (FreeConcubine Pos_Hitman04). `lei_gate = yes` (on in 045) makes it a
  real standing spot. roof-ladder.md even keeps it as "a place to look from".
- `roof_view = yes` (on in 045) fills the spot with tools/rr_roof_view.py: GROUND sheet (4450, 5950)..(6700, 8000) at y -35,
  QUAY along z 8000, and one NEAR house `("red", 5700, 7080, 3, .5)`, which spans about x 5300..6100, z 6380..7780, 7 m high. In
  picture 011 that is the red block with the flat railed roof to the right of the gate. Directly behind the gate (x 4650..5150)
  nothing stands, so the line of sight runs over an empty lot and straight onto the harbour water.

**Cause:** a stock fake gate. It was made to be seen only from the yard's floor, as a gate "to somewhere". Now that lei_gate
lets 47 stand on the landing, he can see that it opens onto a 21 m empty lot and the open sea, with the one added house beside
it instead of behind it. It is level design laid bare, not a render fault.

**Smallest cure:** one more line in rr_roof_view.py `NEAR` (append it at the end, so the THINGS / MASTS indices stay as they
are): a house right behind the gate, e.g. `("red", 4750, 7300, 0, .5)` (x about 4350..5150, z 6600..8000, 7 m, its back on
the quay line). From the landing, the line over the gate then ends on a house front 8-14 m behind the gate, and the gate reads
as the way into a lane. The house is visual only, like the rest of roof_view: no collision, nothing 47 can reach (the strip is
walled and the gate never opens). The `seen()` face culling keeps its south face, because EYES has a point at (4300, 920, 4300),
next to the landing. test_roof_view's "bare background" share can only drop. A second, equally small option is to move the
existing red house from x 5700 to about x 5000 instead of adding one, but then the gap opens on the right.
- If "weird" means that the gate should lead somewhere for real, that is a much bigger job (an opening gate and a lane to
  model). Ask the owner with picture 011 before building that.

**How sure:** object sure (the only gate in the frame; positions, facing and the empty space behind it come from the level
data). What bothers him is a reading of one sentence: fairly sure it is "a gate onto nothing, seen from above". The cure is
data-only and cheap to try, but its look must be checked from the landing (a shot with lei_gate on, 47 on the platform, facing
north).
