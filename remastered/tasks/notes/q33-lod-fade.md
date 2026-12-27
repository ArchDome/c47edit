# Q33: smoother LOD fade-in at distance - research (account 3, 12-23), no code yet

Owner (041, C2_2 snapshots 004-005): "smoother LOD fade-in at distance". I did not open playtests/, so I don't know
which of the mechanisms below the snapshots show. **Step 0 for whoever picks this up: look at 004-005 and say whether
the pop is a character (body changes shape / detail), a piece of scenery (appears or is cut), or the far plane / fog
edge (re-draw-distance.md).** The ranking below assumes characters or scenery. The far plane is already handled
(DrawDistance 250 + h1w_undo).

Sources: HitmanDlc / system.dll decompiles (J:\Tools\ghidra_projects\decomp, local only) and constants read from the
clean HitmanDlc.dlc (image base 0x0fcc0000). Addresses are HitmanDlc VAs at that base.

## What the engine does

### 1. Characters: a hard mesh swap at 21 m (out) / 20 m (back)
- Function 0x0fdb3e70 is the per-frame draw of a skinned character (skin at +0x1f6, the object c47turn head_pose
  works on). It is a vtable slot of three classes (entries at 0x0fec6310 / 0x0fec8ab4 / 0x0fecabc4).
- It keeps a wanted LOD in +0x1ee (0 = near mesh "Ground01", 1 = far mesh "Ground02", see char-poly.md), only when
  the object has a far mesh (+0xc2 != 0):
  - `LevelOfDetail` (Hitman.ini, system.dll key; SysInterface +0x55, default 1, clamped 0..2):
    0 = always far mesh, 2 = always near mesh, 1 = by distance.
  - By distance: the SQUARED camera-to-character distance is compared with two doubles:
    - near -> far when it is over 4 410 000 (21 m): `fcomp qword [0x0fec8e38]` at 0x0fdb3f04 (operand at 0x0fdb3f06);
    - far -> near when it is under 4 000 000 (20 m): `fcomp qword [0x0fec6098]` at 0x0fdb3f1d (operand at 0x0fdb3f1f).
    So there is already a 1 m hysteresis band.
  - A camera flag (camera +0x14e bit 0x100000) gives distance 0, i.e. the near mesh. +0xc1 forces the near mesh (probably
    47 / special characters).
- 0x0fdb4080 applies it: when +0x1ee differs from the applied +0x1f2, it calls the object's vfunc 0x46c(level), which
  swaps the mesh in one frame. **There is no fade.**
- The distance is absolute (cm). It ignores resolution, FOV and the camera Far. The thresholds were tuned for 640x480.
  At 1440p a character 21 m away is about 3x as many pixels tall, so the 113-123-vertex Ground02 body swapping in is
  much easier to see.
- 0x0fec8e38 has no other user. 0x0fec6098 (4e6) is shared by two other compares (in 0x0fd980f0 and 0x0fe24900), so **patch the instruction operands, not the data**.

### 2. Scenery with a visibility range: a planar depth slice, as a percentage of the camera's near..far
- 0x0fd6d450 is the per-object visibility / draw-range test, called from the geometry walk 0x0fd4ec10.
- Objects with flag 0x200 in +0x78 carry a range: doubles +0x88 (min %) and +0x90 (max %). They are set by the setter
  0x0fd6b1a0 (Msg_SetVisRange / SetVisRange; min = max = 0 clears the flag) and by level data.
- The test turns the range into a depth slice
  [near + (far - near) x min / 100, near + (far - near) x max / 100] from the camera's near (+0x17e) and Far (+0x186).
  It passes the slice to the camera's draw vfunc 0x3dc, which clips the object to that slice.
- So the cut is along the VIEW AXIS (planar), like the far-plane problem in re-draw-distance.md: an object at the edge of
  its range is cut or appears when the camera TURNS, not only when 47 walks. Parts of an object can be cut mid-mesh.
- The slice scales with the camera Far, so c47menu DrawDistance=250 already pushes these switch points out 2.5x
  (and fog follows).
- `LevelOfDetail` here:
  - 0: objects whose max is under 99 % are not drawn at all;
  - 1 (default): the slice;
  - 2: an object whose range starts past 0 and ends at or under 100 % (a "far version") is culled, unless flag 0x80
    (objects with a gate / room list) is set. A max at or under 100 % is drawn over the full near..far. So the near
    version is drawn all the way out and the far version is dropped: no switch.
- Unknown: how many objects in C2_2 (or any level) carry 0x200 ranges, and whether some "far-only" pieces have no near
  twin, which LevelOfDetail 2 would make vanish. The probe in test plan T2 answers both.

### 3. Not LOD
- The "No LOD group defined" warning at 0x0fddeec0 (MSG_CHANGENUDE) is the clothes model group for taking a disguise,
  not distance LOD.
- Our Hitman.ini (build_mod.py MAX_GRAPHICS) sets TextureResolution / ShadowDetail / Anisotropy but **not
  LevelOfDetail**, so players run the default 1 (both switches active).

## Candidates, ranked

| # | Change | Patch point | Size | Fixes | Risk |
|---|---|---|---|---|---|
| 1 | `LevelOfDetail 2` in MAX_GRAPHICS (Hitman.ini) | build_mod.py MAX_GRAPHICS / _GFX_KEYS, installer | XS, no code | Character swap gone (always Ground01). Scenery: near versions drawn to Far, far versions dropped | Far-only pieces without a near twin vanish (T2 lists them). More polygons (irrelevant today; check frame time) |
| 2 | Character swap distance scaled to the screen: switch at D = 21 m x (height / 480) x (stock FOV / FOV), band 10 % | c47gfx or c47menu: rewrite the two fcomp operands (0x0fdb3f06, 0x0fdb3f1f) to point at our own doubles (squared), updated on resize / FOV change | S | The swap happens where Ground02 is as small on screen as in 1999; the band stops flip-flop at the edge | Low. Two test_signatures rows. Only needed if #1 is rejected (e.g. far-only scenery loss) |
| 3 | Swap only when the character is off screen or small: defer the 0x46c call in 0x0fdb4080 while the character is in view and closer than D2, cap the wait at ~2 s | hook 0x0fdb4080 (vtable slot, 3 vtables) | M | A visible swap becomes rare (you turn away, it swaps) | Needs an on-screen test (project the bounding box with the camera). An unapplied far LOD costs nothing |
| 4 | Scenery slice made radial + whole-object: decide in / out per object from the radial distance of its centre (with a band) instead of clipping to a planar slice | 0x0fd6d450, where the slice is computed, before the 0x3dc / 0x3e0 call (give the full near..far, or skip the draw) | M | No pop or mid-mesh cut on camera turns | Object centre vs extent: big objects need the bounding sphere. The two versions of an object must flip in the same frame (same centre, so the same test does it) |
| 5 | Dithered cross-fade (screen-door) over ~0.3 s at a switch: draw both versions with a complementary glPolygonStipple, or with alpha-to-coverage when MSAA / AlphaCoverage is on | renderer draw mode for the object (RenderOpenGL), driven by a per-object fade timer from #3 / #4 | L | A real fade | Each switching object drawn twice for 0.3 s. Needs the per-object draw call in RenderOpenGL. Stipple looks dated at low resolution. Do it only if the owner still sees pops after #1 / #2 / #4 |
| 6 | Alpha blend fade | as #5 with blending | L | Fade | LOD pieces aren't depth-sorted: blending gives see-through bodies / sorting errors. Not recommended |

Recommendation: do T1 + T2 first (an hour of probing), then #1 if T2 shows no far-only pieces. If T2 finds far-only
pieces, keep LevelOfDetail 1 and do #2 (characters) and #4 (scenery). #5 only if the owner still sees pops.

## Tests (measurable, headless, lockstep)

- **T1 character swaps** (C2_2, harbour guards; c47menu or c47gfx export reading each character model's +0x1f2, or
  counting 0x46c calls). Scripted walk: 47 (camera behind him) walks from 40 m to 5 m toward a guard group and back,
  in fixed steps.
  - Record every swap with its distance. Stock: swaps at 21 m out / 20 m in.
  - Pass for #1: 0 swaps. For #2: swaps at the scaled D. For any: no swap pair within the same 0.5 m (no flip-flop).
- **T2 range-object census** (each level, at load): walk the level's objects and list those with +0x78 & 0x200, with
  min / max % and name. Group near / far versions (same name stem, adjacent ranges). List the far-only ones (min > 0,
  no near twin).
  - This decides #1 and is worth committing as a probe.
- **T3 pop score along a path** (all candidates): fixed camera path (C2_2 harbour, a walk plus a yaw sweep +-30 deg at
  three stops), 2 runs. Frame diff between consecutive frames, minus the median diff of the path, counting pixels over
  a threshold in compact blobs = "pops".
  - The yaw sweep separates #4's planar cuts (pops while turning in place) from distance switches.
  - Pass: the pop count drops versus stock by the candidate's target (character pops = 0 for #1). Screens at each pop
    for the owner.
- **T4 frame time** (lockstep, best of 3, C2_2 + C4_1 jungle), as test_draw_distance.py: no more than +50 % / +2 ms.

Each fix also gets an old-route proof (the MUTATE / --stock form of its test), and a test_signatures row for every
hooked slot or rewritten operand (0x0fdb3f04 / 0x0fdb3f1d fcomp, the 0x0fdb4080 / 0x0fdb3e70 vtable slots,
0x0fd6d450).

## Measured in C2_2, 12-24 (job 6 steps 1 + 2; measurement only, no fix built, the owner put this one off)

Tools: tools/scratch/probe_visrange_census.py C2_2 and tools/scratch/probe_lod_pops.py [--far 12500]. Stock behaviour, LevelOfDetail 1, 640 x 480,
lockstep, own camera. Raw data and pictures: tools/test-results/visrange/ (not in git).

**T2 census:** 24 of 10548 objects have a range, all of them parts of the ship. (The probe first said 86: other classes keep something else at +0x78,
now filtered.) Metres at the level's own Far (50 m) and at the mod's DrawDistance 250 (125 m):

| Pieces | Near version | Far version | Switch at Far 50 m | at 125 m |
|---|---|---|---|---|
| Bridge (1 pair) | 0-30 % | 29-100 % | 14.5-15 m | 36-37.5 m |
| Cabin (4 pairs), hatches (4), stairs down "WayDown" (2) | 0-66 % | 65-100 % | 32.5-33 m | 81-82.5 m |
| Chimney_loda00 | 0-25 % | **none** (disappears) | 12.5 m | 31 m |
| C2-2_UltraLOD_01 (silhouette of the whole ship) | - | 98-1000 % | 49 m | 122 m |

**Far-only pieces: none** (the silhouette runs past 100 %; that LevelOfDetail 2 keeps it is read from the code, not tested). So the census does not rule out
candidate #1 for C2_2. Other levels were not counted.

**T1 character swaps:** 12 straight flights 40 m -> 5 m -> 40 m at three standing guards (74 characters watched), 15 cm a frame, 47 swaps in all, at Far 50 m.
- At the line: 26 swaps, to near at 19.7-19.8 m (13), to far at 21.1-21.3 m (13), as the code says (20 / 21 m, 15 cm steps). The same at Far 125 m: this
  distance does not scale with DrawDistance. No flip-flop at the line.
- Late: 21 swaps happen on another distance: a character who comes into the picture shows the mesh he had last for a frame, then changes. 16 of them beyond
  22 m, 5 within 13 m; two of these are the only flip-flop pairs (near -> far -> near in two frames, at 5.5 m and 10 m). Read from the state, not looked at in a picture.
- Two of the three targets never swapped themselves (closed rooms, probably not drawn); the numbers come from the third and from the others passed on the way.

**T3 pops:** the plan's frame difference did not work: it counts parallax and the camera going through walls (21-61 "pops" a run, nearly all false). Instead every
frame is drawn twice with the clock stopped, LevelOfDetail 1 and 2; the difference is what the level of detail does, and a pop is a blob of 40 pixels or more
of it (over 16 grey levels) that comes or goes within one frame. Flickering lamps are left out.

| Path (walk + three +-30 degree sweeps) | Far 50 m, run 1 / 2 | Far 125 m, run 1 / 2 |
|---|---|---|
| Guard group, 40 m -> 10 m, 564 frames | 0 / 0 | 0 / 0 |
| Ship's bridge, 90 % of Far -> 17 m (25 m at 125), 550 / 947 frames | **15 / 15** (1 walking, 14 turning) | 2 / 2 (turning) |
| Largest blob; most pixels different in one frame | 248 px; 1482 px | 43 px; 300 px |

- What pops is the ship: at 50 m the inside of the bridge windows fills in within one frame (pop_ship1_far5000_424.png), mostly **while the camera turns**: the range
  is a flat slice across the view, so turning alone moves pieces over the line. Both runs give the same frames; thresholds of 4 and 8 grey levels give the same count.
- With the mod's DrawDistance the switch points move 2.5x out and the pops nearly vanish.
- The guards' swap at 20 m is under the threshold in this dark level (under 100 pixels change by more than 4 grey levels). A bright level was not measured.
- Pixel counts are for 640 x 480; at 2560 x 1440 the same pop covers about 9 times as many pixels.
- If the owner takes this up again: the ship is nearly solved by DrawDistance, so candidate #2 (characters) is what is left, and it should be judged in a bright level.
