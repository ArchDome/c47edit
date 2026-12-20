# Font streaks (FIXES ~249, ~250, ~340, ~359) - 2026-12-19
All four items are ONE cause and were already fixed by 6e3c065 (merge 1fce1cb, branch font-fixes), after the FontNearest work (4577dbc) that missed it.
The 1219 fixes audit listed 250 / 340 / 359 as OPEN because it searched only for FontNearest / font commits; 6e3c065 is titled "draw HUD / menus / laptop without MSAA".
- Cause: MSAA=4 (graphics preset). The text is ZTTFont glyph quads packed edge to edge in the "Font" pages; with multisampling, partly covered
  edge pixels sample the texture at the pixel centre, outside the glyph rect, and pick up the neighbouring glyph's column (A of HEALTH / ARMOR, "%", left of S / T,
  menu / cutscene titles). Not atlas bilinear bleed or alpha: FontNearest, padding and UV clamps cannot fix it. Details: tasks/notes/font-fixes.md.
- Fix: c47gfx pixfmt.rs, [Render] MSAA2D=0 (default): GL_MULTISAMPLE off for 2D views and while a menu / laptop is up; 3D keeps MSAA.
- Re-verified on a fresh worktree build (headless, hidden desktop, muted, 2560x1440, MSAA samples 4):
  `python tools/tests/test_msaa_text.py`          -> MSAA2D=0: 0 one-pixel lines in the HUD box  PASS
  `python tools/tests/test_msaa_text.py --stock`  -> MSAA2D=1: 2 lines ((95,12) the A, (248,9) the %)  FAIL (expected, proves the test)
  Crops (git-ignored): tools/test-results/ttfont/hud_0_crop.png (fix), hud_1_crop.png (before).
- No new test written: test_msaa_text already is the pixel test (threshold 0 lines vs the stock-look MSAA2D=1 case).
- Not shot: the owner's cutscene title (timesi) frame; same 2D-view path.
- Suggest: owner re-check in the next playtest, then tick the four FIXES lines (not edited here).
