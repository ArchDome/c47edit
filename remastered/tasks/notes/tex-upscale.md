# tex-upscale (branch `tex-upscale`, worktree C47-wt\tex-upscale)

Owner request: "My AI upscaled textures could be improved. Take a crack at upscaling all the textures yourself."
Everything image-like stays local and git-ignored (`source-art/textures/*`, `mod/assets/textures_v2/`).

## Pipeline (reproducible, resumable)
1. `python tools/c47_tex_extract.py` - decodes every texture of all level / laptop / intro packs (palette, RGBA, DXT1/DXT3) into
   `source-art\textures\original_all\<name>.png` + `manifest.json` (size, source kind, alpha, levels, tile_score, colours).
   One PNG per name (the hook matches names only); same-name different pixels go to `_variants\<level>\`.
   Result: **3305 unique names** (2658 palette, 647 RGBA, 639 with alpha); 264 textures with an empty name are skipped (the hook
   can't match them anyway). The owner's pack covered 815.
2. `python tools/c47_tex_upscale.py classify` then `run` (resumable via `source-art\textures\v2_work\done.json`, `STOP` file halts,
   waits while the main checkout's `ship.lock` exists, idle CPU priority, 128 px tiles). Classes: keep 142 (tiny / <=4 colours: no
   file, original used), photo 1193 (x4plus), flat 139 (x4plus-anime), ui 48 (animevideov3 x4, <=2 colours nearest), tiling 679
   (wrap-padded), sprite 1104 (alpha / effect frames: colour bled into transparent area, alpha upscaled separately with Lanczos).
   Every output's mean colour is checked against the original (reject > 10/255, fallback chain, then Lanczos+unsharp); small drift
   is corrected. Long side capped at 2048. Full run: 3163 files in ~5 minutes (most textures are 32-128 px).
3. `python tools/c47_tex_compare.py metrics|sheets` - scores + contact sheets in `source-art\textures\compare\` (SUMMARY.md, scores.json,
   sheet_1..7.png = original | owner's Upscayl | v2, 37 representative textures).
4. `python tools/c47_textures.py --pack owner|v2|best` fills `mod/assets/textures`. In-game key: `c47gfx.ini [Render] TextureReplace=1`
   and `TextureFolder=textures` (default, what the pack choice fills) or an absolute path / relative-to-plugin path such as the
   `mod/assets/textures_v2` folder itself.

## Findings
- By eye, v2 is clearly cleaner on walls, floors, metal, guns and faces (the owner's Upscayl version leaves pixel blocks and invents
  text-like detail on bricks, e.g. Wall_05, Wall_10c); heads are about equal. Alpha sprites: v2 has more halo ringing on the edges
  (ring 1.24 vs 0.26) - the owner's is safer there; the tiny UI map symbols are softer in v2 than a nearest scale.
- The objective metrics are weak (see the docstring of c47_tex_compare.py): v2 wins ~45% of the 760 textures both packs have;
  per class: photo 45%, tiling 47%, flat 50%, sprite 41%, ui 12%. Sharpness saturates and "fidelity" rewards plain blur, so the
  `best` pack is only as good as that score: **the owner's eye should decide** (sheets). Colour drift of v2 is lower everywhere
  (mean 0.7 vs 1.6 of 255).
- v2 covers 2502 textures the owner's pack never had (the owner's 815 only cover part of the 13 missions + HUD).
- Atlas textures with black borders can be classed `tiling` (wrap pad); harmless there.

## Status / open
- Test `tools/tests/test_textures_v2.py` (v2 pack vs stock textures, 40 frames, headless; the game ran without a free slot after a 600 s wait):
  C0_1 OK (lum 10.6 / stock 10.4, 311 replaced, 0 bad), C1_1 OK (52.6 / 52.9, 363 replaced, 0 bad),
  C1_2 OK (44.4 / 44.7, 526 replaced, 0 bad): it loaded and ran with the full v2 pack here; no crash, no black / white shift.
  (The earlier C1_2 crash with the owner's full pack was not reproduced with v2 in this single 40-frame run.)
- Open: owner picks per texture from the sheets; the `best` pack depends on weak metrics.

## Review tool + v3 pack (2026-12-04)
Owner feedback: v2/Upscayl sometimes invent detail because the upscaler doesn't know what the texture is. So the owner labels the uncertain ones.
- `python tools/c47_tex_candidates.py rank --n 150` (uncertainty ranking: low SSIM owner-vs-v2, tiny / low-contrast / alpha sources, text / face /
  screen names; effect frames pushed down) -> `source-art/textures/review/{ranking,queue}.json`; `extend --n 100` appends the next ones;
  `make` renders the candidates (original nearest zoom, x4plus, anime, animevideo, Lanczos+unsharp, owner's Upscayl, v2) per texture, resumable.
- **Start:** `python tools/texture_review/serve.py` then open http://127.0.0.1:8048/ (localhost only; `--port N`; other arguments are refused).
  Keys: 1-7 pick candidate, O keep original, R redo with description, S skip, arrows/A/D prev/next, T type description, mouse wheel zoom + drag pan
  (synced across tiles). Each answer is saved at once to `source-art/textures/labels.json` (git-ignored); it reopens at the first unanswered one.
- **Apply:** `python tools/c47_tex_apply_labels.py` -> `mod/assets/textures_v3` (+ `v3_work/report.json` with unresolved ones, `use_original.json`),
  then `python tools/c47_textures.py --pack v3` (v3 over v2 over the owner's pack, minus "keep original"). Category -> method table in its docstring.
- Checked: test_textures_v2 (C47_V2_PACK=<mod/assets/textures after --pack v3>) PASS on C0_1 (lum 10.5 / 10.4, 320 replaced) and C1_1 (52.6 / 52.9, 384 replaced)
  with a fake label set (since removed).

## Face faceting in the limo context shot (2026-12-05)
`python tools/c47_faceting_probe.py C3_1` renders the same spot (47 in the limo, C3_1 start) six ways: tasks/notes/img/faceting_all.png
(rows: stock | preset, AO off | all [Post] off, CharLight off | CharLight + ShadowSoft off) and faceting_<variant>.png.
Result: the facets are NOT the ambient occlusion or any [Post] effect (preset, AO off and all-[Post]-off look the same, facets in all three).
They follow `[Light] CharLight=1` ("soft character light", in tools/presets/graphics.ini): with it off (rows 3) the face is smooth like stock.
The head is a low-poly mesh with one brightness per polygon; CharLight lifts the shadow side so each polygon's brightness step shows,
where the stock engine's harsh shadow hides it. Fix options (not done): CharLight=0 in the graphics preset, or CharSoften > 0 (not tried), or
smooth_head for 47 only. One-line default change if wanted: `CharLight=0` in tools/presets/graphics.ini.
Follow-up: CharSoften (only used by CharLight=3 = custom; mode 1 is hard-wired to floor 0.15 / gain 1.0 / soften 0.5 = toward each polygon's mean = the facets).
`python tools/c47_faceting_probe.py C3_1 stock,preset,soft0,soft20,soft35,no_charlight faceting2` -> tasks/notes/img/faceting2_all.png (rows: stock | old preset,
CharSoften 0 | 20, 35 | CharLight off). CharSoften 0 is smooth like stock and keeps the lifted shadows; 20 and 35 bring facets back.
Set in tools/presets/graphics.ini: CharLight=3, CharAmbient=15, CharGain=100, CharSoften=0 (same ambient floor as the old mode 1).

## White outline round jungle leaves (2026-12-05)
Probes: `python tools/c47_alphafringe_probe.py C4_Leaf_03` / `C4_Treetop_03` (tasks/notes/img/alphafringe_*.png, alphafringe2_*.png): stock, originals with
filters off / TextureFilterAll, v2 pack with filters on / off, v2 with every [Post] effect off. No white outline is visible in any variant at those two
canopy spots (the Treetop textures are black shadow silhouettes), so the report was NOT reproduced here; the owner's exact spot / texture is still needed.
What the data shows: the C4 leaf textures themselves (C4_Leaf_02..09, Branches, Leaf) have dark / green RGB under their transparent texels, not white; the
owner's pack contains no C4 leaf files at all (pack = v2 there). 33 ORIGINAL alpha textures do carry bright RGB under transparent texels (C4: Butterfly_*,
C4_Feathers_01, C4_Floor_07a/b, C4_Fireplace_01*, Clouds_07; elsewhere seagull, flowers, lamp screens, C0_Leaf ...): with trilinear filtering those get a pale halo.
Fix at the source (pack): `dilate_rgba` in tools/c47_tex_upscale.py replaces the colour of every texel with alpha < 128 (including the semi-transparent edge
texels) by the nearest solid colour (24 px), alpha untouched; skipped for soft sprites (>35 % partial alpha: smoke, clouds, glows). New upscale runs do it
automatically; `python tools/c47_tex_upscale.py dilate [folder]` fixes an existing pack: textures_v2 now: 622 alpha PNGs checked, 285 changed.
Before / after at texture level (4x bilinear shrink like a mip, over dark foliage): tasks/notes/img/alphafringe_before_after.png (left original, right fixed pack).
NOT done: the same fix for ORIGINAL textures at upload (texrep.rs / Rust, behind TextureFilterAll): all the affected originals are in the pack, so with the pack on
they are replaced by fixed ones; with TextureReplace=0 and TextureFilterAll=1 the pale halo on those 33 originals remains (needs a plugin change + build; say if wanted).
Test: test_textures_v2 C0_1 / C1_1 PASS with the fixed v2 pack.

### Canopy outline: found (2026-12-05, later)
The owner's shot (butterfly on a branch, dark canopy with thin light contour lines against the sky): the canopy is `C4_Treetop_04` on object `TreeTops_High`
(y ~ 1900, C4_1/2/3; a black tree silhouette with 1-bit alpha). Cause: my pipeline upscaled the ALPHA with Lanczos. On a cut-out mask it has negative lobes,
so just inside every edge the alpha dips below 255 (3357 pixels deep inside the opaque areas of that texture had alpha < 250): a thin semi-transparent line
through which the bright sky shows = a light contour round every leaf group. Not the originals (binary alpha), not TextureFilterAll, not [Post].
Fix: `alpha_up()` in tools/c47_tex_upscale.py (bilinear, no overshoot; binary sources re-sharpened with a smoothstep so edges stay crisp) used by the pipeline and the
review candidates; `python tools/c47_tex_upscale.py fixalpha` rebuilt the alpha channel of all 622 alpha textures in textures_v2 (RGB kept) and dilated them again.
The deep-opaque dips are now 0. Picture: tasks/notes/img/alphafringe_canopy_before_after.png (the texture tiled 3x3 over sky colour, old left / new right).
The owner's own Upscayl pack has no Treetop, so this came from v2 (the pack the owner's shot was running).
(3) originals: not needed for this outline; the 33 originals with white under transparent texels are covered by the pack (dilated). A plugin-side fix for TextureReplace=0 + TextureFilterAll=1 was not made.
Not re-tested in-game (the coordinator asked for no game slots while diagnosing ship test failures): rerun tools/tests/test_textures_v2.py later.

## Owner playtest 016 fixes: WIP (2026-12-06, paused by the coordinator at ~67% usage; resume ~16:40)
Done (committed as WIP): tools/c47_tex_policy.py (+ wiring in c47_tex_apply_labels.py, "x4plus2" two-pass method in c47_tex_upscale.py, tools/c47_tex_seams.py).
- Exclude (no file, original used): the 19 textures used only by the Intro / FlashBack packs (Add, Add_Cells, BlueStreaks_01, Cell, Checker, Clouds_03, Fade_01,
  Gradient_*, IOLogo_02, Logo_Black, Metal_01, Red_Glow_02, Text_*_Black, WaterCaustics_01 ...). The main-menu logo and the subtitle font are NOT in any level pack and
  never appear in the TextureLog of C1_4 (source-art/textures/load_log_C1_4.txt), so the pack cannot be the cause of the fuzzy menu logo / font streaks: needs a plugin-side look
  (TextureFilterAll / aniso on non-world textures?).
- Text/sign/poster/newspaper/label textures: nearest x4. Small (<=128) opaque dirt/soil/grass/gravel/bush ... textures: two Real-ESRGAN passes (x4plus2, cap 1024).
  Everything else: one method per material group (name minus trailing variant number), majority of the owner's picks else of the current methods.
- apply_labels rebuilt textures_v3 (570 regenerated); `c47_textures.py --pack v3` filled mod/assets/textures. Seam check: tasks/notes/img/seam_check.png, twopass_*.png.
Open: view the screenshots from `python tools/c47_tex_seams.py` (tasks/notes/img/seams/, index.md; was still running); rerun tests/test_textures_v2.py (C0_1, C1_1) on the new pack;
atlas-like "tiling" textures (ChessBox_, C2_Linoleom_01: flattened grain / bright edge lines) could be classed photo (no wrap pad); then commit, tell the coordinator, mirror the pack into main's mod/assets/textures.

### 016 fixes: review (2026-12-06, later)
14 C1_4 seam shots (stock top / pack bottom; sheets in tasks/notes/img/tex016/seams_sheet_*.png, full in seams_full/) judged: one method per surface, no ESRGAN/Lanczos
mix visible on road, walls, crates, floors. Remaining owner items needing a plugin-side look (not pack): fuzzy menu logo, font streaks.
Pack = mod/assets/textures (from v3). Pending: test_textures_v2 C0_1/C1_1 once the game slot is free.
test_textures_v2 PASS (2026-12-06, absolute C47_V2_PACK path; a relative path gives replaced 0): C0_1 lum 10.6/10.4 replaced 320; C1_1 52.6/52.9 replaced 384.

## Menu logo / font filtering (2026-12-06)
`python tools/c47_menu_filter_probe.py` shoots the intro + main menu + level list with filters on (preset) vs off (tex016/menufilter_pair_*.png). Result: the main menu
(MainScreen_01) and the Font go through the plain `upload` hook ("original" in c47gfx_textures.log) which never applies TextureFilter / Aniso to originals: menu shots on vs off
are pixel-identical (diff 0.006 / 0). So filtering is NOT the cause of a fuzzy menu logo or font streaks. What FilterAll did touch: the intro's 2D "world"-path textures
(Logo_Black, IOLogo_02, Text_*_Black, Gradient*, Fade_01, Checker ...) -> `is_2d_effect` in plugins/c47gfx/src/texrep.rs now skips them (no filter, no replacement).
Font streaks / the spinning menu logo remain unexplained by textures: needs the owner's exact screen (the logo may be a mesh/alpha-edge issue, or the widescreen/MSAA path).
test_textures_v2 PASS after the change (C0_1 320 / C1_1 384 replaced); lint_plugins clean.

### Menu logo / font streaks vs the owner's 016 screens (2026-12-06, later)
Owner frames 001/010 (2560x1440): the subtitle font is the engine's own 128x128 `Font` atlas, drawn with bilinear sampling, so a neighbour column bleeds in left of
glyphs like Y/A at that scale; the "spinning logo" is the faint ghost sprite in the white MainScreen_01 (low-res original, inherently soft). Probe runs (c47_menu_filter_probe.py,
variants on / post0 / msaa0; C47_PROBE_RES=2560x1440 was not honoured, the window stayed 1280x720 and one run came out 1156 wide) showed no difference between MSAA on/off
(mean 0.11). Not proven which pass adds the streak: needs the owner's eyes / a 2560x1440 repro. Suspect: atlas bilinear bleed (a fix would be clamping glyph UVs half a texel in the font draw path, or nearest for `Font`).

### FontNearest (2026-12-06)
`[Render] FontNearest=1` (graphics preset; default off in build_mod's ini): c47gfx sets GL_NEAREST (min + mag) on the engine's `Font` atlas right after its upload (upload hook in texrep.rs).
`python tools/c47_font_probe.py` -> tasks/notes/img/tex016/font_0.png / font_1.png (off / on), font_pair.png, font_yes_zoom.png (C1_4, subtitle line written via the HUD, 1280x720).
At 1280x720 the change is tiny (51 px differ by > 60): the faint 1 px column next to Y is weaker but not clearly gone; the harness only draws part of the line. The real test is
the owner's 2560x1440 (bleed grows with the on-screen scale). If the streak stays: half-texel UV inset in the font draw path (not done).

## Playtest 017 (2026-12-07)
Curtains (Calligraphy_01/_02a/_03, object Fabric_02, C1_4): `python tools/c47_tex_fixups.py` (idempotent, run after every pack rebuild) turns their soft alpha into a clean cut-out
(>= 96 solid, inner holes filled, ~1.5 px smooth edge, colour dilated under clear texels). Cause of the see-through look not reproduced at the probe camera (pack looks opaque at 3.5 m,
tex017/curtain_all.png stock | pack | pack no-filter): likely trilinear mips averaging the soft/clear texels at distance; the cut-out leaves only the real edge soft.
Probe: python tools/c47_tex_ctxprobe.py C1_4 Calligraphy_01 curtain stock,pack,pack_nofilter
Ground / shrubs (owner 017: restaurant entrance dirt + hedge still low-res): the two-pass x4plus2 jobs of the 016 policy had been REJECTED by the colour-shift check (MAX_SHIFT 10) and
silently fell back to one-pass x4plus (Bush_01 128, Soil_02b 256 ...). finish() now allows 6x the shift for x4plus2 (the mean shift is subtracted anyway).
`python tools/c47_tex_redo_ground.py` redid 15 ground textures (-> tasks/notes/img/tex017/ground_new, nothing copied); 14 copied into mod/assets/textures + textures_v3 (Bush_01 512,
Soil_02b 1024, RoadConstructionDirt 1024, C4_Ground_* ...). Soil_01 (32 px) NOT taken: x16 invented brick ruins. Before/after: tex017/ground_before_after.png (orig | old pack | new).

### 017 research: clouds (5) and pop-in (4)
Clouds: `python tools/c47_cloud_fps_probe.py` (C1_4, first person looking up via c47menu F1 + mouse, lockstep dt 1/30 vs 1/120, sky patch at game time 3 s and 13 s).
30 fps run twice = identical (corr 1.00: deterministic in the frame sequence). Same game times at 120 fps: sky patch corr 0.35 (a) / 0.53 (b) vs 30 fps, and the 10 s change is
corr 0.67 at 30 fps vs 0.15 at 120 fps (4x the frames -> the clouds travelled much further): the cloud animation is advanced PER FRAME, not by game time, so it runs faster at high fps.
Not fixed (needs the sky / cloud-dome update found: 'Clouds_07' is on object "Grid Obj01" at y -999677 in C1_4; likely a per-frame UV or rotation step in the renderer or the sky object's script).
Next step: RE the sky UV step, then scale it by (1/60)/dt like the walking fixes.
Pop-in (4), owner 003-005 (C2_1): the buildings / tanks in the distance appear and vanish between two near-identical views = the camera Far plane (c47menu DrawDistance=150, % of the
level's Far; the renderer's fog follows it, see tasks/notes/movement.md item 1). Cheapest test: DrawDistance=250 or 300 in scripts/c47menu.ini and look at C2_1 from the 004 spot (hero pos in
the 004 json). Ground pieces (001-002): dark patches with straight edges on one surface = per-piece vertex/lightmap shading of stock level geometry, not a texture; not touched.
Font streak (1): not solved: needs the font draw call (GL quads of the `Font` atlas); the atlas bytes could not be read from the upload hook (pix buffer already reused).

### DrawDistance test (2026-12-07)
`python tools/c47_drawdist_probe.py` (C2_1, owner 004 spot, c47menu.ini [Menu] DrawDistance next to the DLL in mod/assets/plugins; harness only): camera Far 7500 / 12500 / 15000 for 150 / 250 / 300,
frame time 1.94 / 2.00 / 2.01 ms (no cost). Pictures tasks/notes/img/tex017/drawdist_all.png (top 150, middle 250, bottom 300): at 150 the far cranes / buildings are drawn crisp up to a hard
edge (that is the pop); at 250 / 300 they sit in the fog and fade into the sky (softer, less detail, no hard edge). Judgement is the owner's: 250 is the proposed value if smoother is wanted.

### CORRECTION: clouds are NOT fps-tied (2026-12-07)
The 30 vs 120 fps picture comparison above was wrong: after "advance(3)" the two lockstep runs sit at different game times (5.2 s vs 3.6 s: different load frames) and the
10 s window is exactly one texture wrap at 0.1 UV/s, so the correlations meant nothing. Direct read (python tools/c47_cloud_scroll_probe.py): the sky is a ZSTDOBJ_ScrollTexture
(HitmanDlc FUN_0fe303b0, vtable 0xfecc740): offset += (gameTime - lastTime) * speed (+0x1c / +0x24), wrapped to the range. Measured offset = 0.1 * game time (mod 1) at BOTH 30 and 120 fps
(30 fps t=5.21 -> 0.5212; 120 fps t=3.55 -> 0.3546, 8.55 -> 0.8546). So the clouds run at game speed at any fps; the speed itself is just fast: 0.1 UV/s = one full texture
loop per 10 s (stock data: C1_4 Clouds_07 params 0.1 / 0; other scrollers in the level 0.025, 0.1/0.01). Fix options: (a) scale the speed in the level data (build_mod patch of the
ScrollTexture params of the sky objects), (b) c47 plugin scales dt*speed in FUN_0fe303b0 (patch the two fmul at 0xfe30481 / 0xfe30496), percent key e.g. [Render] CloudSpeed=50.

### CloudSpeed (2026-12-07)
`[Render] CloudSpeed=<percent>` (c47gfx cloud.rs; default 50, 100 = stock = no patch; env C47GFX_CLOUD_PCT for tests): a stub at HitmanDlc 0x0fe30477 scales the frame time of
every ScrollTexture update (sky, water ...) by the percent. Proof: python tools/c47_cloud_scroll_probe.py (with c47gfx loaded): sky-like scroller offset = 0.05 x game time at 30 and 120 fps
(30 fps t=5.19 -> 0.2593; 120 fps t=3.54 -> 0.1771, 13.54 -> 0.6771). test_signatures PASS (+ the 0xfe303b0 line), lint clean. build_mod writes CloudSpeed=50 in c47gfx.ini [Render].

De-blotch (anti-tiling, 2026-12-07, owner OK for playtest 018): tools/c47_tex_deblotch.py flattens large light/dark patches
(wrap-around gaussian on luminance, keeps grain and colour; idea from runtime anti-tiling shaders such as Repetitionless).
Strong settings (--strength 1.0 --sigma 0.06) applied to Soil_02a and C1_Grass_01 in mod/assets/textures (textures are not
in git; originals on F:\C47-backups\textures-before-deblotch-2026-12-07). Comparisons: tasks/notes/img/deblotch(/strong).
Works on dirt/soil, slightly on grass, not on pavement (slab pattern) or C1_Asphalt_01a (hard seam in the source).
FOR PLAYTEST 018 eyes-on: dirt and grass patches - repeat less visible, nothing looks washed out.

## 2026-12-24: C1 restaurant dirt strips (job 9) and the sign comparison (job 12); pictures for the owner, no pack file or default changed
- New tool tools/c47_tex_spots.py SPOTS.json: same-camera shots per texture folder with its own camera (stub on the engine's camera set call), fixed spots or
  "straight in front of the largest piece of texture X". A level that opens with a cutscene is waited out. Lists used: tools/test-results/spots/*.json (not in git).
- **Dirt:** every strip at the C1_2 entrance (in front of the steps: Ground_03; under and beside the hedges: Ground_01, Ground_02) is **Soil_01**, 32 px,
  in the pack at 128 px. One copy covers 4 to 16 m of ground, so a pixel of the original is 12 to 50 cm wide: that is the blur. The hedge is Bush_01 (512 px in
  the pack), the pavement Pavement_01 (512 px): both fine.
- Job 8's method on Soil_01 still invents brick ruins (checked, dropped). New: tools/c47_tex_self_detail.py OUTDIR = the texture's own grain at 4, 8 and 16 times
  smaller over a softened original, 1024 px, seamless, same mean colour. The file: tools/test-results/spots/new_soil/Soil_01.png. To use it: `fine_dirt = yes`
  in mod/features.ini (see Switches). Also used by C1_4 and the C1_1 arrival scene (not looked at there).
- **Signs:** the pack's nearest x4 keeps letters right but shows pixel steps up close (EXIT, posters, traffic sign). Alternative in the sheet: Lanczos x8 (x4 above 128 px)
  + unsharp (radius 0.9 x scale, 110 %): no steps, no invented letters, slightly darker outlines. To use it: `smooth_signs = yes`.
- test_textures_v2 PASS on C1_2 (and C5_1, C0_1, C1_1) with the new Soil_01 in a copy of the pack.
- Pictures: tools/test-results/owner-1224/.
- **Switches** (mod/features.ini, all `no`; tools/c47_tex_options.py, called by build_mod after the pack is copied into the build, so mod/assets/textures itself never
  changes): `fine_dirt` (1 file: Soil_01), `smooth_signs` (63 signs, posters and labels that the pack enlarges by nearest x4; Poster_01 stays, it has another method),
  `sharp_theatre_walls` (4 files, the job 8 list). Need hd_textures = yes. Checked by sha256 over the 3218 files: all off = identical to the pack, each switch changes
  only its own files. A feature file without the words leaves them off.
  All three on: test_textures_v2 PASS on C1_2 and C5_1; the dirt and the signs looked right in same-camera shots at the C1_2 entrance. The 32 px paper label
  C2_2_Container_01-Sign gets blotchy when smoothed (no readable text on it either way).

