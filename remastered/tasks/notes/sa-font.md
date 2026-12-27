# The mission statistics in New Rocker (branch sa-font, off pt-1227-round2 48e58427)

Owner's pick of 2026-12-10 (hud-design-020), asked for again on 2026-12-26.
- `plugins/c47menu/src/sa_font.rs` `sf_draw`: same sizes / places as `ov_draw_pos`, slanted New Rocker, soft shadow, red dry-brush rule under
  the rating's name. Used by the rating list (laptop, debug), the pause menu's block and MISSION COMPLETE. Other HUD text: Arial as before.
- Glyphs are baked and smoothed (`tools/sa_font_bake.py` -> `sa_font.bin`, 264 KB in the plugin): no font file, no GDI at run time.
- [Menu] StatsFont=0 = Arial as before; also Arial by itself when OpenGL refuses a function.
- End screen rows are 15 % smaller in this font (end_rows.rs ROCKER_TIGHT): its tails reached into the next row at 1280x720.
- Font: SIL OFL 1.1, `tools/fonts/NewRocker-OFL.txt`.
- test_hud_bars' golden check is unstable with or without this branch (round 2's plugin: 1.6 %, 6.2 %, 0 % of the tiles; this one: 6.2 %,
  14.1 %, 0 %; limit 4 %; always at the top of the bars). Not this change; the test needs a look.
- Proof: test_end_screen_rows PASS, red with StatsFont=0 (mutate.py); test_pause_rating, test_rating_laptop, test_rating_screen,
  test_plugin_units PASS on the final build. Pictures looked at: 640x480, 1280x720, 1920x1080, 2560x1440.
