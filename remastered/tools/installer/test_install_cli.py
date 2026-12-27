"""Release check: the PACKAGED installer (build/nexus/.../C47 Remastered and Restored.exe) on a fresh GOG copy.

python installer/test_install_cli.py [--keys-only]
  0. (no exe, ~1 s) the installer's default_keys step (Q54b, owner 2026-12-22: new installs start on "WASD
     (recommended)") on copies of the GOG Hitman.cfg in build/tmp_keys: stock -> the recommended key lines
     (= mod/setup/Hitman.cfg's) + a verbatim backup (KEYS_NOTE); a cfg with one key changed -> untouched; a second
     install -> no change; uninstall -> the stock file byte for byte; keys changed after the install -> uninstall
     keeps them; the mod's RR lines survive. --keys-only: only this part. env C47RR_DEFAULT_KEYS=0 (the step
     skipped) must make it FAIL.
  1. copy the fresh GOG install to build/tmp_install
  2. run the packaged exe's command-line install on it (features.ini as packaged)
  3. every file of build/release must be there with the same content (zip members compared by content, so
     timestamps inside zips don't matter); the release README isn't installed (it ships next to the exe).
     Mission levels too: build_mod puts C47's own clips in (OWN_CLIPS, Q23) exactly as the installer's crouch step
     does with no Contracts, so the former own_clips_level special case is gone
     + Hitman.cfg's key lines are the recommended set and KEYS_NOTE is there (a fresh GOG copy = stock keys)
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
TMP_KEYS = os.path.join(C47, "build", "tmp_keys")
sys.path.insert(0, HERE)
import c47rr_install as I

def key_lines(text):
    return [(a, k) for a, _, k, _ in I._mappings(text)]

def keys_cases():
    """Part 0: the default_keys step on its own. Returns the problems."""
    problems = []
    def say(ok, what):
        print("  keys: %-62s %s" % (what, "ok" if ok else "FAIL"))
        if not ok: problems.append("keys: " + what)
    rd = lambda p: open(p, "rb").read()
    fresh_cfg = os.path.join(FRESH, "Hitman.cfg")
    stock = rd(fresh_cfg); st = stock.decode("latin-1")
    rec = [(a, (k,)) for a, k in I.RECOMMENDED_KEYS]
    setup = key_lines(open(os.path.join(C47, "mod", "setup", "Hitman.cfg"), encoding="latin-1").read())
    say(setup == rec, "RECOMMENDED_KEYS = mod/setup/Hitman.cfg's key lines")
    say(key_lines(st) == [(a, (k,)) for a, k in I.STOCK_KEYS], "STOCK_KEYS = the GOG Hitman.cfg's key lines")
    shutil.rmtree(TMP_KEYS, ignore_errors=True)
    def game(name, data):
        d = os.path.join(TMP_KEYS, name); os.makedirs(d)
        open(os.path.join(d, "Hitman.cfg"), "wb").write(data); return d
    cfg = lambda d: os.path.join(d, "Hitman.cfg"); note = lambda d: os.path.join(d, I.KEYS_NOTE)
    try:
        # 1. stock -> WASD (recommended) + backup; the rest of the file as it was
        g = game("stock", stock); I.default_keys(g); a1 = rd(cfg(g)); t1 = a1.decode("latin-1")
        m = I._mappings(st); head, tail = st[:m[0][3].start()], st[m[-1][3].end():]
        say(key_lines(t1) == rec and t1.startswith(head) and t1.endswith(tail), "stock keys -> WASD (recommended), rest of the file kept")
        say(os.path.exists(note(g)) and rd(note(g)).decode("latin-1") == st[m[0][3].start():m[-1][3].end()],
            "the stock key lines backed up verbatim (KEYS_NOTE)")
        # 4. a second install (reinstall / update): no change
        I.default_keys(g)
        say(rd(cfg(g)) == a1, "second install: no change")
        # 3. uninstall -> the stock file byte for byte, note gone
        I.default_keys(g, uninstall=True)
        say(rd(cfg(g)) == stock and not os.path.exists(note(g)), "uninstall: the stock Hitman.cfg back, byte for byte")
        # 2. a customised cfg (Run on Left Shift) -> untouched
        cust = st.replace('<Mapping Action="Run">\n<Key SCode="17"/>', '<Mapping Action="Run">\n<Key SCode="42"/>', 1)
        g2 = game("custom", cust.encode("latin-1")); I.default_keys(g2)
        say(cust != st and rd(cfg(g2)) == cust.encode("latin-1") and not os.path.exists(note(g2)), "player's own keys (Run moved): untouched")
        # keys changed after the install: uninstall keeps them (and drops the note)
        g3 = game("changed", stock); I.default_keys(g3)
        t3 = rd(cfg(g3)).decode("latin-1").replace('<Mapping Action="ShowLaptop">\n<Key SCode="48"/>', '<Mapping Action="ShowLaptop">\n<Key SCode="38"/>', 1)
        open(cfg(g3), "wb").write(t3.encode("latin-1")); I.default_keys(g3, uninstall=True)
        say(rd(cfg(g3)) == t3.encode("latin-1") and not os.path.exists(note(g3)), "keys changed after the install: uninstall keeps them")
        # the mod's own RR lines (an older install's native key list) survive the rewrite
        rr = '<Mapping Action="RRSlot1">\n<Key SCode="2"/>\n</Mapping>\n'
        st4 = st.replace("<Mouse ", rr + "<Mouse ", 1)
        g4 = game("rr", st4.encode("latin-1")); I.default_keys(g4); t4 = rd(cfg(g4)).decode("latin-1")
        say(key_lines(t4) == rec + [("RRSlot1", (2,))], "RR lines kept, stock part -> WASD (recommended)")
    finally:
        shutil.rmtree(TMP_KEYS, ignore_errors=True)
    return problems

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
    problems = keys_cases()
    if "--keys-only" in sys.argv:
        print("default_keys cases: %s" % ("PASS" if not problems else "FAIL"))
        sys.exit(0 if not problems else 1)
    n_checked = 0
    if not os.path.exists(EXE): sys.exit("no packaged installer - run package_nexus.py first")
    shutil.rmtree(TMP, ignore_errors=True); shutil.copytree(FRESH, TMP)
    try:
        rc, out = run([TMP])
        if "Installed" not in out: problems.append("install did not finish: " + out.strip().splitlines()[-1][:200] if out.strip() else "no output")
        kl = key_lines(open(os.path.join(TMP, "Hitman.cfg"), encoding="latin-1").read())
        if kl != [(a, (k,)) for a, k in I.RECOMMENDED_KEYS] or not os.path.exists(os.path.join(TMP, I.KEYS_NOTE)):
            problems.append("installed Hitman.cfg: not the WASD (recommended) keys + backup")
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
