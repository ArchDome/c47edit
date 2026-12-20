# Menu / HUD small items (2026-12-19)

1. Stats column over the SLOW-MO label (640x480): FIXED. The column is rating.rs `rt_mini`; the owner can only see it with
   engine debug on (LiveStats=1 drives the top-centre box in badass.rs, not rt_mini; on the laptop the bars are not drawn).
   Debug-mode column now: scale 0.7 (was 0.8), step 0.0314 (was 0.036), so the last row ends at <= 0.64 of the height;
   the bars' label starts at ~0.66 (fractions of the height, so the same at 640x480, 800x600, widescreen).
   Test: tools/tests/test_hud_bars.py extended (debug forced on via c47menu_rt_debug, column box = rect slot 4,
   no-overlap check against both bars, triangle, label, SA circle). WRITTEN, NOT RUN (owner playing). Run later:
   `python tools/tests/test_hud_bars.py` and `C47_WIDE=1 python tools/tests/test_hud_bars.py`.
2. Main menu pointer on Start Game / Ok in the profile box: ALREADY DONE (9309444, mouse_start.rs, merged 0e166d0; test_pointer_start.py).
3. Native menu text hover blue/red -> darker grey: ALREADY DONE (7b650fb, 2c3b365; test_shop_menu_fixes / test_menu_grade).
   Items 2 and 3 not re-run (no game runs allowed now).
Build: cargo build --release + build_plugins (c47load fails in a fresh worktree, fine) + lint clean.
