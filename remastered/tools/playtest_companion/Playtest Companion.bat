@echo off
rem Double-click to open the playtest companion next to the game.
rem Its Python, packages and speech model live in J:\Tools\playtest_companion_env (run setup_env.bat once).
set "ENV=J:\Tools\playtest_companion_env"
if not exist "%ENV%\venv\Scripts\pythonw.exe" (
  echo The companion is not set up yet. Running setup_env.bat first...
  call "%~dp0setup_env.bat" || (pause & exit /b 1)
)
start "" "%ENV%\venv\Scripts\pythonw.exe" -I "%~dp0companion.py" %*
