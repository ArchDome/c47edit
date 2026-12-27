# C47 tools (made with Claude, 2026-11-28)

All Python 3 (needs numpy, Pillow; `render_icon.py` also trimesh). Run from this folder.

## Build (start here)
`python build_mod.py`: builds the mod from the clean GOG install (`../Hitman Codename 47 GOG FRESH`, never
modified) + `../mod/handmade` + scripted patches -> `../build/release` and `../build/Hitman Codename 47 TEST`.
All test tools below run against the TEST install (override with env var `C47_GAME`).

## Switches and release
- `../mod/features.ini`: on/off for every scripted feature; `build_mod.py --features other.ini` builds a variant.
- `python package_nexus.py`: Nexus package in `../build/nexus/` (installer exe + features.ini + loose level data,
  no nested zips). Installer source: `installer/c47rr_install.py` (reuses build_mod.py on the user's own files).
- `python build_launcher.py`: the settings window (`launcher/c47_settings.py`) -> `../mod/assets/launcher/C47Settings.exe`;
  build_mod ships it as the game's `Setup.exe` (switch settings_launcher). package_nexus runs it. Test: `tests/test_settings_launcher.py`.
- `c47_fence.py`: applies the broken-fence shortcut to any C4_3. `c47_transplant.py`: copies meshes + textures
  between levels. `c47spk.Level.append_object()`: adds a new object safely (raises the TORP object count).

Installer: `installer/c47rr_install.py` (+ `installer/c47rr_gui.py`, the checkbox window shown when the exe is
double-clicked). `installer/test_gui.py GAME_DIR [--uninstall-after]` drives the real installer window against a game
copy; `installer/test_exe_window.py` checks the packaged exe opens its window. Keep test copies of the game in
`tools/_tmp_install` (delete afterwards).

## Backups
`python backup_to_fork.py "message"` mirrors our code and docs (never game files) to the c47edit fork
https://github.com/ArchDome/c47edit, branch `remastered-restored`, folder `remastered/` (local clone
`J:/GameDev/c47edit-archdome`). Run after every milestone.

## Ship loop
`python ship.py "message"`: build_mod -> every automated test (`tests/run_all.py --compile --smoke`) -> Nexus
package -> the packaged installer on a fresh GOG copy (`installer/test_install_cli.py`: installed = release,
uninstall = fresh) -> `backup_local.py` (zip snapshot of `../mod` into `../backups`, newest 10 kept, skipped when
unchanged; game data never goes to GitHub) -> backup to ArchDome/c47edit, stopping at the first failure (~3 min in
all). `--no-package`, `--no-install-check`, `--no-backup` for quicker iterations.
Shortcuts (2026-12-02, `--full` turns both off): tests whose inputs are unchanged since they passed are skipped
(`tests/testdeps.py`, listed in the output), and a re-run on the same git tree resumes at the step that failed
(`test-results/ship_state.json`). A 15 s `re/sanity.py` step after the build fails a plugin that faults every frame.
Live progress for a dashboard: `test-results/status.json` (`shipstatus.py`). Details: `tasks/notes/ship-speed.md`.
Since 2026-12-03: a tree changed only in notes / tests / playtest presets keeps the build steps; the test step runs in
the background beside package + install-check (`--serial`: one after the other).
`python nightly_run.py YYYYMMDD` (the nightly QA routine, `tasks/routines/c47-nightly-qa.md`): holds `test-results/ship.lock`
like a ship (other sessions' game tests wait), waits at most 15 min for running games (never ends one), builds, runs
`tests/run_all.py` into `test-results/nightly_YYYYMMDD.txt`, releases the lock. Exit 2 = skipped, 3 = build failed.

## Playtest copy
`python make_playtest.py new "<title>" [--check]`: fresh GOG copy + `../mod/setup` (widescreen fix, your ini/cfg) +
the packaged installer (+ crouch from your own Contracts) -> `../playtests/NNN YYYY-MM-DD <title>/`, i.e. what a player
gets. Carries over the previous playtest's save, key bindings and checkpoint; writes `PLAYTEST NOTES.txt` (what's new +
what to check + changes since the last playtest) and the index `../playtests/README.md`; `../Play latest playtest.lnk`
starts the newest. Old playtests stay as history.
`--check` boots every level from it headless. Nothing automated touches this folder otherwise.
`python make_playtest.py quick "<title>" [--preset <name>]`: the same without a full ship when the build inputs are
unchanged since the last green ship (its package + a 15 s sanity check; else `ship.py --no-backup` with only the
changed tests first, `--known-fail a,b` ones not run, no test started after 900 s; not run = NOT FULLY GREEN in the
notes). Presets (`presets/playtest/*.ini`: suspicion[.forgiving|.harder|.stock], controller, graphics,
saves) flip feature switches + plugin keys; every playtest has `playtest-preset.txt` + `Apply preset.bat` to switch
on the same build (`playtest_preset.py`). Details: `tasks/notes/quick-playtest.md`.
`playtest_companion/Playtest Companion.bat`: a window for the owner during a playtest - live event log from the newest
playtest's `Feedback/` (read-only) + local-Whisper voice notes saved to `Feedback/voice_notes_<date>.md`. See its README.

## Fast testing
**Headless (preferred):** `re/headless.py` runs the game off-screen, no focus or mouse grabbing, several at once,
up to 16x speed, with console, input, script-log capture and screenshots. See `re/HEADLESS.md`.
`python re/smoke.py all --secs 60 --speed 8 --cmd "god 1"` (all levels in ~30 s),
`python re/compile_check.py all --errors` (~16 s), `python tests/test_tzun_warnings.py --speed 16` (~2 s).
`python tests/run_all.py --compile --smoke` runs every automated test (30 on 2026-11-29; the RUN_ALONE ones after the
parallel batch, ~2.5 min). When the owner's laptop answers ssh (`c47laptop`), run_all syncs this checkout's changed
files to it and runs the non-RUN_ALONE tests on both machines, 4 game slots each (`remote.py`; `C47_REMOTE=0` = this PC
only; details in `re/HEADLESS.md`, "Second machine"). On the laptop, `C:\GameDev\C47-slots\viewer\Laptop tests.bat`
opens a window that shows what's running there and when it's safe to close the lid (with a Pause button). `Game(level, lock=True)`
= lockstep: frame-exact, repeatable runs (`step()` / `advance()`); `g.hero_pos()` / `g.hero_yaw()` read 47 directly.
Longer checks: `python re/soak.py 120 [--wide]` (every level, random play with all plugins, optionally with the
widescreen fix), `python re/menu_smoke.py --shipped` (real menu -> laptop -> mission with the plugins),
`tests/test_real_loader.py` (plugins through the real ASI loader). Pitfalls (no Msg_Sound without Sound.dll, a
plugin_call between key presses loses the next press, load c47menu last): `re/HEADLESS.md`.
Nexus media: `python nexus_shots.py [lure clip_lure clip_fps ...]` -> `../build/nexus/screenshots`.

| Command | What it does |
|---|---|
| `play C1_3` | Boots straight into a level (no intro/menus/laptop), window at top-left of the left monitor, game stays open. `play C1_HongKong\C1_1_Laptop.zip` opens a shop directly. |
| `python c47test.py C1_2 C4_3 --weapons 3` | Smoke test: boot, run ~25 s, report OK / CRASH / HANG / ERROR-DIALOG, screenshots + weapon-HUD strip in `test-results/`. `all` tests every level (~7 min). |
| `python c47menu.py NAME` | Boot normally to the main menu and screenshot it (for menu/UI fixes). |
| `python test_tzun_copy.py [--suit NAME]` | C1_4 test copy: 47 in Tzun's HQ patrol, other HQ guards sent away. `--suit RedDragon_Test` makes Tzun's checks see a disguise. Restore `C1_4.zip` from `build/release` after. |
| `python test_dinner_copy.py [--suit NAME] [--clear 2500]` | C1_4 test copy: Lee Hong + Tzun go to dinner 3 s after load, 47 2.5 m from Lee's chair, nearby guards sent away (`--clear 0` keeps them). |
| `python test_disguise_copy.py` | C1_4 test copy for a real disguise: the Red Dragon guard at the top of the HQ stairs drops dead 3 s after load; take his clothes (E, facing his torso; the AK pickup takes priority when it's nearer), walk down two flights into Tzun's patrol. Launch with `--cmd "invisible 1"`, then type `god 1` / `invisible 0`. |
| `python re/place_near_post.py LEVEL CHARACTER [--dist 180 --dx 0 --dz -1]` | Any level: 47 next to a character's guard post (`--list` shows posts). |
| `python re/compile_check.py LEVEL... [--errors]` | Boots each built level and checks every AI script compiled at load (a failed one = NPC without AI); `--errors` prints compiler errors. |
| `python re/place_near_guard.py GUARD NOGOBOX` | C1_4 test copy with 47 next to a guard post (trespass/escort tests). |

Known quirk: if 47 dies in a game started by `play`/`c47test` (DefaultScene boot), the game shows "ERROR: Game
Release only supports packed scenes" after the death camera. Test-launcher only: started from the menu, death goes to
the laptop's Mission Status: FAILED and the restart reloads the level fine (checked 2026-11-29). Use `god 1` in direct boots.

How it works: `Hitman.ini` gets `DefaultScene <level zip>` just for the launch (removed again a few seconds
later), and `Hitman.ini` has `Window` so the game runs windowed (needed for screenshots; original ini saved as
`Hitman.ini.bak`). `game-driver/drive.py` sends mouse/keys (the game reads raw relative mouse movement).

Keyboard in menus (already built in): **Enter** = default button / next page (main menu -> profile ->
level list -> laptop pages -> mission), **Esc** = skip intro/cutscene, back a page on the laptop.
Only picking a level in the list needs the mouse.

## Level files
- `handmade_diff.py [LEVEL...]` -> `../tasks/handmade_diff.md`: what the hand-made c47edit levels change vs fresh
  (added/removed/moved objects, HiRes item vs level-geometry meshes, changed properties).
- `c47_unrepeat.py IN.zip OUT.zip`: expand a fresh level's PackRepeat.PAL/.DXT (index into the global Repeat.*
  packs) into full Pack.PAL/.DXT like c47edit does, so meshes and textures can be grafted onto fresh levels.
| Tool | What it does |
|---|---|
| `c47_pics.py LEVEL.zip OUTDIR` | Export picture objects (HUD icons, menu screens) to PNG. |
| `c47_icon_patch.py LEVEL.zip NAME NEW.png OUT.zip` | Replace a 256-colour picture in place (same byte size, nothing else moves). |
| `c47_menu_logo.py Intro.zip.bak OUT.zip --cam-z -360` | Pull the main-menu swirl camera back so it stops covering the menu labels. |
| `blender_render_weapon.py` | Headless Blender (`J:\GameDev\Blender`): render a weapon .glb side-on, muzzle right. |
| `render_icon.py RENDER.png OUT.png` | Turn a render into a green HUD icon on the stock panel. |

## Editing any property (new)
| Tool | What it does |
|---|---|
| `c47spk.py` | Library: load a level, list objects (`lv.objects`, `lv.find(name, cls)`), read/write properties by name (`o.get/set`), save. Rebuilds the scene byte-identically when nothing changes. |
| `c47lvl.py` | Level editor operations on top of c47spk: position / rotation (`get_pos/set_pos`, `get_rot/set_rot`, `euler_to_rows`), `duplicate`, `delete` (refuses while referenced), `import_subtree` from another level (meshes, textures, lightmaps, texture animations, sounds / messages by name), `save(lv, out, base=)` = writes only if the gate passes. |
| `c47lvl_check.py` | The save gate, also a CLI: `python tools/c47lvl_check.py LEVEL.zip [--base FRESH.zip]` - face count, tree counts, refs, Pack.LGT lightmaps, mesh ranges, textures, sounds; with --base, refs still hit the same objects and no lightmap went missing. |
| `c47ed.py` | Level editor journal + CLI: a level = a clean base level + `mod/levels/<name>.json` (ops: move, rotate, duplicate, delete, import, set). `new / list / add / undo / ops / build / boot / bisect [--boot]`; run with no arguments for the full usage. Builds go through the gate. |
| `c47ed_server.py` | Level editor in the browser: `python tools/c47ed_server.py <journal>` then open http://127.0.0.1:8747/ (local only). 3D view (free camera / top-down), object tree + search, properties; edits go into the journal (page: `tools/c47ed_web/`). |
| `c47pf.py` | Read a level's pathfinder data (rooms, walkable cells; format from c47edit): `python tools/c47pf.py LEVEL.zip [x z ...]` lists rooms and which contain each point. |
| `levelmap.py` | Top-down level map PNG: ground, walls, bushes, water, pathfinder cells, patrol routes, guards' view cones, named zones (`levelmap_zones/<LEVEL>.json`); `--live N [--gif]` adds a headless run's positions and trails. `python tools/levelmap.py C4_1` -> `test-results/levelmap/`. See tasks/notes/levelmap.md. |
| `rr_street_civilians.py` | C1_4 street civilians (WIP, feature street_civilians): writes the journal mod/levels/c1_4_street_civilians.json (`--write`); build_mod applies it. |
| `python c47_set.py LEVEL.zip --show GunHardBaller` | Show an object's properties. |
| `python c47_set.py IN.zip OUT.zip GunHardBaller ProjectilesPerMagazine=9 DamageMul=1.6` | Change properties (verified after saving). |
| `python c47_fix_item_crosshair.py IN.zip OUT.zip` | Point items at the small-crosshair mod picture. |

## Backups made (from before the reorganisation; now in `../archive/Hitman Codename 47 (old dev install)`)
- `Hitman Codename 47/C0_Training/C0_1.zip.before-silverballer-icon`, same for `C1_1`, `C1_2`, `C1_3`
- `<level>.zip.before-silverballer-stats` (C1_2, C1_3), `<level>.zip.before-crosshair-fix` (12 levels)
- `Hitman Codename 47/Intro.zip.bak`, `Setup/locale.zip.bak`, `Hitman.ini.bak`, `Launch Hitman Codename 47.lnk.bak`
- `.clean/` is the untouched original game.
