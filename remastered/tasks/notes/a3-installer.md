# a3-installer: the installer, settings window and packaging as a player meets them (2026-12-24)

Read: tools/installer/c47rr_install.py, c47rr_gui.py, tools/launcher/c47_settings.py, tools/package_nexus.py,
tools/build_launcher.py, and the tests next to them. Everything below was found by reading and then shown with a
static test (no game run): `python tools/installer/test_install_cases.py` (fake game folder + fake build, ~20 s;
every case fails on the installer from before its fix). Certainty: "shown" = a test demonstrates it,
"by reading" = not run.

## Fixed (branch a3-installer)

| Commit | What the player saw | Where it was | Certainty |
|---|---|---|---|
| 56bac8ad | An install cut off while it copied an original into the backup (window closed, power cut, disk full) left a half file there; every later run took it for the original and uninstall put the broken file back. A cut-off run also left its `_c47rr_work_*` folder (hundreds of MB) forever. A game copied from CD (read-only files): "Permission denied", install stopped half way. | `install()` backup loop and copy loops used `shutil.copy2` straight onto the target | shown (cut_backup, leftovers, readonly) |
| 83b8c13c | A file the release overwrites that is not on the installer's hand-kept backup list was recorded as "added": uninstall DELETED the player's original, and an update that stopped shipping it deleted it too. An install cut off half way, then Uninstall: the mod's plugins stayed (the added list was written only at the very end). | `install()`: backup only for `rels`; `ADDED_NAME` written after the copy | shown (original, update, cut_install). No file of today's release hits the first part on the clean GOG copy (checked: 53 shipped files, none off the list with an original) - it guards the next omission and other mods' files |
| 9f0f37ee | Game running: install went ahead and failed half way on a locked file. Program Files without admin: a raw PermissionError traceback ending "your original files are in the backup folder" (there was none). Exe run straight out of the .zip: traceback after the backup folder was made; in the window NOTHING (console already hidden). `installer --uninstall "<folder>"` ignored the folder and used the copy it found itself (on this PC the Steam copy!); a wrong folder was quietly replaced the same way. Closing the window mid-install stopped it half way. | `find_game` looked at argv[1] only; no checks before `os.makedirs(backup)`; GUI `run()` / no WM_DELETE_WINDOW | shown (running, no_write via icacls deny, args, extracted, gui) |
| af0dbfdf | Every install (an update, or just re-running after ticking a switch) rewrote scripts\c47menu.ini, c47gfx.ini, c47hud.ini, c47turn.ini: keys set in Options (drag, take clothes, fast forward, quick items, camera), subtitles, centre dot, crouch toggle, HUD size, the settings window's boxes all went back to default. Now the shipped text is recorded in `_RemasteredRestored_inis\` and the next install carries every value the player (or a plugin at run time) changed into the new file; untouched keys take the new defaults. | install copy loop; plugins write these files at run time (options.rs write_ini, c47gfx write_ini_now, c47hud) | shown (settings); merge checked on the real release inis (608 keys of c47menu.ini) |
| e31e3ee4 | The windowed Setup.exe created C47Settings.log in the game folder on every start (left after uninstall). In Program Files without admin, Save did nothing visible and Play did not start the game. | `c47_settings.main` stdout redirect; `window()` save/play | log: shown (launcher_log); Save/Play message: by reading (window code) |
| 5432653b | (tests) window close guard + no-data message box; a game folder "Spiele/Hitman Österreich Хитман" installs, updates, uninstalls | - | shown (gui, unicode_path; the latter passed before too: a guard) |
| 41848a1a | Backup folder deleted (to save space) while the mod is installed, then install: the MOD's files were backed up as "originals", the mod was built on top of itself, uninstall "restored" modded levels. Now a plain refusal (verify / repair first). | `install()` first_install | shown (backup_gone) |
| a78f65bb | Too little disk space: "No space left on device" half way. Now refused up front with the numbers (about 1 GB needed the first time). | new `check_space` | shown (disk_full, disk_usage faked) |
| 97fb9db3 | Antivirus quarantining a DLL / .asi in the extracted download (unsigned files) or a cut-off extraction: the build logged "missing" and the game started with features silently gone. One deleted right after the copy: "Installed" anyway. Now package_nexus writes data\MANIFEST.txt and the installer names missing / damaged files before it starts, and checks its files are still there at the end. | `check_package`, end of `install()`, package_nexus `write_manifest` | shown (antivirus); the manifest in a real package: see the release check below |
| 38c29d7c | Uninstall on a copy the mod was never installed in made a ~100 MB backup folder, and the later real install then skipped its first-install step (resolution). | `install(uninstall=True)` | shown (never) |

Release check (AGENTS.md), on the code of 38c29d7c: `build_mod.py --no-test-install`, `package_nexus.py` (data\MANIFEST.txt
written, 589 MB), `installer/test_install_cli.py`: installed = release (54 files), uninstall = fresh: PASS. (A first
run had "differs Setup.exe" only: this branch changes c47_settings.py, so package_nexus rebuilt C47Settings.exe after
build/release had been made with the old one - the mismatch build_launcher.py's docstring describes; rebuilding the
release first fixed it. When this branch is merged, the release and the package must be rebuilt in that order.)
The frozen exe run alone (no data folder): prints the "extract first" message, exit code 1, nothing changed.
Also run: tools/tests/test_eax_install.py PASS, tools/tests/test_takedown_install.py PASS (both static).
Not run (they start the game): tools/tests/test_settings_launcher.py, test_first_launch.py.

## Open (not changed; how a player would hit it)

- **Uninstall deletes the mod's progress**: `c47rr_install.py` uninstall removes `c47_checkpoint.bin` (F5 checkpoint)
  and `scripts\c47campaign.ini`. A player who uninstalls to update (many do) loses them. A plain reinstall / update
  keeps them (they are not shipped). Owner's call: keep them on uninstall, or move them aside.
- **First update from a version without `_RemasteredRestored_inis`** (every release so far): the ini values are still
  reset that one time (no record to tell the player's values from old defaults). From then on they are kept.
- **Game not found automatically** when Steam is installed outside Program Files (D:\Steam) or GOG Galaxy uses
  another library folder: `steam_libs()` only looks at the two Program Files Steam folders and no registry key
  (HKCU\Software\Valve\Steam SteamPath, HKLM\SOFTWARE\WOW6432Node\GOG.com\Games\1207658996 path). The window's game
  field stays empty (Browse works), the console asks. No static test without writing the real registry.
- **Installer window, download folder not writable** (e.g. extracted into Program Files): "Save and install" writes
  features.ini first; the error goes to the hidden console and nothing happens. Rare.
- **_C47Settings_backups** (the settings window: one folder per Save, never trimmed) stays after uninstall.
- **The mod's backup folder stays after uninstall** on purpose (test_install_cli allows it); if the player then
  removes the game in Steam / GOG, ~100 MB stay behind in the game's folder.
- **Long paths**: the deepest path the installer writes is the game folder + ~60 characters (backup / work folder),
  the download's deepest is its folder + 86. Fine unless the game folder path is over ~180 characters (Windows' 260
  limit with LongPathsEnabled off). Not changed.
- **Steam copy** (checked by reading the Steam layout on this PC): `Hitman.Exe` in another case, no Hitman.cfg, a
  `runme.exe` - the installer's checks are case-insensitive and the cfg steps skip a missing file. Nothing found.
- **A copy already modded by another mod**: its files are backed up as "originals" (uninstall returns to that state,
  as it should); level mods that change the same zips may make build_mod's original-byte checks skip patches. Only
  the widescreen fix is handled on purpose (h47.ini, dsound.dll kept). Not changed.
- After "Nothing to uninstall" the window still prints "Done - original files restored" (wording only).
