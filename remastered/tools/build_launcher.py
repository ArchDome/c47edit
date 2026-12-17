"""Build the mod's settings window (tools/launcher/c47_settings.py) into mod/assets/launcher/C47Settings.exe.

python build_launcher.py        (no arguments; PyInstaller, like package_nexus.py's installer)
build_mod.py (switch settings_launcher) ships it as the game's Setup.exe - the file Steam's launch prompt opens; the
installer keeps the original Setup.exe in its backup folder, where the window reads the 47 banner from.
The exe holds no game data (the banner is read from the player's own files at run time).
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
SRC = os.path.join(HERE, "launcher", "c47_settings.py")
OUT = os.path.join(C47, "mod", "assets", "launcher")
EXE = os.path.join(OUT, "C47Settings.exe")

def main():
    if len(sys.argv) > 1: sys.exit("build_launcher.py takes no arguments")
    work = os.path.join(C47, "build", "pyinstaller_launcher")
    os.makedirs(OUT, exist_ok=True)
    cmd = [sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noconfirm", "--name", "C47Settings",
           "--distpath", OUT, "--workpath", work, "--specpath", work, SRC]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-3000:], r.stderr[-3000:]); sys.exit("PyInstaller failed (launcher)")
    print("%s  %d bytes" % (EXE, os.path.getsize(EXE)))

if __name__ == "__main__":
    main()
