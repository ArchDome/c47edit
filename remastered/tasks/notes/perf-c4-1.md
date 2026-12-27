# Performance: "jitteriness in Find the Uwa Tribe" (C4_1) + the on-screen readout (2026-12-20)

## In plain words
- **The jitter in C4_1 is ours, not the game's.** The stock game runs C4_1 at a steady 165 fps on this PC (every frame
  6.06 ms, the monitor's rate). With the mod's plugins it drops to about 95-110 fps, and the frames wobble between
  8.5 and 15 ms instead of being even - that wobble is what feels jittery. Hong Kong (C1_2) is unaffected (165 fps
  both ways), which is why it only showed in the jungle.
- **Cause:** c47menu looks 47 up ("where is the hero object?") by scanning the engine's whole object table (256K slots,
  a pointer check on every live object) - and c47menu asks for 47 from ~80 call sites, many of them every frame. C4_1 has far more objects
  than Hong Kong, so the scans cost ~4 ms of every frame here (40% of the game thread's time in a sampling profile).
  On the owner's laptop (the minimum-spec target, 60 Hz) this is visible: stock C4_1 holds 60 fps, the mod drops to
  ~50 fps with frames of 15-27 ms (missed refreshes = stutter).
- **The fix is small and contained** (not applied - waiting for the coordinator's OK): remember 47's object between
  calls and only re-scan when the remembered one is gone (wrong class / dead / 0.5 s old). A trial build with exactly
  that brought C4_1 back to 160-164 fps on the PC and to a steady 60 fps on the laptop; c47menu then takes 3% of the
  game thread instead of 40%.
- Two smaller periodic hitches remain (both a single late frame, ~12 ms instead of 6 at 165 Hz): the save thumbnail
  grab every 2 s ([Saves] ThumbEveryMs=2000; shown by switching it off: the 2-second rhythm disappears) and the menu
  pointer search that re-scans the object table every 300 ms while no menu pointer is up (menu.rs pointer()).
- **Aiming:** the mod's camera answers the mouse about twice as fast as the stock game (input -> frame: median ~10-13 ms
  vs ~25-30 ms stock at 165 fps), because free look moves the camera from the raw mouse every frame while stock turns
  47 in 30 Hz logic steps. The per-frame turn steps are a bit less even in the mod (relative sd 0.36 vs 0.30, an
  occasional 2.5x step) - worth a look later, but it is not the jitter the owner saw.
- **Laptop:** measured over ssh once it was opened (NVIDIA OpenGL driver, 60 Hz): table below. C1_2 with the mod's
  plugins would not start there twice (headless load_plugin: CreateRemoteThread failed); C4_1 with the same plugins
  ran - a harness / laptop issue to look at separately, not a game result.
- **Readout (new, off by default):** press **P** in game (or Options > Graphics > Post FX & camera > "Performance
  readout"). Shows FPS, frame time, 1% low, worst frame, hitch count, aim smoothness and a frame-time graph, top
  right under the weapon box. With playtest_debug on it also writes Feedback\perf_<date>_<time>.csv once a second.
  It costs nothing measurable (+0.05 ms a frame in an uncapped run, within noise).

## Proposed fix (needs the coordinator's OK)
`plugins/c47menu/src/restart.rs` `hero(nv)`: cache `(ptr, GetTickCount)`; return the cached ptr while
`ok(ptr, 0x3030) && [ptr] == VT_PLAYER && health(+0x3024) > 0` and it is < 500 ms old, else the existing full scan
(which also handles the "restart left a dead copy" case it was written for: a dead cached one is never returned).
Trial build (tools/test-results/c47menu.herocache.asi, not committed): C4_1 stand 163.8 fps / walk 162.7 / turn 159.5
(was 100.7 / 94.3 / 96.9). Follow-ups, same idea: menu.rs `pointer()` (scan every 300 ms while no pointer: keep a
cheaper "is a menu up" signal), saves.rs thumbnail (read the frame less often or spread the row reads over frames).
Tests to run after: anything restart / respawn / saves-load (the dead-copy case: test_restart*, test_saves*), plus
`re/frame_pacing.py C4_1` and `test_perf_overlay`.

## How it was measured
- `tools/re/frame_pacing.py LEVEL [--stock] [--only plugin,..] [-Section:Key=value] [--asi PATH] [--csv DIR]`: the
  real game in real time (not lockstep) on the hidden desktop; every presented frame is stamped at RenderOpenGL's
  SwapBuffers with QueryPerformanceCounter and the camera's yaw (`headless.Game.frame_clock()` / `frames()`, new).
  Phases of 6 s: standing, walking (W held), a steady mouse turn (one posted move of 4 px from the window centre every
  2 ms, to the game window only), then 12 single mouse moves for input -> frame latency (time from the post to the
  first frame whose camera yaw changed). Hitch = a frame > 2x the median frame.
- `tools/re/frame_profile.py LEVEL ASI MAP [--with ...]`: samples the game thread every 2 ms and names the plugin
  function on the stack from a linker map (`cargo rustc --release -- -C link-arg=-Map=...`).
- Machine load is recorded beside each run (free RAM, GPU use, other hitman / LLM processes). Runs marked "Qwen up"
  had llama-server using ~15 GB RAM and 40-70% GPU: discarded for numbers (they showed C4_1 mod at 45 fps).
- Priority: C47_LOW_PRIO=1 vs normal on an idle machine gave the same numbers (C4_1 mod 105-109 vs 94-101 fps, within
  run-to-run spread), so below-normal priority is fine for these measurements when nothing else is running.
- Resolution 640x480 (CPU-bound problem; the GPU is nearly idle).

## Numbers (PC, 165 Hz, idle machine, normal priority, 640x480)
| run | phase | fps | median ms | p99 ms | max ms | 1% low | hitches |
|---|---|---|---|---|---|---|---|
| C4_1 stock | stand / walk / turn | 165.0 / 165.0 / 165.0 | 6.06 | 6.54-6.67 | 7.0-10.1 | 141-150 | 0 / 0 / 0 |
| C4_1 mod | stand / walk / turn | 100.7 / 94.3 / 96.9 | 9.7-10.3 | 13.3-15.8 | 14.8-17.9 | 60-72 | 0 (wobble 8.5-15 ms, no single spikes) |
| C4_1 mod, low prio | stand / walk / turn | 109.2 / 109.5 / 105.6 | 8.7-9.2 | 14.0-15.4 | 15-19 | 62-68 | 1 / 0 / 0 |
| C4_1 mod + hero cache (trial) | stand / walk / turn | 163.8 / 162.7 / 159.5 | 6.0-6.1 | 8.6-9.6 | 11.6-13.5 | 94-101 | 0 / 0 / 1 |
| C1_2 stock | stand / walk / turn | 164.8 / 165.0 / 164.8 | 6.05 | 6.5-6.8 | 7-12.9 | 132-149 | 1 / 0 / 1 |
| C1_2 mod | stand / walk / turn | 164.6 / 164.8 / 164.5 | 6.06 | 6.5-6.7 | 12-14.7 | 116-128 | 1 / 1 / 3 (every 2.00 s) |
| C1_2 mod, ThumbEveryMs=60000 | stand / walk / turn | 164.8 / 165.0 / 165.0 | 6.06 | 6.5-6.6 | 6.9-12.2 | 137-152 | 1 / 0 / 0 |

## Numbers (owner's laptop 60 Hz, over ssh, nothing else running, 8 GB RAM free)
| run | phase | fps | median ms | p99 ms | max ms | 1% low | hitches |
|---|---|---|---|---|---|---|---|
| C4_1 stock | stand / walk / turn | 60.0 / 60.0 / 60.0 | 16.67 | 17.4-17.6 | 17.9-20.1 | 54-57 | 0 |
| C4_1 mod | stand / walk / turn | 51.2 / 50.6 / 49.6 | 19.5-19.9 | 24.9-26.3 | 26.9-27.3 | 37-39 | 0 (every frame late, no single spikes) |
| C4_1 mod + hero cache (trial) | stand / walk / turn | 60.0 / 60.0 / 60.0 | 16.6 | 18.2-18.8 | 18.9-19.3 | 52-54 | 0 |
| C1_2 stock | stand / walk / turn | 60.0 / 60.0 / 60.0 | 16.67 | 17.2-18.0 | 17.4-18.8 | 55-58 | 0 |
| C1_2 mod | - | could not start (see above) | | | | | |
Laptop aim (steady turn): stock C4_1 yaw step rel sd 0.29, mod 0.31, trial 0.31; input -> frame stock C4_1 21-53 ms
(median ~28), mod 13-32 (median ~22), trial 15-32 (median ~27); C1_2 stock 27-59 ms (3 samples).

Plugin bisect, C4_1 (Qwen up - relative only): c47gfx alone 165 fps, c47hud alone 165, c47turn alone 165, c47menu
alone 98-123 fps. All four: 45-50 fps with Qwen up, 95-110 clean.

Aim (steady 45 deg/s turn):
| run | yaw step / frame median (max) | step rel sd | speed rel sd | zero-yaw frames | input -> frame ms (median, range) |
|---|---|---|---|---|---|
| C4_1 stock | 0.298 (0.356) | 0.30 | 0.31 | 75 / 1026 | ~28 (13-42) |
| C4_1 mod | 0.480 (0.840) | 0.34 | 0.30 | 41 / 601 | ~14 (9-18) |
| C4_1 mod + hero cache | 0.240 (0.600) | 0.36 | 0.36 | 69 / 991 | ~10 (7-17) |
| C1_2 stock | 0.296 (0.427) | 0.30 | 0.31 | 77 / 1024 | ~18 (16-20, 3 samples) |
| C1_2 mod | 0.240 (0.600) | 0.37 | 0.37 | 81 / 1022 | ~7 (6-9, 3 samples) |
The input is posted from Python every ~2 ms (Windows timer granularity makes it uneven), so the absolute judder
numbers are an upper bound; stock vs mod got the same input. The latency probe finds fewer samples in C1_2 (its camera
yaw changes less per move there); treat those as rough.

## The readout (c47menu perf.rs)
- Key **P** (VK 0x50, `[Menu] PerfOverlayKey`, 0 = none). Free in Hitman.cfg (scan code 25 unused) and in the mod's
  key list (native_keys.rs NK_ROWS: F1-F9, F11, F12, V, H, I, B, T, F, Y, Tab, Ctrl, Alt, 0-9 are taken; F10 was the
  old restart key and players' inis may still have it; ` is the console; Scroll Lock is passed as bullet time). Ignored
  while the console or the laptop is up (laptop cheats are typed). Not on the Mouse & Keyboard page yet (would add a
  row to native_keys.rs NK_ROWS; left out to keep this change small).
- Options: Graphics > Post FX & camera, right column, "Performance readout Off / On" (`[Menu] PerfOverlay`, saved).
  Not a row on the Graphics page itself: that page's rows go down to y 416 (the new third / first-person FOV rows) and
  the next slot would sit on the bottom border.
- Shows: FPS (0.5 s), mean frame ms; 1% low and worst frame of the last 5 s; hitches (> 2x the previous 0.5 s median,
  since the last load - a frame over 1 s resets it); aim: camera yaw step per frame + judder (rel sd of the camera's
  turn speed over turning frames, c47turn's camera heading c47turn_cam[7]; "Aim -" when not turning); a 2.5 s graph
  (bar per 25 ms = its longest frame, full height 33 ms, faint line at 16.7 ms, hitch bars orange).
- CSV: `Feedback\perf_YYYYMMDD_HHMMSS.csv`, one line a second (time, fps, frame ms, 1% low, worst of that second,
  median, hitches total / this second, aim step, judder, frames, loads, readout on) while the readout is shown, or
  always with `[Menu] PerfLog=1` (= playtest_debug).
- Feature switch `perf_readout` (mod/features.ini; no = no key). Test: `tools/tests/test_perf_overlay.py` (PASS:
  numbers vs harness FPS 165.0/165.0, median 6.03/6.06 ms, worst 11.44 within 6.97..11.44, 1% low 134/146; box at
  x 490..633 y 50..140 of 640x480; cost +0.046 ms a frame uncapped).

## Done (branch worktree-agent-a47f99dea1727bf23)
- 1ece2f5 this note (first version), frame_pacing --asi.
- 9777821 readout + frame_clock + frame_pacing / frame_profile + test; c47load .cargo/config.toml .def path fix
  (pointed at the deleted C47-wt/levels worktree: every worktree's build_plugins failed at c47load).
- Worktree setup note: build_mod.py needs `PYTHONPATH="J:/GameDev/mind palace/tools"` in a .claude/worktrees
  worktree (c47_pics.py finds c47_to_glb two folders up, which only works from J:\GameDev\C47).

## Follow-ups (2026-12-20, second pass)
- **Object-table scans cheaper (menu.rs `for_objects`)**: `ok(p, 0x48)` (IsBadReadPtr) ran on every live object; now a
  scan-local 256-entry cache of pages already found readable skips repeat asks (same results, game thread only). This
  speeds every scan (pointer() every 300 ms in a mission, hero() every 500 ms, button_named, ...). No new global was
  needed for "is a menu up": behaviour of pointer() is unchanged.
- **Save thumbnail spread over frames (saves.rs)**: the periodic shot reads the back buffer once into a 14 MB BSS
  buffer (one glReadPixels, a consistent snapshot) and the box filter then runs 24 of the 216 thumbnail rows per
  SwapBuffers (9 frames). F5/F6 shots (wanted ones) still run in one go, and drop a half-done periodic one. Frames
  larger than 2560x1440 fall back to the old one-go shoot().
- Hitch not reproducible on this PC any more (C1_2, 640x480 and 1920x1080, ThumbEveryMs=250 and 2000: max frame 7-8 ms
  with the old build too, 97 thumbnails taken in a run) - earlier 12 ms spikes were load-dependent. frame_pacing.py now
  prints "save thumbnails grabbed" (c47menu_sv_shots) so a run shows the grab is active.
- Other per-frame scans: none found that are clearly per frame and left unfixed; every for_objects caller is gated
  (pointer 300 ms, hero 500 ms, button_named/knob_of only with a menu up or on key presses).
- Laptop (60 Hz, 8 s phases): C4_1 old build 1% low 43.8 / 50.6 / 51.3, max 30.2 / 22.0 / 22.6 ms; new build 1% low
  53.0 / 53.3 / 54.6, max 19.3 / 19.3 / 18.7 ms. C1_3: both steady 60 fps, 1% low 56-57, no hitches. PC C1_2/C4_1:
  old and new within noise (C4_1 1% low 95 -> 104-107).
- Laptop gotcha: remote.py skips a test that failed there lately by script name: `python tools/remote.py forget frame_pacing`
  (the key is the file name, not the path).
