# Bandana blood + C5_1 theatre texture (FIXES "Visual", owner snapshots 001 / 009 of playtest 038)

The snapshots are in playtests/_feedback_archive/038 .../Feedback (the FIXES line says 040; 040 has no snapshots).

## 1. Blood on 47's jungle bandana (001_C4_1_175619)
Not in any texture. Stock Hitman_Head_Jungle_02 (bandana + face, 256 px) and Hitman_Jungle_01 (outfit) are clean in the stock pack and in the
mod pack (mod/assets/textures, 1024 px). The red marks in the shot (bandana tail + back + sleeve, 6 in all) are the engine's wound decals
(bloodburst_04#N sprites, 32 px, hammer-and-sickle-looking splats) projected onto the model at health 11 (hero.health 11 in the JSON). The bandana
tail hangs over the back, so hits land on it too. No texture edit can remove them; fixing it means a plugin change (skip wound decals on the
head / bandana mesh, or scale them down), not done here: needs RE of the decal projection. Open for the coordinator.

## 2. C5_1 operating theatre wall (009_C5_1_181911)
Texture = Wall_56 (32x32 original; brick + dark stud), found by listing the texture of every face within 15 m of the snapshot position
(hero 293.5, 514, 551.4) with the face lookup from tools/c47_tex_context.py. The pack only had it 4x (128 px, blurry) and it repeats every
32 texels. Same area also uses 32 px Wall_57a (panel wall), Ceiling_15, Floor_53.
Fix: new method "boost" (c47_tex_upscale.py: two-pass Real-ESRGAN x4plus2, 512 px, then a share of the bicubic original mixed back: BOOST_KEEP 0.3,
BOOST_KEEP_OVER Wall_56 0.5). Wired into c47_tex_policy.py as an explicit list BOOST = Wall_56, Wall_57a, Ceiling_15, Floor_53 (chosen over a "<= 32 px" size rule:
that would also catch UI / decals / effects); since 12-24 it is off and switched on with `sharp_theatre_walls = yes` in mod/features.ini
(tools/c47_tex_options.py; the env switch C47_TEX_BOOST is gone)
(12-24: OFF until the owner has seen the pictures): then a rebuild writes the 512 px files, not 4x.
tools/c47_tex_lowres_boost.py [OUTDIR] [NAMES] = the same recipe stand-alone; tools/check_lowres_boost.py checks the files. The pack is git-ignored:
copy the 4 PNGs into the main checkout's mod/assets/textures (or rebuild).
Look check (in game, below): at 0.3 the brick wall reads as wooden planks / pallets (the AI invents grain); at 0.5 it is still sharper than the
128 px blur but keeps more of the painted brick rhythm. It is the compromise; a hand-painted brick would be the real fix.
Tiling: NOT fixed (one UV repeat = 32 texels of the original; needs bigger texture + UV change or a plugin detail layer).

## Verification status
- tools/check_lowres_boost.py [PACKDIR]: the 4 files exist, >= 512 px, not flat (PASS on tools/test-results/bw/new).
- In-game before/after OBTAINED: tools/c47_tex_theatre_shots.py [stock,old,new] boots C5_1 headless, plays 75 s (gate cutscene), puts 47 at the snapshot-009
  position (293.5, 514, 551.4) facing 4 candidate directions from yaw 154.3 (third person, 1280x720) -> tools/test-results/bw/shot_<variant>_<k>.png; k=0 faces
  the Wall_56 wall. Crops: tools/test-results/bw/crop_wall_old_vs_new.png (old 4x | boost 0.3 | boost 0.5 for Wall_56). Old/new dirs hold only the 4 textures.
- 2026-12-24: same-camera pair shot again on the current build (old,new): tools/test-results/owner-1224/theatre-wall_before_after.png. test_textures_v2 PASS
  on C5_1, C1_2, C0_1, C1_1 with a copy of the pack holding these four files and the new Soil_01 (no unusable file). Still off by default.
