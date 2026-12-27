# shop-ballers-1224: the Silverballer's slide, insignia torn and lettering gone (fixed)

## Cause (offline simulation matches the owner's shot; the game's code was not read for it)
The engine reads a mesh's UV list by FACE NUMBER; the list holds records for the textured faces only. Silverballer Slide.glb has
6 faces without a texture (0, 1, 72-75, underside of the rear sight), so the other 496 took a neighbour's UVs. Not the wrong
texture or model, no rescale. **The mission gun is torn too** (playtest 042 C1_1, first person, GunSilverballerSD), so
"compare with the in-game model" compares with the same fault. The reference is the .glb.
The loading-screen turntable is pre-rendered from the .glb and is right on both sides: nothing to change.

## Change
- c47_glb.fill_untextured (apply(fill=True)): faces without a texture get the touching part's texture at one plain texel. Covers
  the shop, the missions and the second copies. test_glb_import part 1 (compare with c47edit) uses fill=False.
- rr_laptop_silverballer.texture_all_faces: the same for meshes already in a level; build_mod runs it on hand-made laptops (C1_2).
- Branch has 80235b2d cherry-picked (C47_ALONE=0).

- C1_2 shop (ours): the clean game's laptop has a real Hardballer and Beretta 92SD; the hand-made C1_2 laptop had a Silverballer in
  both. With silverballer = no, build_mod puts the clean game's two models back (rr_laptop_silverballer.stock_pistols). The
  file's own Desert Eagle and R93 stay. Checked in the files only, not photographed in the game.
- Branch has 80235b2d cherry-picked (C47_ALONE=0).

## Proven
- test_shop_slide_uv: --old FAIL (0 of 496 faces right, shop and mission); after the rebuild (15:52) PASS, 496 of 496.
- test_gun_choice --no-game: FAIL on the old build (C1_2), PASS after. test_glb_import, test_silverballer_names --no-game: PASS.
- Looked at, 042 files without / with the fix: shop loud and SD (C2_1), mission SD (C1_1), both sides of each. Insignia mid-slide,
  "CUSTOM SLIDE" and "CALIBER .45" readable on both sides, serrations at the rear, red sight dots back.
  Strip: tools/test-results/owner-1224/round2/silverballer_slide_before_after.png in the main checkout (not in git).
- Brightness, gun metal, before / after mean: shop loud 115.4 / 116.0, shop SD 110.9 / 111.4 (24 frames each); mission
  123.7 / 123.8 and 127.2 / 126.9 (one frame per side; 47 sways, so not pixel for pixel). Textures and lighting not touched.

## How to photograph the held gun
Orbit view hides it behind 47. repl.py + cmd_before_1.py (tools/test-results/shop-ballers, not in git): Camera01's SetMatPos (vtable
0x160) and SetFov (0x37c) slots point at a `ret 8`, then the camera is written by hand each frame.

## Game tests
(C47_ALONE=0)
- test_laptop_silverballer: PASS.
- test_silverballer_sd_model --dir <042's levels, fixed laptops>: **FAIL overall**. Static part and the mission part (both pistols
  taken, drawn, fired) are right; the shop part never opened a preview: it looks the rows up by their shown label, and the test
  install (new_silverballers off, so no texts for them) shows the raw keys GunSilverballer / GunSilverballerSD. Nothing about the
  models was tested there. Not run again without C47_ALONE=0, not run on the old build. The same two previews were photographed
  and looked at by hand (above). To do: accept the raw keys as labels in the test's shop(), or run it on a preset install.
- Game parts of test_glb_import and test_gun_choice: not run.
