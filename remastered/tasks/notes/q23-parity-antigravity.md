# J6 — Q23: Does the `TEST` install match what the owner plays?

## 1. What I read
- `tools/installer/c47rr_install.py:115-160, 280-500` (`sound_channels`, `eax_reverb`, `crouch_step`, `walk_step`, `takedown_step`, `install`)
- `tools/build_mod.py:1850-1915` (`DeathJingle`, `LoadScreen`, `TEST` install assembly)
- `tools/installer/test_install_cli.py:37-90` (`own_clips_level` special case from `d21a6d7`)
- `comms/data/ship3_041.txt:61-66` (playtest 041 install summary)

## 2. Every difference between `build/Hitman Codename 47 TEST` and an owner install

| # | Area | Owner install / Playtest | `TEST` install (`build_mod.py`) | Impact on testing |
|---:|---|---|---|---|
| 1 | **C47's own animation clips** (`RR_Mir_UB_Reload_Gun`, `RR_Mir_Ub_Reload_Gun02`, `RR_SideStep_Left/Right`, `RR_Walk_Right_Shift`) | Always added by `crouch_step` (`anm_crouch_port.port(..., None)`) even without Contracts. | **Missing** from `build/release` and `TEST`. | Headless tests never see `RR_Walk_Right_Shift` or mirrored dual reloads unless they port a level themselves; required `own_clips_level()` workaround in `test_install_cli.py`. |
| 2 | **Contracts animation ports** (`crouch_step`, `takedown_step`, `walk_step`) | Added to all 13 mission levels when Contracts is installed (true on the owner's PC). | **Missing** (stock `.ANM`s). | Crouch/takedown/walk tests must port private level copies; general smoke/playthrough tests run without Contracts clips. |
| 3 | **`eax_reverb` (DSOAL + `c47load.dll`)** | `c47rr_install.py:479` replaces `dsound.dll` with `c47load.dll` and adds `dsoal.dll`, `dsoal-aldrv.dll`, `alsoft.ini`. | Not run by `build_mod.py` (`TEST` keeps `mod/setup`'s `dsound.dll`). | Tests don't exercise `c47load.dll` + DSOAL unless `test_real_loader` / `test_eax_variants` swaps them explicitly. |
| 4 | **`Hitman.ini` graphics & resolution** | `max_graphics` + `first_launch_resolution` (OpenGL, max detail, desktop resolution, fullscreen/borderless). | Overwritten by `mod/test-setup/Hitman.ini` (windowed 640×480). | Intentional for headless tests, but means fullscreen/high-res defaults are only covered by dedicated graphics tests. |
| 5 | **Owner-only audio (`Sounds/DeathJingle.wav`, `Sounds/LoadScreen.wav`)** | Not bundled in the Nexus `.exe` (excluded in `test_install_cli.py:70`). | Copied into `build/release` and `TEST` when present on this PC (`build_mod.py:1858,1878`). | Minor: `TEST` has these files while a clean Nexus install without local audio does not. |
| 6 | **Playtest preset (`playtest023`) & carried-over `Hitman.cfg` / `Hitman.sav`** | Playtests overlay `playtest023` (`throw_any`, `knives`, `disarm`, `suspicion`, `LiveTimer`, `SlowMo`, `Armory`) and carry over `Hitman.cfg`/`Hitman.sav` from the prior playtest. | Uses `mod/features.ini` defaults (`c47menu.ini` has playtest-only features OFF unless a test edits it). | Real source of Q24/Q25/Q29; features enabled in `playtest023` aren't exercised together in default smoke runs. |

## 3. Recommended fix (for Q23)

**Run C47's own-clips port (`anm_crouch_port.port(..., None)`) inside `build_mod.py`** when building each mission level (100% C47's own data — zero Contracts IP), and make `c47rr_install.py::crouch_step` skip levels when `src is None` (only run `anm_crouch_port` when Contracts *is* found, with `anm_crouch_port` skipping any already-present `RR_*` own clips so they aren't duplicated).

- **Cost:** ~10–15 s added once to `build_mod.py` (13 mission `.zip`s).
- **Payoff:**
  1. `build/release`, `TEST`, and a no-Contracts player install become **byte-for-byte identical** on all 13 mission levels.
  2. `test_install_cli.py`'s `own_clips_level()` special case (`d21a6d7`) can be removed cleanly (plus its leftover `build/tmp_install_expected` folder).
  3. Every headless test in `TEST` automatically runs with `RR_Walk_Right_Shift`, `RR_SideStep_Left/Right`, and the mirrored dual-pistol reloads.
- **Risks:** Low. `anm_crouch_port.port(..., None)` already passes all checks on all 13 levels in `test_install_cli.py`. The only care point is ensuring `anm_crouch_port` is idempotent for the 5 own clips when `crouch_step` later runs *with* Contracts on top of a level that already has them.

## 4. Experiment to confirm
1. Add the `anm_crouch_port.port(..., None)` step to `build_mod.py` and verify idempotency when `crouch_step` runs with Contracts on a built `C1_1.zip` (no duplicate clip names, `anm_crouch_port` check table passes).
2. Remove `own_clips_level()` from `tools/installer/test_install_cli.py` and run `python tools/installer/test_install_cli.py` — confirm **0 differs** across all 54 release files (`PASS`).
3. Run `test_strafe_pose` and `test_dual_reload` directly against `TEST` without per-test porting.
