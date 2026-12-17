# settings-launcher (newest first)

## 2026-12-12 - Setup.exe = the mod's settings window (owner request)
- Stock Setup.exe (v1.92, MFC) only edits Hitman.ini (DrawDll, Resolution, ColorDepth, Window, texture compression,
  blood) and HKLM\SOFTWARE\Io Interactive\Hitman - Codename 47. Its banner is RT_BITMAP 148 (520x128, 24-bit;
  144 in Setup<Language>.dll).
- Owner chose: our own window, and it replaces Setup.exe so Steam's launch prompt opens it. The original stays in
  _RemasteredRestored_backup (installer backs up Setup.exe now; uninstall restores it).
- tools/launcher/c47_settings.py (tkinter; PyInstaller via tools/build_launcher.py, ~13 MB, not in git):
  Display (resolution, fullscreen / borderless (c47gfx DisplayMode=1) / window (Hitman.ini "Window"), renderer, colour
  depth, HUD scale), Graphics (c47gfx [Post] Preset + effect boxes), Game (first person, controller menus/missions,
  saves). With h1w the size goes to h47.ini and Hitman.ini keeps a stock 4:3 mode (as first_launch_resolution).
  Reset to safe defaults: backup to _C47Settings_backups/<time>/, then Window, 800x600, OpenGL (D3D if missing),
  32-bit, Preset 0 + effects off, HUD auto. Undo restores the newest backup. --reset / --selftest without the window.
  Banner read at run time from the backup's Setup.exe or the language DLLs (no game data shipped).
- Wiring: features.ini settings_launcher, build_mod copies mod/assets/launcher/C47Settings.exe -> release Setup.exe,
  package_nexus builds + ships data/assets/launcher, installer backs up Setup.exe.
- Test: tools/tests/test_settings_launcher.py PASS (window, banner, reset, boot C1_1 + menu at 800x600 after a reset);
  --stock FAIL as expected.
