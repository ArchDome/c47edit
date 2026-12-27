# keybinds - Q54: the native key list without old controls, presets "WASD (recommended)" + "IOI original" (2026-12-22)

Owner: "lets make sure the new native keybinds page gets rid of old controls. Such as binoculars being bound to 5
currently. Lets also make it so the two binds presets say WASD (recommended) - which will be my current keybinds! And
then IOI original will replace numpad." Branch `keybinds`. Code: `plugins/c47menu/src/native_keys.rs` (header block
"the two presets + old controls"), switch `[Menu] KeyPresets=1` (0 = stock rows + buttons as before; lib.rs passes it
to nk_init). Labels: build_mod.py `NK_PRESET_LABELS` (locale LoadDefault1 / 2). Test: `tools/tests/test_key_presets.py`.

## The 23 stock actions, one by one (what the mod does with each)
| action | owner's key (last mapping) | verdict |
|---|---|---|
| Binoculars | 5 (and numpad *) | **removed** (row hidden, no key in WASD (recommended)): the mod's Binoculars = quick slot 8 (9), items.rs picks the item itself; 5 only ever hid behind slot 5 |
| ToggleMouseControl | F1 (and numpad /) | **removed** (row hidden, no key in WASD (recommended)) while KeepMouseControl=1 (default): camera.rs holds mouse control on, and F1 is first person |
| ShowLaptop | B (and F1) | **row hidden, mapping kept**: the mod's Laptop inventory key (I) posts ShowLaptop's scan code (camera.rs, pad_game.rs SCAN[LAPTOP]); B = drag body, F1 = first person both eat the stock keys |
| TurnLeft / TurnRight | 1 / 2 (and numpad 4 / 6) | **kept, text merged**: Mouse 4 / 5 post their scan codes (mouse_turn.rs, cinematic A / D). While a mod row covers their key (slots 1 / 2) the row says "Mouse 4" / "Mouse 5"; IOI original shows A / D |
| ShowStatus | F2 (numpad set only) | kept - not replaced by the mod, but F2 = Camera mode eats it (open question below) |
| EmptyHands (Holster), ToggleWeaponMode (fire mode), DoAction (hold-E menu), LeanOut L/R, DropItemInHand (hold G throw), ShowMap (map -> laptop map page), Sneak, Run, Walk x4, FireWeapon, ReloadWeapon, SelectNext2 / Prev2 | | kept: the mod reads their keys from Hitman.cfg and builds on them |

Hidden rows stay in the config (the stock apply 0x0ff62eb0 walks the fixed table 0x0ff93068, not our list) and are taken
out of the page's "same keys -> unbind" rule (nk_dedup), so binding a shown row to B never breaks the laptop carrier.

## Presets
- **WASD (recommended)** (button 1, 0x3ea, 0x98(0)): the owner's playtest 041 Hitman.cfg = the stock numpad set
  (0x98(0)) + a second mapping per action (`WASD` table; only the last mapping acts) + the mod rows' defaults (NK_ROWS
  = the owner's RR keys, checked line by line). Differences from the owner's file: Binoculars and ToggleMouseControl
  = none (511) instead of 5 / numpad * and F1 / numpad /. `mod/setup/Hitman.cfg` has the same stock part (its
  Binoculars / ToggleMouseControl lines -> one 511 mapping each).
- **IOI original** (button 2, 0x3eb, 0x98(1)): the game's own WSAD table (EngineData 0x0ff930c8, third column;
  identical to the GOG Hitman.cfg): W Run, S WalkForward, X back, Z / C side step, A / D turn, Q / E lean, 1 reload,
  2 binoculars, 3 mouse control, 4 sneak, Tab fire mode, G / T next / previous item, F drop, Space use, M map, F1
  laptop, F2 status, R holster. Mod rows whose default is one of those keys are cleared (511) so the original keys do
  what they did: First person (F1), Camera mode (F2), Take clothes (T), Bullet time (F), Dual weapons (Tab), Slots 1-4.
  The other mod rows keep their defaults. WASD (recommended) gives the cleared ones back.
- A mapping of 511 on a mod row now means "no key" (take_sc; before it was ignored and the old key stayed), and such a
  row stays listed after a restart (nk_init: a 511 in Hitman.cfg keeps the row).

## New installs
- The test install starts from mod/setup/Hitman.cfg = WASD (recommended) (test: Ok at once writes the owner's lines).
- **The real installer does not write Hitman.cfg's keys** (c47rr_install.py only raises NumBuffers): a player's new
  install keeps their own Hitman.cfg - for an untouched GOG install that is IOI original. Making WASD (recommended)
  the default there needs an installer change (not this branch's files): e.g. if the player's <Controls> equal the
  GOG shipped set exactly, write the recommended set (backed up like NumBuffers). Open for the coordinator.

## Open
- ShowStatus (F2) is shadowed by Camera mode (F2) in the owner's binds; the row stays (the mod does not replace it).
- The owner's file lists the numpad set first (dead mappings: only the last per action acts); kept, to match exactly.

## Results (2026-12-22, worktree keybinds, PC)
- test_key_presets PASS (run_all, pc): 20 stock rows, none of Binoculars / ToggleMouseControl / ShowLaptop; Turn left /
  right = "Mouse 4" / "Mouse 5"; buttons read "WASD (recommended)" / "IOI original" (golden key_presets/buttons blessed
  in this worktree and looked at: both labels fit the button band); fresh install = owner's acting keys (stock from
  the file, mod keys from the plugin); IOI original = the shipped 23 exactly, rows W / S / A / D, 9 mod rows cleared
  (511), plugin keys 0; WASD (recommended) again = owner's keys, slots back.
- mutate.py key_presets (--no-baseline, baseline = the run_all PASS): KeyPresets=0 -> red (verdict).
- test_native_keys PASS, test_keys_page PASS, test_signatures PASS (run_all). test_native_keys_clear PASS run alone
  (python -u, 2 games); in run_all it TIMED OUT twice: its second game queued 846-1085 s for a slot while other
  sessions' games ran - the queue counts against the test's time budget (not this change; a harness point).
- lint_plugins clean, lint_tests clean.
- Note on "exactly": the page's own duplicate rule (0xd8, after Load default) keeps only the newest mapping per
  action, so WASD (recommended) writes one mapping per action (the acting one); the owner's file's dead numpad
  duplicates are not recreated. The test compares the acting (last) key per action.
