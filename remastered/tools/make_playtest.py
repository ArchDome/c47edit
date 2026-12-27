"""Numbered, dated playtest builds for hand playtesting - the latest mod exactly as a player would install it.

python make_playtest.py new "<short title>" [--check]
    -> C47/playtests/NNN YYYY-MM-DD <short title>/  (NNN = next number)
  1. fresh GOG copy + mod/setup on top (your widescreen fix + ASI loader, Hitman.ini/.cfg)
  2. the PACKAGED Nexus installer's command-line install on it (features.ini as packaged) - what a player gets; with
     --contracts pointing at your own Hitman: Contracts (other ioi games/) so the crouch animations are added
  3. your state from the previous playtest: Hitman.sav, Hitman.cfg, c47_checkpoint.bin; its Hitman.ini as
     Hitman.ini.yours; hand-edited plugin inis as scripts/*.ini.yours
  4. PLAYTEST NOTES.txt in the folder: what's new + what to check (the "CHECK THIS BUILD FIRST" section of
     tasks/PLAYTEST CHECKLIST.txt) + the change list since the previous playtest (local git log); the full checklist and
     the mod README next to it; BUILD.txt = the git commit it was built from
  5. playtests/README.md = the index of every playtest (number, date, title, highlights, folder); shortcut
     C47/"Play latest playtest.lnk" + "Launch Hitman Codename 47.lnk" inside the folder
  --check  afterwards boot every level headless from a COPY of the new playtest (re/smoke.py, ~1 min; the check
           never writes into the playtest folder)
python make_playtest.py quick "<short title>" [--preset <name>] [--check]
    the same playtest without a full ship: when the build inputs are unchanged since the last green ship
    (ship_state.json; notes / tests / presets don't count) its package is reused after a 15 s sanity check;
    otherwise ship.py --no-backup runs first (resumes build steps, only changed tests). --preset <name>
    (tools/presets/playtest: suspicion[.stock|.forgiving|.harder], controller, graphics, saves; default: the
    preset of the last playtest, from its playtest-preset.txt)
    installs with that preset's switches. Every playtest gets playtest-preset.txt + "Apply preset.bat": change
    the preset there and re-apply on the same build (playtest_preset.py), no rebuild.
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
CONTRACTS = next((p for p in (os.path.join(C47, t, "Hitman Contracts") for t in ("other ioi games", "other hitman titles"))
                  if os.path.isdir(p)), os.path.join(C47, "other ioi games", "Hitman Contracts"))   # folder renamed 12/2026
LATEST_LNK = os.path.join(C47, "Play latest playtest.lnk")   # only migrate() still uses it
NEXT = os.path.join(C47, "tasks", "PLAYTEST NEXT.txt")     # curated per build: needs your eye / pending your OK
def latest_lnk(num): return os.path.join(C47, "Play playtest %03d.lnk" % num)
def side_notes(num): return os.path.join(C47, "Playtest %03d - what to test.txt" % num)
KEEP = ("Hitman.sav", "Hitman.cfg", "c47_checkpoint.bin",   # player state that carries over
        os.path.join("scripts", "h47.ini"))                 # + the screen size picked in Options > Graphics (widescreen fix)
KEEP_AS_YOURS = ("Hitman.ini",)                      # rewritten by the installer: the old one is kept as <name>.yours
PLUGIN_INIS = ("c47menu.ini", "c47hud.ini", "c47turn.ini", "c47gfx.ini")   # c47gfx.ini: Antigravity 12-25
MUSIC_START = 90                                     # Hitman.cfg MusicVol a new playtest starts with when it would be 0 (Q29)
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

def curated_next(num):
    """tasks/PLAYTEST NEXT.txt, only when its first line says "FOR PLAYTEST <num>" (owner 2026-12-06: the notes carried
    playtest 008's list for weeks). Returns the text without that line, or ""."""
    if not os.path.exists(NEXT): return ""
    t = open(NEXT, encoding="utf-8", errors="replace").read().strip().splitlines()
    m = re.match(r"\s*FOR PLAYTEST (\d{3})", t[0]) if t else None
    return "\n".join(t[1:]).strip() if m and int(m.group(1)) == num else ""

FEEDBACK = ["HOW TO SEND FEEDBACK", "-" * 60,
            "- Press F12 at the moment something looks wrong: it saves a screenshot + what the game was doing (Feedback folder).",
            "- Then tell me the item number from the list above and one line: OK, or what looked wrong.",
            "- A crash writes Feedback\\crash_<time>.txt by itself; just say roughly when it happened."]
SKIP_CHANGE = re.compile(r"^(Merge |FIXES|usage|WINDOW_LOG|PLAYTEST NEXT|Restore line endings|tests?:|notes?:|ROADMAP)", re.I)

def write_notes(dest, num, date, title, section, changes, base_note=""):
    lines = ["PLAYTEST %03d - %s - %s" % (num, date, title), "=" * 60, ""]
    eyes = curated_next(num)
    lines += ["WHAT I NEED YOUR EYES ON", "-" * 60,
              eyes or "(no list written for this build - tell me anything that looks or feels wrong)", ""]
    lines += FEEDBACK + [""]
    shown = [c for c in changes if not SKIP_CHANGE.match(c)]
    if shown:
        lines += ["EVERYTHING ELSE THAT CHANGED (short, from the build history)", "-" * 60] + ["  - " + c for c in shown[:30]]
        if len(shown) > 30: lines += ["  ... and %d more (git log)" % (len(shown) - 30)]
        lines += [""]
    if base_note:
        lines += ["BUILD DETAILS (for Claude - you can skip this part)", "-" * 60, base_note, ""]
    lines += ["Full list of everything ever added: PLAYTEST CHECKLIST.txt in this folder."]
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

def apply_bat(dest):
    """'Apply preset.bat' in the playtest: applies the preset named in playtest-preset.txt (playtest_preset.py)."""
    open(os.path.join(dest, "Apply preset.bat"), "w", newline="\r\n").write(
        "@echo off\nrem Applies the preset named in playtest-preset.txt to this playtest (close the game first).\n"
        "set C47_PRESET_PAUSE=1\n\"%s\" \"%s\" apply \"%%~dp0.\"\nif errorlevel 1 pause\n"
        % (sys.executable, os.path.join(HERE, "playtest_preset.py")))

def last_preset():
    """The preset the newest playtest uses (first line of its playtest-preset.txt), or "none". Playtest 041 was made
    with the default "none" while 040 ran playtest023: the owner played without throwing, the live timer and the
    suspicion bar (2026-12-22). So a new playtest keeps the last one's preset unless --preset says otherwise."""
    prev = playtests()
    if not prev: return "none"
    try: name = open(os.path.join(prev[-1][1], "playtest-preset.txt"), encoding="utf-8").readline().strip()
    except OSError: return "none"
    return name or "none"

def new(title, check, preset=None, note=""):
    import playtest_preset as PP
    if preset is None:
        name = last_preset(); print("preset: %s (the last playtest's; --preset to change)" % name, flush=True)
        preset = PP.load(name)
    pr = preset
    if not os.path.exists(EXE): sys.exit("no packaged installer - run ship.py / package_nexus.py first")
    prev = playtests()
    num = (prev[-1][0] + 1) if prev else 1
    # this playtest's own installer: hard links to the package (presets re-install THIS build with other switches)
    inst = PP.link_installer(PKG, num)
    feats = None
    if inst:
        feats = PP.features_text(PP.packaged_features(inst), pr); PP.write_features(inst, feats)
    elif pr["features"]: sys.exit("preset %s needs an installer copy (hard links on J:) - none could be made" % pr["name"])
    src_state = prev[-1][1] if prev else None
    date = datetime.date.today().isoformat()
    safe = re.sub(r"[^A-Za-z0-9 _.-]", "", title).strip()[:40].rstrip(" .") or "build"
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
    out = PP.run_installer(inst or PKG, dest, CONTRACTS)
    crouch = [l for l in out.splitlines() if l.startswith("Crouch walk:")]
    for name, data in kept.items(): open(os.path.join(dest, name), "wb").write(data)
    # playtest 030 ("why does it say only 8 channels?"): the installer raised Hitman.cfg <Sound NumBuffers> to 16 (switch
    # sound_channels: it leaves Hitman.cfg.NumBuffers_before_RemasteredRestored), and the line above put the previous
    # playtest's Hitman.cfg (8, from before that switch) back over it. Keep the player's file, with the installer's 16.
    cfg = os.path.join(dest, "Hitman.cfg")
    if "Hitman.cfg" in kept and os.path.exists(os.path.join(dest, "Hitman.cfg.NumBuffers_before_RemasteredRestored")):
        t = open(cfg, encoding="latin-1", newline="").read(); m = re.search(r'NumBuffers="(\d+)"', t)
        if m and int(m.group(1)) < 16:
            open(cfg, "w", encoding="latin-1", newline="").write(t.replace(m.group(0), 'NumBuffers="16"', 1))
            print("Hitman.cfg: NumBuffers %s -> 16 (the installer's sound_channels)" % m.group(1))
    if music_on(cfg): print("Hitman.cfg: MusicVol 0 -> %d (a new playtest never starts with the music off)" % MUSIC_START)
    # the owner's own sound files never go into the packaged installer (DeathJingle: HitmanAudioTool Cool Sounds;
    # LoadScreen: load_theme, rendered from the game's Music/Main): build_mod puts them in build/release - copy them in
    for snd in ("DeathJingle.wav", "LoadScreen.wav"):
        sp = os.path.join(C47, "build", "release", "Sounds", snd)
        if os.path.exists(sp):
            os.makedirs(os.path.join(dest, "Sounds"), exist_ok=True); shutil.copy2(sp, os.path.join(dest, "Sounds", snd))
    PP.own_sounds(dest, feats or open(os.path.join(PKG, "features.ini"), encoding="utf-8").read())     # fight_music
    ini_p = os.path.join(dest, "scripts", "c47menu.ini")        # playtest builds: the debug mode is ON (F12 snapshot, Ctrl+Shift+F12 overlay)
    if os.path.exists(ini_p):
        t = open(ini_p, "rb").read()
        open(ini_p, "wb").write(t.replace(b"PlaytestDebug=0", b"PlaytestDebug=1"))
    saved_inis = []
    for name, data in old_inis.items():
        newp = os.path.join(dest, "scripts", name)
        if os.path.exists(newp) and open(newp, "rb").read() != data and data != built_ini(name):
            open(newp + ".yours", "wb").write(data); saved_inis.append(name + ".yours")
    # the preset's plugin keys (its switches were in the install above); before PREV_BUILD, so the next playtest
    # doesn't take them for your own edits
    PP.write_state(dest, {"installer": inst, "contracts": CONTRACTS if os.path.isdir(CONTRACTS) else None, "features": feats})
    PP.apply(dest, pr["name"], installed=True)
    apply_bat(dest)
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
    pnote = ("PRESET: " + PP.describe(pr) + "\n  To switch: edit playtest-preset.txt in the game folder, close the game,"
             " double-click \"Apply preset.bat\" (same build, no rebuild).")
    tex_cfg = pr["inis"].get("c47gfx.ini", {}).get("Render", {})
    if tex_cfg.get("TextureReplace") == "1":            # upscaled textures: scripts\<TextureFolder> in the game folder
        tdir = os.path.join(dest, "scripts", tex_cfg.get("TextureFolder", "textures"))
        # the packaged installer has no textures: the pack comes from here, with this playtest's own texture switches (fine_dirt, smooth_signs ...)
        PP.own_textures(dest, pr, feats or open(os.path.join(PKG, "features.ini"), encoding="utf-8").read())
        n = sum(len(fs) for _, _, fs in os.walk(tdir)) if os.path.isdir(tdir) else 0
        pnote += ("\n  Upscaled textures: %d files in scripts\\%s." % (n, os.path.basename(tdir)) if n else
                  "\n  Upscaled textures: NONE in this playtest - mod/assets/textures is missing (tools/c47_textures.py fills it"
                  " from source-art/textures/upscaled), so TextureReplace=1 changes nothing yet.")
    guide = PP.guide_text(pr) if pr else ""
    if guide: pnote += "\n\n" + guide
    tune = PP.tune_text(dest, pr)
    if tune: pnote += "\n\n" + tune
    write_notes(dest, num, date, safe, check_section(), changes, base_note="\n".join(x for x in (note, pnote) if x))
    shortcut(os.path.join(dest, "Launch Hitman Codename 47.lnk"), dest)
    shortcut(latest_lnk(num), dest)
    update_index()
    print("playtest %03d ready in %.0f s: %s" % (num, time.time() - t0, dest))
    print("  kept from playtest %s: %s" % (os.path.basename(src_state) if src_state else "-", ", ".join(kept) or "nothing (first one)"))
    for l in crouch: print("  " + l)
    if saved_inis: print("  your edited plugin settings kept as scripts\\" + ", scripts\\".join(saved_inis))
    print("  start it with: %s (notes: %s)" % (os.path.basename(latest_lnk(num)), os.path.basename(side_notes(num))))
    if check:
        sys.exit(check_copy(dest))

def music_on(cfg):
    """Playtest 041 started with the music off: it kept 040's Hitman.cfg, whose <Sound MusicVol="0"> the game wrote when
    040 was quit on 12-19 11:11 (the owner muted the music back in playtest 022). Owner 12-22: music at 90% on start. A
    carried MusicVol of 0 becomes MUSIC_START; any other value is the player's choice and stays. True when changed."""
    if not os.path.exists(cfg): return False
    t = open(cfg, encoding="latin-1", newline="").read()
    m = re.search(r'(<Sound\b[^>]*\bMusicVol=")(\d+)(")', t)
    if not m or int(m.group(2)) > 0: return False
    open(cfg, "w", encoding="latin-1", newline="").write(t[:m.start()] + m.group(1) + str(MUSIC_START) + m.group(3) + t[m.end():])
    return True

def check_copy(dest, run=None, work=None):
    """--check: boot every level headless (re/smoke.py), on a COPY of the new playtest. Run on the playtest itself, the
    muted test games wrote into the owner's folder (Hitman.cfg, Hitman.sav, Feedback/startup_*.txt; Antigravity audit
    12-22, Q29). The copy goes to build/playtest_check (J:) and is deleted afterwards. Returns smoke.py's exit code.
    run: the function that runs smoke (a test passes a fake one)."""
    work = work or os.path.join(C47, "build", "playtest_check")
    shutil.rmtree(work, ignore_errors=True)
    game = os.path.join(work, os.path.basename(dest))
    print("check: copying the playtest to %s (the check never runs in your folder)..." % work, flush=True)
    shutil.copytree(dest, game)
    try:
        cmd = [sys.executable, os.path.join("re", "smoke.py"), "all", "--secs", "20", "--lock", "--jobs", "4"]
        env = dict(os.environ, C47_GAME=game)
        if run: return run(cmd, game, env)
        return subprocess.run(cmd, cwd=HERE, env=env).returncode
    finally:
        shutil.rmtree(work, ignore_errors=True)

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

GREEN = ("build", "sanity", "package", "install-check", "test")    # the ship steps a reusable package needs
QUICK_TEST_BUDGET = int(os.environ.get("C47_QUICK_TEST_BUDGET", "900"))   # quick's test step: no test starts after it
PACKAGE_ROOTS = ("build_mod.py", "build_plugins.py", "package_nexus.py", os.path.join("installer", "c47rr_install.py"),
                 os.path.join("re", "sanity.py"))

def package_irrelevant(paths):
    """True when none of these changed paths can change the package or the sanity check: ship.non_build() paths, and
    tools/*.py outside the python import closure of the build / package / installer / sanity scripts (e.g. the test
    harness re/headless.py). Every rr_* / c47_* module counts (package_nexus bundles them all); so do mod/, plugins/
    and any non-.py file."""
    import ship
    sys.path.insert(0, os.path.join(HERE, "tests")); import testdeps
    closure = set()
    for r in PACKAGE_ROOTS: closure |= {os.path.normcase(os.path.abspath(p)) for p in testdeps.py_closure(os.path.join(HERE, r))}
    closure.discard(os.path.normcase(os.path.join(HERE, "re", "headless.py")))  # sanity's game runner: sanity itself reruns
    for p in paths:
        if ship.non_build(p): continue
        q = p.replace("\\", "/")
        if not (q.startswith("tools/") and q.endswith(".py")): return False
        b = os.path.basename(q)
        if b.startswith(("rr_", "c47_")) or os.path.normcase(os.path.abspath(os.path.join(C47, q))) in closure: return False
    return True

ACCEPTED = os.path.join(HERE, "test-results", "quick_accepted.json")   # the last quick ship accepted NOT FULLY GREEN

def reuse_accepted(st, tree, known):
    """True when the last ship is a quick ship accepted NOT FULLY GREEN (ACCEPTED), no ship ran since (ship_state is
    still that tree, its build steps done), the changes since are package-irrelevant (presets, notes ...), the package
    is there, and this run's --known-fail covers that ship's. Then a preset-only playtest needs no new ship."""
    import ship
    try: acc = __import__("json").load(open(ACCEPTED))
    except (OSError, ValueError): return False
    if not (tree and acc.get("tree") and st.get("tree") == acc["tree"] and os.path.exists(EXE)): return False
    if not all(s in st.get("done", []) for s in GREEN if s != "test"): return False
    if not set(acc.get("known", [])) <= set(known): return False
    if acc["tree"] == tree: return True
    ch = ship.changed_paths(acc["tree"], tree)
    return ch is not None and package_irrelevant(ch)

def quick(title, preset, check, known=(), must=(), top=""):
    """A playtest without a full ship when the build inputs haven't changed since the last green ship."""
    import ship, playtest_preset as PP
    if not preset:                                         # default: the last playtest's preset (last_preset)
        preset = last_preset(); print("preset: %s (the last playtest's; --preset to change)" % preset, flush=True)
    pr = PP.load(preset)                                   # an unknown preset fails here, before anything runs
    tree = ship.tree_hash()
    st = {}
    try: st = __import__("json").load(open(ship.STATE))
    except (OSError, ValueError): pass
    done = st.get("done", []) if tree else []
    ch = [] if st.get("tree") == tree else ship.changed_paths(st.get("tree"), tree)
    if ch: print("changed since that ship (%d): %s" % (len(ch), ", ".join(ch[:6]) + (" ..." if len(ch) > 6 else "")))
    if tree and all(s in done for s in GREEN) and ch is not None and package_irrelevant(ch) and os.path.exists(EXE):
        print("build inputs unchanged since the green ship of %s: reusing its package; sanity check (~15 s)..."
              % st.get("t", "?"), flush=True)
        r = subprocess.run([sys.executable, os.path.join("re", "sanity.py")], cwd=HERE)
        if r.returncode: sys.exit("sanity FAILED - no playtest")
        note = "QUICK BUILD: the package of the green ship of %s (tree %s), unchanged since; sanity check OK." % (st.get("t", "?"), tree)
    elif reuse_accepted(st, tree, known):
        acc = __import__("json").load(open(ACCEPTED))
        print("build inputs unchanged since the quick ship of %s that was accepted NOT FULLY GREEN (its known / cut tests "
              "are in --known-fail or were cut): reusing its package; sanity check (~15 s)..." % acc.get("t", "?"), flush=True)
        r = subprocess.run([sys.executable, os.path.join("re", "sanity.py")], cwd=HERE)
        if r.returncode: sys.exit("sanity FAILED - no playtest")
        note = acc["note"] + "\n  (package reused from that quick ship of %s; sanity check OK)" % acc.get("t", "?")
    else:
        why = ("the last ship of this tree didn't finish green" if st.get("tree") == tree or done
               else "build inputs changed since the last ship (or none recorded)")
        print("%s: ship.py --no-backup (only the changed tests run, --known-fail ones not at all, no test starts after "
              "%d s; build steps resume where possible)..." % (why, QUICK_TEST_BUDGET), flush=True)
        # run_all.py (the ship's test step) reads these: the known failures don't run, and the test step is capped.
        # Either makes the test step exit 1, so ship_state never records it as green; the checks below accept that.
        env = dict(os.environ, C47_TEST_EXCLUDE=",".join(known), C47_TEST_BUDGET=str(QUICK_TEST_BUDGET),
                   C47_TEST_MUST=",".join(must))
        t_ship = time.time()
        r = subprocess.run([sys.executable, "ship.py", "--no-backup"], cwd=HERE, env=env)
        note = "QUICK BUILD: shipped first (tree %s; only changed tests ran - every other test passed with these inputs before)." % tree
        if r.returncode:
            # only the test step may fail, and only by not running everything: KNOWN (--known-fail) or CUT (budget)
            # rows. Any FAIL row (a test, compile or smoke) means no playtest.
            try: st = __import__("json").load(open(ship.STATE))
            except (OSError, ValueError): st = {}
            pre = [s for s in GREEN if s != "test"]
            lr = os.path.join(HERE, "test-results", "last_run.txt")
            if not (st.get("tree") == tree and all(s in st.get("done", []) for s in pre)
                    and os.path.exists(lr) and os.path.getmtime(lr) >= t_ship - 2):   # this ship's (file times lag time.time() a little)
                sys.exit("ship failed before / outside the test step - no playtest")
            rows = open(lr, encoding="utf-8").read().splitlines()
            col = lambda st_: [l.split()[4] for l in rows if l.split()[:1] == [st_] and len(l.split()) > 4]
            name = lambda p: os.path.basename(p).replace(".py", "")
            fails, kn, cut = col("FAIL"), col("KNOWN"), col("CUT")
            if fails: sys.exit("ship failed - no playtest (FAIL: %s)" % ", ".join(map(name, fails)))
            if not (kn or cut): sys.exit("ship failed - no playtest (test step failed without a FAIL row: see last_run.txt)")
            note += "\nNOT FULLY GREEN:"
            if kn: note += "\n  not run, known failures (--known-fail): " + ", ".join(map(name, kn))
            if cut: note += "\n  not run, test budget of %d s used up (they run on the next ship): %s" % (
                QUICK_TEST_BUDGET, ", ".join(map(name, cut)))
            note += "\n  Every test that did run passed."
            print("no test failed; %d known not run, %d cut: making the playtest anyway" % (len(kn), len(cut)))
            __import__("json").dump({"tree": tree, "known": sorted(known), "note": note, "t": time.strftime("%Y-%m-%d %H:%M")},
                                    open(ACCEPTED, "w"))
        if must:                      # say how each must-run test ended (PASS / FLAKY / SKIP = unchanged since its pass)
            lr = os.path.join(HERE, "test-results", "last_run.txt")
            rows = open(lr, encoding="utf-8").read().splitlines() if os.path.exists(lr) else []
            def how(m):
                row = next((l for l in rows if os.path.join("tests", m + ".py") in l and l[:5].strip()), "")
                return row.split()[0] if row else ("PASS" if r.returncode == 0 else "?")
            note += "\nMUST-RUN tests (never cut): " + ", ".join("%s %s" % (m, how(m)) for m in must)
    if must and "MUST-RUN" not in note:
        note += "\nMUST-RUN tests: not run by this quick (package reused; they ran with the ship whose package this is)."
    if top: note = top + "\n" + note
    new(title, check, preset=pr, note=note)

def main():
    a = sys.argv[1:]
    if a[:1] == ["new"] and len(a) >= 2 and not a[1].startswith("--") and set(a[2:]) <= {"--check"}:
        return new(a[1], "--check" in a)
    if a[:1] == ["quick"] and len(a) >= 2 and not a[1].startswith("--"):
        rest = a[2:]; opts = {"--preset": "", "--known-fail": "", "--must-run": "", "--note": ""}
        for o in opts:
            if o in rest:
                i = rest.index(o)
                if i + 1 >= len(rest): sys.exit(o + " needs a value")
                opts[o] = rest[i + 1]; rest = rest[:i] + rest[i + 2:]
        lst = lambda o: [k.strip().replace(".py", "") for k in opts[o].split(",") if k.strip()]
        known, must = lst("--known-fail"), lst("--must-run")
        missing = [m for m in must if not os.path.exists(os.path.join(HERE, "tests", m + ".py"))]
        if missing: sys.exit("--must-run: no such test: " + ", ".join(missing))
        if set(rest) <= {"--check"}:
            return quick(a[1], opts["--preset"], "--check" in rest, known, must, opts["--note"])
    if a == ["migrate"]: return migrate()
    sys.exit(__doc__.strip() + "\n\nusage: make_playtest.py new \"<short title>\" [--check]  |  "
             "quick \"<short title>\" [--preset <name>] [--known-fail a,b] [--must-run a,b] [--note \"text\"] [--check]"
             "  |  migrate")

if __name__ == "__main__":
    main()
