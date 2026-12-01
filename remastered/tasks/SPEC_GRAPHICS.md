# Graphics roadmap: how far Codename 47's renderer can be pushed

Scope: the OpenGL renderer `RenderOpenGL.dll`, the one the mod recommends. The Direct3D 7 path (`RenderD3D.dll`, via
DDrawCompat) gets only what DDrawCompat gives it.

Rule for every item: **"Original graphics" stays an option**. Each upgrade has its own switch, default OFF until it
is proven. The c47gfx ini `[Post]` / `[Render]` sections and, later, the Options > Graphics screen offer
"Original". With every switch off, nothing is patched.

Evidence:
- Addresses come from the decompile `J:\Tools\ghidra_projects\decomp\RenderOpenGL.dll.c` (preferred base
  0x0fb70000).
- IOI's later Glacier 1 games are used as references: Hitman: Blood Money (BM), Kane & Lynch (K&L), Mini Ninjas
  (MN), Freedom Fighters (FF) and Kane & Lynch 2 (K&L2), all decompiles in the same folder, read 2026-11-30/12-01. These decompiles stay local; never copy them into the repo.

## 1. What the renderer actually does

| Area | What RenderOpenGL.dll does | Where |
|---|---|---|
| API | OpenGL 1.1, fixed function, no shaders at all (string "OPENGL11"). Immediate mode (`glBegin`/`glVertex3f`) plus `glDrawElements`. Uses NV_vertex_array_range + NV_fence when present (NVIDIA, 2000). | init 0xfb71xxx, ext checks ~0xfb71c40 |
| Extensions | ARB_multitexture (2 units), EXT_texture_env_add, EXT_paletted_texture (`glColorTableEXT`), ARB_texture_compression (DXT), EXT_texture_filter_anisotropic, WGL_EXT_swap_control | strings 0xfba27c0.. |
| Contexts | A hidden **share** context (DAT 0xfba7268 on DC 0xfba726c) used for texture uploads, plus one context per window (device +0x959, HDC +0x12d = `GetWindowDC`), linked by `wglShareLists`. With SysInterface+0x38f1 set, the window context is current only between BeginScene 0xfb73210 and EndScene 0xfb73290. | 0xfb728e0, 0xfb73210/90 |
| Pixel format | First format with the requested colour bits, draw-to-window + OpenGL + double buffer, and any depth > 0. No stencil, no multisample (no WGL_ARB_pixel_format). | 0xfb71ff0 |
| Frame end | Present 0xfb748f0 (device vtable 0xfb9f340 +0x28): BeginScene, `glFinish`, `SwapBuffers`, EndScene. WM_PAINT repaint at 0xfb74ce0. | 0xfb748f0 |
| Lighting | **No `glLight*` calls.** Lighting is either baked lightmaps (2nd texture unit, modulate; "LGT" textures, "Detailed light maps" = ini DisableLight 0) or per-vertex colours computed on the CPU ("vertex lighting"). Characters are presumably lit by the engine on the CPU into vertex colours (inferred from the missing glLight calls; not traced). | multitexture 0xfb73xxx, "Loaded LGT textures" |
| Draw modes | Material modes chosen per surface: gouraud, point, lpoint, lbilinear, tbilinear, trans, opaclight, opactwo, pointmul, bilinearmul, **mirror**, **refrac**, **shadow**, bullethole, wire. Mirror/refrac are fake (environment-style textures), not real reflections. | strings 0xfba28e0.. / 0xfba6ac4.. |
| Shadows | Option 0..2 (none / only 47 / everyone, HitmanDlc 0xfd89613). Drawn with the "shadow" draw mode, presumably a dark textured projected shape under characters, blended (not traced yet). No shadow maps, no stencil (the pixel format has no stencil). | HitmanDlc ShadowDetail |
| Textures | Formats: 16/32-bit RGB(A), 8-bit palettised (PAL, via `glColorTableEXT`), DXT (compressed), lightmaps (LGT). **Size limit: 256 x 256** (512 tall for one flagged kind); anything bigger is replaced by a 2 x 2 dummy ("WARNING: Texture size too big", 0xfb83700). Filtering: bilinear, or trilinear with c47gfx (0xfb83214); anisotropy is set once with `glTexParameteri` (0xfb72450; c47menu forces 16x per texture). | 0xfb83700 |
| Fog | Linear fixed-function fog (`glFogi(GL_FOG_MODE, GL_LINEAR)`), console vars r_fog_near / r_fog_far / r_fog_near_far_override. Fog distance is the draw distance. | 0xfb728e0, 0xfb73xxx |
| Sky | Six-face skybox textures `_N/_S/_E/_W/_T/_B.tga`. | strings 0xfba6ea4.. |
| Other | r_gamma, r_antialias (console var only; the caps never offer AA), wglSwapIntervalEXT (vsync). MiniFont console. | |

How IOI moved on (references):
- **FF (2003)** is still D3D8 fixed function: hardware vertex lights (max 8), projected shadow textures rendered
  to a target, EMBM water, lens flares, multisample AA.
- **BM (2006), K&L (2007), MN (2009)** are D3D9 with D3DX `.fx` effects (`Shaders\PC\FX`). The shader code lives
  in those data files, not the exes.
  - Lighting: a depth pre-pass (`ZFill`), an `Ambient` base, then one additive `Lighting` pass per light (omni /
    spot).
  - Other passes: `ShadowMap` (default 512 px, `ShadowResolution`), `ShadowDrop` blob shadows, baked static
    shadows, `Reflection` / `Refraction` (water patches, EMBM).
  - Post-processing is "post filters" switched by level boxes and cutscenes: `PostFilterBloom`, a z-pass for
    depth-based effects, `ZMotionBlur`.
  - Added in K&L / MN: `PostFilterPalettes` (palette/LUT colour grading), artist-placed AO volumes
    (`ZAMBIENTOCCLUSION`, an `AOSHADOW` blend), rain/snow as level variables (`RainLevel`, `SNOWLEVEL`) and
    `VSyncInterval`.
  - Shader quality tiers are chosen from the card's pixel-shader version (none / 1.x / 2.0 / 3.0).
  - Menus: TextureResolution, LevelOfDetail, PostFilterLOD, ShadowDetail, SelfShadows, BlurShadows, Reflection,
    Anisotropy, Antialias, EnableVSync.
- **K&L2 (2010)**, the look the owner likes, keeps the same chain and adds:
  - real screen-space AO: registry/menu `EnableSSAO` (`DisableSSAO` console var), with a shader constant block of
    `SSAO_Strength=0.8`, `SSAO_Blur=2.0`;
  - Video-menu options "FullscreenEffects" (the post-filter chain on/off) and "Sharpen" (registry `SharpGraphics`):
    a sharpen pass;
  - `PostFilterPalettes` grading, `PostFilterBloom`, `ZMotionBlur` and `PostFilterLOD`, as before.

  Its grainy, handheld look is presumably in the .fx data, not the exe (not checked).
  For us, this suggests sharpen and SSAO join the post layer, and one "Fullscreen effects" switch = our "Original" off.
- **The takeaway:** IOI's own path was post filters (bloom, then LUT grading) first, shadow maps + per-light passes
  next, AO and weather last. That order also suits us, because the first steps don't touch the engine's scene
  code.

## 2. Ranked upgrades (payoff vs effort)

Effort: S = days of one session, M = a week or so, L = several weeks with real engine RE. Risk = how likely it is to
break levels, other renderers or the test harness.

| # | Upgrade | Payoff | Effort | Risk | How |
|---|---|---|---|---|---|
| 1 | **Post-processing layer in c47gfx** (LUT grading, film grain: DONE) | High | S | Low | `post.rs`: the present function's `call [glFinish]` -> our pass (copy back buffer, GLSL 1.10 full-screen quad), then glFinish. Default OFF. Next: bloom, vignette, sharpen (K&L2 has one), FXAA/SMAA. |
| 2 | **Antialiasing: FXAA/SMAA in the post layer** (FXAA DONE 2026-12-01) | High (the GL path has no AA) | S | Low | Shader pass on the copied frame. SMAA needs 3 passes and two lookup textures (can be generated). |
| 3 | **Bloom** (DONE 2026-12-01) | High (neon Hong Kong, sky, lamps) | S | Low | Downsample the frame copy (bright-pass), 2-pass blur at 1/4 size into textures (needs FBOs: GL 3.0 / ARB_framebuffer_object via `wglGetProcAddress`), add back. |
| 4 | **Grade only the 3D scene, not the HUD** (DONE 2026-12-01: BeginView hook, see section 3) | Medium | S-M | Low | Find where HitmanDlc starts the 2D/HUD drawing (device ortho setup / text calls) and run the pass there instead of at present. K&L does post filters before UI. |
| 5 | **Depth-based effects (AO, DOF, depth fog)** (SSAO DONE 2026-12-01; DOF / depth fog next) | High (AO is the biggest "modern" change) | M | Medium | Copy depth with `glCopyTexSubImage2D(GL_DEPTH_COMPONENT)` at the same point (#4), linearise with the projection's near/far (device; RE needed), SSAO (MXAO-like) at half resolution. Ask the pixel format for 24-bit depth in 0xfb71ff0 (16-bit depth bands). Try ReShade first (`tasks/GRAPHICS_RESHADE.md`). |
| 6 | **MSAA** | Medium | M | Medium | Either (a) WGL_ARB_pixel_format + multisample in 0xfb71ff0 (needs a dummy context first to get `wglChoosePixelFormatARB`; the window is recreated on size switches, so hook there), or (b) render into a multisampled FBO and resolve at present. (a) is simpler. Note that alpha-tested foliage needs alpha-to-coverage. FXAA (#2) is the cheap substitute. |
| 7 | **Higher-resolution textures / AI upscales** | High for close-ups | M (code) + L (art) | Medium | Lift the 256 px cap (0xfb83700 compare constants 0x100 / 0x200) and check every texture path (PAL, DXT, LGT) and memory budgets. Then a texture-replacement hook keyed by a hash of the original pixels, loading DDS/PNG from a mod folder at upload (`glTexImage2D` in the share context). Licensing: upscales of game textures are game data (rule 2: local / release only, never online). |
| 8 | **Anisotropy / trilinear** | Low (exists) | - | - | Done: c47menu 16x anisotropy, c47gfx trilinear. |
| 9 | **Draw distance** | Medium | S-M | Medium | r_fog_far / r_fog_near_far_override raise fog distance, but levels were built with fog hiding culling and LOD pop. Try per level with the console. Engine cull distance needs HitmanDlc RE. |
| 10 | **High-fps fixes** | Medium (playability) | S each | Low | Sway done (sway.rs). The engine already steps one game step per frame with real dt; check physics, animation blending and particle effects at 144+ fps (FIXES "High-fps bugs"). Optional frame cap via WGL_EXT_swap_control / sleep. |
| 11 | **Per-pixel lighting (GLSL replacing fixed function)** | High but subtle (the lighting is baked) | L | High | All scene draws go through a handful of draw-mode setters (texture env + blend per mode). Replace them with GLSL programs per mode: lightmap x albedo stays the same, add per-pixel specular from the engine's light list. Needs RE of the engine's light objects (HitmanDlc) and normals in the vertex stream (immediate-mode `glNormal` isn't sent today). This is the base for #12-#14. |
| 12 | **Normal / roughness maps** | Medium | L | High | Needs #11 and #7 (texture replacement with extra maps per texture) plus tangents (computed per vertex at upload). Lots of art. |
| 13 | **Real-time shadows** | High | L | High | Shadow maps from one dominant light per level (BM: 512 px default). Render the depth of characters from the light into an FBO and project in the GLSL scene shader (#11). Until then, softer blob shadows (blur the "shadow" draw-mode texture) are an S-sized upgrade. |
| 14 | **Reflections** | Medium | L | High | Planar reflections for marked floors/water (re-render the scene mirrored: expensive in immediate mode) or screen-space reflections from the post layer + depth (#5): cheaper, with artefacts. The "mirror" draw mode today is a fake environment texture. |
| 15 | **Rain** | Medium (atmosphere, Hong Kong) | M | Medium | Post-layer rain (screen streaks + droplets, masked by depth for indoors) is S-M. Real particle rain needs HitmanDlc's particle system (later games: `RainLevel`). Per-level switch, never forced. |

Recommended order: 1 -> 2 -> 3 (one post layer, all S), then 5 via ReShade findings, then 4/6, then 7. Items 11-14
are an engine project: start only after the post layer has shipped and the owner has judged it.

## 3. The prototype (done 2026-11-30)

`plugins/c47gfx/src/post.rs`; settings in `scripts\c47gfx.ini [Post]`:
- `ColorGrade` (built-in K&L-ish grade, or `LutFile=` a BMP LUT strip), `GradeStrength`
- `FilmGrain`, `GrainStrength`
- All off by default. With all off, RenderOpenGL is not patched.

How it works:
- Hook: the present function's `call [glFinish]` at 0xfb74902. The operand at 0xfb74904 is redirected with one
  aligned 4-byte store, so the watcher thread can do it while the game renders.
- The test harness's SwapBuffers IAT capture runs after it, so screenshots include the effect.
- No GL 2.0, or a shader error: the pass is skipped and the game looks original.

Test: `tools/tests/test_post_fx.py`:
- defaults = not patched;
- effects toggled at run time on one frozen frame, compared with the effect off;
- `--stock` FAILS.

Known limits (prototype): the HUD and menus were graded too (fixed in step 2).

## 3b. Step 2 (done 2026-12-01): before the HUD, bloom, FXAA, SSAO

Settings added to `[Post]`: `Bloom` (`BloomStrength` 60, `BloomThreshold` 50), `Antialias` (FXAA),
`AmbientOcclusion` (`AOStrength` 70, `AORadius` 100 = 64 units). All off by default.

Before the HUD:
- Device vtable slot 0x30 is BeginView(camera, clear) (0xfb98a40); slot 0x38 is EndView (0xfb98ff0). Views nest:
  device +0xa7 counts the depth, and the renderer throws "Fatal Lock error" if it goes below 0.
- A frame (trace of C1_2) runs BeginScene, then:
  - the 3D view (camera +0xbd = 0, clear 3, glFrustum through slot 0x118);
  - a nested view with no projection change;
  - the 3D view's draws and its sorted alpha flush at EndView;
  - the HUD view: camera +0xbd != 0 makes BeginView call slot 0x124(0), which is glDepthFunc(GL_ALWAYS); no clear;
  - text (slot 0xd0), then present.
- The pass runs at the first top-level no-depth view after a 3D view. The depth buffer and GL_PROJECTION_MATRIX /
  GL_VIEWPORT still belong to the 3D view at that point, which is what SSAO needs.

Pipeline (one FBO, GL 3.0 entry points; without them only grade + grain run):
AO (1/2 size) -> blur -> bloom (1/4 size) -> composite (AO x, bloom screen blend, LUT, grain) -> FXAA (+ grain).
- The projection gives near 5 and far 6000-12000, so world units are presumably centimetres.
- The depth buffer copies straight into a DEPTH_COMPONENT24 texture with glCopyTexSubImage2D.

Tests (one frozen frame each, effect on vs off, all `--stock` FAIL; shots in `tools/test-results/post_fx/`):
- `test_post_fx`: grade + grain; the HUD's ink stays unchanged when graded before the HUD.
- `test_post_bloom`: only adds light; glows around bright pixels.
- `test_post_fxaa`: edge steps x0.70, not a blur.
- `test_post_ssao`: local darkening (AO buffer about half white, 16 % occluded), brightness x0.92.

Known limits:
- AO uses depth-only normals, which show faint vertical banding on some flat walls.
- AO uses the main 3D view only. Picture-in-picture views (scope) get no AO.

Next: the Graphics-screen option, sharpen (K&L2), SMAA (better edges than FXAA), DOF, depth fog, vignette.

## 4. Settings plan ("Original" everywhere)

- c47gfx.ini `[Post]`: one switch per effect plus a strength. Later `[Render]`: TextureFolder (replacements),
  MSAA, DepthBits24, FogFar.
- Options > Graphics (c47gfx owns that screen): a "Post-processing: Original / Film / Custom" row. "Original" sets
  every `[Post]` switch to 0.
- The Direct3D path is untouched. It shows the row as unavailable ("OpenGL only").
