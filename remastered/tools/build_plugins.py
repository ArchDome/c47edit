"""Build the Rust plugins (plugins/*/) for i686 and copy the DLLs to mod/assets/plugins/<name>.asi.

python build_plugins.py          (needs rustup's cargo; see plugins/README.md)
The built .asi files are kept in mod/assets/plugins so build_mod.py and the installer work without Rust.
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
PLUGINS = os.path.join(C47, "plugins"); OUT = os.path.join(C47, "mod", "assets", "plugins")
SHIP = ["c47hud", "c47turn", "c47menu", "c47gfx"]
LOADER = "c47load"   # the dsound.dll for the eax_reverb switch (mod/assets/dsoal/c47load.dll)                                   # crates that are part of the mod (hello32 is a template)

def cargo():
    c = shutil.which("cargo") or os.path.join(os.path.expanduser("~"), ".cargo", "bin", "cargo.exe")
    if not os.path.exists(c): sys.exit("cargo not found (install rustup, see plugins/README.md)")
    return c

def main():
    os.makedirs(OUT, exist_ok=True)
    for name in SHIP:
        crate = os.path.join(PLUGINS, name)
        r = subprocess.run([cargo(), "build", "--release"], cwd=crate, capture_output=True, text=True)
        if r.returncode: print(r.stderr[-2000:]); sys.exit("build failed: " + name)
        dll = os.path.join(crate, "target", "i686-pc-windows-gnu", "release", name + ".dll")
        shutil.copy2(dll, os.path.join(OUT, name + ".asi"))
        print("%s.asi  %d bytes" % (name, os.path.getsize(dll)))
    crate = os.path.join(PLUGINS, LOADER)
    r = subprocess.run([cargo(), "build", "--release"], cwd=crate, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-2000:]); sys.exit("build failed: " + LOADER)
    dll = os.path.join(crate, "target", "i686-pc-windows-gnu", "release", LOADER + ".dll")
    shutil.copy2(dll, os.path.join(C47, "mod", "assets", "dsoal", LOADER + ".dll"))
    print("%s.dll  %d bytes" % (LOADER, os.path.getsize(dll)))

if __name__ == "__main__":
    main()
