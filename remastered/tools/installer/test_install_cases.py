"""Static test (no game, no packaged exe, ~10 s): the installer's install / update / uninstall flow on a tiny fake game
folder, with a fake build_mod that "builds" a release of a few files. What a player meets beyond the one clean install
test_install_cli.py covers:

  settings      an update keeps the values the player changed in the plugins' ini files (Options menu keys, subtitles,
                the settings window's boxes), takes the new version's new keys and changed defaults; a plain reinstall
                with nothing changed gives the release file byte for byte
  original      a file the release overwrites that is NOT on the installer's backup list is backed up first, so
                uninstall puts it back (it was recorded as "added" and uninstall deleted the player's original)
  update        install v1, install v2 (one file dropped, one new): the backup still holds the originals (not modded
                files); uninstall after the update, and a second uninstall, give the original folder
  never         Uninstall on a copy the mod was never installed in: nothing changes (it made a backup folder, and the
                later first install then skipped its first-install steps)
  cut_backup    an install cut off while copying an original into the backup: the next run must not take the half
                file for the original
  cut_install   an install cut off while copying the mod's files in, then uninstall: nothing of the mod is left
  backup_gone   the backup folder deleted while the mod is installed: install / uninstall refuse (the files there
                are the mod's now, not the originals) and change nothing
  leftovers     a cut-off run's work folder and half-copied files are removed by the next run
  disk_full     too little free space on the game's drive: install refuses before it starts, nothing changed
  antivirus     a file of the download's data folder gone or damaged (quarantined DLL, cut-off extraction): install
                refuses with the file names; a plugin deleted right after the install copied it: no "Installed", a
                message naming it
  running       hitman.exe in use (the game running): install refuses with a plain message and changes nothing
  readonly      game files with the read-only attribute (copied from a CD): install and uninstall still work
  no_write      a game folder Windows won't let us write (Program Files without admin): a plain message, nothing changed
  args          "installer --uninstall <folder>" uses that folder; a folder without hitman.exe is refused (never
                another copy quietly, never a prompt)
  extracted     the exe run without its data folder (straight out of the .zip): a plain "extract first" message and
                no backup folder made
  unicode_path  a game folder with spaces and non-ASCII letters ("Spiele/Hitman Österreich Хитман"): install, update,
                uninstall give the original folder
  gui           the installer window: closing it during an install is refused (it stopped the install half way);
                started without its data folder it shows a message instead of vanishing (its console is hidden)
  launcher_log  the settings window (Setup.exe, no console) leaves no C47Settings.log in the game folder; uninstall
                removes one an older version left

python installer/test_install_cases.py [case ...]     exit code 0 = pass
Each case was checked to FAIL on the installer before its fix (tasks/notes/a3-installer.md).
"""
import ctypes, os, shutil, subprocess, sys, types, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "launcher"))
ROOT = os.path.join(C47, "build", "tmp_install_cases")
os.environ["C47RR_CONTRACTS"] = "none"
import c47rr_install as I
WORK_PREFIX, PART = "_c47rr_work_", ".c47rr_part"      # (literal: the cases also run against an installer from before the fixes)

# ---------------------------------------------------------------- the fake build
RELEASE_FILES = {}                     # rel -> bytes: what the fake build_mod "builds"
B = types.ModuleType("build_mod")
B.LOG = []
B.on = lambda key: False
def _fake_main():
    for rel, data in RELEASE_FILES.items():
        p = os.path.join(B.RELEASE, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(data)
    open(os.path.join(B.RELEASE, "BUILD_LOG.txt"), "w").write("fake build\n")
B.main = _fake_main
sys.modules["build_mod"] = B

def zip_bytes(text):
    import io
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z: z.writestr(zipfile.ZipInfo("a.txt", (2000, 12, 1, 0, 0, 0)), text)
    return b.getvalue()

def setup_package():
    data = os.path.join(ROOT, "pkg", "data")
    os.makedirs(os.path.join(data, "assets"), exist_ok=True); os.makedirs(os.path.join(data, "handmade"), exist_ok=True)
    open(os.path.join(data, "assets", "x.txt"), "w").write("asset")
    feats = os.path.join(ROOT, "pkg", "features.ini")
    open(feats, "w").write("[base]\ncrouch_walk = no\n")
    I.DATA, I.FEATURES = data, feats

def make_game(name):
    g = os.path.join(ROOT, name)
    if os.path.exists(g): rmtree(g)
    for rel, data in {"hitman.exe": b"MZ game", "C1_HongKong/C1_1.zip": zip_bytes("original level"),
                      "Sounds/Other.wav": b"original sound", "Setup.exe": b"MZ setup"}.items():
        p = os.path.join(g, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(data)
    return g

def rmtree(p):
    def onerr(f, q, e):
        os.chmod(q, 0o666); f(q)
    shutil.rmtree(p, onerror=onerr)

def tree(g, skip_backup=True):
    out = {}
    for d, ds, fs in os.walk(g):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), g).replace("\\", "/")
            if skip_backup and rel.startswith(I.BACKUP_NAME + "/"): continue
            out[rel] = open(os.path.join(d, f), "rb").read()
    return out

def ini_get(text, sec, key):
    """The value Windows' GetPrivateProfileString reads (first [sec], first key=), or None."""
    cur = None; seen = set()
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("["):
            cur = s[1:s.index("]")].strip().lower() if "]" in s else None
            if cur in seen: cur = "\0dup"
            elif cur: seen.add(cur)
        elif cur == sec.lower() and "=" in s and s.split("=", 1)[0].strip().lower() == key.lower():
            return s.split("=", 1)[1].strip()
    return None

def rd(g, rel): return open(os.path.join(g, rel), "rb").read()
def quiet(fn, *a, **k):
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()) as out: r = fn(*a, **k)
    return r, out.getvalue()

V1 = {"scripts/c47menu.asi": b"plugin v1", "scripts/c47menu.ini": b"; menu\r\n[Menu]\r\nSubtitles=0\r\nDragKey=0\r\nOld=1\r\n",
      "C1_HongKong/C1_1.zip": zip_bytes("modded level v1"), "Sounds/Other.wav": b"modded sound", "Setup.exe": b"MZ settings window"}
V2 = {"scripts/c47menu.asi": b"plugin v2",
      "scripts/c47menu.ini": b"; menu v2\r\n[Menu]\r\nSubtitles=0\r\nDragKey=17\r\nNewKey=5\r\n\r\n[Armory]\r\nC1=a\r\n",
      "scripts/c47new.asi": b"new plugin", "C1_HongKong/C1_1.zip": zip_bytes("modded level v2"), "Setup.exe": b"MZ settings window 2"}

V1_LISTED = {k: v for k, v in V1.items() if k != "Sounds/Other.wav"}    # only files on the installer's own backup list

def run_install(g, files, uninstall=False):
    RELEASE_FILES.clear(); RELEASE_FILES.update(files)
    return quiet(I.install, g, uninstall)

# ---------------------------------------------------------------- the cases
def case_settings(say):
    g = make_game("settings"); run_install(g, V1)
    ini = os.path.join(g, "scripts", "c47menu.ini")
    t = rd(g, "scripts/c47menu.ini").decode("latin-1")
    t = t.replace("Subtitles=0", "Subtitles=1") + "[HUD]\r\nCenterDot=1\r\n"       # Options menu: subtitles on; a key the plugin wrote
    open(ini, "wb").write(t.encode("latin-1"))
    run_install(g, V2)
    t2 = rd(g, "scripts/c47menu.ini").decode("latin-1")
    say(ini_get(t2, "Menu", "Subtitles") == "1", "update: the player's Subtitles=1 kept")
    say(ini_get(t2, "Menu", "DragKey") == "17" and ini_get(t2, "Menu", "NewKey") == "5" and ini_get(t2, "Armory", "C1") == "a",
        "update: the new version's changed default and new keys arrive")
    say(ini_get(t2, "HUD", "CenterDot") == "1", "update: a key the plugin wrote at run time kept")
    say(t2.startswith("; menu v2\r\n") and "\n" not in t2.replace("\r\n", ""), "update: the new file's comments, CRLF kept")
    g2 = make_game("settings2"); run_install(g2, V1); run_install(g2, V1)
    say(rd(g2, "scripts/c47menu.ini") == V1["scripts/c47menu.ini"], "reinstall with nothing changed: the release file exactly")
    m = getattr(I, "merge_ini", lambda *a: "")("[A]\nx=1\n[B]\ny=2\n[A]\nx=9\n", "[A]\nx=1\n", "[A]\nx=3\nz=4\n[C]\nw=5\n")
    say(ini_get(m, "A", "x") == "3" and ini_get(m, "A", "z") == "4" and ini_get(m, "C", "w") == "5" and m.count("x=9") == 1,
        "merge_ini: first section wins, added keys / sections placed")

def case_never(say):
    g = make_game("never"); orig = tree(g, False)
    try: _, out = run_install(g, V1, uninstall=True); err = None
    except Exception as e: err, out = e, ""
    say(err is None and tree(g, False) == orig, "uninstall without an install: nothing changed (%s)" % (err or out.strip().splitlines()[-1:]))

def case_original(say):
    g = make_game("original"); orig = tree(g)
    run_install(g, V1)
    say(rd(g, "Sounds/Other.wav") == V1["Sounds/Other.wav"], "install: the release's file is in")
    run_install(g, V1, uninstall=True)
    say(tree(g).get("Sounds/Other.wav") == orig["Sounds/Other.wav"], "uninstall: the original of a file off the backup list is back")

def case_update(say):
    g = make_game("update"); orig = tree(g)
    run_install(g, V1); run_install(g, V2)
    b = os.path.join(g, I.BACKUP_NAME)
    say(rd(b, "C1_HongKong/C1_1.zip") == orig["C1_HongKong/C1_1.zip"] and rd(b, "Setup.exe") == orig["Setup.exe"],
        "update: the backup still holds the originals")
    say(rd(g, "Sounds/Other.wav") == orig["Sounds/Other.wav"] and os.path.exists(os.path.join(g, "scripts", "c47new.asi")),
        "update: a file v2 no longer changes is original again, its new file is in")
    run_install(g, V2, uninstall=True)
    say(tree(g) == orig, "uninstall after the update: the original folder")
    run_install(g, V2, uninstall=True)
    say(tree(g) == orig, "a second uninstall: still the original folder")

def _cut_copy(when):
    """shutil.copy2 that writes half of the file and stops (KeyboardInterrupt = the window closed) when when(src, dst)."""
    real = shutil.copy2
    def copy2(src, dst, *a, **k):
        if when(src, dst):
            data = open(src, "rb").read(); open(dst, "wb").write(data[:len(data) // 2]); raise KeyboardInterrupt
        return real(src, dst, *a, **k)
    return real, copy2

def case_cut_backup(say):
    g = make_game("cut_backup"); orig = tree(g)
    real, shutil.copy2 = _cut_copy(lambda s, d: I.BACKUP_NAME in d and s.replace("\\", "/").endswith("C1_HongKong/C1_1.zip"))
    try:
        try: run_install(g, V1_LISTED); cut = False
        except KeyboardInterrupt: cut = True
    finally: shutil.copy2 = real
    say(cut, "(the first run was cut off in the backup)")
    run_install(g, V1_LISTED)
    say(rd(os.path.join(g, I.BACKUP_NAME), "C1_HongKong/C1_1.zip") == orig["C1_HongKong/C1_1.zip"], "the next run: the backup holds the whole original")
    run_install(g, V1_LISTED, uninstall=True)
    say(tree(g) == orig, "uninstall: the original folder")

def case_cut_install(say):
    g = make_game("cut_install"); orig = tree(g)
    # the mod's files go in one by one; cut at the last one (the others, c47menu.asi among them, are in by then)
    when = lambda s, d: os.sep + "release" + os.sep in s and os.path.basename(d).startswith("c47new.asi")
    real, shutil.copy2 = _cut_copy(when)
    try:
        try: run_install(g, V2); cut = False
        except KeyboardInterrupt: cut = True
    finally: shutil.copy2 = real
    say(cut and os.path.exists(os.path.join(g, "scripts", "c47menu.asi")), "(the install was cut off with the mod's other files in)")
    run_install(g, V2, uninstall=True)
    left = sorted(set(tree(g)) - set(orig)); changed = sorted(r for r in orig if tree(g).get(r) != orig[r])
    say(not left and not changed, "uninstall after it: the original folder (left: %s, changed: %s)" % (left[:3], changed[:3]))

def case_backup_gone(say):
    g = make_game("backup_gone"); run_install(g, V1)
    rmtree(os.path.join(g, I.BACKUP_NAME)); modded = tree(g)          # "to save space"
    for uninstall in (False, True):
        try: run_install(g, V2, uninstall); err = None
        except Exception as e: err = e
        what = "uninstall" if uninstall else "install"
        say(type(err).__name__ == "InstallError" and "backup" in str(err), "%s: refused with a message (%s)" % (what, type(err).__name__ if err else "went ahead"))
        say(tree(g) == modded and not os.path.exists(os.path.join(g, I.BACKUP_NAME)), "%s: nothing changed" % what)
        if os.path.exists(os.path.join(g, I.BACKUP_NAME)): rmtree(os.path.join(g, I.BACKUP_NAME))
        for rel in set(tree(g)) - set(modded): os.remove(os.path.join(g, rel))
        for rel, data in modded.items():
            os.makedirs(os.path.dirname(os.path.join(g, rel)), exist_ok=True); open(os.path.join(g, rel), "wb").write(data)

def case_leftovers(say):
    g = make_game("leftovers")
    os.makedirs(os.path.join(g, WORK_PREFIX + "old", "release")); open(os.path.join(g, WORK_PREFIX + "old", "release", "big.zip"), "wb").write(b"x" * 1000)
    os.makedirs(os.path.join(g, "scripts")); open(os.path.join(g, "scripts", "c47menu.asi" + PART), "wb").write(b"half")
    run_install(g, V1)
    say(not any(d.startswith(WORK_PREFIX) for d in os.listdir(g)), "a cut-off run's work folder removed")
    say(not any(f.endswith(PART) for f in tree(g, False)), "half-copied files removed")

def _hold(path):
    """Open path the way a running program holds its exe (others may read, nobody may write). Returns the handle."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.restype = ctypes.c_void_p
    k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    h = k32.CreateFileW(path, 0x80000000, 1, None, 3, 0, None)       # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING
    assert h and h != ctypes.c_void_p(-1).value, "could not open " + path
    return k32, h

def case_running(say):
    g = make_game("running"); orig = tree(g)
    k32, h = _hold(os.path.join(g, "hitman.exe"))
    try:
        try: run_install(g, V1); err = None
        except Exception as e: err = e
    finally:
        k32.CloseHandle(ctypes.c_void_p(h))
    say(type(err).__name__ == "InstallError" and "running" in str(err), "game running: a plain message (%s)" % (type(err).__name__ if err else "installed anyway"))
    say(tree(g) == orig and not os.path.exists(os.path.join(g, I.BACKUP_NAME)), "game running: nothing changed")

def case_disk_full(say):
    g = make_game("disk_full"); orig = tree(g)
    real = shutil.disk_usage
    shutil.disk_usage = lambda p: types.SimpleNamespace(total=2**30, used=2**30 - 50 * 2**20, free=50 * 2**20)
    try:
        try: run_install(g, V1); err = None
        except Exception as e: err = e
    finally: shutil.disk_usage = real
    say(type(err).__name__ == "InstallError" and "free" in str(err), "50 MB free: a plain message (%s)" % (type(err).__name__ if err else "went ahead"))
    say(tree(g) == orig and not os.path.exists(os.path.join(g, I.BACKUP_NAME)), "50 MB free: nothing changed")
    run_install(g, V1)
    say(os.path.exists(os.path.join(g, "scripts", "c47menu.asi")), "with space: installed")

def case_antivirus(say):
    g = make_game("antivirus"); orig = tree(g)
    man = os.path.join(I.DATA, "MANIFEST.txt")
    os.makedirs(os.path.join(I.DATA, "assets", "dsoal"), exist_ok=True)
    open(os.path.join(I.DATA, "assets", "dsoal", "c47load.dll"), "wb").write(b"MZ loader")
    open(man, "w", encoding="utf-8").write("5\tassets/x.txt\n9\tassets/dsoal/c47load.dll\n")
    try:
        try: run_install(g, V1); err = None                     # the manifest matches: installs
        except Exception as e: err = e
        say(err is None, "a complete data folder: installed (%s)" % err)
        run_install(g, V1, uninstall=True); orig2 = tree(g)
        os.remove(os.path.join(I.DATA, "assets", "dsoal", "c47load.dll"))        # quarantined
        try: run_install(g, V1); err = None
        except Exception as e: err = e
        say(type(err).__name__ == "InstallError" and "c47load.dll" in str(err), "a DLL gone from data\\: refused, named (%s)" % (type(err).__name__ if err else "went ahead"))
        say(tree(g) == orig2, "a DLL gone from data\\: nothing changed")
    finally:
        os.remove(man)
    real = I.copy_file
    def copy_then_av(src, dst):
        real(src, dst)
        if os.path.basename(dst) == "c47menu.asi" and I.BACKUP_NAME not in dst: os.remove(dst)   # deleted at once
    I.copy_file = copy_then_av
    try:
        try: _, out = run_install(g, V1); err = None
        except Exception as e: err, out = e, ""
    finally: I.copy_file = real
    say(type(err).__name__ == "InstallError" and "c47menu.asi" in str(err) and "Installed" not in out,
        "a plugin deleted after the copy: no 'Installed', the file named (%s)" % (type(err).__name__ if err else "said Installed"))
    run_install(g, V1, uninstall=True)
    say(tree(g) == orig, "uninstall after it: the original folder")

def case_readonly(say):
    g = make_game("readonly"); orig = tree(g)
    for rel in ("C1_HongKong/C1_1.zip", "Sounds/Other.wav", "Setup.exe"): os.chmod(os.path.join(g, rel), 0o444)
    try: run_install(g, V1_LISTED); err = None
    except Exception as e: err = e
    say(err is None and rd(g, "C1_HongKong/C1_1.zip") == V1["C1_HongKong/C1_1.zip"], "read-only game files: installed (%s)" % err)
    try: run_install(g, V1_LISTED, uninstall=True); err = None
    except Exception as e: err = e
    say(err is None and tree(g) == orig, "read-only game files: uninstall gives the original folder (%s)" % err)

def _icacls(*args):
    return subprocess.run(["icacls"] + list(args), capture_output=True, text=True)

def case_no_write(say):
    g = make_game("no_write"); orig = tree(g)
    who = os.environ.get("USERNAME", "")
    r = _icacls(g, "/deny", "%s:(W,D,DC)" % who)
    if r.returncode:
        say(False, "could not take write access away for the test: " + (r.stdout + r.stderr).strip()[:120]); return
    try:
        try: run_install(g, V1); err = None
        except Exception as e: err = e
    finally:
        _icacls(g, "/remove:d", who)
    say(type(err).__name__ == "InstallError" and "administrator" in str(err), "folder not writable: a plain message (%s: %s)" % (type(err).__name__, str(err)[:60]))
    say(tree(g) == orig, "folder not writable: nothing changed")

def case_args(say):
    g = make_game("args"); argv = sys.argv; import builtins; inp = builtins.input
    def no_prompt(*a): raise RuntimeError("asked for the folder")
    builtins.input = no_prompt
    try:
        sys.argv = ["installer", "--uninstall", g]
        try: got = I.find_game()
        except Exception as e: got = e
        say(isinstance(got, str) and os.path.normcase(os.path.abspath(got)) == os.path.normcase(g), "--uninstall <folder>: that folder (%s)" % got)
        sys.argv = ["installer", g + "\\\""]                       # "D:\Games\Hitman\" as cmd passes it
        try: got = I.find_game()
        except Exception as e: got = e
        say(isinstance(got, str) and os.path.normcase(os.path.abspath(got)) == os.path.normcase(g), "a folder with a trailing backslash (%s)" % got)
        sys.argv = ["installer", os.path.join(ROOT, "no such folder")]
        try: got = I.find_game()
        except Exception as e: got = e
        say(type(got).__name__ == "InstallError", "a folder without hitman.exe: refused (%s)" % got)
    finally:
        sys.argv = argv; builtins.input = inp

def case_extracted(say):
    g = make_game("extracted"); orig = tree(g)
    lone = os.path.join(ROOT, "lone_exe"); os.makedirs(lone, exist_ok=True)
    shutil.copy2(os.path.join(HERE, "c47rr_install.py"), lone)
    r = subprocess.run([sys.executable, os.path.join(lone, "c47rr_install.py"), "--cli", g], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=120, env=dict(os.environ, C47RR_CONTRACTS="none", PYTHONPATH=""))
    out = r.stdout + r.stderr
    say("Extract" in out and "Traceback" not in out and r.returncode != 0, "no data folder: 'extract first', no traceback (%s)" % out.strip().splitlines()[-1][:70] if out.strip() else "no output")
    say(tree(g) == orig and not os.path.exists(os.path.join(g, I.BACKUP_NAME)), "no data folder: nothing changed")

def case_launcher_log(say):
    import c47_settings as L
    g = make_game("launcher"); open(os.path.join(g, "Hitman.ini"), "w").write("Resolution 800x600\n")
    win, out = L.window, sys.stdout
    L.window = lambda *a, **k: None; sys.stdout = None                # the windowed exe: no console
    try: L.main(["--game", g])
    finally:
        if sys.stdout is not out and sys.stdout is not None: sys.stdout.close()
        L.window, sys.stdout = win, out
    say(not os.path.exists(os.path.join(g, "C47Settings.log")), "the settings window leaves no C47Settings.log")
    os.remove(os.path.join(g, "Hitman.ini")); orig = tree(g)
    run_install(g, V1); open(os.path.join(g, "C47Settings.log"), "w").write("old")
    run_install(g, V1, uninstall=True)
    say(tree(g) == orig, "uninstall removes a C47Settings.log an older version left")

def case_unicode_path(say):
    g = make_game(os.path.join("Spiele", "Hitman \u00d6sterreich \u0425\u0438\u0442\u043c\u0430\u043d")); orig = tree(g)
    try:
        run_install(g, V1); run_install(g, V2); err = None
    except Exception as e: err = e
    say(err is None and rd(g, "scripts/c47new.asi") == V2["scripts/c47new.asi"], "install + update in %s (%s)" % (os.path.basename(g).encode("ascii", "replace").decode(), err))
    run_install(g, V2, uninstall=True)
    say(tree(g) == orig, "uninstall: the original folder")

def case_gui(say):
    import c47rr_gui as G, tkinter as tk
    shown = []; real = G.messagebox.showwarning, G.messagebox.showerror
    G.messagebox.showwarning = G.messagebox.showerror = lambda *a, **k: shown.append(a[-1])
    try:
        root = tk.Tk(); root.withdraw(); app = G.App(root, I)
        app.busy = True
        handler = root.protocol("WM_DELETE_WINDOW")
        if handler: root.tk.call(handler)                          # the window's X button, mid-install
        try: alive = bool(root.winfo_exists())
        except tk.TclError: alive = False                         # (the old window: destroyed, the install thread with it)
        say(bool(handler) and alive and shown, "closing the window during an install: refused with a message")
        app.busy = False
        if alive: root.destroy()
        shown[:] = []; data, feats = I.DATA, I.FEATURES
        I.DATA, I.FEATURES = os.path.join(ROOT, "nowhere", "data"), os.path.join(ROOT, "nowhere", "features.ini")
        try:
            try: G.run(I); err = None
            except Exception as e: err = e
        finally: I.DATA, I.FEATURES = data, feats
        say(err is None and shown and "Extract" in shown[0], "no data folder: a message box, not a silent exit (%s)" % (err or shown[:1]))
    finally:
        G.messagebox.showwarning, G.messagebox.showerror = real

CASES = {n[5:]: f for n, f in sorted(globals().items()) if n.startswith("case_")}

def main():
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or list(CASES)
    if os.path.exists(ROOT): rmtree(ROOT)
    os.makedirs(ROOT); setup_package()
    problems = []
    try:
        for name in names:
            def say(ok, what, name=name):
                print("  %-12s %-86s %s" % (name, what[:86], "ok" if ok else "FAIL"))
                if not ok: problems.append(name + ": " + what)
            try: CASES[name](say)
            except Exception as e:
                import traceback; traceback.print_exc(); say(False, "crashed: %s: %s" % (type(e).__name__, e))
    finally:
        rmtree(ROOT)
    print("installer cases: %s (%d problems)" % ("PASS" if not problems else "FAIL", len(problems)))
    sys.exit(0 if not problems else 1)

if __name__ == "__main__":
    main()
