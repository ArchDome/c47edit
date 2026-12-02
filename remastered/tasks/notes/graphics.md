# graphics session notes (newest first)

## 2026-12-02 - texture shimmer fix, lit-character pass 2, destructibility plan (policy: edit + build only, no game runs)
- texrep.rs `filter_fix`: right after the engine uploads a REPLACED texture (still bound) it gets `glGenerateMipmap(EXT)` (full chain
  from level 0, when the driver exports it), GL_LINEAR_MIPMAP_LINEAR and GL_TEXTURE_MAX_ANISOTROPY_EXT = `[Render] Aniso` (default 8,
  clamped to the driver maximum; only if `texture_filter_anisotropic` is in the extension string). Cause of the shimmer: the engine sets
  the min filter to NEAREST_MIPMAP_LINEAR unless its own trilinear option is on, never sets anisotropy for uploads, and a 4x texture
  minified a lot at a grazing angle aliases. `[Render] TextureFilter=0` turns it off (default 1; only replaced textures are touched).
  Without glGenerateMipmap the trilinear filter is set only when the engine itself uploaded mip levels (mips arg != 0), so a texture
  can never become incomplete (white). Export `c47gfx_texrep(6)` = textures filtered, `(7)` = driver max anisotropy; test_texrep checks.
- research note: 7b (lit characters, second static pass: single-textured, white vertex colours, no second tex-coord set, fog only),
  9 (restaurant destructibility prototype plan), 10 (tests to run). tools/c47_furniture.py = read-only inventory of the restaurant furniture.
- Tests to run: see section 10 of graphics-research.md (all queued, nothing run).

## 2026-12-02 - feature 5 (steps 1 + 2): soft blob shadows, contact shadows
Step 1 `[Render] SoftTextures=name,name` (+`SoftRadius`, env `C47GFX_SOFT`): in the texture upload hook (texrep.rs) a texture whose
name contains one of the words, with no replacement file, is decoded the way the engine would (palette / 32-bit, stacked alpha plane)
and box-blurred (premultiplied) before the engine uploads it. The engine's shadow texture NAME is not known yet (no game slot):
run with `TextureLog=1`, read `c47gfx_textures.log`, and put the real name in the list. Alternatively drop a hand-blurred
`<name>.png` into the textures folder (feature 3). Step 2 `[Post] AOContact` 0..100: the nearest AO samples count extra
(`c47gfx_post_param(8)`), i.e. contact darkening at small radius without a second pass. Test `test_soft_shadows.py` (written,
NOT RUN); it prints the texture names when none contains "shadow". Before/after screenshots for the coordinator: not taken yet
(game slots); the test saves them to tools/test-results/soft_shadows/.
No stencil / projected shadows (the coordinator said to stop and show first).

## 2026-12-02 - feature 4: MSAA (pixfmt.rs)
`[Render] MSAA=2|4|8` (default 0; env C47GFX_MSAA=4). Same hook as feature 2 (the chooser calls): a hidden 16x16 STATIC window
gets a plain format + context so `wglChoosePixelFormatARB` can be fetched; it asks for colour bits (32 only), depth 24, stencil 8,
sample buffers 1, N samples (N, N/2 ... 2 tried); the game's current context is restored; the index is used for the game's DC.
No ARB / failure = the engine's pick. The post pass reads the (implicitly resolved) back buffer, so it should work unchanged.
Not done: alpha-to-coverage for alpha-tested foliage, an Options row (restart needed; ini only). Exports:
`c47gfx_pixfmt_get(2)` samples obtained, `(3)` samples wanted. Test `test_msaa.py` (written, NOT RUN).
Risk: wglShareLists between the engine's share context (plain format) and the MSAA window context; check on a real run.

## 2026-12-02 - feature 3: texture replacement hook (texrep.rs, png.rs)
`[Render] TextureReplace=1` (feature `hd_textures`, default no), folder `scripts\textures\<name>.png`. The owner's upscales
(Upscayl 4x, J:\GameDev\C47\source-art\textures\upscaled, about 1100 PNGs, 168 MB) are gathered by `tools/c47_textures.py`
into `mod/assets/textures/` (815 names, git-ignored: game data; the `_upscayl_4x_ultramix_balanced` suffix is stripped; `alt*`
variant folders skipped). Hook: the upload function 0xfb83700 (thiscall, 11 stack args, name = arg 8) through its vtable slot
0xfb9f5dc; a hit is decoded (png.rs: own inflate + PNG, 8-bit types 0/2/3/4/6, checked against PIL on 86 files, bit-identical) and
passed on as 32-bit 0xAARRGGBB pixels with palette 0 (alpha: flag 4 = stacked height, inverted alpha), so the engine's own
mip-map + upload code runs; the 256/512 size cap's three immediates (0xfb83725 / 0xfb8373c / 0xfb83748) become 0x1000 / 0x2000 /
0x1000. Skips (original kept): no file, bad PNG, non power-of-two, aspect ratio different from the original, "MiniFont".
Log: `TextureLog=1` / env `C47GFX_TEXLOG=1` writes c47gfx_textures.log (shows the engine's real name format; unverified: names
assumed to be like "Asphalt_01.tga"). Test `test_texrep.py` (written, NOT RUN). Not touched: lightmaps (separate loader).

## 2026-12-02 - feature 2: better pixel format (pixfmt.rs)
`[Render] BetterDepth=1` (default 0; env C47GFX_DEPTH=1 for tests). The two `call 0xfb71ff0` sites in 0xfb721d0 (0xfb721e3, 0xfb7220b)
are repointed at `choose`, which runs the engine's chooser first, then takes a hardware format with the same colour bits + window +
double buffer that scores better (depth 24/32, stencil 8). Exports `c47gfx_pixfmt()` (patched | calls << 8) and
`c47gfx_pixfmt_get(0|1)` (ours | engine's, index << 16 | depth << 8 | stencil). Test `test_pixfmt.py` (written, NOT RUN: no game slots yet).
Risk: the watcher may patch after the first window is created; the calls counter shows it (the patch then applies after a size switch).
ENB (asked by the owner): ENBSeries is a Direct3D 9/11 injector for other games; it cannot load here (OpenGL 1.1). Ideas worth
borrowing for the post layer: eye adaptation (exposure easing), sun glow, a real tonemap.

## 2026-12-02 - 007 ship failures: test_playtest_debug hang (fixed)
Cause: run_all sets C47_CRASHLOG=1, i.e. a DEBUGGER is attached to every game, and `scan()` probed every object's name pointer
with IsBadReadPtr every second to find the level name; each bad pointer is a first-chance exception, which the debugger handles
slowly (game time crawled at 0.1 s per wall second). Now the level name is looked up only when 47's object is new or the name is
unknown (at most every 3 s). With the debug mode OFF nothing of it runs (PT_ON gates pt_swap / pt_msg / pt_block / fp_record, the
hooks and the log patches install only when `PlaytestDebug=1`). test_graphics_resolution passes alone (flaky under load); test_saves_alert
passes alone and failed only when run in parallel with others (flaky, debug mode was off in that build: PlaytestDebug=0).
The log capture cannot block the game thread: lines arrive by SendMessage to the plugin's own message thread, which only copies the text and
appends to the log file.

## 2026-12-02 - playtest debug mode, round 2 (c47menu `playtest.rs`)

1. **Script prints / engine log** go into the session log (`"e":"script"`) and the snapshot JSON (`script_log_last_30s`). Mechanism:
   `ZSysCom::LogMessage` sends WM_COPYDATA to a "viewer" window (syscom+0x1F, ready flag syscom+0x12) and script `System.print`
   needs `sysinterface+0x398a`; the plugin runs its own hidden message-only window as the viewer (as headless does). The log gate in
   system.dll also wants the float `sysinterface+0xa75`, which IS the console variable `ip_debug` = the engine's debug KEYS (F12 would
   kill the NPC at the crosshair), so the two gates (system.dll 0xffa47de and 0xffa4993: `jne pass` -> `jmp`, bytes checked first)
   are made unconditional instead. Lines are the engine's own ("(file.cpp:line)text" messages and script prints; RRSAY keys show up
   when a script prints them). Whether a dialogue line had SOUND is still not known; the subtitle `dialogue` events and the script
   prints together say what was triggered.
2. **Per-character state and alarms**: each character's script state (`saves.rs` `script_state`, VM +0xb9, now `pub(crate)`) is in
   the snapshot (`script_state`), above the head in the overlay, and state changes within 40 m go to the log (`state`, kind `alert`
   when the new state contains Alert / Attack / Hunt / Alarm: e.g. `BlueLotusMember#SE1: Guard > ApproachDeadBody` after a kill).
   Scene values (script variables of the level, `scene_walk`, also `pub(crate)` now) that change are logged as `scene` events
   (max 6 per second), so alarm flags show up by name.
3. **Debug views menu, Ctrl+F11** (keys 1-8, Esc closes): wireframe (T), draw through walls (Y), sound audible ranges (Shift+F3),
   pathfinding nodes (F11), door portals (Shift+F5), camera positions (Shift+F7), collision volume (Shift+F9), light info (Shift+F6).
   The menu sends the engine its key straight to the game's own window procedure with `ip_debug` on and Shift forced through
   system.dll's GetAsyncKeyState import; while any view is on `ip_debug` stays on and the engine's debug keys (T, Y, F, Tab, 0,
   F1-F12 ...) are swallowed after the mod's own handlers (`pt_block`), so they never clash; the last view off turns `ip_debug`
   back to 0. Test: wireframe and through-walls change the picture, ip_debug returns to 0. Only T / Y verified by picture; the
   Shift views (sound ranges, portals, camera positions, collision) are sent the same way but not looked at (need an eye).
   Test: `test_playtest_debug` (PASS), plus first_person_aim, signatures, saves_scene still pass.

## 2026-12-01 - playtest debug mode (c47menu `playtest.rs`) - for playtest 007

Off for players, ON in playtest builds: `make_playtest` rewrites `PlaytestDebug=0` to `1` in the playtest's `scripts\c47menu.ini`;
the installer switch is `playtest_debug` in `features.ini` (default no; it writes `PlaytestDebug=1`). `SnapshotKey=123` (F12).

- **F12** -> `<game folder>\Feedback\NNN_<level>_<hhmmss>.png` + `.json` ("Snapshot N saved" on screen, N continues after the
  highest number already in the folder). The PNG is the GL back buffer read at the start of the overlay's SwapBuffers hook,
  before any plugin overlay (uncompressed PNG, about 1 MB at 640x480, 6 MB at 1080p). While the menu pointer or the laptop
  is up, the last clean frame (grabbed every 2 s while no menu is up, so at most 2 s old) is saved instead, and the JSON says
  `menu_or_laptop_up: true` with `frame_age_ms`.
  JSON: build (BUILD.txt next to hitman.exe), level (from the object names `<dir>/C1_2-....zip`), wall clock, game time,
  47 (position, yaw, health, armour, outfit, item in hand, inventory, camera mode), characters within 30 m (name, position,
  distance, alive/dead), events of the last 30 s, the active lines of `c47menu.ini` and `c47gfx.ini`.
- **session_<date>.jsonl** in the same folder: `pos` every second (+ health / armour, `menu:true`), `level`, `death`, `hit`
  (47's health fell), `kill` (a character went dead, with its distance), `dialogue` (the SubTitles window text), `key` (mod key
  presses: checkpoint / restart / drag / take clothes / bullet time / dual / fast forward / crouch / camera / quick item keys,
  V, F6), `snapshot`, `crash` (chained unhandled-exception filter: code + module + offset). Rotates at 20 MB (`.jsonl.1`).
- **Ctrl+F12**: overlay with 47's coordinates / health at the top left and name, state and distance above each character within
  60 m. World-to-screen uses the game's camera view (`first_person.rs` `fp_record`: the 3x3 + position the camera update gives
  its set call, now recorded in every view while the debug mode is on) and the frame's first glFrustum (IAT hook in
  RenderOpenGL). Checked: 47's head projects to about (303, 271) in the classic camera at 640x480, which matches the picture.
  Labels of distant characters bunch up (it is a debug view).
- Everything runs on the game thread in `ov_swap` (`pt_swap` first, `pt_draw` last), so engine reads and the inventory message
  are safe. OpenGL renderer only (the same limit as every c47menu overlay).
- Hooks in shared files, all small: `overlay.rs` (two calls in `ov_swap`), `window.rs` (one `pt_msg` line), `lib.rs`
  (`PlaytestDebug` ini read, NAV set-up, hook install tick), `first_person.rs` (`fp_record` call at the camera set hook).
- Test: `tools/tests/test_playtest_debug.py` (PASS): F12 files (valid PNG, JSON fields), a kill + hit in the log and the next
  snapshot's events, a snapshot with a menu up uses the undimmed frame, Ctrl+F12 overlay + projection inside the window, the
  session log. Headless has no menu pointer, so the test sets `c47menu_pt[15]` to say a menu is up. First_person tests still pass.
  Not tested: a real crash line, log rotation, the installer checkbox, the real-fullscreen / 1080p path.

Not available (offsets unknown; each is a separate reverse-engineering job):
- per-character alertness / script state / weapon in hand (FIXES.md "What a save holds" lists them as research only);
- alarms (no engine event hooked; kills and 47's hits are found by polling once a second, so an event can be up to 1 s late);
- whether a dialogue line had sound (only the subtitle text is seen).

Bugs found on the way (fixed in the same commit): `glPixelStorei(GL_PACK_ALIGNMENT)` is 0x0d05 (0x0d03 is GL_PACK_SKIP_ROWS and
made `glReadPixels` write one row past the buffer: the driver crashed the game).

## 2026-12-01 - restart prompt in front of a fullscreen game (96783e8)
See tasks/FIXES.md (marked done there): step aside (non-topmost + minimise + display mode back), box without owner, restore after
No; also asks on Apply. A real fullscreen check needs the owner's eye.
