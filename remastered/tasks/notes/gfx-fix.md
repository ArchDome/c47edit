# gfx-fix (2026-12-22): fixes from tasks/notes/bughunt-gfx.md (swarm-notes worktree)

Brief: items 1 (turntable GL context), 6 (.c47tt decode bounds), 10 (post viewport), 8 ([Light] ShadowVolume), 9
(TextureFolder overflow) of bughunt-gfx.md. Each was confirmed in the source first (all five were real).

## What changed
- **#1 turntable texture across a GL context change** (c47menu turntable.rs): TT_TEX is now remembered with the
  context it was generated in (wglGetCurrentContext); when tt_draw runs in another context the name is dropped (not
  deleted: in the new context it is not ours) and a new one is generated and uploaded. Test exports
  `c47menu_ls_tt_gl(i)` (0 name, 1 generated-in context, 2 context of the last draw, 3 names generated, 4 draws that
  bound another context's name which the current context already has as a texture = an engine texture overwritten)
  and `c47menu_ls_tt_ctxfix(0|1)` (0 = the old behaviour, for the mutation proof).
- **#6 .c47tt bounds** (turntable.rs + new tt_format.rs, pure): tt_read walks every frame's runs (frame_ok) and refuses
  the file if a run header or literal run leaves its frame, or the frame does not end exactly at its length word
  (turntable_pack.py writes nothing else) -> the polygon pistol. decode uses the frame's own end (TT_END), not the
  VirtualAlloc size, and decode_frame never reads past it.
- **#10 vignette / CRT viewport** (c47gfx post.rs): note_vp() reads GL_VIEWPORT just before every crt_split (the
  pre-HUD point in begin_view; at present in post_entry), and pass() turns it into VPT every pass. Before, only
  read_proj (AO / haze on) refreshed VPT. Exports: c47gfx_post_count 18..21 (VPT x 10000), 22..25 (noted viewport,
  px); `c47gfx_post_vpfix(0|1)` (0 = old behaviour, mutation proof).
- **#8 [Light] ShadowVolume** (c47gfx rast.rs): ShadowVolume (0..2, anything else = 0) and ShadowVolumeAlpha (0..100,
  0 = stencil.rs's default 45) are read; env C47GFX_STENCIL* still override (stencil::setup reads them after). Ships
  ShadowVolume=0 (feature stencil_shadows = no), so nothing changes by default; tools/presets/graphics_max.ini
  (ShadowVolume=1) now really turns it on, as that preset intended.
- **#9 TextureFolder overflow** (c47gfx texrep.rs + new texpath.rs, pure): the folder join is bounded to 259 bytes
  (MAX_PATH - 1, also keeps the 400-byte path joins in bounds). Too long = refused: replacement off, a startlog line
  (Feedback\startup_*.txt) and a texture-log line, `c47gfx_texrep(29)` = the refused length. The LOGPATH copy is
  bounded too (a plugin folder > 280 bytes = no texture log instead of a panic).

## Proof (game runs 04:30-07:00, hidden desktop, C47_LOW_PRIO=1, muted)
- **#10 viewport, new test_post_viewport** (C4_1 intro cutscene, probed first: the 3D view is [0, 60, 640, 360] px of
  640x480 for ~14 s, then [0, 0, 640, 480]). With the fix: cutscene + AO viewport used [0, 1250, 10000, 7500] (x10000);
  AO off, vignette + CRT 1 on; after 47 walks: [0, 0, 10000, 10000], noted 640x480 -> PASS. VP_OLD
  (c47gfx_post_vpfix(0) = old code path): after the cutscene still [0, 1250, 10000, 7500] -> FAIL.
  `tests/mutate.py post_viewport`: baseline PASS, const VP_OLD=True red (verdict) - "proven".
- **#1 turntable, test_graphics_resolution part D** (C47_GFXRES_PARTS=D C47_GFXRES_D_SIZE=720x1280): PASS, every
  turntable check ok (drawn 18 -> 36 -> 54 frames, generated-in context == draw context, 0 writes into another
  texture). FINDING: the live in-mission switch (640x480 -> 720x1280 -> 640x480, windowed) keeps its GL context:
  wglGetCurrentContext 0x10000 before and after, and the turntable texture 1152 is still there with its priority mark
  (stale 0, gens 1). So bughunt #1's trigger does not happen on this path; the fix is kept as a guard (cheap: one
  glIsTexture + one glGetTexParameterfv per curtain frame). TT_OLD could not be made red (no context change to catch),
  so it is NOT in MUTATE. Unproven: whether any other path (fullscreen toggle, driver change) recreates the context.
- **Environment, 2026-12-22 ~05:00:** the desktop was PORTRAIT (EnumDisplaySettings: every mode HxW, e.g. 720x1280,
  1080x1920; no 1280x720). test_graphics_resolution parts A/D's default target 1280x720 is then not listed ("D: (1280,
  720) not picked: 19 sizes, listed False") - not caused by this branch (the 01:xx nightly passed). Part D got env
  C47_GFXRES_D_SIZE to pick another listed size; parts A/B/C were not rerun.
- **#8 ShadowVolume, test_rast part C:** shipped c47gfx.ini (ShadowVolume=0) -> stencil mode 0; ShadowVolume=1 -> 1;
  ShadowVolume=1 + env C47GFX_STENCIL=0 -> 0. test_rast PASS (A/B unchanged: status 15, 321059 polygons, charlight
  diff 8.17, off diff 0.02).
- **#6 / #9, test_plugin_units (static, rustc --test):** tt_format 6/6 (truncated literal run refused and not read past,
  frame ends at its own length not a bigger buffer, odd trailing byte refused, the shipped Silverballer.c47tt's 120
  frames all walk cleanly); texpath 3/3 (259 accepted, 260 refused untouched, the old 299 + 199 case refused). PASS.
- **Regression run** (`run_all.py post_ loadscreen plugin_units soft_shadows`, after build_mod): 15 of 15 passed
  (6 laptop, 9 PC): all 12 test_post_* (incl. the new post_viewport, crt, fx, ssao, grade_match, ao_bands, look),
  test_loadscreen, loadscreen_f5f9, loadscreen_menu, plugin_units, soft_shadows. Two FLAKY: plugin_units failed on
  the laptop (no rustc there: now prints "SKIP:" = NORUN, passed on the PC); soft_shadows failed in the busy parallel
  batch and passed alone on the PC.

## Overlap with tonight's failures (coordinator's question)
- **test_soft_shadows** (Q15, part B contact AO): it exercises post.rs (AO) and texrep.rs (SoftTextures), both changed
  on this branch. The nightly failure ran main, which does not have this branch, so it is not caused by it; on this
  branch the test FAILED once in a crowded parallel batch and PASSED alone (run_all FLAKY row).
- **test_ingame_graphics** (Q17, Hitman.cfg left changed): nothing on this branch touches that test or its cfg handling.

## Open
- #1: find whether any path really makes a new GL context (fullscreen toggle, driver switch). The guard is in;
  post.rs's own `ctx != CTX` rebuild has the same handle-value-reuse blind spot (bughunt #3 area, not changed here).
- test_graphics_resolution parts A-C were not rerun (portrait desktop: 1280x720 not listed); rerun the full test when
  the desktop is landscape again.

## Commits (branch gfx-fix)
- 6deaba8 the five fixes + tests; 37fc566 turntable priority mark, part D measurements, test_rast part C; and the
  notes / plugin_units SKIP commit after it.
