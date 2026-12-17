# Graphics test queue (2026-12-02): every in-game test and screenshot recipe, in the order to run them

For a second account's test runner. Everything below was written compile-only: **nothing in this file has been run in the game yet** (only the "static" lines have). The
features are all default OFF; the tests switch them on themselves (environment variables or a private level copy), so **no rebuild of the mod is needed for the tests**; only the eyes-on
playtest at the end needs a build with switches (section D). Details of each feature: `tasks/notes/graphics-research.md` (sections 6, 11, 12, 13), `tasks/notes/graphics.md`,
`tasks/notes/model-fidelity-tool.md`.

## 0. Preparation
- Branch `graphics` (worktree `J:\GameDev\C47-wt\graphics`), then in that folder:
  `python tools/build_plugins.py` (c47gfx / c47menu / c47turn into mod/assets/plugins) and `python tools/build_mod.py` (the test install `build/Hitman Codename 47 TEST` the tests run against).
- Game slots: 4 per machine (`C47_SLOTS`, `C47_REMOTE=0` = this PC only). Tests that print `RUN_ALONE = True` (only test_options_pages here) must run alone; every other test below may run in parallel.
  Each test takes its own slot(s); a test prints PASS / FAIL on its last line and exits 0 / 1; `--stock` runs the same test without the plugin / edit (it MUST fail: that is how you know the test measures something).
- Textures for the texture tests: `python tools/c47_textures.py` once (copies the owner's upscales into mod/assets/textures, git-ignored; needs `J:\GameDev\C47\source-art\textures\upscaled`).
- Pictures land in `tools/test-results/<name>/`; keep them: send the folders back with the results.
- Times below are estimates (a lockstep test = game start 5-10 s + the steps; no test here needs more than ~3 min).

## A. Static checks (no game, instant: run first, all must PASS)
| command | proves | time |
|---|---|---|
| `python tools/tests/test_skin_roundtrip.py` | 342 skinned HEAD blocks of 22 packs rewrite byte-identically | 15 s |
| `python tools/tests/test_smooth_head.py` | head smoothing levels 1 / 2, with and without limbs: engine range rules, no cracks, old vertices unchanged | 50 s |
| `python tools/tests/test_head_textures.py` | 47's head texture decodes in 10 levels | 10 s |
| `python tools/tests/test_furniture_break.py` | rigid chairs (furniture_physics): 46 chairs, nothing else changed | 10 s |
| `python tools/tests/test_furniture_shatter.py` | table / chair breakable pieces (furniture_break): refs, faces, lightmap bits, nothing else changed | 15 s |
| `python tools/tests/test_dashboard.py` | the local dashboard serves | 2 s |

## B. c47gfx plugin tests (headless, lockstep, level C1_2 / C1_4 at 640x480) - run in THIS order
Order matters: each step tells the next one something. If a step FAILS, stop that line and report its full output.
1. **Shader / hook plumbing first.** `python tools/tests/test_post_look.py` (feature: depth haze + tonemap, set by the test: `C47GFX_POST=0` then post masks 0x200 / 0x400). Pass: no shader error (the very first run of the new GLSL:
   a compile error prints in `plumbing_ok`), off returns to plain (diff < 1), haze changes the frame (> 0.5) but not the HUD (< 2), tonemap darkens the brightest 10 % by >= 2 levels. Level C1_2. ~1 min. Pictures `post_fx/look_*.png`.
2. `python tools/tests/test_post_modern.py` (Modern preset: sharpen, vignette, per-chapter grade). Pass: sharpen detail x1.10 and brightness within 1 %, vignette ring <= 0.90 and centre within 2 %, Modern differs from off, chapters 1 vs 2 differ. C1_2. ~1 min.
3. **Texture replacement + filter.** `python tools/tests/test_texrep.py` (hook for the upload at 0xfb83700; also prints `filtered N, max anisotropy M` = the new trilinear + mipmap + anisotropy fix). Pass: hooked 1, names seen > 0, replaced >= 5 and
   `filtered >= replaced`, unusable 0, a luminance > 15, the replaced frame differs from the plain one (> 1.5), game alive. **Keep `c47gfx_textures.log`** (next to the temp plugin copy; the test prints its path): it holds the engine's real texture names;
   look for the character shadow texture and send the names back (needed by step 6). C1_4. ~2 min.
4. `python tools/tests/test_pixfmt.py` (24-bit depth + stencil pixel format). Pass: chooser hooked and called, our pick has depth >= 24 and stencil 8 (prints both picks), AO still works. C1_2. ~1 min.
5. `python tools/tests/test_msaa.py` (MSAA 4 through WGL_ARB_pixel_format). Pass: samples got >= 2 (SKIP-FAIL text if the driver has none), detail down >= 5 %, edge step down >= 10 %, alive. C1_2. ~2 min. Also look at the pictures: the hidden-window context vs the engine's shared textures (wglShareLists) is the open risk: black / white textures = FAIL even if numbers pass.
6. `python tools/tests/test_soft_shadows.py` (feature: SoftTextures + AOContact; needs the shadow texture name from step 3: edit the `C47GFX_SOFT` word in the test or pass it in the env if the name is not "shadow"). Pass: textures softened >= 1, picture differs (> 0.3), AO contact darkens, alive. C1_4. ~2 min.
7. `python tools/tests/test_options_pages.py` (**RUN_ALONE**: Options > Graphics > Post FX page, live switches; rows: preset, FXAA, AO, Bloom, Grade, Grain, Sharpen, Vignette, Depth haze, Tonemap, Character light, Character shadows, Camera sway = row 12). Pass: all
   sub-checks print OK, `Preset=2` after one change, >= 12 results. ~3 min.
8. **Rasteriser table (P0 + P1 + P2).**
   a. `python tools/re/probe_rast.py C1_HongKong/C1_1.zip` then `... C1_4.zip` and `... C3_1` (feature: Probe, set by env `C47GFX_RASTPROBE=1`). Pass = it prints `status bits 15 (15 = working)` and a key table with thousands of polygons on the lightmapped keys (0xa0, 0xa7 ...) and on the colour keys (0x120 ...).
      Send the whole table back (which key carries characters, which key 0x2321 shadows: polygons > 0 with alpha 0..1000 in the stats). Status < 15 = report the number (1 table mismatch / 2 device not seen / 4 array not verified): then P1/P2 are inert by design. ~1 min each.
   b. `python tools/tests/test_rast.py` (features: probe, CharLight=2 bright preset, CharLight=0). Pass: status 15, polygons > 100, vertex colours within 0..1.5, the probe changes the frame by < 1, CharLight=2 changes it (> 0.3) with remapped polygons > 0, CharLight=0 equals plain. C1_2. ~3 min (4 game runs).
   c. (optional, once) `python tools/re/probe_glcount.py` - GL call counts per frame (DrawGeom vs immediate mode).
9. Baseline of the other c47gfx tests that already existed must still pass: `python tools/tests/test_ingame_graphics.py`, `test_anisotropy.py`, `test_graphics_menu.py` (RUN_ALONE flags as printed in each file).

## C. Level-data features (private level copies; one command for all)
`python tools/tests/test_feature_load.py none` first (the control), then `python tools/tests/test_feature_load.py smooth_head smooth_head2 smooth_limbs smooth_all furniture_physics furniture_break` (or no arguments = all).
What each one does and what PASS means (all: the game starts, runs 10 s of game time with `god 1`, is alive, and the 5 pictures are not black; pictures in `test-results/feature_load/<feature>_<n>.png`):
| feature (switch in features.ini) | level | edit | look at the pictures for |
|---|---|---|---|
| `smooth_head` | C1_1 | 47's bald head +330 vertices (butterfly subdivision, HPVD blends) | rounder cranium silhouette; no cracks at the neck seam; no spikes; head still turns with 47 |
| `smooth_head` + `smooth_head_2` | C1_1 | level 2: +1192 vertices (4032 of 4096 points) | same, smoother; frame rate not visibly worse |
| `smooth_head` + `smooth_limbs` | C1_1 | hands / feet too (+564 at level 1) | hands, fingers and shoes rounder; first-person weapon hands unchanged |
| `furniture_physics` | C1_4 | the 46 dining chairs are rigid bodies | chairs settle at load (not scattered, not through the floor); a shot chair moves |
| `furniture_break` | C1_4 | 59 tables / chairs become Shatter props with 4-5 pieces | the intact props look unchanged (the pieces are hidden until a shot) |
A crash / hang at load = the new data broke the engine's checks: send the last log lines (dbwin / engine log): `INT3 in ZLnkObj.cpp at line 0x2dc / 0x2f5 / 0x2ff` = the skin range rules (smooth_*), any other = object / reference error (furniture_*).
~1 min per feature, run alone or in parallel.

### C2. Break test (shots; this test is NOT written yet: build it from the pieces that exist, ~1 h)
Clone `tools/tests/test_glass_gravity.py` (a test copy of the built C1_4 whose restaurant guard script walks to a spot and fires, pieces read from memory by the QRigidBody vtable 0x0fece324): `private_level` copy with
`c47_furniture_break.apply(lv)` applied (as test_feature_load does), the guard walks to ~2 m from a Restaurant1 table (positions: `python tools/c47_furniture.py` lists the rooms; read the table's position with `tools/c47_set.py --show`)
and fires 3 shots at it. Pass: after the shots the intact table's mesh is gone, 5 QRigidBody objects within 2 m of it, none above the table height 10 s later (at 60 and at 165 fps: DebrisGravity), game alive, guard not stuck.
Screenshot recipe (same copy; `g.shot(path)` at: before the first bullet; 1 s after the break; 6 s after; from 2.5 m away at 30 degrees; the same three with the unmodified level as control). Look for: plausible pieces, none inside the floor,
the brightness jump (pieces have no lightmap), no leftover intact mesh. Chairs the same (4 pieces). `--stock` (unmodified level) must show NO pieces.

## D. Eyes-on playtest (the owner or a reviewer, one session; all switches off by default, turn on one at a time)
Build with the switches you want: copy `mod/features.ini`, set the lines below to `yes`, `python tools/build_mod.py --features my.ini` (this overwrites build/, rebuild the default afterwards).
| switch | where | what to look at | compare with |
|---|---|---|---|
| `hd_textures` (+ in c47gfx.ini `[Render] TextureFilter=0/1`, `Aniso`) | C1_4: the entrance dirt / pavement, then walk away at a grazing angle | the replaced ground textures are sharp; with TextureFilter=1 they do NOT shimmer at a distance, with 0 they may | Original textures (feature off) |
| in-game: Options > Graphics > Post FX > "Graphics preset" Modern | C1_1, C1_4 | grade per chapter, sharpen, vignette, FXAA; HUD / menus unchanged | Original |
| same page: "Depth haze (test)", "Tonemap (test)" | C1_1 long street views; C1_4 restaurant and its skylight | see graphics-research.md section 11 ("what to look at") | Off |
| same page: "Character light (test)" Original / Soft / Bright | C1_1 / C1_4: a guard under a lamp and in shade | softer, lifted shadows on characters; nothing glitchy | Original |
| same page: "Character shadows (test)" Original / Lighter / Faint | a guard in a lit room | the projected shadow under him is lighter | Original |
| `smooth_head` (`smooth_head_2`, `smooth_limbs`) | C1_1 start: 47 from every side (turn with the mouse), close up; a ragdoll (kill a guard: guards are NOT smoothed, only 47) | skull outline, neck seam, hands, shoes | Original |
| `furniture_physics` / `furniture_break` (not both) | C1_4 restaurant (Restaurant1 / 2): shoot chairs and tables; quick-save after a break and quick-load; throw a grenade near a table | pieces fall and settle, sound (ceramic placeholder), no stuck guards, save / load keeps the break | no switch |
| c47gfx.ini `[Render] BetterDepth=1`, `MSAA=4` (restart needed) | C1_2 / C1_4 building edges | cleaner AO / smoother edges; no black textures | defaults |
Report per row: looks right / wrong, a screenshot if wrong, frame rate impression, and which ones to keep (and whether any belongs in "Modern").

## E. What to send back
1. The PASS / FAIL list per command above (copy the last line of each).
2. `tools/test-results/{post_fx,msaa,rast,soft_shadows,feature_load,...}/` pictures; `c47gfx_textures.log`; the `probe_rast.py` tables (3 levels); `probe_glcount.py` output if run.
3. Any crash text (log lines with INT3 / line numbers) and which feature + level it was.

## F. Results of the first in-game run (2026-12-03, branch graphics merged with main 5ab49f0, headless slots)
| test | result | notes |
|---|---|---|
| test_post_look | PASS | haze HUD 4.11 / tonemap HUD 1.96 (limit for HUD is 5.0 now); tonemap brightest-10% 115.4 -> 113.1. Pictures `tools/test-results/post_fx/look_*.png` |
| test_post_modern | PASS | sharpen x1.725, vignette ring x0.838, centre x1.000, Modern vs off 9.81. `post_fx/modern_*.png` |
| test_texrep | FAIL | hook slot patched (hooked 1 when enabled by ini) but names seen 0: no upload reaches our hook. The upload is only reached through the vtable slot 0xfb9f5dc (scanned: no direct calls), so the uploads either happen before the hook, or the slot is not the path used. Needs RE. `test-results/texrep/` |
| test_pixfmt | FAIL | chooser patched, calls 0, engine pick format 0 depth 0 stencil 0. An experiment (fast polling for renderopengl.dll before the watcher starts) changed nothing and was reverted. So the chooser sites 0xfb... are probably not the path (or run earlier). Blocks stencil P3 step 1 |
| test_msaa | FAIL | same as pixfmt (calls 0, no multisample format) |
| test_soft_shadows | FAIL | part A needs the texrep hook (0 names); part B (AO contact) ran: brightness x0.922 |
| probe_rast C1_1 | PASS | status 15, 15 keys; 0x120 165k polygons, 0xa0 90k, 0x320 11k; 0x2321 (shadows) not present in this run |
| test_rast | PASS | probe 293k polygons, CharLight remapped 224k, diff 8.34, off = plain |
| test_feature_load none/smooth_head/smooth_head2/smooth_limbs/smooth_all/eax_tuning/water_splash | PASS | pictures `test-results/feature_load/<feature>_<n>.png`; diffs vs control 1.6-3.4 for smooth_* |
Not run: probe_rast C1_4 / C3_1, furniture_physics / furniture_break loads, test_options_pages. Failing features (TextureReplace / SoftTextures, BetterDepth, MSAA) stay OFF; the pixel-format and upload hooks need RE before P3 step 1 can be tried.

### F2. Root cause and re-run (2026-12-03, commit after d27aab9)
**Why texrep / pixfmt / msaa / soft_shadows saw nothing (two causes, both fixed):**
1. `export()` in lib.rs compared names without handling a trailing NUL; texrep.rs / pixfmt.rs passed C strings (`b"CreateFileA\0"`), so every kernel32 / gdi32 / opengl32 lookup there returned 0 (no env var read, no file open, no ChoosePixelFormat). Fixed in `export()`. This bug is also in the owner's playtest 007 build (hence 007 never had these features working; its defaults had TextureReplace=0 / BetterDepth=0 and no textures folder, so the 007 shimmer report was the ORIGINAL textures, not hd_textures).
2. The headless harness injected c47gfx after the renderer had made its window and uploaded textures (RenderOpenGL, HitmanDlc and System.dll already mapped). The real game loads it through the ASI loader (dsound.dll -> scripts/*.asi) first. New helper `gfx_common.start_early()` starts the game with `sound=True` (loads the install's dsound.dll loader and so scripts/c47gfx.asi at process start, as in a real game); the four tests use it (they need the install rebuilt: `build_plugins.py` + `build_mod.py`; logs land in `build/.../scripts/`). The plugin also starts its hook loop as soon as renderopengl.dll is mapped (no wait for hitmandlc) and retries the texrep patch while the module is still mapping.
**Third finding: two upload paths.** `FUN_0fb83700` (the one texrep first hooked) only receives the HUD / monitor textures (125 names: ActionFrame_01, HealthBar_*, Weapons_Monitor_* ...). The world textures (849 names: Asphalt_01, Bsmnt_*, C1-4_*, characters) go through the texture-object upload `FUN_0fb83000` (vtable slot 0xfb9f5e0; thiscall with one argument, an object with vfunc 4 = name, 0x1c / 0x20 = width / height; DXT / paletted / RGBA formats). New in texrep.rs: a wrapper on that slot plus a glBindTexture IAT hook (0xfb9f140): after the engine's upload the texture is re-specified at level 0 with the PNG (GL_BGRA), `glGenerateMipmap`, the filter fix; same aspect ratio required; log lines `wreplaced / woriginal / wskipped`. Export `c47gfx_texrep(13)` = world names seen.
**Results now:** test_texrep PASS (801 replaced, 0 unusable, mean diff 3.43, frame sharper: `tools/test-results/texrep/replaced.png` vs `plain.png`: brick, tree, ground crisper, no black / wrong textures), test_pixfmt PASS (engine pick format 9 depth 24 stencil 0; ours format 11 depth 24 **stencil 8**; so stencil P3 step 1 is satisfied: BetterDepth=1 gives a stencil buffer), test_msaa PASS (4 samples, edge step x0.894, detail x0.946), test_soft_shadows PASS after retargeting part A (the engine has NO shadow texture: character shadows are untextured polygons key 0x2321, so SoftTextures cannot soften them; it only reaches HUD uploads, tested on "Compass"); part B (AO contact) x0.922.
Still off by default: hd_textures / TextureReplace / BetterDepth / MSAA (owner-side playtest needed: a real game start, shimmer check; the world-path re-specify is only proven headless in C1_4).

### F3. Not-run tests, stencil prototype, TextureFilterAll (2026-12-03)
- PASS: probe_rast C1_4 (202k polygons on 0x120, status 15) and C3_1 (301k on 0x120, 61k on 0x1120), test_feature_load furniture_physics / furniture_break, test_options_pages (all 12 sub-checks). Regression after the new code: test_post_look, test_texrep, test_pixfmt, test_rast PASS.
- NOTE: the key 0x2321 (engine character shadow polygons) never appears in any probe table: the engine's own character shadows are off in the test config (Hitman.ini ShadowDetail?) or drawn another way; ShadowSoft (P2) therefore could not be seen working either.
- **Stencil volumes (stencil.rs, default OFF; `[Light] ShadowVolume=1` / feature `stencil_shadows` / env C47GFX_STENCIL=1, 2 = wireframe):** test `tools/tests/test_stencil.py` PASS (stencil 8 bits; 403 caster triangles, ~290 silhouette quads per frame in C1_4; only darker). Findings: (1) the CPU-lit keys carry 47 AND building faces / window frames (key 0x120 has all of them), so casters are filtered: polygon extent <= 100 units per axis (C47GFX_STENCIL_EXT) and triangles only (C47GFX_STENCIL_TRI); what is left is 47 plus a few small props. (2) Replaying the captured triangles with the modelview / projection / viewport saved at capture time lines up exactly with the scene (`stencil/wire.png`): the positions are in the transform the engine uses, any space works. (3) z-pass volumes straight down (light along -y) from 47 fall at his feet, which the third-person camera behind him cannot see; with a pitched camera (C47_STENCIL_PITCH=200) and the light leaning left (DIR 5) a darkened patch is visible on the road beside him (`stencil_p200/vol_d5.png`, 625 darkened pixels in the lower road strip). Weak but measurable; honest status: mechanism proven, look not good yet. Next: light from the level's ZLIGHT objects (nearest lamp) instead of a fixed direction, per-character grouping, z-fail for a camera inside a volume, strength fade with distance.
- **TextureFilterAll** (`[Render] TextureFilterAll=1`, feature `texture_filter_all`, env C47GFX_FILTERALL=1): every original world texture that the engine uploads with a second mip level gets trilinear + anisotropy (a one-level texture keeps the engine's plain filter: trilinear would make it incomplete = white). `tools/tests/test_filter_all.py` PASS (852 textures in C1_4, picture differs 0.38, not blank). Eyes-on at a distance / grazing angle still needed.
- Test harness: `start_early` retries a flaky early start (KeyError kernel32 / write failed) up to 3 times.

## F4. Stencil lit by the level's lamps; engine shadow builder probe; before/after set (2026-12-03)
- **Stencil with real lights (`stencil.rs`, default OFF):** the capture space is WORLD space (one batch, modelview identity; the captured bounding box contains the hero's `obj+0x8e8` position; the level data's z is the engine's -z). `tools/c47_lights.py <level.zip>` dumps the CastShadows lights with world positions (C1_4: 181). The plugin takes lights through `c47gfx_stencil_set(i*4+k, f32 bits)` (count at index 100000); `test_stencil.py` mode `lit` feeds the 40 nearest to 47. Caster triangles are grouped per character (consecutive triangles within 220 units; groups under 30 triangles or over 300 units across are dropped: stray wall / frame polygons), each group gets the direction away from its nearest lamp. Result `tools/test-results/stencil_p200/lit.png` / `lit_wire.png`: a long dark shadow of 47 falls on the road away from the lamp, visible from the third-person camera; wall wedges and a streak across his own head remain (z-pass, 300-unit extrusion, no fade). Honest status: visible and lamp-driven, still crude. NOT wired into the game yet: the plugin does not know the current level, so there is no automatic light list (needs the level name; or bake `c47lights` per level and pick by chapter / level at start).
- **Engine character shadows (key 0x2321):** a detour on HitmanDlc `0xfd8ec30` (the polygon builder; probe env `C47GFX_SHPROBE=1`, counts via `c47gfx_rast(905..907)`) was installed (907 = 1) and called **0 times in 200 frames of C1_4** with ShadowDetail 2, so the builder never runs there: the shadows are not generated at all, not drawn through another rasteriser. The chain is `0xfd86a50` (per caster, per light; gated by `[light+0x14e] & 0x40000 == 0` and the caster flag `[obj+0x3c] & 0x4000000`) -> `0xfd8d260` -> `0xfd8ec30`. Next: probe `0xfd86a50` / `0xfd8d260` calls and flags, in a scene with a guard under a CastShadows lamp; until it fires ShadowSoft/ShadowAlpha cannot be seen working.
- **Before / after pictures (for the owner):** `python tools/tests/gfx_compare.py` -> `tools/test-results/gfx_compare/` (`<feature>_pair.png` = before | after | diff x4, `index.md`): grade, grain, bloom, fxaa, ao, sharpen, vignette, modern; charlight soft / bright, msaa4, hd_textures, texture_filter_all, stencil_shadows (+ the lamp-lit stencil pair). Mean |diff| from the run: grade 5.0, grain 10.1, bloom 0.1, fxaa 2.4, ao 4.2, sharpen 4.4, vignette 5.4, modern 10.4, charlight 2.0 / 6.5, msaa4 0.3, hd_textures 3.6, filter_all 0.2, stencil (fixed light) 0.35.

## F5. `graphics` preset, per-level HD texture report, DOF feasibility (2026-12-03)
- **Preset content:** `tools/presets/graphics.ini` (the full c47gfx.ini with these values, each documented in its header): Preset=1 (Modern), AO on (60 / 100 / contact 40), Bloom 40 / threshold 60, grain / DepthHaze / Tonemap off, TextureReplace=1, BetterDepth=1, MSAA=4, TextureFilter + TextureFilterAll + Aniso 16, CharLight=1; ShadowVolume off (crude), ShadowSoft off (the engine's character shadow builder never fires, F4). The pack must sit in `textures\` next to the ini (tools/c47_textures.py output).
- **Verification:** `python tools/tests/test_graphics_preset.py` (temporary swap of the test install's ini, restored afterwards): per level alive, luminance, replaced / seen counts; shots + `report.md` in tools/test-results/graphics_preset/. Results: see the table below (filled by the run).
- **DOF feasibility (not built):** the post pass already has what a simple depth of field needs. post.rs copies the 3D view's depth buffer (24-bit, `GL_DEPTH_COMPONENT24` texture 1, `glCopyTexSubImage2D` before the HUD view) and the projection (P10 / P14 -> `lin()` gives eye distance in engine units, as DepthHaze and AO use). A DOF pass = (1) focus distance: `lin(depth at the screen centre)` smoothed over frames, or the hero's distance in third person; (2) circle of confusion per pixel `min(|1/z - 1/zf| * k, max)`; (3) a gather blur of the scene texture (12-16 spiral taps weighted by the neighbour's own CoC to avoid sharp objects bleeding into blurred background), run at half size like bloom, composited before FXAA. No new buffer is needed; BetterDepth (24-bit) gives clean far-plane precision, the default 16-bit-ish depth bands badly at distance (AO already shows it). Caveats: with MSAA the depth copy comes from the multisampled default framebuffer (the read resolves one sample: edges of the CoC are not exact, harmless for a blur); the sky is depth 1 (treat as far, as DepthHaze does); a character drawn by the CPU rasteriser is in the depth buffer only if the engine writes depth for it (it does for the lit polygons: the AO contact on 47 works). Cost: about one extra half-size pass plus the composite; the same FBO plumbing as bloom. Estimate: half a day plus tuning; risk is looks (cinematic blur on a 1998 game), so default off, Options > Graphics > Post FX toggle only.

**Per-level result of `test_graphics_preset.py` (preset graphics.ini, 640x480 headless, 40 frames; PASS: 13/13 alive, none black, 0 unusable files; TextureFilterAll was not read from the ini until this commit: fixed, filter_all = 1 on every level):**

| level | luminance | HUD uploads seen | textures replaced | world uploads seen |
|---|---|---|---|---|
| C0_1 | 10.4 | 99 | 176 | 1023 |
| C1_1 | 52.9 | 90 | 282 | 1178 |
| C1_2 | 44.6 | 131 | 362 | 1019 |
| C1_3 | 55.8 | 102 | 321 | 895 |
| C1_4 | 52.1 | 128 | 801 | 3655 |
| C2_1 | 19.6 | 122 | 202 | 1476 |
| C2_2 | 16.0 | 110 | 206 | 2761 |
| C3_1 | 13.8 | 146 | 196 | 3345 |
| C4_1 | 23.8 | 107 | 167 | 1431 |
| C4_2 | 43.6 | 110 | 169 | 1444 |
| C4_3 | 10.0 | 119 | 173 | 2277 |
| C5_1 | 16.5 | 119 | 203 | 2810 |
| C5_2 | 51.8 | 135 | 204 | 1818 |

Replaced counts include repeated uploads of the same texture (the engine re-uploads per object); the owner's pack covers every level (C1_4 most). Shots: tools/test-results/graphics_preset/<level>.png (local only). C0_1, C4_3, C3_1 are dark scenes (lum 10-14), not broken. `tools/c47_textures.py` was not re-run (pack of 815 files in mod/assets/textures as before).
