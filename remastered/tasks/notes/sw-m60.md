# sw-m60 - Q35 hi-res M60 (newest first)

## 2026-12-22 (swarm helper, branch sw-m60)

Done:
- d4a6ef8 `tools/rr_m60_model.py` + `tools/tests/test_m60_model.py`, build_mod hook (after new_silverballers, mission
  levels), feature `m60_hires = yes` in mod/features.ini. e8a43df / 8e8fd55: test tweaks (RUN_ALONE, captions).
- Build: C1_1, C4_1, C4_2, C4_3 get "hi-res M60 (35 shop parts, 1239 verts, scale 0.998)".

Evidence (18:30-19:00):
- `python tests/run_all.py m60_model` (with the game): 1 of 1 passed (617 s incl. queue, PC slot). Lineup: worst piece
  Box01 off by 0.0013 (limit 0.01), fit turn 0.002 deg, scale 0.9982; muzzle (0, -0.1, -0.01) vs stock (0, -0.1, 0);
  length 110.00 = stock; RifleM60 properties + 15 children's placements byte-identical before / after the step; the
  side-by-side rows differ in 1.3 % of tiles; golden m60_model/side_by_side blessed on PC47 and passing.
  In game: C1_1 loads, 47 takes the M60 from the item menu, fires (clip 50 -> 49), game alive.
  Pictures: tools/test-results/m60_model/side_by_side.png, in_hand_vs_shop.png, third_person.png.
- `python tests/mutate.py m60_model --no-baseline`: const STOCK=True (old model) -> red (verdict), 21.1 % of the
  rows differ, golden 12.6 %; "proven".
- Installer: reads only files it already backs up (mission zips, every *_Laptop.zip, Repeat.PAL/.DXT).

Unproven: the M60 on 47's back / on the ground and the C4_1 pick-ups were not looked at in the game (static: pick-ups
have no mesh, they reference RifleM60); C4 levels not run in the game; first-person (F1) shot is clipped too close to
judge.

Findings:
- The shop's hi-res M60 is in every `*_Laptop.zip`: `<clip>/AllLevels/LapTopMain.zip/AllLevels/Items_hires.zip/Weapons/M60_Hires`
  -> `Group` -> `Bipod` (8 meshes: legs Cylinder10/13, feet Box01/15, Box09/12/16/18) and `M60_Main_group` (27 meshes:
  Body, Barrel02, GasBarrel, Handle, Top Lid01, Loader, FeedMouth*, sights, ForwardGrip, Carryinghandle, ...).
  35 meshes, 1 239 vertices, 693 tris + 803 quads, unlit (flags 0x20/0x220/0x227), no lightmap slots, textures 80..90
  of the laptop's PackRepeat.* (Repeat.PAL/.DXT). C1_1_Laptop.zip is used (same copy everywhere).
- M60_Main_group is turned 8.5 deg about z in the shop (display tilt on the bipod). Composing everything into
  M60_Main_group's frame removes it; the bipod stays attached where the shop puts it (deployed, legs down ~23 units).
- In that frame the shop model has the in-game M60's axes (barrel +x from muzzle, up +y) and size (110.2 vs 110.0):
  the fit is a shift + scale 0.998, muzzle centre onto the stock muzzle (y -0.1, z 0 = PosBox_MuzzleExit / Flash).
- Game M60: `Items/RifleM60/M60`, one 57-vertex mesh (texture 1025), placed in RifleM60 by a fixed matrix. Pick-ups
  (`Pickup M60` ZITEMs in C4_1) have no mesh of their own: they reference the RifleM60 item group, so they get it too.
  No other object shares the stock M60 mesh.
- Engine face order: all triangles, then all quads (mind palace c47_to_glb build_mesh); indices stored as 2 x vertex.
  c47_transplant.merge_meshes refuses quads, so rr_m60_model has its own merge.
- c47_transplant reads Pack.PAL/.DXT from the donor: the laptop has PackRepeat.*; rr_m60_model writes a temporary
  full-pack copy (c47lvl.packs) as the donor and hands the merged mesh to transplant through the donor's Body slot
  (c47mesh.mesh_raw swapped only for that object, only during the call).

Check: `python tools/tests/test_m60_model.py [--level ZIP] [--no-game]`; `--stock` = old model, expected FAIL.

Open / for the owner:
- The bipod is DEPLOYED (as the shop shows it). If it looks wrong in hand, folding it is a small change (rotate the
  Bipod group's pieces about the hinge before the merge) - owner's call.
