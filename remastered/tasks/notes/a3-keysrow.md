# a3-keysrow: J27, remove the "Show mission status (F2)" row (playtest 042)

Status 2026-12-23 (WIP commit before the owner's PC restart):
- Done in code: native_keys.rs hides ShowStatus (stock F2 = the mod's camera mode key) while the camera mode row is
  on, like Binoculars. test_key_presets.py (HIDDEN / LEFTOVERS) and test_native_keys.py (STOCK_ROWS = 19) updated.
- build_plugins OK; lint_plugins clean; lint_tests: only main's 2 findings (test_saves_main_menu_load_*).
- NOT yet run in a game: test_native_keys.py, test_key_presets.py (first try had no test install; the second was
  stopped by a low-memory reap). Next: run both, then a red run (main's c47menu.asi or NativeKeys=0), then report.
- tools/scratch/probe_jade_crash.py here is an untracked copy for J22 (the a3-lod one is committed); not part of J27.

## Handover 2026-12-23 evening (proven, main 40e2d8a0 merged in; replaces the status above)

- `mutate.py test_native_keys`: baseline PASS; NativeKeys=0 and STOCK_ROWS=20 (the old row count) red by verdict.
- `mutate.py test_key_presets`: first run FAILED "fresh install = WASD (recommended)": the preset cleared ShowStatus but
  the shipped Hitman.cfg still had it on F2. Fixed in 6994f557 (mod/setup/Hitman.cfg + the installer's RECOMMENDED_KEYS).
  Rerun: baseline PASS, KeyPresets=0 red by verdict.
- `installer/test_install_cli.py --keys-only`: PASS, red with C47RR_DEFAULT_KEYS=0. The packaged installer was not run.
- test_key_presets needs the golden key_presets/buttons (git-ignored): copied here from main's checkout.
- Logs: a3-scratch/p_keys_native.txt, p_keys_presets.txt (the failure), p_keys_presets2.txt.
