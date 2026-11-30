# C47: Hitman Codename 47 "Remastered and Restored"

## Folder map
| Folder | What's in it |
|---|---|
| `Hitman Codename 47 GOG FRESH/` | Clean GOG install (no Steam DRM). **Never modified**: the base every build starts from. |
| `mod/handmade/` | Your hand-made game files (c47edit work: HiRes weapons, level edits, Silverballer models, locale text). Edit/replace files here. |
| `mod/setup/` | Your preferred setup, from "c47 best set up": widescreen fix (`dsound.dll`, `scripts/`), `Steam.dll`, `Hitman.ini`, `Hitman.cfg` (keys). |
| `mod/test-setup/` | Test install only: windowed `Hitman.ini` (needed for automated testing) and your save/profile. |
| `mod/assets/` | Art the build script uses (Silverballer HUD icons). |
| `build/release/` | Output: only the mod's files + `BUILD_LOG.txt` (what you'd upload to Nexus). |
| `build/Hitman Codename 47 TEST/` | Output: fresh GOG + setup + mod, ready to play/test. Rebuilt by the build script. |
| `tools/` | Build, test and editing tools. See `tools/README.md`. |
| `tasks/` | `FIXES.md` (current backlog), `weapon_stats.md`, Planner exports (`Levels.xlsx`, `CONTRACTS.xlsx`). |
| `source-art/` | HiRes weapon work, Blood Money assets, crosshairs, main menu art, meshes, models, textures. |
| `editors/` | c47edit builds + source, HitmanAudioTool. |
| `ideas/` | Level ideas. |
| `playtests/` | Hand playtesting, one numbered + dated folder per build (`NNN YYYY-MM-DD title`): fresh GOG + your setup + the packaged installer. `playtests/README.md` = the history; each folder's `PLAYTEST NOTES.txt` = what's new + what to check; `Play latest playtest.lnk` starts the newest. Your save/key bindings carry over to each new one (`tools/make_playtest.py new "<title>"`). |
| `backups/` | Local snapshots of `mod/` (`tools/backup_local.py`); code and docs are backed up to the GitHub fork. |
| `archive/` | Old dev install (with today's backups), "crazy stuff" install, other mods, old Remastered folder. Review, then delete what you don't need. |

## Workflow
1. Change something: edit a file in `mod/handmade/` (e.g. a level in c47edit) or a scripted patch in `tools/build_mod.py`.
2. `python tools/build_mod.py`: rebuilds `build/release` and the TEST install from the fresh GOG files.
3. `tools/play C1_3`: boots straight into a level in ~20 s. `python tools/c47test.py all`: smoke-tests every level.
