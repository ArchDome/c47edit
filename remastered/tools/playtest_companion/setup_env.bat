@echo off
rem One-time setup: a Python 3.13 venv with faster-whisper + sounddevice in J:\Tools\playtest_companion_env.
rem Every cache and temp file goes to J: (nothing on C:). The speech model (small.en, ~460 MB) downloads into
rem J:\Tools\playtest_companion_env\models the first time the companion starts.
set "ENV=J:\Tools\playtest_companion_env"
mkdir "%ENV%\tmp" "%ENV%\pipcache" "%ENV%\models" "%ENV%\hf" 2>nul
set "TMP=%ENV%\tmp"
set "TEMP=%ENV%\tmp"
set "PIP_CACHE_DIR=%ENV%\pipcache"
set "HF_HOME=%ENV%\hf"
if not exist "%ENV%\venv\Scripts\python.exe" py -3.13 -m venv "%ENV%\venv" || exit /b 1
"%ENV%\venv\Scripts\python.exe" -I -m pip install --disable-pip-version-check faster-whisper sounddevice numpy pillow || exit /b 1
echo Setup done.
