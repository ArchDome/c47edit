"""Release check: the PACKAGED installer (build/nexus/.../C47 Remastered and Restored.exe) on a fresh GOG copy.

python installer/test_install_cli.py
  1. copy the fresh GOG install to build/tmp_install
  2. run the packaged exe's command-line install on it (features.ini as packaged)
  3. every file of build/release must be there with the same content (zip members compared by content, so
     timestamps inside zips don't matter); the release README isn't installed (it ships next to the exe)
  4. uninstall -> the folder must equal the fresh copy again (no leftovers; the backup folder stays on purpose)
Exit code 0 = pass. Takes ~1-2 min.
"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
RELEASE = os.path.join(C47, "build", "release")
PKG = os.path.join(C47, "build", "nexus", "C47 Remastered and Restored")
EXE = os.path.join(PKG, "C47 Remastered and Restored.exe")
TMP = os.path.join(C47, "build", "tmp_install")

def digest(path):
    """Content hash; for zips, of the sorted (name, member hash) list."""
    if path.lower().endswith(".zip"):
        z = zipfile.ZipFile(path)
        h = hashlib.md5()
        for i in sorted(z.infolist(), key=lambda i: i.filename):
            h.update(i.filename.encode("latin-1")); h.update(hashlib.md5(z.read(i)).digest())
        return h.hexdigest()
    return hashlib.md5(open(path, "rb").read()).hexdigest()

def tree(root):
    return {os.path.relpath(os.path.join(d, f), root): os.path.join(d, f) for d, ds, fs in os.walk(root) for f in fs}

def run(args):
    # C47RR_CONTRACTS=none: the crouch step must not pick up a Contracts on this machine (installed must = release)
    r = subprocess.run([EXE] + args, cwd=PKG, input="\n", capture_output=True, text=True, timeout=900,
                       env=dict(os.environ, C47RR_CONTRACTS="none"))
    return r.returncode, (r.stdout + r.stderr)

def main():
    if not os.path.exists(EXE): sys.exit("no packaged installer - run package_nexus.py first")
    shutil.rmtree(TMP, ignore_errors=True); shutil.copytree(FRESH, TMP)
    problems = []
    try:
        rc, out = run([TMP])
        if "Installed" not in out: problems.append("install did not finish: " + out.strip().splitlines()[-1][:200] if out.strip() else "no output")
        inst = tree(TMP)
        for rel, p in tree(RELEASE).items():
            if rel.startswith("README") or rel == "BUILD_LOG.txt": continue
            if rel.replace("\\", "/") in ("Sounds/DeathJingle.wav", "Sounds/LoadScreen.wav"): continue   # the owner's own file (HitmanAudioTool Cool Sounds): build_mod ships it into build/release when it exists on this machine, the packaged installer never bundles it; same for LoadScreen.wav (load_theme: rendered from the game's Music/Main)
            if rel not in inst: problems.append("missing " + rel)
            elif digest(p) != digest(inst[rel]): problems.append("differs " + rel)
        n_checked = len(tree(RELEASE))
        rc, out = run([TMP, "--uninstall"])
        fresh, now = tree(FRESH), tree(TMP)
        # the backup folder stays on purpose (it holds the player's originals)
        extra = sorted(r for r in set(now) - set(fresh) if not r.startswith("_RemasteredRestored_backup"))
        gone = sorted(set(fresh) - set(now))
        changed = [r for r in fresh if r in now and digest(fresh[r]) != digest(now[r])]
        for r in extra: problems.append("left after uninstall: " + r)
        for r in gone: problems.append("missing after uninstall: " + r)
        for r in changed: problems.append("not restored: " + r)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    for p in problems[:20]: print("  " + p)
    print("installed = release (%d files), uninstall = fresh: %s" % (n_checked, "PASS" if not problems else "FAIL"))
    sys.exit(0 if not problems else 1)

if __name__ == "__main__":
    main()
