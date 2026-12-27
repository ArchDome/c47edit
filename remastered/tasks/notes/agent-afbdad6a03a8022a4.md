# test_ao_shimmer regression after the System.dll start gate (2026-12-21)

## Finding
- Bisect (swapping tools/re/headless.py + inject.py, same plugins): 547c733 harness PASS (far forest 0.46 / 0.9),
  376ec72 (System.dll gate, merged as 6796222) FAIL (1.83 / 5.8). Later harness commits and the c47turn fixes are not
  involved (the test doesn't load c47turn).
- Cause: the gate makes plugins load before renderopengl.dll / hitmandlc.dlc are mapped, as the real ASI loader does
  (c47gfx_started: 7 before = all three game DLLs already mapped, 4 now = only system.dll). Before the gate every
  headless test ran with plugins loaded AFTER the renderer, so:
  - h1w (widescreen fix) never applied its Hor+ view: projection P0/P5 1.4994/2.6657 (hfov 67.4 deg at 16:9) before,
    1.1282/2.0057 (83.1 deg, 4:3 vertical FOV kept) now. Camera position unchanged (c47menu_fpdbg, within 5 cm).
  - c47gfx's pixel format hook (MSAA, BetterDepth) never ran: c47gfx_pixfmt calls 0 before, 1 now (24-bit depth +
    MSAA 4 chosen). So tests asking for MSAA / BetterDepth didn't get them until today.
  - c47menu starts before the level, sees no hero and tells c47gfx "no level" (c47gfx_post_menu 1: post pass off)
    until its once-a-WALL-second hero lookup finds 47. A lockstep game at ~20x runs seconds of game time in that
    second, so AO-buffer shots taken early were plain frames (C1_4 "blotch" 7.2, darkness 190), by wall clock.
- So the measurement changed, not the AO: with the wider view the fixed pixel FAR_BOX framed the silhouette edge of a
  near leaning trunk (flicker map: all of it on that edge). Mapped back to the same view directions the far forest is
  0.38 / 0.7 (12-17: 0.44 / 0.9), now with MSAA 4 really on.
- Other C47_WIDE tests with fixed pixel boxes / expectations of the old FOV, and any test that shoots the post pass
  soon after start, may be affected the same way (not checked here).

## Fix (branch worktree-agent-afbdad6a03a8022a4)
- test_ao_shimmer: boxes mapped through the measured projection (box(), BOX_PROJ = the 12-17 projection); level_on()
  waits (wall clock, game held in lockstep, so still frame-exact) for c47gfx_post_count(13) == 0 before shooting, and
  fails if the post pass goes off during the shots; C4_1 waits for 47 to exist (hero_pos() was 0 during the intro: the
  old "until 47 walks" loop broke on his spawn) and places him at C4_SPOT facing 90 (his spawn matrix convention is
  (c,0,s / 0,1,0 / s,0,-c); the (.., -s,0,c) form turned him upside down). Limits unchanged.
- headless: a game that dies while _startup waits for frame 1 raised a bare OSError (read error 299); now it raises
  "game exited during startup (exit code ...)". Seen twice when the C1_4 game started right after the C4_1 one.
- MUTATE ("ini", c47gfx, Post, AmbientOcclusion, 0) was never a valid proof: series() forces the AO views on with
  c47gfx_post_set, so the test passed with AO switched off (mutate: STILL PASSES). series() now FAILs when the
  ini's effect mask lacks AO (16).
