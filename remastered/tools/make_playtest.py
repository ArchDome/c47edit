"""Set up the latest mod as a normal player would have it, for hand playtesting.

python make_playtest.py --main [--check]     (the owner's main copy: only with their OK - they may be playing)
python make_playtest.py --to "Hitman Codename 47 PLAYTEST NEW" [--check]
  1. fresh GOG copy -> ../Hitman Codename 47 PLAYTEST (the previous copy's Hitman.sav, Hitman.cfg and
     c47_checkpoint.bin are kept, its Hitman.ini as Hitman.ini.yours, so playtest progress, key bindings and the F5
     checkpoint survive a refresh; first time: the save from ../mod/test-setup)
  2. ../mod/setup on top (your preferred setup: widescreen fix + ASI loader, Hitman.ini/.cfg)
  3. the PACKAGED Nexus installer's command-line install on it (features.ini as packaged) - exactly what a player
     who downloads the mod gets
  --check  afterwards boot every level headless from the playtest folder (re/smoke.py, ~1 min)
  --to NAME  build a SECOND copy in ../NAME instead (e.g. "Hitman Codename 47 PLAYTEST NEW"), taking the save, key
             bindings and hand-edited plugin settings from the main playtest copy, which stays untouched (so a new
             build can wait for the owner while they may be mid-mission in the old one); shortcut "Play NAME.lnk"
Run package_nexus.py (or ship.py) first so the installer is current.
"""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
DEST = os.path.join(C47, "Hitman Codename 47 PLAYTEST")
SETUP = os.path.join(C47, "mod", "setup")
TEST_SAV = os.path.join(C47, "mod", "test-setup", "Hitman.sav")
PKG = os.path.join(C47, "build", "nexus", "C47 Remastered and Restored")
EXE = os.path.join(PKG, "C47 Remastered and Restored.exe")
KEEP = ("Hitman.sav", "Hitman.cfg", "c47_checkpoint.bin")   # player state that survives a refresh
KEEP_AS_YOURS = ("Hitman.ini",)                      # rewritten by the installer: the old one is kept as <name>.yours

PREV_BUILD = os.path.join(C47, "build", "playtest_inis")       # the plugin inis the last refresh installed

def built_ini(name):
    """The plugin ini the previous refresh installed (so an untouched old copy isn't mistaken for a hand edit)."""
    p = os.path.join(PREV_BUILD, name)
    return open(p, "rb").read() if os.path.exists(p) else None

def remember_inis():
    os.makedirs(PREV_BUILD, exist_ok=True)
    for name in ("c47menu.ini", "c47hud.ini", "c47turn.ini"):
        p = os.path.join(DEST, "scripts", name)
        if os.path.exists(p): shutil.copy2(p, os.path.join(PREV_BUILD, name))

def main():
    global DEST
    # 2026-11-30: `make_playtest.py --help` (an unknown flag) silently rebuilt the owner's MAIN copy. Now: unknown
    # arguments are refused, and the main copy is only rebuilt with an explicit --main.
    args = sys.argv[1:]; known = {"--to", "--main", "--check"}
    extra = [a for i, a in enumerate(args) if a not in known and not (i > 0 and args[i - 1] == "--to")]
    if extra or not ({"--to", "--main"} & set(args)):
        sys.exit(__doc__.strip() + "\n\nusage: make_playtest.py --to \"Hitman Codename 47 PLAYTEST <name>\" | --main   [--check]"
                 + ("\nunknown: %s" % " ".join(extra) if extra else ""))
    if not os.path.exists(EXE): sys.exit("no packaged installer - run package_nexus.py first")
    src_state = DEST                                     # where the player's save / keys / ini edits come from
    if "--to" in sys.argv:
        name = sys.argv[sys.argv.index("--to") + 1]
        # the target folder is deleted and rebuilt: only ever a "Hitman Codename 47 PLAYTEST <something>" folder
        if os.path.basename(name) != name or not name.startswith("Hitman Codename 47 PLAYTEST ") or len(name) <= 29:
            sys.exit('--to: a folder name like "Hitman Codename 47 PLAYTEST NEW"')
        DEST = os.path.join(C47, name)
    t0 = time.time()
    kept = {}
    for name in KEEP:
        p = os.path.join(src_state, name)
        if os.path.exists(p): kept[name] = open(p, "rb").read()
    for name in KEEP_AS_YOURS:
        p = os.path.join(src_state, name)
        if os.path.exists(p): kept[name + ".yours"] = open(p, "rb").read()
    # the plugin ini files are regenerated (new options, new comments); keep the old ones to compare with if they
    # were edited by hand (i.e. differ from what the build wrote for that copy)
    old_inis = {}
    for name in ("c47menu.ini", "c47hud.ini", "c47turn.ini"):
        p = os.path.join(src_state, "scripts", name)
        if os.path.exists(p): old_inis[name] = open(p, "rb").read()
    if os.path.exists(DEST): shutil.rmtree(DEST)
    shutil.copytree(FRESH, DEST)
    shutil.copytree(SETUP, DEST, dirs_exist_ok=True)
    if "Hitman.sav" not in kept and os.path.exists(TEST_SAV): shutil.copy2(TEST_SAV, os.path.join(DEST, "Hitman.sav"))
    r = subprocess.run([EXE, DEST], cwd=PKG, input="\n", capture_output=True, text=True, timeout=900)
    out = (r.stdout + r.stderr).strip()
    if "Installed" not in out: sys.exit("install failed:\n" + out[-2000:])
    for name, data in kept.items(): open(os.path.join(DEST, name), "wb").write(data)
    saved_inis = []
    for name, data in old_inis.items():
        new = os.path.join(DEST, "scripts", name)
        if os.path.exists(new) and open(new, "rb").read() != data and data != built_ini(name):
            open(new + ".yours", "wb").write(data); saved_inis.append(name + ".yours")
    # GOG's shortcut points at C:\GOG Games (an unmodded game): repoint it, plus one in the C47 folder
    exe = os.path.join(DEST, "hitman.exe")
    play = "Play PLAYTEST.lnk" if DEST == src_state else "Play %s.lnk" % os.path.basename(DEST).replace("Hitman Codename 47 ", "")
    for lnk in (os.path.join(DEST, "Launch Hitman Codename 47.lnk"), os.path.join(C47, play)):
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';"
              "$s.WorkingDirectory='%s';$s.Save()" % (lnk, exe, DEST))
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True)
    readme = os.path.join(PKG, "README.txt")                  # what's new + new controls, for playtesting
    if os.path.exists(readme): shutil.copy2(readme, os.path.join(DEST, "README - Remastered and Restored.txt"))
    checklist = os.path.join(C47, "tasks", "PLAYTEST CHECKLIST.txt")         # what to try (kept current by hand)
    if os.path.exists(checklist): shutil.copy2(checklist, os.path.join(DEST, "PLAYTEST CHECKLIST.txt"))
    if DEST == src_state: remember_inis()
    asis = sorted(f for f in os.listdir(os.path.join(DEST, "scripts")) if f.lower().endswith(".asi"))
    print("playtest install ready in %.0f s: %s" % (time.time() - t0, DEST))
    print("  plugins: " + ", ".join(asis))
    print("  kept from the previous copy: " + (", ".join(kept) or "nothing (first install)"))
    if saved_inis:
        print("  your edited plugin settings were saved next to the new ones (copy over what you want): scripts\\"
              + ", scripts\\".join(saved_inis))
    if "--check" in sys.argv:
        env = dict(os.environ, C47_GAME=DEST)
        r = subprocess.run([sys.executable, os.path.join("re", "smoke.py"), "all", "--secs", "20", "--lock", "--jobs", "4"],
                           cwd=HERE, env=env)
        sys.exit(r.returncode)

if __name__ == "__main__":
    main()
