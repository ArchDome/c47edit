# a3-sbpreview: Silverballer SD laptop preview, "slide texture / material looks wrong" (playtest 042)

Newest first. Static work only; no game runs in this session. No code changed: the hypothesis did not hold (below).

## 2026-12-24: the two one-change variants shot in the game: no difference; it is the texture's brightness

C2_1 laptop of playtest 042, new shop rows on, Silverballer SD (i) preview, same moment (lockstep). Brightness over the 10871 metal pixels of the gun:

| laptop file | mean | p10 | p90 | pixels that differ from "now" |
|---|---|---|---|---|
| now (042) | 121 | 72 | 164 | - |
| v_weird (header word 14) | 121 | 72 | 164 | 0 |
| v_sametex (the loud preview's texture ids) | 121 | 72 | 164 | 0 |
| v_mid (the two silver textures x 0.7) | 85 | 51 | 114 | 10851 |
| v_dark (x 0.5) | 62 | 38 | 82 | 10871 |

So neither the header word nor the texture copies matter. Darkening the frame + slide textures ("892-Pistol_01_WPNC_H3", "flipped baller texture",
RGB x 0.7 / 0.5) gives back the shading. The slide's lettering stays faint in all of them. Owner's call (his texture): now, 70 % or 50 %. Nothing in the
build changed. Not tried: PALN textures with mips. Pictures: tools/test-results/owner-1224/silverballer-sd-in-shop_*.png; zips and the two scripts
(sbdark.py, sbshoot.py): tools/test-results/sb_variants/ (not in git).
If he picks one: darken the two textures in the laptop preview only (rr_laptop_silverballer), not in the missions.

## 2026-12-23: face flags of the transplanted previews vs the stock hi-res models

Owner, playtest 042 voice note 12:43 (C1_4 laptop, screenshots Feedback/002 + 003): "the silver baller that does, the
texture is messed up, look at the slide ... Look how the material properties are." The shot is the **Silverballer SD**
row. That build has silverballer = no and new_silverballers = yes. So the preview is
`SilverballerSD_Hires/Beretta92_Silenced_Hires01/BerettaSilencedHires` + `..._Slide`, made by `rr_new_pistols.preview_zip`
-> `rr_laptop_silverballer.apply_silenced` (donor = build_mod sd_preview_donor: C1_3 + Silverballer.glb with its silencer +
Silverballer Slide.glb, via c47_glb). The loud row, `Weapons/Silverballer_Hires/...`, is built the same way through
`apply_zip`.

Data read: the playtest copies of C1_4_Laptop.zip and C2_1_Laptop.zip (read-only). Face record = 6 x u16 in XTFP
(c47mesh). Object header = 15 u32 in PHEA.

**Hypothesis "the transplant keeps in-game face flags that the laptop scene doesn't expect": FALSE.**
- f[0] (face +0, flags; c47edit FTXFlag): stock BerettaSilencedHires, Hardballer_Hires, DesertEagle_Hires (+ Slide),
  HKMP5, Uzi, knife, sawn-off: all 0x20 (bilinear texture; no lightmap 0xC0, no gouraud 0x100, no opac 0x200). The
  Franchi has 0x220 on 54 faces. Transplanted SD frame: 0x20 x970. SD slide: 0x20 x496 + **0x0 x6**. The loud
  Silverballer_Hires is the same (frame 0x20 x874; slide 0x20 x496 + 0x0 x6).
- f[3] lightmap, f[4] second texture, f[5]: 0 in both. No uv2 slots in either. `uv2_overruns` is clean on both laptops.
- f[1] (+2): stock triangles are always 0. Stock quads are 0 / 8 / 0xC (face list = triangles first, then quads, as
  c47edit video.cpp reads it). The transplanted meshes are triangle-only with f[1] = 0, the same as stock triangles.
- The 0x20 / 0x220 / 0x227 note in rr_m60_model is about the M60's in-game meshes, not the laptop's hi-res models.

**What does differ (none of it is a face flag):**
1. Textures. Stock hi-res pistol textures are PALN (8-bit paletted), square (64-256 px), with a full mip chain (7-9
   levels), and dark: mean luminance 46-63, p90 78-139 (Hardballer2_01_Hires, Beretta92_0x_Hires). The transplanted ones
   are 'ABGR' 32-bit RGBA, 512x256 / 256x128 / 128x128, mips 1, flags 0x14, random 0x12345678 (c47_glb's header). The
   slide's "flipped baller texture" (316 of 496 faces) and the frame's "892-Pistol_01_WPNC_H3" (674 faces) have mean
   luminance **169** (p10 147, p90 185). Under the preview's lights the silver reads almost white and flat.
2. UVs outside 0..1 (they need wrap): frame 136/970 faces (wood / leather / metal tiles, v -19.9..20.7), slide 22/496
   (u up to 1.35, v down to -0.32, texture "flipped baller"). Stock: only Hardballer_Hires's 6 faces on its 16x16
   grip tile.
3. 6 untextured faces in the slide (f[0] = 0, f[2] = 0): faces 0, 1, 72-75, normal +z, about y -17..-18, z 0.56 (the rear
   sight, inside the slide's top). The stock pistols have none. The engine draws them in the mesh colour (header [13] =
   0xa9d7ff, a leftover c47edit value).
4. Header word 14 (+0x38, c47edit "weird"): stock hi-res 0x74000000 (Uzi, knife, DesertEagle slide 0x64000000);
   transplanted 0 (c47_glb writes 0, the transplant copies it). EngineData's mesh object loader (0x0ff6be00) reads header
   words 5-13, not 14. tasks/notes/fp-re.md found that setting it changed nothing on the in-game Beretta. Unlikely to matter.
5. The SD preview copies its 7 textures again under new ids. They are byte-identical to the loud preview's
   (C2_1: 0xe3-0xe9 = 0xec-0xf2; C1_4: 0xae-0xb4 = 0xb7-0xbd), about +1.6 MB RGBA in Pack.PAL per laptop.
- Same in both, ruled out: winding (signed volume negative like stock), placement (the slide clone has the frame's
  position and matrix, det +1), vertex sharing at hard edges (stock shares too), and no frame triangle doubles the slide
  (frame_slide_tris 0, slide_cover 0.0 at eps 0.01).
- An offline render of the SD preview's own data (scratch render.py: z-buffer, texture at the face UVs, wrap or clamp)
  shows a clean slide: "CUSTOM SLIDE / logo / CALIBER .45" mid-slide, serrations at the rear. In the owner's shot the
  slide has dark slivers at the front and the logo / serrations near the rear. The data's UV mapping is sound, so the
  difference comes from how the game draws it (lighting, texture handling, or the view angle). Only a game screenshot can
  settle this.

## Open: next steps need game time (the coordinator's)
- Before/after crop: `python tools/tests/test_silverballer_sd_model.py --dir <a build with new_silverballers = yes>`.
  Its `shop()` writes `tools/test-results/silverballer_sd/shop_SD.png` + `shop_SD_preview.png` (and shop_loud*). With
  the default build/release (feature off) the test says "nothing to check".
- One-change laptop variants of the playtest C2_1_Laptop.zip, built in `J:\GameDev\C47-wt\a3-scratch\sbpreview\variants\`
  (scratch `variants.py`):
  `v_weird.zip` (header word 14 = 0x74000000 on the SD frame + slide) and `v_sametex.zip` (the SD faces use the loud
  preview's texture ids, no duplicates). Shoot each with `test_silverballer_sd_model.shop(<zip>)` and compare with the
  unchanged playtest laptop.
- If neither changes the look: the remaining candidate is the texture itself (32-bit, one mip, bright). The next variant
  would convert the preview's textures to PALN with mips, or darken / re-grade them for the laptop only. That is a
  decision for the owner (it is his texture).
- Scratch analysis scripts (not in the repo): `J:\GameDev\C47-wt\a3-scratch\sbpreview\` faces.py (per-field histograms),
  tex.py, survey*.py, f1axis.py, dups.py, winding.py, overlap.py, mixed.py, render.py.

## Status 2026-12-23 (WIP commit before the owner's PC restart)

No code change: the face flags match stock (see above). Coordinator: run the two one-change variant crops
(a3-scratch/sbpreview/variants/v_weird.zip, v_sametex.zip, through test_silverballer_sd_model.shop(<zip>), copying
shop_SD*.png between runs) at the lowest priority, after J25, J22 and J26. If neither changes the look, stop and write
the before/after crops here; the texture (paletted / mips / darker) is the owner's call.
