# menus-fix (2026-12-22) - bughunt-menus.md findings 1, 2, 3, 4, 6

Source: `tasks/notes/bughunt-menus.md` (swarm-notes). Each finding was confirmed in the source first; all five held.

## Done (code)
- **Graphics preset row applied only after a restart** (bughunt 2): options.rs `gfx_fn(b"c47gfx_preset\0")` -> bare
  name. c47menu's `export()` (lib.rs) compares the given bytes and then wants the NUL right after them, so with the
  `\0` it tested the byte after the terminator (the next export name) and returned 0. c47gfx's own export() strips a
  trailing NUL, c47menu's / c47hud's / c47turn's / c47load's do not.
  - New lint (tools/lint_plugins.py check h): per crate, if its `export()` wants the bare name, a `b"...\0"` passed to
    `export(m, ...)` or to a wrapper `fn w(name: &[u8]) -> usize { ... export(m, name) }` (gfx_fn, hud_fn) is flagged.
    It flags the old options.rs line; unit samples in tests/test_lint_plugins.py.
- **All mod keys page: 32 key rows + Back overflowed a fixed 32-row array -> panic -> `loop {}` = hang** (bughunt 1):
  every row buffer in options.rs (rows / page_rows / op_nav_rows / the click, draw and export copies) and menu.rs's nav
  copy are now `OP_ROWS = KP_MAX + 8`; KP_MAX 32 -> 40 (33 rows today with lean + coin + PlaytestDebug).
- **A key cleared on the mod's panels came back** (bughunt 3): nk_panel_key returned early for vk 0, so Hitman.cfg and
  the page's copy of the mappings kept the old scan code and the next nk_apply (Ok on the game's key list) handed it
  back. Now: vk 0 = scan code 0x1ff ("none", what the key config uses for empty slots) in Hitman.cfg (nk_file_key) and
  in the mapping (ensure). nk_apply also takes rows changed on the panels since the config's last sync (NK_SEEN = MAX)
  before the original runs (ensure(this)), and rewrites their Hitman.cfg line afterwards: the page copies the mappings
  when the screen opens, and Ok saves that copy (0x7c) before 0x88.
  - Corrected detail: a plain restart did NOT bring the key back (nk_init only shows / syncs rows whose plugin key is
    non-zero, so a cleared row is not synced at start). The trigger is Ok on the stock list in the same session
    (and from then on every restart, since Ok saved the old key).
  - The decompile shows the config writer (EngineData 0x0ff615a0) iterates the mapping list and writes every key != 0,
    and the page's key-text refresh (HitmanDlc 0x0fd28690) calls the names slot 0x30 = nk_names -> ensure.
- **Hitman.cfg read once per session** (bughunt 4): mouse_turn.rs `cfg_reload()` (called at the end of nk_apply, after
  Ok saved the file) reads it again and re-runs the readers: mt_scans (Mouse 4 / 5), camera tank_init (cinematic A / D),
  ctx_hold hc_rescan (hold-E), items holster_rescan, caps_run caps_rescan (Run), lappage mr_rescan (map redirect),
  skip_hint cs_key_init (DropCutSequence key + prompt text; cs_init split into key + hook). The keys page reads
  cfg_scan live, so it follows too. Only with NativeKeys=1 (nk_apply is its hook).
- **Save screen key written to [Menu]** (bughunt 6): native_keys.rs row 9 now writes `[Saves] SaveMenuKey`, the section
  saves.rs sv_init reads and build_mod.py / SPEC_OPTIONS_AND_HUD.md use.

## Tests / proof
- tools/tests/test_options_pages.py: + preset Custom -> Original (c47gfx mask 0 live) -> Modern (mask != 0, level mode 1).
  `MENU_ASI` const: a name loads tools/test-results/menus_fix/<name>/c47menu.asi (a build with one fix reverted).
- tools/tests/test_native_keys_clear.py (new, RUN_ALONE): 33-row All mod keys page opens; clear Drag body there ->
  plugin 0, Hitman.cfg 511; Ok on the stock list at once -> still 0; three stock rebinds (Holster K, Turn left J, Save
  screen L) + Ok -> keys page Holster K, Mouse 4 posts J, [Saves] SaveMenuKey=76; next start Drag body still none.
- One-fix-reverted builds: tools/test-results/menus_fix/variants.py (nofix1 preset, nofix2 rows, nofix3 clear, nofix4 re-read,
  nofix5 [Saves]) -> tools/test-results/menus_fix/ (untracked; rebuild them for a re-proof).

## Results (2026-12-22 04:30-07:30, hidden desktop, C47_LOW_PRIO=1, muted)
Runs through mutate.py's own run() / verdict() (tools/test-results/menus_fix/prove.py; logs prove_*.log there).
- test_native_keys_clear, fixed build: PASS (11/11): 33 rows; clear -> plugin 0, Hitman.cfg RRDragBody [511]; Ok at
  once -> 0 / [511]; after the stock rebinds + Ok -> 0, mapping dropped; Holster K, Mouse 4 scan 36 (J), [Saves]
  SaveMenuKey=76; next start Drag body none.
- nofix3 (clear reverted): RED - Hitman.cfg [48] after the clear, after rebinds + Ok the plugin is back on 66 (B),
  next start B. (Ok right after the clear: plugin still 0 but the file kept 48 - the key returns on the next Ok.)
- nofix4 (no re-read): RED - Holster still 'Q' on the page, Mouse 4 still the start scan code (2).
- nofix5 ([Menu]): RED - [Saves] SaveMenuKey missing, [Menu] SaveMenuKey=76.
- nofix2 (32-row arrays): RED - "game did not finish 4 frames" on opening All mod keys (the panic hang).
- ini [Menu] NativeKeys=0 (the test's MUTATE): RED (first run crashed parsing the empty export; test fixed to treat
  "not installed" as no rows, re-run below).
- test_options_pages, fixed build: PASS - preset mask 0x24 (Custom bloom + sharpen) -> Original 0x0 -> Modern 0x129,
  level mode 1.
- nofix1 (b"c47gfx_preset\0"): first run died at game start (headless read error 299, not a verdict); re-run RED:
  mask stays 0x24 through Original and Modern (level mode 0) although Preset=0 / 1 were written.
- Re-runs after the NativeKeys=0 test fix: baseline GREEN (923 s incl. queue), [Menu] NativeKeys=0 RED (Hitman.cfg [48],
  plugin rows missing).
- run_all --stale-ok (the TEST install predates the new c47menu.asi; these tests load their own plugin copy):
  test_native_keys PASS (618 s), test_keys_page FAIL "rebind on the page" - the same failure as the 12-21 nightly
  (Q13), not this branch: with Lean + coin the page has 31 rows, 16 per column, so rows are (308 - 90) / 16 = 13.6 px
  high since the Performance readout row (d80ed59); the test clicks row 3 at 90 + 16 * 3 + 8 = 146 = row 4 (Switch
  shoulder) - confirmed: its plugin ini after the run has ShoulderSwapKey=74 (J), CameraDistanceKey still 71 (G).
  Fix belongs in the test: click the rects from c47menu_op_rows (as test_native_keys_clear does).
  test_native_keys_clear PASS (854 s) in the same run_all: 2 of 3 passed in 2018 s.
- Lint: tools/lint_plugins.py clean; tests/test_lint_plugins.py PASS (new check flags the old options.rs line).
