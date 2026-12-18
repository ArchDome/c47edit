# Pistol slides: doubled slide + Silverballer SD slide too high (playtest 035), 2026-12-17

Owner: "a couple of pistol models still have their slide loaded in the main model so when the slide pulls back during
a shot you see two slides. With the silverballer SD the slide height position is too high."

## Doubled slide
- Cause: `bake_pistol_slides` (playtest 031, fp-re.md) merged a copy of each `<gun>_Slide` into its frame so a slide
  shows before the first shot. On a shot the moving slide ran back over that static copy. Every hi-res pistol in every
  mission had it (Hardballer, Beretta 92, Beretta SD, Desert Eagle, Silverballer, Silverballer SD, the `*2` copies of
  dual_pistols, the armory's): the frames held all of the slide's triangles (slide surface doubled 0.84 - 0.95).
- Engine: pistol meshes are ZGEOM_ItemState objects. `State` = enumbits {IS_DEFAULT, IS_PICKUP, IS_HOLD, IS_HIDE,
  IS_USE, IS_ACTIVATE 0x20, IS_ACTIVATE2, IS_DROP, IS_EMPTY, IS_RELOAD, IS_RELOAD2, IS_ACTION, IS_ACTION2 0x1000}
  (DBL entry `<end ZGEOM_ItemState>`), then bIsMain (property string in HitmanDlc). FUN_0fdae810 files the object
  under each state bit of its mask (13 slots). Stock masks: frame 0x1FFF (bIsMain 1), `<gun>_Slide` 0xDF (Hardballer
  0x1FDF), `<gun>_Slide*Activate` (ZGEOM_MatPosAnim, the one that moves) 0x20.
- Probes (first person, C1_4, all six pistols; scripts `tools/test-results/pistol_slides/exp_*.py`):
  - before the first shot neither slide object draws;
  - from the first shot on, the Activate slide draws for good (frame by frame: it moves back, then stays on);
  - `<gun>_Slide` given a mask that shows it at rest (0x1FDF + bIsMain) also stays on: two slides while firing;
  - single-bit masks give mixed results (the slot table is shared with the _Empty / _Reload groups, last one wins);
  - the Activate slide with IS_ACTION2 0x1000 in its mask draws at rest on all six (bIsMain not needed).
- Fix (`pistol_slide_at_rest = yes`, `bake_pistol_slides = no`; `c47_transplant.slides_at_rest` in build_mod
  patch_level): the Activate slide gets the frame's mask (0x1FFF: every state, also dropped / NPC-held), `<gun>_Slide`
  gets mask 0 (never drawn), frame triangles on slide vertices are dropped. `c47_transplant.BAKE` (set in
  build_mod.load_features) stops transplant(bake_slide=...) baking. Stock low-res frames (quads / lit faces, own slide
  modelled in: the armory's Desert Eagle in C1_1 / C2_1 / C2_2, laptop previews) are left as the game has them (they
  still double after a shot, as in the original game - giving them the hi-res Deagle would fix that).
- The hand-made frames (mod/handmade C1_4) hold no slide of their own (side views:
  test-results/pistol_slides/side_c14.png; what stays inside the slide's box is barrel, hammer, rails). The old C1_3
  Silverballer import's base does have a static partial slide - only used with `final_model = no`.

## Silverballer SD slide too high
- Cause: rr_new_pistols.sd_frame gave the SD clone's parts the Hardballer's placement (header words 3 / 4) but not
  word 1, the PEXC extra chunk. On the slide parts that chunk is the MatPosAnim keys, which hold the slide's position
  in the group: the Beretta SD's (16.13, 0.89, -0.51) vs the Hardballer's (15.79, -1.44, 0). Fired, the SD's slide
  went to the Beretta's spot, (0.347, 2.326, -0.506) off, and stayed there.
- Fix: sd_frame copies word 1 too. After: (0, 0, 0) in every mission.

## Test
`tools/tests/test_pistol_slides.py`: static over every mission + laptop of the test install; `--game` = C1_4 first
person at rest / mid-shot / after per pistol (test-results/pistol_slides/<item>_{rest,mid,after}.png); `--stock` = the
same on a private C1_4 made as before the fix (expected FAIL, PNGs `*_stock_*`). test_fp_slide / test_gun_choice
accept unbaked frames.

## Armory Desert Eagle (2026-12-18)
`armory_hires_deagle = yes`: build_mod.armory_pistol_models also transplants the hi-res Deagle (DEAGLE_PARTS, C1_4 donor) into
the armory's low-res one (C1_1 / C2_1 / C2_2) before slides_at_rest. test_pistol_slides fails on a low-res GunDeserteagle left in.
