# a2-crt: CRT filter experiment (playtest 021: "start experimenting, owner to pick")

2026-12-10. c47gfx post.rs, [Post] CRT=0|1|2|3 (default 0 = off), mask bit 0x800, in the final composite shader.
- 1 Clean monitor: scanlines 0.35, glow 0.10.
- 2 Arcade: scanlines 0.55, aperture mask 0.30, curvature 0.10, glow 0.30.
- 3 Old TV: scanlines 0.45, mask 0.25, curvature 0.22, glow 0.45.
- Scanlines: virtual raster min(270, height / 3) lines; bright lines get wider (beam), brightness compensated.
- Mask: aperture grille (R, G, B columns, 1 px each), brightness compensated.
- Curvature: barrel warp of every sample (scene, AO, bloom) + dark rounded corners; outside = black.
- Glow: the bloom blur (bright pass) added on top; the bloom pass runs for it even with Bloom=0.
- FXAA is skipped while CRT is on (it smeared the mask). Sharpen is skipped with curvature.
- Limits (experiment): the pass runs before the HUD, so the HUD is drawn flat and unfiltered over a curved picture;
  menus / laptop get no CRT (no post pass there).
- Tuning at run time: c47gfx_post_crt(n), c47gfx_post_crt_param(i 0..3, v 0..100).
- Test: tools/tests/test_post_crt.py PASS (640x480 and --res 1600x960), --stock FAIL.
- Screenshots (local): tasks/notes/a2-crt/ off.png, crt1.png, crt2.png, crt3.png, crt_compare.png (1600x960).

## Debug key (2026-12-10, for 022)
Ctrl+F8 (Ctrl + GradeStrengthKey): next CRT preset, Off -> Clean monitor -> Arcade -> Old TV -> Off, with a short
"CRT: <name>" text like the grade keys. Not saved. c47gfx export c47gfx_post_crt_cycle(cmd), c47menu test export
c47menu_crt(cmd). Branch merged a2-grade in first (the key lives next to the grade keys). test_grade_keys step 4.
