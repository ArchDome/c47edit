# Per-country colour grades (worktree color-grade)

Newest first.

## 2026-12-06 - playtest 016: menu grade, horizontal bands (branch post-bands)
- **Menu grade that went away on Start game.** The pass runs before the first no-depth (HUD) view after a depth-tested
  3D view. The main menu scene draws such a view, so it got the whole pass for the owner's Modern preset: chapter-0
  grade (no LutFile0: the built-in default tones), FXAA, sharpen, vignette, plus his AO and bloom. The vignette on the
  near-white menu is what showed most (with visible 8-bit rings). After Start game the briefing / laptop screens have
  no 3D view, so no pass: the grade "went away". **Chosen: the menu stays ungraded**, like the rest of the 2D UI (the
  menu art is authored; a level's grade on it would be arbitrary, and the vignette darkens a white panel). c47menu
  (modern.rs, once a second, already looked up the hero) now reports "no hero = no level" through the new export
  `c47gfx_post_menu(on)`; with it on, begin_view / post_entry skip the pass. Without c47menu: the old behaviour.
  Up to a second of the old look is possible when leaving a level for the menu.
- **Dark horizontal bands (street 004-008, AO on).** Not depth precision, not the LUT, vignette or dither: the AO pass.
  It renders at half size, so each of its pixel centres sat exactly on the border between two full-size depth texels;
  the nearest-filtered depth rounded to either side depending on the row (float error), so in some rows p and its
  +/-1 neighbour were the same texel, the slope came out 0, the normal was wrong and the whole row read as occluded:
  regular lines fixed on the screen (they slide over the world as the view pitches - exactly the owner's description).
  Fix (post.rs FS_AO, FS_AOBLUR): sample the depth at the centre of full-size texel 2i (`floor(gl_FragCoord) * 2 + 0.5`),
  so p and its neighbours are always distinct, exact texels. The 16 -> 24-bit depth note was most likely the same
  bug (AO came in at about the same time); the probe measures the same bands whatever depth format the test game gets.
- **Test** `tools/tests/test_post_ao_bands.py`: C1_4 at the snapshot spot, first person looking down at flat pavement
  and steps, 1280x720. Banding = std / max of a flat-ground region's row-mean profile minus its 15-row running mean.
  Before the fix: AO buffer 4.05 / 18 levels, frame with AO 1.31 vs 0.95 without. After: buffer 0.27 / 1.0, frame with
  AO 0.87 vs 0.99 without; the steps keep their contact shading. Also checks the "no level" state: no pass ran, the shot
  equals the effect-off one (0.29), and the pass runs again once the level is back.

## Picks (owner, 2026-12-06; tools/grade/picks.json)
| Chapter | Pick | Strength (baked into the LUT) |
|---|---|---|
| 1 Hong Kong | warmgreen (warm green, cool blue only in the deep shadows) | 80 % |
| 2 Rotterdam | current (the old built-in tones(2): cold, desaturated) | 60 % |
| 3 Budapest | sunny (warm white balance, golden highlights, a touch brighter) | 70 % |
| 4 Colombia | greenorange (green shadows and mids, orange highlights, light green veil) | 85 % |
| 5 Sanitarium | current (the old built-in tones(5): sickly, desaturated) | 70 % |
| 0 Training | no file: built-in default tones | - |
`python tools/grade/apply_picks.py` wrote `mod/assets/grades/c1..c5.bmp` (24-bit 1024x32 strips, 96 KB each).
To change a grade later: edit `tools/grade/candidates.py`, re-run `make_review.py` (+ the server) for a new round,
then `apply_picks.py` and `run_all.py post_grade_match`.

## 2026-12-06 - what was built
- **Data-driven grade per chapter** (`plugins/c47gfx/src/post.rs`): ini `[Post] LutFile0..LutFile5` (0 Training,
  1 Hong Kong, 2 Rotterdam, 3 Budapest, 4 Colombia, 5 Sanitarium), relative to the plugin folder. With LevelGrade (or
  the Modern preset) the chapter's file wins, then `LutFile`, then the old built-in `tones(ch)`. Original preset = no
  pass at all, untouched. `build_mod.py` ships `mod/assets/grades/c<ch>.bmp` as `scripts/grades/` and writes
  `LutFile<ch>=grades\c<ch>.bmp` for each file present. Test export `c47gfx_post_lut(k, path)` (k 0..5 = chapter,
  6 = LutFile) sets a path at run time and re-uploads.
- **Why LUT files, not richer `tones()`:** the review previews and the game then share one artifact. Every look
  (lift / gamma / gain, white balance, saturation, split tone, a colour veil "haze") is baked offline into a 32^3
  LUT strip, and the shader's lookup is reproduced in Python (`grade_lib.apply_lut`), so a preview is exactly what the
  game draws. Strength is baked too (`apply_picks.py`: identity + (LUT - identity) x strength, exact because the
  shader's `mix(c, lut(c), grade)` and the trilinear lookup are linear in the LUT), so each chapter can have its own
  strength while `GradeStrength` stays a global 100.
- **Depth haze per chapter was not used** for "green haze" (Colombia): the preview frames have no depth, so a
  depth-based haze could not be previewed exactly. The Colombia candidates use a colour veil in the LUT instead
  (stronger in the darks). Follow-up idea: `HazeColor<ch>` for the existing DepthHaze, previewed from captured depth.
- **Tools** (`tools/grade/`):
  - `grade_lib.py` - grade maths, LUT strip .bmp write/read, `builtin_lut(ch)` (= post.rs `fill_builtin`, for the
    "current" candidate), `apply_lut` (the shader's lookup), `hud_mask`.
  - `candidates.py` - 3 candidates per country from the brief, plus "current" and "none".
  - `capture_frames.py` - muted lockstep headless games, one at a time, 1280x720 with the widescreen fix
    (C47_WIDE=1), `god 1` + `invisible 1`; waits out intro cutscenes (C3_1 limo, C4_1), then 47 is placed 2.6 m behind
    each of a few characters (hero vfunc 0x5a0, like walklib.place). Each view is shot twice: raw (grade off) and
    graded with an all-black LUT, which leaves only the HUD (drawn after the pass) -> the HUD mask, so previews
    leave the HUD alone. Frames go to `J:\GameDev\C47\source-art\grades\cands` (outside git: game data).
  - `frames.json` - the 4 frames per country used (outdoor + indoor, 47 and a guard where possible).
  - `make_review.py` - renders every candidate on every frame (offline, exact lookup) into `source-art\grades\review`.
  - `review/serve.py` + `index.html` - the review page on http://127.0.0.1:8057/ (127.0.0.1 only; 8049 is the
    texture review's). Country tabs, frame strip, A/B split (drag) or toggle (Space), B strength slider (= the graded
    image over the raw one at that opacity = GradeStrength), notes, tips. Picks save on every answer to
    `source-art\grades\picks.json` (atomic replace).
  - `apply_picks.py` - picks -> `mod/assets/grades/c<ch>.bmp` (strength baked), copy of the picks in `tools/grade/picks.json`.
- **Test** `tools/tests/test_post_grade_match.py`: one frame per chapter (C1_2, C2_2, C3_1, C4_1, C5_2), the
  per-chapter path exactly as the ini runs it (preset 1 -> LevelGrade on, mask 1, LutFile<ch>, post_level(ch)) vs the
  offline preview of the same frame. Judged on flat pixels (5x5 neighbourhood within 6 levels): the stock camera sway
  advances per drawn frame even at dt 0, so edges move a fraction of a pixel between shots (over every pixel C1_2
  gave mean 0.75 / max 212 from edges alone; over flat pixels mean 0.25, 99.5 % within 2 levels). Pixels that change
  between a raw shot before and one after the graded shot are left out too: the harbour water (C2_2) and the sky
  (C3_1) animate per drawn frame even at dt 0 (first run with the picks: C2_2 mean 0.52 / 99.5 % 5 and C3_1 0.62 / 4,
  unbiased per channel, all of it on the water / sky). `--stock` FAILs.
- **Gotchas found:**
  - Python's `HTTPServer` on Windows sets SO_REUSEADDR, so a second server can bind a port another one already
    listens on (8049 was the texture review; the browser got that one). `serve.py` sets `allow_reuse_address = False`.
  - `headless.shot()` under C47_WIDE crops to the render size only while `C47_WIDE=1` is still in the environment;
    popping it after start made dark frames bbox-cropped (e.g. 1271x53). Keep it set for the whole run.

## Grading tips given to the owner (also on the review page)
- Judge 47's skin and the guards' faces first: if skin looks sick or grey, the grade is too strong.
- Flip A / B for a second, then look away: a good grade feels right straight away and the original looks flat.
- Check the darkest corners: blacks should stay black-ish, not milky. A haze should read as air, not fog on the lens.
- Compare outdoor and indoor frames: one grade has to work for both lights in the level.
- Strong looks tire the eye after an hour of play: if you like a look at 100 %, try it at 60-80 % too.
- Review in the room light you play in, with night-light / blue-light filters off.

## Owner's brief (playtest feedback, roughly)
- Hong Kong: "a nice warm green ... mix blue but also warm tones"
- Colombia: "nice green and orange, but mostly green haze"
- Budapest: "maybe like a sunny feel ... maybe something light blue, we could try a couple things"
- Rotterdam: "dark purple kind of colour tint, or grey"
- Romania: "a blue colour tint"
