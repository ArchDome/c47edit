# q54b-installer-keys - new installs start on "WASD (recommended)" (2026-12-22)

Owner's decision (via the coordinator): WASD (recommended) is the default on new installs too. Follows Q54
(branch keybinds, notes tasks/notes/keybinds.md: the key list's presets).

## What the installer does now (tools/installer/c47rr_install.py `default_keys`)
- Install (after sound_channels): if Hitman.cfg's stock key lines (every <Mapping> except the mod's RR... ones) are
  exactly the game's shipped set (`STOCK_KEYS` = EngineData's WSAD default table = the GOG Hitman.cfg: never changed),
  the span of key lines is saved verbatim to `Hitman.cfg.Controls_before_RemasteredRestored` and replaced by
  `RECOMMENDED_KEYS` (= mod/setup/Hitman.cfg's key lines, checked by the test) + the file's RR lines, if any. The rest
  of the file (Mouse, Sound, NumBuffers) is untouched; the file's own line endings are kept.
- Anything else is left alone: keys the player changed, a second install / update (the note is there), a file that
  already has the recommended keys, no Hitman.cfg at all.
- Uninstall (after the NumBuffers undo): if the keys acting now (last mapping per stock action) are still the
  recommended ones, the saved lines go back byte for byte; if the player changed keys since, theirs stay. The note is
  removed either way.
- The GUI installer (c47rr_gui.py) runs the same `install()` in a worker thread: same path.
- env `C47RR_DEFAULT_KEYS=0` skips the step (the tests' sabotage).

## Tests
- `python installer/test_install_cli.py --keys-only` (~1 s, no exe): RECOMMENDED_KEYS = mod/setup/Hitman.cfg,
  STOCK_KEYS = GOG Hitman.cfg; stock -> recommended + verbatim backup; second install no change; uninstall = stock
  byte for byte; customised (Run on L Shift) untouched; keys changed after the install kept by uninstall; RR lines kept.
  `C47RR_DEFAULT_KEYS=0` -> 3 cases FAIL, exit 1.
- Full `python installer/test_install_cli.py` (packaged exe on a fresh GOG copy): also checks the installed
  Hitman.cfg has the recommended keys + the note; the uninstall = fresh check covers the byte-exact restore.

## Open
- Steam ships no Hitman.cfg (the game writes one at first start, from its own default): nothing to rewrite there, so a
  fresh Steam install starts on the game's default until the player picks WASD (recommended) in Options.
- test_install_cli is outside tools/tests, so lint_tests / mutate.py do not see it (sabotage by the env switch).
- In a fresh worktree, package_nexus rebuilds the settings window (Setup.exe) after build_mod copied the old one into
  build/release -> "differs Setup.exe"; build_mod + package_nexus again fixes it (not this change).

## Results (2026-12-23)
- `test_install_cli.py --keys-only` PASS (7 cases); with `C47RR_DEFAULT_KEYS=0` exit 1 (3 cases red).
- Full `test_install_cli.py` PASS: installed = release (54 files) with the recommended keys + note, uninstall = fresh
  (Hitman.cfg byte for byte). lint_tests: 420 tests, 0 unexplained findings.
