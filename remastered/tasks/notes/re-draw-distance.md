# Draw distance / pop-in by camera angle (playtest 022, F12 010-014) - research, no code yet

## FOUND (step 1, 2026-12-10 evening): the widescreen fix's own draw distance, not portals
- **Room bits are not per-frame visibility.** `scratch/probe_room_vis.py` sweeps yaw -40..+40 at the 010 spot.
  - Only 3 interior rooms change 0x0c000000 (15 -> 1d), and they never go back: a "seen once" mark.
- **First person** (`scratch/probe_fp_sweep.py`; 47 out of the picture), C1_4 at the 010 spot:
  - 4:3, no widescreen fix, with or without c47gfx: the apartment block at the end of the street is drawn at every
    yaw (`test-results/fp_sweep/s010_sheet.png`, `gfx43_sheet.png`).
  - **C47_WIDE** (h1w.asi + h47.ini at 1280x720, the owner's setup): the block is MISSING at every yaw in -20..+20,
    only the skyline shows (`gfxwide_sheet.png`). This matches F12 010-013.
  - Same, with h47.ini `Draw_Distance = 20.0` instead of the shipped `6.0`: the block is drawn (`wide_dd20_sheet.png`).
- **Cause (exact; `scratch/probe_h1w_patches.py` diffs live code against the files).**
  - h1w (third-party widescreen fix) patches HitmanDlc 0xfce4ec2. The original is `mov eax, [ebp+0x18a]` ... `push eax`
    (+0xb): it pushes the high dword of the camera's Far double (+0x186) to the renderer.
  - h1w writes `push <h47 Draw_Distance as float bits> ; nop` there, and a nop at +0xb.
  - The renderer then reads a double whose high dword is a float's bits: 6.0 -> 8192 cm (82 m), 9.0 -> ~2.6 km,
    15.0 -> ~1.7e7 cm (no limit at all). This holds whatever the camera's Far, and so our DrawDistance, says.
  - The fog still follows the camera Far, so at 82 m there is a hard planar cut with no fog. A building just past it
    shows when 47 turns, because its depth = distance x cos(angle).
  - Raising Draw_Distance is no fix: 15.0 means "no far plane". The C4 jungle went 2.7 -> 10.7 ms/frame.
- **Fix (in c47menu):** first_person.rs `h1w_undo` puts the 7 original bytes back on the game thread, on the first camera
  set (fp_record, every view). It only acts when the bytes are exactly h1w's.
  - The camera Far (the level's value x DrawDistance) decides the cut and the fog again, as in the stock game.
  - h1w's other patches (the widescreen ones) stay. Export c47menu_h1w_undo: 1 = undone.
- **Test `tests/test_h1w_draw_distance.py` PASS.**
  - C1_4, the F12 010 spot, first person, h1w + the shipped h47.ini + DrawDistance 250.
  - Undone: the end-of-street block is drawn. With h1w's bytes written back: cut. Street-end patch differs by 13.6.
  - Frame time, lockstep, best of 3 x 60 (`--fps <level>`), h1w's 82 m -> undone (camera Far x 250 %):

    | level | h1w's 82 m | undone (camera Far x 250 %) | spot |
    |---|---|---|---|
    | C1_4 | 2.16 ms | 2.34 ms | level start |
    | C1_4 | 1.75 ms | 1.73 ms | street spot |
    | C3_1 | 3.81 ms | 3.70 ms | |
    | C4_1 jungle | 3.22 ms | 6.23 ms | DrawDistance 250 now really applies there |

  - If the jungle cost matters, a per-level DrawDistance (C4 at 100-150 %) is the knob: fog hides it anyway.
- The h47 Draw_Distance sync idea (6 x DD / 100) is dropped: it can't work, because the value is a float written over
  a double's high word.
- The portal analysis below stays as background. Not needed now.

## Earlier analysis (before step 1)

Owner (022): in C1_4's street (F12 010-013, 47 at x -190 .. 400 looking +x, yaw ~178) a far building at the end of the
street is missing. It shows when 47 turns left / right or walks closer (014, x 1523). The owner wants it tied to the
player's distance, so turning the camera never pops distant buildings in or out.

## What we know
- **Camera far plane.** The gameplay camera `MouseConCam` (ZCAMERA, a double at +0x186) holds the far plane. c47menu
  `DrawDistance` scales it, and the renderer's distance fog follows it (`movement.md` item 1, `tex-upscale.md` "Pop-in (4)").
  The 022 playtest copy runs DrawDistance=250: C1_4's 6000 cm becomes 15000 cm (150 m).
- **Probe** `tools/scratch/probe_draw_distance_c1_4.py` puts 47 at the F12 010 spot, turned 0 / +-5 / +-10 / +-15 /
  +-30 deg, with DrawDistance 250 / 600 / 1000. Far comes out 15000 / 24000 / 24000 (c47menu clamps), and the shots
  (`tools/test-results/dd_c1_4/`) are the same at every Far. At +10 deg the apartment block at the end of the street
  is drawn the same at 150 m and 240 m.
- In 014 the building stands at most ~30-50 m past 47 (x 1523). From the 010 spot that is ~50-60 m, well inside 150 m.
  **So the far plane does not cull it.** Planar far-plane culling would also explain "turning shows it": depth along
  the view axis = distance x cos(angle). But that only matters near Far, and this building is far closer.
- Headless limit: the stock third-person camera sits right behind 47, so 47 covers the centre of the picture (the
  vanishing point down the street). The straight-ahead case can't be seen without moving the camera.
- **C1_4 has 168 ZROOMs and 437 ZGATEs** (`walkthrough-c1_4.md`). Room objects carry visibility bits 0x0c000000 that
  change with where 47 is (`saves-solid.md`: C1-4_Corridor03 0x1d88.. -> 0x1188..).

## Likely cause: room / gate (portal) visibility
- The street is split into rooms joined by gates.
- A room is drawn when the camera's room can see it: the current room plus rooms reached through gates that lie
  inside the view (typically each gate's screen rectangle, clipped to the parent gate's rectangle).
- That is decided by the camera's view, not by distance. A gate at the end of the street that is nearly edge-on, or
  just behind the clip rectangle of a nearer gate, fails the test looking straight ahead. Turning a little changes
  the projection, and the room behind it appears. Walking closer makes the gate big on screen, so it passes.
- Owner-visible symptoms (pops by angle, shows when closer) fit this, not a distance cut-off.

## Next steps (in order, with sizes)
1. **Confirm (0.5 day).** Two cheap ways:
   - Free / first-person camera so 47 doesn't block the centre: c47menu first-person mode, or move the camera
     object's matrix.
   - At the 010 spot, sweep yaw in 1 deg steps and read the room objects' 0x0c000000 bits each step. Expected: the
     end-of-street room's bit flips at the angle where the building pops.
   - Also name the building's room and its gate (level dump: `tools/levelnav.py` / the ZROOM list).
2. **Find the gate test in HitmanDlc / EngineData (1-2 days RE).** Where rooms get the visible bit each frame (writes
   to the object flags +0x3c with 0x0c000000), and the gate projection / clip code it calls.
3. **Fix options:**
   - **A. Distance rule on top of portals (recommended, 1-2 days after step 2).** Hook the per-frame room visibility:
     any room whose bounding box is within R of 47 (R per level, e.g. 60-80 m, or from DrawDistance) is marked
     visible regardless of gates. Cost: more rooms drawn in open areas. C1_4 frame time is ~2 ms in lockstep, so
     there is room. No pop by angle within R; rooms beyond R still use the gates (far, mostly fogged).
   - **B. Loosen the gate test (1 day after step 2).** Grow each gate's screen rectangle by a margin, or skip the
     parent-rectangle clipping, so nearly edge-on gates still pass. Cheaper per frame, but it may still pop at some
     angles: a smaller fix, not a guarantee.
   - **C. Level data (no code, per spot, 0.5 day each).** Mark the end-of-street room as always visible (room flags /
     gate data) for C1_4 only. Quick for this one street, but it doesn't scale and needs the room format.
   - **D. Far plane / fog (already have it).** Doesn't help here: proven above, Far 150 -> 240 m changes nothing.
     It stays the knob for real distance pop (C2_1 cranes, `tex-upscale.md`).
   - (The planar-vs-radial far-plane issue is real too, but separate. If pop near the fog edge ever shows on turns,
     use radial fog (GL_NV_fog_distance EYE_RADIAL, or c47gfx's depth haze from radial distance) and set Far =
     R / cos(half diagonal FOV). About 0.5 day.)
4. **Test plan (any fix):**
   - Headless at the 010 / 011 / 013 spots with a free camera, sweeping yaw: the building pixel region must not
     change between steps, apart from the expected parallax.
   - Frame time with and without the fix (lockstep, best of 3).

Question for the owner / Coordinator: OK to spend step 1 (0.5 day) to confirm before the RE?
