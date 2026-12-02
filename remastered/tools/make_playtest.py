"""Numbered, dated playtest builds for hand playtesting - the latest mod exactly as a player would install it.

python make_playtest.py new "<short title>" [--check]
    -> C47/playtests/NNN YYYY-MM-DD <short title>/  (NNN = next number)
  1. fresh GOG copy + mod/setup on top (your widescreen fix + ASI loader, Hitman.ini/.cfg)
  2. the PACKAGED Nexus installer's command-line install on it (features.ini as packaged) - what a player gets; with
     --contracts pointing at your own Hitman: Contracts (other hitman titles/) so the crouch animations are added
  3. your state from the previous playtest: Hitman.sav, Hitman.cfg, c47_checkpoint.bin; its Hitman.ini as
     Hitman.ini.yours; hand-edited plugin inis as scripts/*.ini.yours
  4. PLAYTEST NOTES.txt in the folder: what's new + what to check (the "CHECK THIS BUILD FIRST" section of
     tasks/PLAYTEST CHECKLIST.txt) + the change list since the previous playtest (local git log); the full checklist and
     the mod README next to it; BUILD.txt = the git commit it was built from
  5. playtests/README.md = the index of every playtest (number, date, title, highlights, folder); shortcut
     C47/"Play latest playtest.lnk" + "Launch Hitman Codename 47.lnk" inside the folder
  --check  afterwards boot every level headless from the new copy (re/smoke.py, ~1 min)
python make_playtest.py migrate   (one time: files the old "Hitman Codename 47 PLAYTEST" / "... PLAYTEST NEW" copies
    into playtests/ as 001 / 002, with notes, and repoints their shortcuts)

Existing playtests are never rebuilt or deleted (history); unknown arguments are refused (2026-11-30: `--help` once
rebuilt the owner's copy). Run ship.py (or package_nexus.py) first so the installer is current.
"""
import datetime, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
ROOT = os.path.join(C47, "playtests")
INDEX = os.path.join(ROOT, "README.md")
SETUP = os.path.join(C47, "mod", "setup")
TEST_SAV = os.path.join(C47, "mod", "test-setup", "Hitman.sav")
PKG = os.path.join(C47, "build", "nexus", "C47 Remastered and Restored")
EXE = os.path.join(PKG, "C47 Remastered and Restored.exe")
CHECKLIST = os.path.join(C47, "tasks", "PLAYTEST CHECKLIST.txt")
CONTRACTS = os.path.join(C47, "other hitman titles", "Hitman Contracts")
LATEST_LNK = os.path.join(C47, "Play latest playtest.lnk")   # only migrate() still uses it
NEXT = os.path.join(C47, "tasks", "PLAYTEST NEXT.txt")     # curated per build: needs your eye / pending your OK
def latest_lnk(num): return os.path.join(C47, "Play playtest %03d.lnk" % num)
def side_notes(num): return os.path.join(C47, "Playtest %03d - what to test.txt" % num)
KEEP = ("Hitman.sav", "Hitman.cfg", "c47_checkpoint.bin",   # player state that carries over
        os.path.join("scripts", "h47.ini"))                 # + the screen size picked in Options > Graphics (widescreen fix)
KEEP_AS_YOURS = ("Hitman.ini",)                      # rewritten by the installer: the old one is kept as <name>.yours
PLUGIN_INIS = ("c47menu.ini", "c47hud.ini", "c47turn.ini")
PREV_BUILD = os.path.join(C47, "build", "playtest_inis")       # the plugin inis the last build installed
OLD_COPIES = [("Hitman Codename 47 PLAYTEST", "Play PLAYTEST.lnk"), ("Hitman Codename 47 PLAYTEST NEW", "Play PLAYTEST NEW.lnk")]

def playtests():
    """[(number, folder path)] sorted by number."""
    out = []
    if os.path.isdir(ROOT):
        for d in os.listdir(ROOT):
            m = re.match(r"(\d{3}) ", d)
            if m and os.path.isdir(os.path.join(ROOT, d)): out.append((int(m.group(1)), os.path.join(ROOT, d)))
    return sorted(out)

def git(*a):
    r = subprocess.run(["git", "-C", C47] + list(a), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""

def built_ini(name):
    p = os.path.join(PREV_BUILD, name)
    return open(p, "rb").read() if os.path.exists(p) else None

def shortcut(lnk, dest):
    exe = os.path.join(dest, "hitman.exe")
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';"
          "$s.WorkingDirectory='%s';$s.Save()" % (lnk, exe, dest))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True)

def check_section():
    """The CHECK THIS BUILD FIRST section of the checklist (what's new + what to check)."""
    if not os.path.exists(CHECKLIST): return ""
    t = open(CHECKLIST, encoding="utf-8", errors="replace").read()
    a = t.find("=== CHECK THIS BUILD FIRST")
    if a < 0: return ""
    b = t.find("\nNEW IN THE PREVIOUS BUILD", a)
    return t[a:b if b > 0 else len(t)].strip()

def highlights(section):
    """One line for the index: the numbered headings of the check section."""
    heads = re.findall(r"^(\d+)\. ([^\n]+)", section, re.M)
    def short(h):                                     # "CROUCH (new, hold Ctrl). The animations ..." -> "Crouch"
        h = re.sub(r"\s*\(.*?\)", "", h).split(". ")[0].strip().rstrip(".")
        return h[:1] + h[1:].lower() if h.isupper() else h
    return "; ".join(short(h) for _, h in heads)[:220]

def write_notes(dest, num, date, title, section, changes, base_note=""):
    lines = ["PLAYTEST %03d - %s - %s" % (num, date, title), "=" * 60, ""]
    if base_note: lines += [base_note, ""]
    if os.path.exists(NEXT): lines += [open(NEXT, encoding="utf-8", errors="replace").read().strip(), ""]
    lines += [section or "(no check list for this build)", ""]
    if changes:
        lines += ["CHANGES SINCE THE PREVIOUS PLAYTEST (from the build history)", "-" * 60] + ["  - " + c for c in changes] + [""]
    lines += ["Full list of everything to try: PLAYTEST CHECKLIST.txt in this folder.",
              "Tell me per item: OK / what looked wrong (level + roughly where)."]
    open(os.path.join(dest, "PLAYTEST NOTES.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    # a copy next to the numbered shortcut in the C47 folder; older numbered shortcuts + notes there are removed
    for f in os.listdir(C47):
        if re.match(r"(Play playtest \d{3}\.lnk|Playtest \d{3} - what to test\.txt|Play latest playtest\.lnk)$", f):
            os.remove(os.path.join(C47, f))
    shutil.copy2(os.path.join(dest, "PLAYTEST NOTES.txt"), side_notes(num))

def update_index():
    rows = []
    for num, path in playtests():
        name = os.path.basename(path); notes = os.path.join(path, "PLAYTEST NOTES.txt")
        hl = ""
        if os.path.exists(notes):
            hl = highlights(open(notes, encoding="utf-8", errors="replace").read())
        commit = open(os.path.join(path, "BUILD.txt")).read().split()[0] if os.path.exists(os.path.join(path, "BUILD.txt")) else "-"
        date = name[4:14]; title = name[15:]
        rows.append("| %03d | %s | %s | %s | `%s` | %s |" % (num, date, title, hl or "-", commit, name))
    rows.reverse()
    text = ["# Playtests", "",
            "Every playtest build of Remastered and Restored, newest first. Each folder is a complete game install;",
            "`PLAYTEST NOTES.txt` inside says what's new and what to check. `Play latest playtest.lnk` (C47 folder)",
            "starts the newest one. Built by `tools/make_playtest.py new \"<title>\"` - old ones are kept as history.", "",
            "| # | Date | Title | What's new | Commit | Folder |", "|---|---|---|---|---|---|"] + rows + [""]
    open(INDEX, "w", encoding="utf-8").write("\n".join(text))

def new(title, check):
    if not os.path.exists(EXE): sys.exit("no packaged installer - run ship.py / package_nexus.py first")
    prev = playtests()
    num = (prev[-1][0] + 1) if prev else 1
    src_state = prev[-1][1] if prev else None
    date = datetime.date.today().isoformat()
    safe = re.sub(r"[^A-Za-z0-9 _.-]", "", title).strip()[:40] or "build"
    dest = os.path.join(ROOT, "%03d %s %s" % (num, date, safe))
    if os.path.exists(dest): sys.exit("exists already: " + dest)
    t0 = time.time()
    kept = {}
    if src_state:
        for name in KEEP:
            p = os.path.join(src_state, name)
            if os.path.exists(p): kept[name] = open(p, "rb").read()
        for name in KEEP_AS_YOURS:
            p = os.path.join(src_state, name)
            if os.path.exists(p): kept[name + ".yours"] = open(p, "rb").read()
    old_inis = {}
    for name in PLUGIN_INIS:
        p = os.path.join(src_state or "", "scripts", name)
        if src_state and os.path.exists(p): old_inis[name] = open(p, "rb").read()
    os.makedirs(ROOT, exist_ok=True)
    shutil.copytree(FRESH, dest)
    shutil.copytree(SETUP, dest, dirs_exist_ok=True)
    if "Hitman.sav" not in kept and os.path.exists(TEST_SAV): shutil.copy2(TEST_SAV, os.path.join(dest, "Hitman.sav"))
    args = [EXE, dest] + (["--contracts", CONTRACTS] if os.path.isdir(CONTRACTS) else [])
    r = subprocess.run(args, cwd=PKG, input="\n", capture_output=True, text=True, timeout=1200)
    out = (r.stdout + r.stderr).strip()
    if "Installed" not in out: sys.exit("install failed:\n" + out[-2000:])
    crouch = [l for l in out.splitlines() if l.startswith("Crouch walk:")]
    for name, data in kept.items(): open(os.path.join(dest, name), "wb").write(data)
    ini_p = os.path.join(dest, "scripts", "c47menu.ini")        # playtest builds: the debug mode is ON (F12 snapshot, Ctrl+F12 overlay)
    if os.path.exists(ini_p):
        t = open(ini_p, "rb").read()
        open(ini_p, "wb").write(t.replace(b"PlaytestDebug=0", b"PlaytestDebug=1"))
    saved_inis = []
    for name, data in old_inis.items():
        newp = os.path.join(dest, "scripts", name)
        if os.path.exists(newp) and open(newp, "rb").read() != data and data != built_ini(name):
            open(newp + ".yours", "wb").write(data); saved_inis.append(name + ".yours")
    os.makedirs(PREV_BUILD, exist_ok=True)
    for name in PLUGIN_INIS:
        p = os.path.join(dest, "scripts", name)
        if os.path.exists(p): shutil.copy2(p, os.path.join(PREV_BUILD, name))
    readme = os.path.join(PKG, "README.txt")
    if os.path.exists(readme): shutil.copy2(readme, os.path.join(dest, "README - Remastered and Restored.txt"))
    if os.path.exists(CHECKLIST): shutil.copy2(CHECKLIST, os.path.join(dest, "PLAYTEST CHECKLIST.txt"))
    head = git("rev-parse", "--short", "HEAD")
    prev_commit = ""
    if src_state and os.path.exists(os.path.join(src_state, "BUILD.txt")):
        prev_commit = open(os.path.join(src_state, "BUILD.txt")).read().split()[0]
    changes = git("log", "--no-merges", "--format=%s", "%s..HEAD" % prev_commit).splitlines() if prev_commit else []
    open(os.path.join(dest, "BUILD.txt"), "w").write("%s  built %s\n" % (head or "-", time.strftime("%Y-%m-%d %H:%M")))
    write_notes(dest, num, date, safe, check_section(), changes)
    shortcut(os.path.join(dest, "Launch Hitman Codename 47.lnk"), dest)
    shortcut(latest_lnk(num), dest)
    update_index()
    print("playtest %03d ready in %.0f s: %s" % (num, time.time() - t0, dest))
    print("  kept from playtest %s: %s" % (os.path.basename(src_state) if src_state else "-", ", ".join(kept) or "nothing (first one)"))
    for l in crouch: print("  " + l)
    if saved_inis: print("  your edited plugin settings kept as scripts\\" + ", scripts\\".join(saved_inis))
    print("  start it with: %s (notes: %s)" % (os.path.basename(latest_lnk(num)), os.path.basename(side_notes(num))))
    if check:
        env = dict(os.environ, C47_GAME=dest)
        r = subprocess.run([sys.executable, os.path.join("re", "smoke.py"), "all", "--secs", "20", "--lock", "--jobs", "4"],
                           cwd=HERE, env=env)
        sys.exit(r.returncode)

def migrate():
    """One time: move the old fixed-name copies into playtests/ (oldest first), with notes, and repoint shortcuts."""
    have = [(n, l) for n, l in OLD_COPIES if os.path.isdir(os.path.join(C47, n))]
    if not have: sys.exit("nothing to migrate")
    # only games started FROM these folders matter (headless test games run from build/)
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='hitman.exe'\" | ForEach-Object { $_.ExecutablePath }"],
                       capture_output=True, text=True)
    running = [p.strip().lower() for p in r.stdout.splitlines() if p.strip()]
    for n, _ in have:
        if any(p.startswith(os.path.join(C47, n).lower() + "\\") for p in running):
            sys.exit("a game is running from %s - close it first (folders can't move while in use)" % n)
    titles = {"Hitman Codename 47 PLAYTEST": "morning", "Hitman Codename 47 PLAYTEST NEW": "midday crouch"}
    notes = {"Hitman Codename 47 PLAYTEST":
                 "Build of the morning of 2026-11-30 (checkpoints with disguises, widescreen menus, controller, F9 restart,"
                 " graphics menu, sprint, fibre wire camera ...). No crouch. See PLAYTEST CHECKLIST.txt items A-N.",
             "Hitman Codename 47 PLAYTEST NEW":
                 "Build of 2026-11-30 midday: hold-Ctrl crouch (from your Contracts), checkpoints keep items + spare ammo."}
    os.makedirs(ROOT, exist_ok=True)
    num = (playtests()[-1][0] + 1) if playtests() else 1
    for name, lnk in have:
        src = os.path.join(C47, name)
        # when the copy was built (its scripts folder; hitman.exe keeps GOG's original file date)
        date = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(os.path.join(src, "scripts"))))
        dest = os.path.join(ROOT, "%03d %s %s" % (num, date, titles.get(name, "build")))
        shutil.move(src, dest)
        sec = check_section() if name.endswith("NEW") else ""
        write_notes(dest, num, date, titles.get(name, "build"), sec, [], base_note=notes.get(name, ""))
        open(os.path.join(dest, "BUILD.txt"), "w").write("-  (built before playtest numbering; moved %s)\n" % time.strftime("%Y-%m-%d %H:%M"))
        shortcut(os.path.join(dest, "Launch Hitman Codename 47.lnk"), dest)
        old_lnk = os.path.join(C47, lnk)
        if os.path.exists(old_lnk): os.remove(old_lnk)
        print("moved %s -> playtests/%s" % (name, os.path.basename(dest)))
        num += 1
    shortcut(LATEST_LNK, playtests()[-1][1])
    update_index()
    print("index: playtests/README.md; latest: Play latest playtest.lnk")

def main():
    a = sys.argv[1:]
    if a[:1] == ["new"] and len(a) >= 2 and not a[1].startswith("--") and set(a[2:]) <= {"--check"}:
        return new(a[1], "--check" in a)
    if a == ["migrate"]: return migrate()
    sys.exit(__doc__.strip() + "\n\nusage: make_playtest.py new \"<short title>\" [--check]  |  migrate")

if __name__ == "__main__":
    main()
