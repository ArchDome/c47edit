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
Fix: tools/c47_tex_lowres_boost.py = the existing "x4plus2" two-pass Real-ESRGAN recipe (as c47_tex_redo_ground.py), 512 px, 30 % of the bicubic
original mixed back (plain x4plus2 turns the bricks into planks). 4 tiny images, seconds of GPU. Output goes to mod/assets/textures (git-ignored
pack): copy the 4 PNGs into the main checkout's pack and rerun tools/c47_textures.py if the pack is rebuilt (the policy there would 4x them again:
the boost is not wired into c47_tex_policy.py yet).
Tiling: NOT fixed. The replacement covers exactly one UV repeat of the wall, so the stud / brick rhythm stays. Breaking it needs a bigger
texture plus UV change (level geometry) or a plugin decal/detail layer.
Before / after: tools/c47_tex_theatre_shots.py -> tools/test-results/bw/shot_{stock,old,new}_N.png (git-ignored).

## Verification status
- tools/check_lowres_boost.py [PACKDIR]: the 4 files exist, >= 512 px, not flat (PASS on tools/test-results/bw/new).
- In-game before/after NOT obtained: tools/c47_tex_theatre_shots.py boots C5_1 headless (works, 3 variants shot), but the level's opening gate cutscene
  owns the camera for the first minute (teleport shows only the iron gate) and after 70 s the auto-picked stand (biggest Wall_56 face group, y 850, 3.5 m
  off) shows a dark empty view. Needs a hand-picked stand (a spot reachable on the theatre floor) - set POS / use c47_tex_context.stands with the
  exact camera. Texture-level before/after instead: old pack 128 px blur vs new 512 px sharper (viewed side by side, tools/test-results/bw/{old,new}).
