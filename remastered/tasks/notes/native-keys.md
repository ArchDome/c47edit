# native-keys - the mod's keys inside the game's own Mouse & Keyboard key list (2026-12-19)

Owner request (FIXES "ALL MOD KEYS NATIVE"): every mod key is a row of the stock key-binding list, same look, rebound the
stock way, saved with the stock bindings; non-key options of that page (crouch Hold / Toggle) on it too.
Code: `plugins/c47menu/src/native_keys.rs` ([Menu] NativeKeys=1, default on). Test: `tools/tests/test_native_keys.py`.
Addresses at the preferred bases (HitmanDlc 0x0fcc0000, EngineData 0x0ff60000).

## How the stock list is built (decompile + live probe)
- **Answer to the first question: a fixed table, not the cfg.** Probe (stock game, no plugin): the page's config
  object's 0x30 returns EngineData **0x0ff93068**, a null-ended table of the 23 stock names (WalkForward, Run, ...,
  ShowStatus); 0x2c (0x0ff612a0) counts it. Mapping entries of other names in Hitman.cfg are parsed and kept
  (the parser calls 0x34 for any name), and written back, but get no row.
- Key config class (EngineData, vtable **0x0ff90150**): a list of mappings {+0 name, +0x80..+0x8c four scan codes
  (bit 8 = extended, >= 0x164 mouse, 0x1ff = none), +0x90 double tap}. 0x34(name, dbl, k1..k4) appends (ret 0x18),
  0x38(entry) removes, 0x3c(name, prev) next entry of a name ("*" = all, ret 8), 0x40(name) count. 0x7c = save
  (0x80 = writer 0x0ff615a0 writes every mapping), 0x9c = apply (0x88 = 0x0ff62eb0: stock-table actions without a
  mapping get 0x1ff, then the list goes to the input manager ZSysInterface+0x37b1 vfunc 0), 0x98(0/1) = load default
  (removes "*", adds the numpad / WSAD table 0x0ff930c8). Its own set-up calls 0x98 before reading the file.
- Page = StateConfigControls (HitmanDlc vtable **0x0feb5aac**, object 0x3c68 bytes; its config copy in global
  **0x0ff03cc0**, made by ZSysInterface+0x59 vfunc 0x10 in 0x0fd27d10). Build 0x0fd281d0: a ZScrollArea
  "ControlsScroller" (400 x 210), per name a label button (factory 0xd0, id 100 + i, locale
  Laptop_Options_ActionNames/<name>) and a key text (0xcc); rows array at +0x48 = {name, key text, label, id} x 16 bytes.
  0xd4 (0x0fd28690) = key texts from the mappings (system.dll key names), 0x94 (0x0fd29040) = buttons (row click ->
  capture flag +0x47, row +0x3f; 0x3ea / 0x3eb Load default numpad / WSAD; 0x3ec invert), 0x9c (0x0fd28d50) = the
  capture (Esc cancels; reads the key state table ZSysInterface+0x19b1; skips Esc / Ctrl / 0x165), then 0x34 + 0xd8 +
  0xd4. **0xd8 (0x0fd29230)**: older mappings of an action are dropped, and any two actions with exactly the same keys
  -> the older one is set to 0x1ff (unbound). Ok = 0xc4 (0x0fd29570): config 0x7c + 0x9c. Cancel = 0xc8 (new copy).
- The page has no arrow-key / D-pad navigation of its own: in the stock game the list is mouse + scroll bar only
  (the arrows go to the mod's Item keys panel, options.rs, which draws over the right side of this page).

## What native_keys.rs does
- Config vtable slots 0x2c / 0x30 replaced: the stock table copied + one name per shown mod key ("RRFirstPerson" ...
  31 possible, 28 with default switches; a switched-off feature's key is not listed, like the All mod keys page). The
  page then makes our rows itself: same look, pointer, scroll bar, click + key capture. 0x30 also makes sure each of
  our names has a mapping holding the plugin's current key (VK -> scan code with MapVirtualKey VK_TO_VSC_EX).
- 0x88 (apply) wrapped: after it, each of our mappings' first key -> the plugin's static (+ its c47menu.ini line);
  a key whose scan code already matches is kept as it is (Ctrl vs L Ctrl). Mouse buttons are ignored (the plugin's
  keys are keyboard keys). Called on Ok, and when Options is entered (the hub applies its fresh copy); the
  game's start-up apply runs before the plugin hooks (probe: applies 0 after boot), hence the file read below.
- 0x98 (load default) wrapped: only when called from the page's two Load default buttons (flag set in the 0x94 hook)
  our rows get the mod's defaults (NK_ROWS); the config's own set-up call is left alone (a probe showed it put the
  defaults over a custom c47menu.ini).
- Page 0xd8 wrapped: our mappings are taken out before the stock duplicate rule and put back after (newest key
  kept), so the mod's deliberate shared keys (B = laptop / drag, F1 = camera mode / first person, 5 = binoculars /
  slot 5, F12 snapshot / overlay) never unbind a stock action or ours.
- Start: the game reads Hitman.cfg before the plugin hooks, so nk_init takes our actions' keys from the file text
  (mouse_turn.rs cfg_scan). Hitman.cfg wins over c47menu.ini; the ini is the default (no mapping = the ini's key).
- The mod's own panels (Item keys, All mod keys; options.rs put_entry_key) rebinding a key also patch that row's
  SCode in Hitman.cfg (if the mapping exists), so the next start keeps the panel's choice.
- Non-key row "Crouch key: Hold / Toggle" ([Menu] CrouchToggle): a pseudo name without a mapping; the 0xd4 hook
  writes its text, the 0x94 hook flips it on a click (no capture).
- Labels: build_mod.py NK_LOCALE -> locale.zip Laptop/Options/ActionNames (always added; unused without the plugin).

## Results (headless, test install)
- test_native_keys PASS: 23 stock + 28 mod rows, every label + key name right; screenshot
  tools/test-results/native_keys_list.png; Grade strength / CRT rebound F8 -> K the stock way (capture armed, row K),
  Ok -> plugin K, All mod keys page K, ini GradeStrengthKey=75, Hitman.cfg RRGradeStrength SCode 37; Load default WSAD
  -> row F8, Cancel keeps K; Crouch key row -> Toggle (no capture, ini CrouchToggle=1); next start with an ini
  without the key -> K from Hitman.cfg. `--stock` (main's asi) FAILS as expected.
- test_keys_page PASS (also with an RRCameraDistance mapping in Hitman.cfg: the panel's rebind J moved it 34 -> 36).
- test_signatures: 11 new rows, 0 mismatches. lint_plugins clean.

## Open / not done
- Uninstall: Hitman.cfg keeps the RR mappings (the stock game ignores names it has no row for; harmless).
- A player may bind a mod key to a key a stock action uses (no warning; both act, as today with the shared defaults).
- Not tested in a mission: each new key actually firing after a native rebind (the test checks the plugin's static,
  the same static the key handlers read). D3D renderer not checked (the rows are the game's own objects).
- The separate "All mod keys" page (keys_page.rs) still works and stays consistent; it may now be redundant.
- Build note: tools/build_plugins.py fails in a fresh worktree at c47load (plugins/c47load/.cargo/config.toml links
  J:/GameDev/C47-wt/levels/plugins/c47load/c47load.def, a path in another worktree); the four .asi build fine first.

## Arrows / D-pad on the key list (2026-12-19, owner: "Yes, list gets arrows")
- native_keys.rs nk_action (called first in input.rs do_action) takes Up / Down on Options > Mouse & Keyboard
  (OP_SCREEN 3 + the page's vtable + its window shown): one loop of Mouse speed knob, Invert mouse, every row of the
  list (stock + mod), Load default "numpad", Load default "WSAD", Ok, Cancel, then back to the top. The game's pointer
  is put on the target (stock hover look); rows scroll into view by ZScrollArea 0x498(pos, 1) (page +0x4c; pos f32
  +0xe5, visible height f64 +0xd1). Accept (Enter / pad A) is menu.rs' normal click = the stock capture, or the
  Hold / Toggle flip on the Crouch key row. Left / Right move the Mouse speed knob when it is the target, else nothing.
- Pointer spots: text buttons anchor at +8; right-aligned (row labels, Load default numpad, Ok, Cancel) centre =
  pos - half, left-aligned (WSAD) pos + half (row_point). The step starts from the last target while the pointer is
  still where it was put, else from the nearest target (30 units; rows only when in the list's window); none = the
  first / last row.
- While the page waits for a key (+0x47) only Back / Menu go on (Esc = stock: the capture ends, the page stays);
  every other action is left to the game's capture.
- The Item keys panel no longer gets arrows here (still drawn, mouse works). Tab / RB still jumps the pointer onto
  the panel's first row (options.rs op_jump), Enter / A there clicks it; the next Up / Down comes back to the list
  (no target near the pointer = the first / last row).
- Test: test_native_keys step 6 (c47menu_nk_nav export = target | moves << 16, writes the scroll position): Up to
  row 0, Down x13 -> row 13 "Equip binoculars", scroll 68, pointer on the row (tools/test-results/native_keys_arrows.png);
  Enter + L -> row L; Down past row 50 -> 0x3ea, 0x3eb, Ok 999, Cancel 1000; Enter on Cancel closes; the pad:
  D-pad down x3 from row 0 + A arms the capture, Esc ends it (page stays). PASS; test_keys_page, test_menu_keys,
  test_controller_menus PASS; test_signatures +1 row (ZScrollArea 0x498, 2 args) 0 mismatches; lint clean.
- Seen: a test pad tap (held ~0.3 s wall clock on a loaded machine) sometimes passes the 400 ms repeat delay = one
  extra row; the check allows 3..7 rows for 3 taps. A real D-pad held = repeats, as on every other menu.
