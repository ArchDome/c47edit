# Fog follows the grade + AO shimmer (playtest 034)

Newest first.

## 2026-12-17 - found and built

**Fog colour at run time (owner: "fog a little too green ... shift with the grade").**
- How the engine sets the fog each frame: RenderOpenGL BeginView 0xfb98a40 reads the camera's packed 0xRRGGBB at
  camera +0x18e on EVERY view and passes it (with the fog distances +0x192 / +0x196 x far) to device vfunc 0x11c =
  0xfb734d0 (glFogfv GL_FOG_COLOR + start / end). HitmanDlc's camera control 0xfce4d90 copies the level's colour
  (ZDEF CameraBackColor, kept at control +0x76) onto the gameplay camera's +0x18e every frame.
- So the 032 probe ("poking +0x18e changes nothing") was overwritten by that per-frame copy, and the "glFog cache stays
  black" was the HUD view's call (its camera has 0) read after the frame. Writing +0x18e inside our BeginView hook,
  just before the engine reads it, works.
- c47gfx post.rs `fog_follow`: fog = stock + FOG_SHIFT[chapter] x GradeStrength/100 while the grade is on; grade off or
  0 % = stock. Only chapter 4 (Colombia) has a shift: (6, 24, 7) per 100 %, so C4 stock (36, 42, 28) -> (42, 66, 35) at
  100 % (a bit less green than 032's baked (46, 82, 40)) and (48, 90, 42) at 200 %. F8 moves the fog with the grade.
- rr_fog_colour.py no longer bakes the jungle green (C4_1..C4_3 stay stock; C2_1 black as before).
- ini [Post] `FogFollowsGrade=1` (default on; 0 = stock fog). Test export: c47gfx_post_count 14/15/16, param 12.
- test_fog_grade: PASS (written colours 2a4223 / 305a2a at 100 / 200 %; far-fog G-R +13 / +27 vs the switch off);
  `--stock` FAIL.

**AO shimmer (owner: "flat shadow texture that shimmers", "static noise far away" in C4_1).**
- Cause 1, the flat-surface texture: the 12 AO samples were rotated by white noise fixed to the screen. The 9x9 blur
  turns that into soft blotches which stay put on the screen while surfaces slide under them. Now a 4x4 ordered
  (Bayer) rotation pattern: the blur removes a 4-pixel period almost completely. Same strength.
- Cause 2, far noise: far off the samples cover a few pixels of foliage, so the AO there changes with every small move,
  and there was no distance fade (only a hard cut at 1.5 px screen radius). Now AO fades out with distance
  (ini [Post] `AODistance=40` metres, full up to 35 % of it, 0 = no fade) and smoothly as its screen radius drops to
  2-6 px, plus a small height bias beyond 10 m.
- Tried and dropped: a height bias near the camera (4 units + 0.3 % z). It cleaned the C4 forest floor but took the
  creases too (test_post_ssao 4.9 % -> 0 % occluded).
- test_ao_shimmer (new; before = `--stock` = c47gfx_post_param 13, the old shader, reproduces the old build exactly):
  C4_1 far forest flicker 3.88 -> 0.44 levels per turn, darkness 9.3 -> 0.9; C1_4 steps blotch 2.80 -> 0.99,
  darkness 71.7 -> 71.8 (contact shading unchanged). PASS; `--stock` FAIL. test_post_ao_bands, test_post_ssao,
  test_post_modern PASS.

**Still open (not fixed here).**
- C4_1 forest floor: leaf-litter cut-outs are real geometry in the depth buffer (AlphaDepth) and their AO aliases as
  the view turns (flicker 7.9 before and after). Options: AlphaDepth off for flat ground decals, or AO ignoring them.
- C1_4 hanging cloth banners pop in and out of the depth buffer from frame to frame (seen in the AO buffer view, MSAA
  on or off, AlphaCoverage on or off). That flickers the AO behind them. rast.rs AlphaDepth territory.

Shots: tools/test-results/ao_shimmer/{before,after,stock}_{c4,c1}_NN.png (AO buffer), *_final.png;
tools/test-results/fog_grade/C4_1_grade{0,100,200}[_nofog].png.
