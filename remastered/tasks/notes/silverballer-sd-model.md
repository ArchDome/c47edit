# Silverballer SD model + pistol audio audit (playtest 030)

Owner (playtest 030): "In the shop and in game the Silverballer SD used the Beretta SD model. Make sure audio and
models are consistent everywhere."

## Cause
- `new_silverballers` (tools/rr_new_pistols.py) cloned GunBeretta92_Silenced -> GunSilverballerSD and transplanted
  SD_PARTS from SILVERBALLER_DONOR (mod/handmade/C1_HongKong/C1_3.zip). That donor's
  Items/GunBeretta92_Silenced/Beretta92Silenced is the hi-res Beretta 92SD (1128 verts, byte-identical to C1_4's):
  there never was a hand-made Silverballer SD in it.
- The shop (i) preview (rr_laptop_silverballer.apply_silenced, SD_FRAME = that same donor mesh) did the same.
- The real Silverballer SD = mod/assets/models/Silverballer.glb WITH its "Silencer" parts (the loud gun excludes
  them). Silencer: z 28.01..43.96 in the Hardballer item frame (the gun ends at 27.96), 16 units long.

## Fix
- rr_new_pistols.sd_frame: the SD clone's frame / slide / slide-MatPos / PosBox_CartridgeEject take the
  GunHardBaller objects' position + rotation (header words 4 / 3); PosBox_MuzzleFlash / Smoke / Exit / Light = the
  Hardballer's moved 16 along the frame's z row (lands at group x -28.2, where the Beretta SD's own muzzle was).
  Then c47_glb.apply puts Silverballer.glb (silencer kept) + Silverballer Slide.glb on those parts, in the same call
  as the loud clone's jobs (sd_glb_jobs). Item props, states and sounds of the silenced item stay.
- Shop preview: build_mod.sd_preview_donor() = C1_3 + all SILVERBALLER_GLB jobs without the exclude;
  preview_zip(..., sd_donor) -> apply_silenced(frame=FRAME, slide=SLIDE) fits it into the Beretta SD hi-res box.
- Missions: new_silverballers now runs AFTER the armory, so every mission has both new pistols (before: C0_1, C1_1,
  C4_1, C4_2, C5_1, C5_2 had no GunSilverballerSD - no stock Beretta SD to clone - while C5_1's laptop sold it).
  Laptops keep the old order (preview_zip expands a Repeat-pack laptop, which the armory's imports need: running the
  armory first on C1_3_Laptop failed on Repeat.PAL).
- build_mod.armory_pistol_models: those 6 missions' armory-imported GunBeretta92_Silenced was the stock 41-vertex
  model; it now gets the same hi-res parts (HARDBALLER_DONOR, bake_slide) as everywhere else.
- rr_sd_sounds.LIKE_DEFAULTS: in those 6 missions Gun_Silenced is only a name in SNDR (no SNDC object), so the SD
  shot (params copied from it) was skipped and the SD kept the stock shot. Default params = the value every clean
  mission has (72, 4, 0, 0).

## Audio audit (built with new_silverballers + dual_pistols + armory, every mission)
- GunSilverballerSD: RR_SD_Shot / ClipIn / Chamber / Empty in all 13 missions (after the fix).
- GunSilverballer: RR_SB_Shot; reloads + empty = the Hardballer's (AMT_Clip-In, AMT_Chamber, Gun_Empty).
- GunHardBaller / GunBeretta92 / GunBeretta92_Silenced: the game's own (no RR_ sound).
- Every <item>2 second copy: same sounds and meshes as its first copy.
- Open: in levels where the armory imported a gun whose sound the level holds only as an SNDR name (Gun_Silenced for
  the stock Beretta SD in the 6 missions above; Desert Eagle shot/reload in C1_1, C2_1, C2_2), the gun may be silent
  in game - not checked (tests are muted). Also: the armory-imported Desert Eagle is the stock low-poly one there.

## Test
tools/tests/test_silverballer_sd_model.py (static over build/release + game: C1_1 item menu / third / first person /
fire for both pistols, C2_1 laptop (i) previews). Screens: tools/test-results/silverballer_sd/.
