"""Package the mod for Nexus: one folder, no .zip files inside (game level data stored as loose members).

python package_nexus.py            -> build/nexus/C47 Remastered and Restored/   (+ a .zip of it to upload)

Layout:
  C47 Remastered and Restored.exe    installer (PyInstaller build of installer/c47rr_install.py + build tools)
  features.ini                       the switches (same file as mod/features.ini)
  README.txt
  data/handmade/<Chapter>/<Level>.zip/<member>   only members that differ from the original GOG zip
  data/handmade/... other files (BARCODE.txt)
  data/assets/icons/*.png, data/assets/fence/C4_3.zip/Pack.SPK
"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
C47 = os.path.normpath(os.path.join(HERE, ".."))
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
HANDMADE = os.path.join(C47, "mod", "handmade")
ASSETS = os.path.join(C47, "mod", "assets")
NAME = "C47 Remastered and Restored"
OUT = os.path.join(C47, "build", "nexus", NAME)

def hidden_imports():
    """build_mod loads level scripts by name at install time, so PyInstaller can't see them: every rr_* / c47_* module
    plus the fixed helpers (a hand-kept list went stale: Antigravity review 2026-12-01)."""
    names = ["build_mod", "pscr", "c47mesh", "anm_decode", "anm_expand", "anm_crouch_port", "anm_sidestep", "anm_mirror","anm_takedown_port", "anm_walk_port", "c47spk", "rating_targets", "profile_trophies", "apply_takedowns"]
    names += sorted(f[:-3] for f in os.listdir(HERE) if f.endswith(".py") and (f.startswith("rr_") or f.startswith("c47_")))
    # every module build_mod loads by name (__import__("x") / import x inside functions): scanned, not hand-listed
    # (three installer failures on 2026-12-02/03 were modules missing from this list: rating_targets, detection_tuning...)
    import re as _re
    _src = open(os.path.join(HERE, "build_mod.py"), encoding="utf-8").read()
    names += _re.findall(r'__import__\("([A-Za-z0-9_]+)"\)', _src)
    names += _re.findall(r"^\s+import ([A-Za-z0-9_]+)\s*(?:#.*)?$", _src, _re.M)
    out = []
    for n in dict.fromkeys(names):
        if os.path.exists(os.path.join(HERE, n + ".py")): out += ["--hidden-import", n]
    return out

def explode(src_zip, fresh_zip, out_dir):
    """Write members of src_zip that differ from fresh_zip as loose files. Returns (written, kept)."""
    zs = zipfile.ZipFile(src_zip)
    zf = zipfile.ZipFile(fresh_zip) if fresh_zip and os.path.exists(fresh_zip) else None
    fm = {i.filename: zf.read(i) for i in zf.infolist()} if zf else {}
    w = k = 0
    dirs = [i.filename for i in zs.infolist() if i.filename.endswith("/") and i.filename not in fm]
    if dirs:
        os.makedirs(out_dir, exist_ok=True)
        open(os.path.join(out_dir, "__zip_dirs__.txt"), "w").write("\n".join(dirs) + "\n")
    for info in zs.infolist():
        if info.filename.endswith("/"): continue
        d = zs.read(info)
        if fm.get(info.filename) == d: k += 1; continue
        p = os.path.join(out_dir, info.filename); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(d); w += 1
    # members that exist in fresh but not in the hand-made zip would come back (rare); report them
    missing = [n for n in fm if n not in zs.namelist()]
    if missing:                                   # installer must leave these out of the rebuilt zip
        os.makedirs(out_dir, exist_ok=True)
        open(os.path.join(out_dir, "__removed_members__.txt"), "w").write("\n".join(missing) + "\n")
    return w, k

def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    data = os.path.join(OUT, "data")
    for d, ds, fs in os.walk(HANDMADE):
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, HANDMADE)
            if f.lower().endswith(".zip"):
                w, k = explode(p, os.path.join(FRESH, rel), os.path.join(data, "handmade", rel))
                print("%-45s %d changed members, %d same as original" % (rel, w, k))
            elif f.lower().startswith("readme"):
                shutil.copy2(p, os.path.join(OUT, "README.txt"))
            else:
                os.makedirs(os.path.join(data, "handmade", os.path.dirname(rel)), exist_ok=True)
                shutil.copy2(p, os.path.join(data, "handmade", rel))
    if os.path.isdir(os.path.join(ASSETS, "plugins")):                 # built Rust plugins (.asi)
        shutil.copytree(os.path.join(ASSETS, "plugins"), os.path.join(data, "assets", "plugins"))
    if os.path.isdir(os.path.join(ASSETS, "dsoal")):                   # DSOAL (LGPL) for the eax_reverb switch, with its licences
        shutil.copytree(os.path.join(ASSETS, "dsoal"), os.path.join(data, "assets", "dsoal"))
    if os.path.isdir(os.path.join(ASSETS, "voice")):                  # Lee Hong lines + death jingle (rr_voice.py): the owner's own Contracts sounds
        shutil.copytree(os.path.join(ASSETS, "voice"), os.path.join(data, "assets", "voice"))
    import rr_sd_sounds                                                # the silenced pistol's sounds (the owner's own samples)
    for snd in (rr_sd_sounds.SOUNDS, rr_sd_sounds.LOUD_SOUNDS):
        if rr_sd_sounds.available(snd):
            os.makedirs(os.path.join(data, "assets", "sounds", "sd"), exist_ok=True)
            for p in rr_sd_sounds.sources(snd): shutil.copy2(p, os.path.join(data, "assets", "sounds", "sd", os.path.basename(p)))
    if os.path.isdir(os.path.join(ASSETS, "models")):                  # the owner's handmade gun models (glb): golden Deagle etc.
        shutil.copytree(os.path.join(ASSETS, "models"), os.path.join(data, "assets", "models"))
    if os.path.isdir(os.path.join(ASSETS, "grades")):                  # per-chapter colour grade LUTs (build_mod -> scripts/grades)
        shutil.copytree(os.path.join(ASSETS, "grades"), os.path.join(data, "assets", "grades"))
    subprocess.run([sys.executable, os.path.join(HERE, "build_launcher.py")], check=True)   # Setup.exe = settings window
    shutil.copytree(os.path.join(ASSETS, "launcher"), os.path.join(data, "assets", "launcher"))
    if os.path.isdir(os.path.join(ASSETS, "turntables")):              # load screen turntables (build_mod -> LoadScreen/*.c47tt)
        shutil.copytree(os.path.join(ASSETS, "turntables"), os.path.join(data, "assets", "turntables"))
    os.makedirs(os.path.join(data, "assets", "icons"))
    for f in os.listdir(os.path.join(ASSETS, "icons")):
        shutil.copy2(os.path.join(ASSETS, "icons", f), os.path.join(data, "assets", "icons", f))
    os.makedirs(os.path.join(data, "assets", "scripts"))
    for f in os.listdir(os.path.join(ASSETS, "scripts")):
        if not f.endswith(".original.sdl"):
            shutil.copy2(os.path.join(ASSETS, "scripts", f), os.path.join(data, "assets", "scripts", f))
    explode(os.path.join(ASSETS, "fence", "C4_3.zip"), os.path.join(FRESH, "C4_ColombianRainForest", "C4_3.zip"),
            os.path.join(data, "assets", "fence", "C4_3.zip"))
    shutil.copy2(os.path.join(C47, "mod", "features.ini"), os.path.join(OUT, "features.ini"))
    shutil.copy2(os.path.join(C47, "mod", "VERSION"), os.path.join(data, "VERSION"))   # build_mod.VERSION_FILE at install
    # installer exe
    work = os.path.join(C47, "build", "pyinstaller")
    cmd = [sys.executable, "-m", "PyInstaller", "--onefile", "--console", "--noconfirm", "--name", NAME,
           "--distpath", OUT, "--workpath", work, "--specpath", work,
           "--paths", HERE, "--paths", os.path.join(C47, "..", "mind palace", "tools"),
           "--add-data", os.path.join(HERE, "classes.json") + os.pathsep + ".", "--add-data", os.path.join(HERE, "levelmap_zones") + os.pathsep + "levelmap_zones",   # rr_jungle_radio: the radio zones (037 install-check)
           "--add-data", os.path.join(HERE, "handmade_groups.json") + os.pathsep + ".", "--add-data", os.path.join(os.path.dirname(HERE), "tasks", "notes", "training-tips.md") + os.pathsep + ".", *hidden_imports(),
           os.path.join(HERE, "installer", "c47rr_install.py")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-3000:], r.stderr[-3000:]); raise SystemExit("PyInstaller failed")
    # upload archive (contains no nested zips)
    arc = os.path.join(C47, "build", "nexus", NAME + ".zip")
    if os.path.exists(arc): os.remove(arc)
    nested = 0
    with zipfile.ZipFile(arc, "w", zipfile.ZIP_DEFLATED) as z:
        for d, ds, fs in os.walk(OUT):
            for f in fs:
                p = os.path.join(d, f); z.write(p, os.path.join(NAME, os.path.relpath(p, OUT)))
                nested += f.lower().endswith((".zip", ".7z", ".rar"))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, ds, fs in os.walk(OUT) for f in fs)
    print("\npackage: %s (%.0f MB unpacked, upload %.0f MB, nested archives: %d)" % (OUT, size / 1e6, os.path.getsize(arc) / 1e6, nested))

if __name__ == "__main__":
    main()
