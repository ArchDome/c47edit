# font-fixes (FONT lane, 2026-12-08; branch font-fixes)

## Owner 019 (2560x1440): laptop lines before S / T, a line in the HUD "A" of HEALTH / ARMOR, stray pixels in "%"
### Which font, which draw path
- All of it is **ZTTFont** text (HitmanDlc, Z:\Hitman\Laptop\Source\ZTTFont.cpp): FreeType glyphs rendered into texture pages
  created under the name **"Font"** (create call in 0x0fd4d130, name string 0x0feea804). HUD = AllLevels/IngameDisplayItems.zip
  BNKGOTHL.TTF (Bank Gothic); laptop page = Bank Gothic; laptop / cutscene titles = LapTopMain.zip timesi.ttf. c47hud / c47menu draw
  none of it. So the "128x128 Font atlas" of the earlier notes and FontNearest (texrep.rs, name "font") are these same pages.
- 0x0fd4d2c0 (one glyph): glyphs are packed EDGE TO EDGE in the page (x += width; next row at the row's bottom; page cursor
  +4 x, +8 row y, +0xc row bottom); the quad's UVs are x / size, exactly on the texel boundary.
- 0x0fd4d130 (new page): created from zero bytes with palette entry 0 = 0xffffffff (`mov [0x0ff03ebc], -1` at 0x0fd4d1e4);
  a glyph's empty texels are written 0x00ffffff (coverage b -> entry 255 - b). Not needed for the fix (see below).

### Cause: MSAA (the graphics preset's MSAA=4), proven by bisecting the owner's preset
Headless, C1_4 started directly, 2560x1440 (h47.ini sizes the window: the harness's Resolution line alone gives 1280x720):
| c47gfx.ini | 1-px lines in the HUD box (x, rows, value) |
|---|---|
| test install defaults (MSAA=0) | none |
| graphics preset (owner's) | (115, 12, 155) = the A line, (268, 9, 68) = next to the % - same columns as the owner's 002 |
| preset, FontNearest=0 | the same two |
| preset, Preset=0 (post off) | the same two |
| preset, MSAA=0 | none |
With multisampling a glyph quad's partly covered edge pixels take the texture colour at the PIXEL CENTRE, which lies outside the
glyph's rect, so they sample the neighbouring glyph's column in the page: a 1-screen-pixel line at partial coverage.
Tried first and dropped: 1 texel of padding around each glyph + transparent page fill (patching 0x0fd4d55c / 0x0fd4d1ea). With
MSAA on it did NOT remove the A line and added lines to L, "%" and "1" (it moved the glyphs' texel phase). Without MSAA the
laptop shots were pixel-identical with and without it, so no need for it.

### Fix: c47gfx pixfmt.rs, [Render] MSAA2D=0 (default; 1 = the old look; env C47GFX_MSAA2D for tests)
post.rs begin_view (already the BeginView hook) calls pixfmt::view(flat) for each top-level view: a view without depth (camera
+0xbd != 0: the HUD view and the text after it, menus, laptop) gets glDisable(GL_MULTISAMPLE), the 3D view glEnable. Only when
the game really got a multisample format (GOT_SAMPLES >= 2). The 3D scene keeps its MSAA; 2D gains nothing from it.
The LAPTOP draws its pages inside views WITH depth (2 depth + 2 flat top-level views a frame, counted in a 2 s window), so the
view test alone left its lines; while c47menu reports a menu up (c47gfx_post_menu, modern.rs: main menu, laptop, pause / options;
sent whenever c47gfx is loaded) every view is drawn without MSAA (post::menu_up). Cost: the frozen scene behind the pause menu
has no MSAA while paused.
Test export c47gfx_msaa2d() = 2D views without MSAA (15 bits) | 3D views << 15 | MSAA2D << 31.
Laptop page bisect (C1_4 briefing, preset, 2241x1440 - the menu route's window): 1-px lines in the "ENCLOSED IN THIS" row
x 702 / 852 / 918 / 1017 (before S, T, S ...) with MSAA2D=1; none with the fix; the whole page 68 -> 2 (the 2 left are laptop art,
also there with MSAA=0).
- Proof (worktree, png is git-ignored): tasks/notes/img/font/hud_owner_before_after.png (rows: owner 019 / MSAA2D=1 / MSAA2D=0;
  HEALTH 8x and %100 4x) and tasks/notes/img/font/laptop_before_after.png (top MSAA2D=1, bottom fix; "ENCLOSED IN THIS" 3x).
- Test: `python tools/tests/run_all.py msaa_text` (test_msaa_text.py; --stock = MSAA2D=1, expected FAIL).
- Probe: `python tools/c47_ttfont_probe.py hud|laptop [1,0]`.

## Status
- Done on branch font-fixes (commit below). test_msaa_text PASS (HUD box 0 lines); --stock FAIL (x 115 the A, x 268 the %).
  lint_plugins clean. Not run: the owner's exact cutscene title frame (001, "The Lee Hong Assassination", timesi): it is a 2D
  view over a 3D cutscene, so it is covered by the same switch, but not shot.
- Harness notes: the window size comes from the widescreen fix's scripts/h47.ini Width / Height (the probe sets 2560x1440 and
  puts it back); the menu route came out 2240/2241 wide (h1w), the direct level start 2560. Don't run two probes at once: both
  rewrite the test install's c47gfx.ini / h47.ini.
- Open idea (not needed now): ZTTFont packs glyphs edge to edge and fills unused page texels opaque white (see above); padding
  them is only worth it if lines show up WITHOUT MSAA.
