"""Build the mod's settings window (tools/launcher/c47_settings.py) into mod/assets/launcher/C47Settings.exe.

python build_launcher.py        (no arguments; PyInstaller, like package_nexus.py's installer)
build_mod.py (switch settings_launcher) ships it as the game's Setup.exe - the file Steam's launch prompt opens; the
installer keeps the original Setup.exe in its backup folder, where the window reads the 47 banner from.
The exe holds no game data (the banner is read from the player's own files at run time).
Nothing is rebuilt while the exe is the one last built from the same source: PyInstaller's output differs on every run, so
a rebuild between build_mod.py and package_nexus.py put two different Setup.exe files in the release and the installer
(ship of 2026-12-23, install-check).
"""
import hashlib, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
SRC = os.path.join(HERE, "launcher", "c47_settings.py")
OUT = os.path.join(C47, "mod", "assets", "launcher")
EXE = os.path.join(OUT, "C47Settings.exe")
WORK = os.path.join(C47, "build", "pyinstaller_launcher")
STAMP = os.path.join(WORK, "built_from.txt")      # sha256 of the source, of this script and of the exe they gave

def state():
    """The hashes STAMP holds after a build (None: a file is missing)."""
    try: return " ".join(hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (SRC, os.path.abspath(__file__), EXE))
    except OSError: return None

def up_to_date():
    try: return state() == open(STAMP, encoding="ascii").read().strip()
    except OSError: return False

def main():
    if len(sys.argv) > 1: sys.exit("build_launcher.py takes no arguments")
    if up_to_date(): print("%s  up to date" % EXE); return
    work = WORK
    os.makedirs(OUT, exist_ok=True)
    cmd = [sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noconfirm", "--name", "C47Settings",
           "--distpath", OUT, "--workpath", work, "--specpath", work, SRC]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-3000:], r.stderr[-3000:]); sys.exit("PyInstaller failed (launcher)")
    with open(STAMP, "w", encoding="ascii") as f: f.write(state() + "\n")
    print("%s  %d bytes" % (EXE, os.path.getsize(EXE)))

if __name__ == "__main__":
    main()
