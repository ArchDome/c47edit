"""Hitman: Codename 47 - Remastered and Restored: installer.

Put this folder anywhere, then run "C47 Remastered and Restored.exe".
  - Double-click: a window with every feature as a checkbox (saved to features.ini), Install / Uninstall.
  - Command line (any argument, e.g. a game path, --uninstall or --cli): the console flow below.
  - It finds the game (its own folder's parent, a folder next to it, or asks).
  - First run: backs up every original file it may touch into <game>\\_RemasteredRestored_backup.
  - Builds the mod from the backed-up originals + data\\ + the switches in features.ini, and copies it in.
  - Run again after changing features.ini to apply new choices. "--uninstall" restores the originals.
No game files are shipped as .zip inside the download: level data is stored loose and zipped here.
"""
import os, re, shutil, sys, tempfile, zipfile, traceback

def here():
    return os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))

ROOT = here()
DATA = os.path.join(ROOT, "data")
FEATURES = os.path.join(ROOT, "features.ini")
BACKUP_NAME = "_RemasteredRestored_backup"
ADDED_NAME = "_RemasteredRestored_added.txt"     # files the mod added (no original): uninstall deletes them
INI_COPY = "Hitman.ini.before_RemasteredRestored"   # your Hitman.ini as it was before the first max-graphics install

def max_graphics(game, B):
    """First install with max_graphics on: Hitman.ini gets the maximum-quality graphics keys (a copy of the old
    one is kept as INI_COPY). Later installs leave it alone, so settings changed in Options > Graphics stay.
    Uninstall puts INI_COPY back."""
    ini, copy = os.path.join(game, "Hitman.ini"), os.path.join(game, INI_COPY)
    if not B.on("max_graphics") or os.path.exists(copy) or not os.path.exists(ini): return
    shutil.copy2(ini, copy)
    text = open(ini, encoding="latin-1", newline="").read()
    open(ini, "w", encoding="latin-1", newline="").write(B.max_graphics_ini(text))
    print("Hitman.ini: maximum graphics quality (your old one: %s)" % INI_COPY)

RES_NOTE = "_RemasteredRestored_resolution.txt"   # first_launch_resolution: what it changed (uninstall puts it back)

def desktop_size():
    """The desktop's current resolution (w, h) in pixels, or None (not Windows / no display). DPI-aware, so a scaled
    4K desktop reports 3840x2160, not the scaled size."""
    try:
        import ctypes
        u = ctypes.windll.user32
        try: u.SetProcessDPIAware()
        except Exception: pass
        w, h = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        return (w, h) if w >= 640 and h >= 480 else None
    except Exception:
        return None

def _stock_mode(w, h):
    """The largest of the engine's own 4:3 modes (RenderOpenGL: 640x480 .. 1600x1200) that fits w x h."""
    best = (640, 480)
    for mw, mh in ((640, 480), (800, 600), (1024, 768), (1152, 864), (1280, 960), (1600, 1200)):
        if mw <= w and mh <= h: best = (mw, mh)
    return best

def _set_h47(t, w, h):
    t = re.sub(r"(?mi)^(\s*Width\s*=\s*)\d+", lambda x: x.group(1) + str(w), t, count=1)
    return re.sub(r"(?mi)^(\s*Height\s*=\s*)\d+", lambda x: x.group(1) + str(h), t, count=1)

def first_launch_resolution(game, size=None):
    """First install only (the caller checks): the game's resolution = the desktop's. With the widescreen fix
    (scripts\\h47.ini, third-party, read at start) its Width / Height get the desktop size and Hitman.ini keeps a stock 4:3
    "Resolution" (the engine's fullscreen switch uses it; a wide one there failed the next start). Without it Hitman.ini's
    "Resolution WxH" gets the desktop size (Options > Graphics lists every size the display reports, c47gfx). Later
    installs never call this, so a size picked in Options > Graphics stays. What it changed is noted in RES_NOTE;
    uninstall puts the old values back. Returns the desktop size used, or None."""
    size = size or desktop_size()
    ini, h47, note = os.path.join(game, "Hitman.ini"), os.path.join(game, "scripts", "h47.ini"), os.path.join(game, RES_NOTE)
    if not size or os.path.exists(note) or not os.path.exists(ini): return None
    w, h = size
    text = open(ini, encoding="latin-1", newline="").read()
    m = re.search(r"(?mi)^[ \t]*Resolution[ \t]+\d+x\d+[ \t]*(?=\r?$)", text)
    lines = ["ini %s" % (m.group(0).strip() if m else "")]
    wide = False
    if os.path.exists(h47):
        t = open(h47, encoding="latin-1", newline="").read()
        mw, mh = re.search(r"(?mi)^\s*Width\s*=\s*(\d+)", t), re.search(r"(?mi)^\s*Height\s*=\s*(\d+)", t)
        if mw and mh:
            lines.append("h47 %s %s" % (mw.group(1), mh.group(1)))
            open(h47, "w", encoding="latin-1", newline="").write(_set_h47(t, w, h))
            w, h = _stock_mode(w, h); wide = True
    new = "Resolution %dx%d" % (w, h)
    if m: text = text.replace(m.group(0), new, 1)
    else: text = text.rstrip("\r\n") + "\r\n" + new + "\r\n"
    open(ini, "w", encoding="latin-1", newline="").write(text)
    open(note, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("Resolution: %s (your desktop is %dx%d)" % ("widescreen fix set to %dx%d" % size if wide else "%dx%d" % (w, h), size[0], size[1]))
    return size

def restore_ini_files(game):
    """Uninstall: h47.ini and Hitman.ini as they were. The resolution undo runs FIRST (it leaves Hitman.ini to INI_COPY when
    that exists), then INI_COPY goes back as a whole - the other way round the old Resolution line of the max-graphics
    Hitman.ini was written over the player's own file ("not restored: Hitman.ini", test_install_cli)."""
    undo_first_launch_resolution(game)
    if os.path.exists(os.path.join(game, INI_COPY)):
        os.replace(os.path.join(game, INI_COPY), os.path.join(game, "Hitman.ini"))

def undo_first_launch_resolution(game):
    """Uninstall: the widescreen fix's size and Hitman.ini's Resolution line as they were before the first install."""
    note = os.path.join(game, RES_NOTE)
    if not os.path.exists(note): return
    ini, h47 = os.path.join(game, "Hitman.ini"), os.path.join(game, "scripts", "h47.ini")
    for l in open(note, encoding="utf-8").read().splitlines():
        if l.startswith("h47 ") and os.path.exists(h47):
            _, ow, oh = l.split()
            t = _set_h47(open(h47, encoding="latin-1", newline="").read(), ow, oh)
            open(h47, "w", encoding="latin-1", newline="").write(t)
        elif l.startswith("ini ") and l[4:].strip() and os.path.exists(ini) and not os.path.exists(os.path.join(game, INI_COPY)):
            t = open(ini, encoding="latin-1", newline="").read()          # (INI_COPY, when there is one, is put back as a whole)
            t = re.sub(r"(?mi)^[ \t]*Resolution[ \t]+\d+x\d+[ \t]*(?=\r?$)", lambda x: l[4:].strip(), t, count=1)
            open(ini, "w", encoding="latin-1", newline="").write(t)
    os.remove(note)

CFG_NOTE = "Hitman.cfg.NumBuffers_before_RemasteredRestored"   # sound_channels: your NumBuffers before the mod

def sound_channels(game, B, uninstall=False):
    """Switch sound_channels: Hitman.cfg NumBuffers (sounds playing at once, GOG default 8) raised to 16, the engine's
    maximum (build_mod.sound_channels_cfg). The old value is noted in CFG_NOTE; uninstall puts it back (only that
    number - key bindings changed since stay)."""
    cfg, note = os.path.join(game, "Hitman.cfg"), os.path.join(game, CFG_NOTE)
    if not os.path.exists(cfg): return
    text = open(cfg, encoding="latin-1", newline="").read()
    if uninstall:
        if os.path.exists(note):
            old = open(note, encoding="utf-8").read().strip()
            if old.isdigit():
                import re
                text = re.sub(r'NumBuffers="\d+"', 'NumBuffers="%s"' % old, text, count=1)
                open(cfg, "w", encoding="latin-1", newline="").write(text)
            os.remove(note)
        return
    if not B.on("sound_channels"): return
    new = B.sound_channels_cfg(text)
    if new == text: return
    if not os.path.exists(note): open(note, "w", encoding="utf-8").write("%d\n" % B.numbuffers(text))
    open(cfg, "w", encoding="latin-1", newline="").write(new)
    print("Hitman.cfg: %d sound channels (was %d)" % (B.SOUND_CHANNELS, B.numbuffers(text)))

EAX_NOTE = "_RemasteredRestored_eax.txt"                 # eax_reverb: the files that step created (uninstall / switching off removes them)
EAX_DSOUND = "dsound.dll.before_RemasteredRestored"      # eax_reverb: the dsound.dll that was there (the widescreen fix's ASI loader)
EAX_FILES = (("c47load.dll", "dsound.dll"), ("dsoal.dll", "dsoal.dll"), ("dsoal-aldrv.dll", "dsoal-aldrv.dll"), ("alsoft.ini", "alsoft.ini"))

def eax_reverb(game, B, uninstall=False):
    """Switch eax_reverb: DSOAL (kcat/dsoal, LGPL: DirectSound3D + EAX on OpenAL Soft) makes Options > Sound "Use hardware" /
    "Use EAX" available (modern Windows has no DirectSound hardware). Sound.dll and EAX.dll import dsound.dll, which is also
    where the ASI loader sits (the widescreen fix's), and winmm.dll / version.dll cannot take its place (Windows loads the
    system ones first, for shell32). So dsound.dll becomes c47load.dll (plugins/c47load): it loads scripts/*.asi like the
    Ultimate ASI Loader and forwards the DirectSound exports to dsoal.dll (DSOAL under another name). The old dsound.dll is
    kept as EAX_DSOUND; uninstall / switching off puts it back."""
    note, keep, ds = os.path.join(game, EAX_NOTE), os.path.join(game, EAX_DSOUND), os.path.join(game, "dsound.dll")
    made = set(l.strip() for l in open(note, encoding="utf-8") if l.strip()) if os.path.exists(note) else set()
    if uninstall or not B.on("eax_reverb"):
        if not made and not os.path.exists(keep): return
        shipped_ini = os.path.join(DATA, "assets", "dsoal", "alsoft.ini")
        for f in sorted(made):
            q = os.path.join(game, f)
            if f == "alsoft.ini" and os.path.exists(q) and os.path.exists(shipped_ini) and open(q, "rb").read() != open(shipped_ini, "rb").read(): continue   # your edits stay
            if os.path.exists(q): os.remove(q)
        if os.path.exists(keep): os.replace(keep, ds)
        elif "dsound.dll" in made: pass                       # there was none before
        if os.path.exists(note): os.remove(note)
        print("EAX reverb (DSOAL) removed; dsound.dll as it was")
        return
    src = os.path.join(DATA, "assets", "dsoal")
    if not all(os.path.isfile(os.path.join(src, s)) for s, d in EAX_FILES):
        print("eax_reverb: data/assets/dsoal is missing; skipped"); return
    if not os.path.exists(keep):
        if os.path.exists(ds): shutil.copy2(ds, keep)
        else: made.add("dsound.dll")
    for s, d in EAX_FILES:
        dst = os.path.join(game, d)
        if d == "alsoft.ini" and os.path.exists(dst): continue    # keep your own settings
        if d not in ("dsound.dll",) and not os.path.exists(dst): made.add(d)
        shutil.copy2(os.path.join(src, s), dst)
    open(note, "w", encoding="utf-8").write("".join(f + chr(10) for f in sorted(made)))
    print("EAX reverb: DSOAL installed (dsound.dll is now the mod's loader); Options > Sound: tick Use hardware / Use EAX")

def read_added(game):
    p = os.path.join(game, ADDED_NAME)
    return set(l.strip() for l in open(p, encoding="utf-8") if l.strip()) if os.path.exists(p) else set()

def is_game(p): return p and os.path.isfile(os.path.join(p, "hitman.exe")) and os.path.isdir(os.path.join(p, "C1_HongKong"))

def steam_libs():
    """Every Steam library folder (the Steam install itself + libraryfolders.vdf entries)."""
    libs = []
    for steam in (os.path.join(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"), "Steam"),
                  os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Steam")):
        libs.append(steam)
        try:
            vdf = open(os.path.join(steam, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace").read()
            libs += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', vdf)]
        except OSError: pass
    return libs

def game_build(game):
    """'steam' / 'gog' / 'unknown' from HitmanDlc.dlc's PE date (Steam 2000-12-18, GOG 2000-12-01; the plugins pick
    their address shifts the same way, plugins/common/build_map.rs)."""
    try:
        d = open(os.path.join(game, "HitmanDlc.dlc"), "rb").read(0x400)
        ts = int.from_bytes(d[int.from_bytes(d[0x3c:0x40], "little") + 8:][:4], "little")
    except (OSError, ValueError): return "unknown"
    return {0x3a3e13d1: "steam", 0x3a27b1fa: "gog"}.get(ts, "unknown")

def find_game():
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--") and is_game(sys.argv[1]): return sys.argv[1]
    for c in (os.path.dirname(ROOT), ROOT, os.path.join(ROOT, ".."), r"C:\GOG Games\Hitman Codename 47",
              r"C:\Program Files (x86)\GOG Galaxy\Games\Hitman Codename 47",
              *[os.path.join(l, "steamapps", "common", "Hitman Codename 47") for l in steam_libs()]):
        if is_game(c): return os.path.abspath(c)
    while True:
        p = input("Path to your Hitman Codename 47 folder (contains hitman.exe): ").strip().strip('"')
        if is_game(p): return p
        print("  hitman.exe not found there.")

def touched_files():
    """Game-relative paths the mod may write (from data/ layout + every mission level + fixed extras)."""
    rels = set()
    hm = os.path.join(DATA, "handmade")
    for d, ds, fs in os.walk(hm):
        if os.path.basename(d).endswith(".zip"):          # loose zip-member folder
            rels.add(os.path.relpath(d, hm).replace("\\", "/")); ds[:] = []; continue
        for f in fs: rels.add(os.path.relpath(os.path.join(d, f), hm).replace("\\", "/"))
    return rels

def rebuild_zip(original_zip, member_dir, out_zip):
    """Original zip's members, with loose files from member_dir replacing / adding members."""
    loose = {}; removed = set()
    rm = os.path.join(member_dir, "__removed_members__.txt")
    if os.path.exists(rm): removed = set(l.strip() for l in open(rm) if l.strip())
    for d, ds, fs in os.walk(member_dir):
        for f in fs:
            if f in ("__removed_members__.txt", "__zip_dirs__.txt"): continue
            p = os.path.join(d, f); loose[os.path.relpath(p, member_dir).replace("\\", "/")] = p
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zo:
        names = []
        if original_zip and os.path.exists(original_zip):
            zi = zipfile.ZipFile(original_zip)
            for info in zi.infolist():
                if info.filename in removed: continue
                names.append(info.filename)
                data = open(loose.pop(info.filename), "rb").read() if info.filename in loose else zi.read(info.filename)
                z = zipfile.ZipInfo(info.filename, info.date_time); z.compress_type = info.compress_type
                zo.writestr(z, data)
        for name, p in sorted(loose.items()):
            zo.write(p, name)
        dl = os.path.join(member_dir, "__zip_dirs__.txt")
        if os.path.exists(dl):
            for name in (l.strip() for l in open(dl)):
                if name and name not in names: zo.writestr(zipfile.ZipInfo(name), b"")

CONTRACTS_MEMBER = "SCENES/C02-1/C02-1_MAIN.ANM"

def crouch_enabled():
    """features.ini crouch_walk (missing = yes)."""
    import configparser
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(FEATURES)
    for s in cp.sections():
        if cp.has_option(s, "crouch_walk"): return cp.getboolean(s, "crouch_walk")
    return True

def find_contracts(game):
    """The player's own Hitman: Contracts (its C02-1 level holds 47's crouch animations): --contracts <folder>, env
    C47RR_CONTRACTS, every Steam library, the usual GOG folders, or a folder next to the game. None if not found."""
    if os.environ.get("C47RR_CONTRACTS", "").lower() == "none": return None     # tests: never pick up a local copy
    cands = []
    if "--contracts" in sys.argv and sys.argv.index("--contracts") + 1 < len(sys.argv):
        cands.append(sys.argv[sys.argv.index("--contracts") + 1])
    if os.environ.get("C47RR_CONTRACTS"): cands.append(os.environ["C47RR_CONTRACTS"])
    cands += [os.path.join(l, "steamapps", "common", "Hitman Contracts") for l in steam_libs()]
    parent = os.path.dirname(os.path.abspath(game))
    cands += ["C:\\GOG Games\\Hitman Contracts", "C:\\Program Files (x86)\\GOG Galaxy\\Games\\Hitman Contracts",
              os.path.join(parent, "Hitman Contracts"), os.path.join(parent, "other hitman titles", "Hitman Contracts")]
    for c in cands:
        z = os.path.join(c, "Scenes", "C02-1", "C02-1_MAIN.ZIP")
        if os.path.isfile(z): return z
    return None

def crouch_step(game, work):
    """Hold-Ctrl crouch (c47menu): port 47's crouch animations from the player's OWN Contracts into every mission
    level (never shipped with the mod). The levels' originals are in the backup, so uninstall restores them."""
    src = find_contracts(game) if crouch_enabled() else None
    if not crouch_enabled(): print("Crouch walk: switched off in features.ini.")
    elif not src:
        print("Crouch walk: Hitman: Contracts not found - hold-Ctrl crouch needs its animations from your own copy.\n"
              "  Install it (Steam / GOG), or run the installer with --contracts \"<its folder>\". Ctrl does nothing until then.")
    # without Contracts the levels still get C47's OWN mirrored reload clips (dual pistols: the left gun's reload)
    import zipfile, anm_crouch_port as P
    out_dir = os.path.join(work, "crouch"); os.makedirs(out_dir, exist_ok=True); n = 0; failed = []
    for d in sorted(os.listdir(game)):
        if not (os.path.isdir(os.path.join(game, d)) and d[:1] == "C" and d[1:2].isdigit()): continue
        for f in sorted(os.listdir(os.path.join(game, d))):
            p = os.path.join(game, d, f)
            if not (len(f) == 8 and f.endswith(".zip")): continue           # mission levels (C1_2.zip), not laptops / cutscenes
            try:
                if not any(m.upper().endswith(".ANM") for m in zipfile.ZipFile(p).namelist()): continue
                out = os.path.join(out_dir, f)
                import contextlib, io
                log = io.StringIO()
                with contextlib.redirect_stdout(log): P.port(p, out, src, CONTRACTS_MEMBER, game)   # its check table: quiet
                shutil.copy2(out, p); n += 1
            except BaseException as e:                       # (the port signals failed checks with SystemExit)
                failed.append("%s (%s)" % (f, (str(e) or log.getvalue().strip()[-120:])[:120]))
    print("Crouch walk: animations %s added to %d mission levels%s." % ("from your Hitman: Contracts" if src else "(only the mirrored reload clips, no Contracts)", n, ("; failed: " + ", ".join(failed)) if failed else ""))

def walk_enabled():
    """features.ini contracts_walk (missing = no): prototype, default off."""
    import configparser
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(FEATURES)
    for s in cp.sections():
        if cp.has_option(s, "contracts_walk"):
            try: return cp.getboolean(s, "contracts_walk")
            except ValueError: return False
    return False

def walk_step(game, work):
    """Contracts walk (tools/anm_walk_port.py): 47's walk, run and idles (anm_walk_port.CLIPS: Walk_Forward, Run,
    Stand_Relaxed, Stand_Do_Nothing / _Left / _Right) from the player's OWN Contracts replace the stock clips by name
    in every mission level (the stock ones stay as C47_<name>). All speed-neutral (Run is stretched to C47's 19
    frames). Runs LAST: the crouch and takedown converters measure their retarget on the stock Walk_Forward.
    Originals are in the backup (uninstall restores)."""
    if not walk_enabled(): return
    src = find_contracts(game)
    if not src:
        print("Contracts walk: Hitman: Contracts not found - the stock walk stays."); return
    import zipfile, contextlib, io, anm_walk_port as W
    out_dir = os.path.join(work, "walk"); os.makedirs(out_dir, exist_ok=True); n = 0; failed = []
    for d in sorted(os.listdir(game)):
        if not (os.path.isdir(os.path.join(game, d)) and d[:1] == "C" and d[1:2].isdigit()): continue
        for f in sorted(os.listdir(os.path.join(game, d))):
            p = os.path.join(game, d, f)
            if not (len(f) == 8 and f.endswith(".zip")): continue           # mission levels, not laptops / cutscenes
            log = io.StringIO()
            try:
                if not any(m.upper().endswith(".ANM") for m in zipfile.ZipFile(p).namelist()): continue
                out = os.path.join(out_dir, f)
                with contextlib.redirect_stdout(log): W.port(p, out, src, CONTRACTS_MEMBER, game, clips=W.CLIPS, quiet=True)
                shutil.copy2(out, p); n += 1
            except BaseException as e:
                failed.append("%s (%s)" % (f, (str(e) or log.getvalue().strip()[-120:])[:120]))
    print("Contracts walk: 47's walk, run and idles from your Hitman: Contracts in %d mission levels%s." % (n, ("; failed: " + ", ".join(failed)) if failed else ""))

def takedowns_enabled():
    """features.ini takedown_anims (missing = no)."""
    import configparser
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(FEATURES)
    for s in cp.sections():
        if cp.has_option(s, "takedown_anims"):
            try: return cp.getboolean(s, "takedown_anims")
            except ValueError: return False
    return False

def takedown_step(game, work):
    """Contracts takedowns (c47menu takedown.rs): port the syringe / fibre wire / knife / meat cleaver pairs from the
    player's OWN Contracts into every mission level (never shipped). Runs after crouch_step (both only append clips);
    the levels' originals are in the backup, so uninstall restores them."""
    if not takedowns_enabled(): return
    src = find_contracts(game)
    if not src:
        print("Takedowns: Hitman: Contracts not found - the Contracts takedown animations need your own copy; the stock ones play.")
        return
    import zipfile, contextlib, io, anm_takedown_port as T
    out_dir = os.path.join(work, "takedown"); os.makedirs(out_dir, exist_ok=True); n = 0; failed = []
    for d in sorted(os.listdir(game)):
        if not (os.path.isdir(os.path.join(game, d)) and d[:1] == "C" and d[1:2].isdigit()): continue
        for f in sorted(os.listdir(os.path.join(game, d))):
            p = os.path.join(game, d, f)
            if not (len(f) == 8 and f.endswith(".zip")): continue           # mission levels, not laptops / cutscenes
            log = io.StringIO()
            try:
                if not any(m.upper().endswith(".ANM") for m in zipfile.ZipFile(p).namelist()): continue
                out = os.path.join(out_dir, f)
                with contextlib.redirect_stdout(log):
                    good = T.run(p, out, src, T.MEMBER, game, list(T.PAIRS), "keep", False)
                if not good or not os.path.exists(out): failed.append("%s (checks)" % f); continue
                shutil.copy2(out, p); n += 1
            except BaseException as e:                       # the port signals failed checks / "already in" with SystemExit
                msg = str(e) or log.getvalue().strip()[-120:]
                if "already in" in msg: n += 1; continue
                failed.append("%s (%s)" % (f, msg[:120]))
    print("Takedowns: Contracts takedown animations added to %d mission levels%s." % (n, ("; failed: " + ", ".join(failed)) if failed else ""))

def main():
    print("Hitman: Codename 47 - Remastered and Restored\n")
    install(find_game(), "--uninstall" in sys.argv)

def install(game, uninstall=False):
    """Back up originals, then build + install with features.ini (or restore the originals)."""
    print("Game folder:", game, "(%s version)" % {"steam": "Steam", "gog": "GOG"}.get(game_build(game), "unknown"))
    backup = os.path.join(game, BACKUP_NAME)
    first_install = not os.path.isdir(backup)                  # first_launch_resolution: only the very first time
    os.makedirs(backup, exist_ok=True)
    # every mission level + menu + locale + the hand-made files
    # + HitmanDlc.dlc and Repeat.PAL/.DXT (read by the laptop hi-res preview step; Repeat.ANM: brothel_patdown expands C1_4's animations; the build treats this backup as the clean game; the mod
    # never changes it) and every mission laptop (C?_?_Laptop.zip: donors for that step, and rewritten by it)
    # + AllLevels/LapTopMain.zip (its Bank Gothic font draws the laptop's "MERCERS" label, rr_laptop_mercers.py; never changed)
    rels = touched_files() | {"Intro.zip", "Setup/locale.zip", "Setup.exe", "gsc.dll", "HitmanDlc.dlc", "Repeat.PAL", "Repeat.DXT", "Repeat.ANM",
                              "AllLevels/LapTopMain.zip",
                              "Sounds/Speech/English.idx", "Sounds/Speech/English.bin"}
    for d in os.listdir(game):
        if os.path.isdir(os.path.join(game, d)) and d[:1] == "C" and d[1:2].isdigit():
            for f in os.listdir(os.path.join(game, d)):
                if (len(f) == 8 and f.endswith(".zip")) or f.lower().endswith("_laptop.zip"): rels.add(d + "/" + f)
    new_backups = 0; added = read_added(game)
    for rel in sorted(rels - added):          # never back up a file the mod itself added (e.g. BARCODE.txt)
        src, dst = os.path.join(game, rel), os.path.join(backup, rel)
        if os.path.exists(src) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); new_backups += 1
    print("Backup: %d new original files saved in %s" % (new_backups, BACKUP_NAME))

    if uninstall:
        for d, ds, fs in os.walk(backup):
            for f in fs:
                p = os.path.join(d, f); shutil.copy2(p, os.path.join(game, os.path.relpath(p, backup)))
        for rel in sorted(added):
            p = os.path.join(game, rel)
            if os.path.exists(p): os.remove(p)
        restore_ini_files(game)                                    # h47.ini / Hitman.ini back as they were
        sound_channels(game, None, uninstall=True)                 # Hitman.cfg NumBuffers back as it was
        eax_reverb(game, None, uninstall=True)                     # dsound.dll back (DSOAL out, ASI loader's extra winmm.dll out)
        for extra in (ADDED_NAME, "RemasteredRestored_install_log.txt", "c47_checkpoint.bin", os.path.join("scripts", "c47campaign.ini")):   # + the F5 checkpoint
            if os.path.exists(os.path.join(game, extra)): os.remove(os.path.join(game, extra))
        # c47gfx's decoded-texture cache (TextureCache=1): made by the game at run time, so it is not in the added list
        shutil.rmtree(os.path.join(game, "scripts", "textures", "cache"), ignore_errors=True)
        print("Original files restored%s." % (", %d added files removed" % len(added) if added else "")); return

    # work files next to the game, not in %TEMP%: hundreds of MB on C: per install (owner: never fill C:)
    work = tempfile.mkdtemp(prefix="_c47rr_work_", dir=game)
    try:
        # rebuild hand-made files (loose zip members -> real zips) on top of the originals
        hm_out = os.path.join(work, "handmade"); hm = os.path.join(DATA, "handmade")
        for rel in touched_files():
            src = os.path.join(hm, rel); dst = os.path.join(hm_out, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.isdir(src): rebuild_zip(os.path.join(backup, rel), src, dst)
            else: shutil.copy2(src, dst)
        assets = os.path.join(work, "assets"); shutil.copytree(os.path.join(DATA, "assets"), assets)
        fence_dir = os.path.join(DATA, "assets", "fence", "C4_3.zip")
        if os.path.isdir(fence_dir):
            os.remove(os.path.join(assets, "fence", "C4_3.zip")) if os.path.isfile(os.path.join(assets, "fence", "C4_3.zip")) else shutil.rmtree(os.path.join(assets, "fence", "C4_3.zip"))
            rebuild_zip(os.path.join(backup, "C4_ColombianRainForest", "C4_3.zip"), fence_dir, os.path.join(assets, "fence", "C4_3.zip"))
        import build_mod as B
        if hasattr(B, "LOG"): del B.LOG[:]                    # fresh build log when run twice from the window
        B.FRESH, B.HANDMADE, B.ASSETS = backup, hm_out, assets
        B.VERSION_FILE = os.path.join(DATA, "VERSION")          # the main menu version text (package_nexus ships it)
        if hasattr(B, "rebase_models"): B.rebase_models()          # glb model paths follow the installer's assets copy
        B.REPEAT_DIR = game                                    # global Repeat.PAL/.DXT live in the game folder
        B.LOUD_ICON = os.path.join(assets, "icons", "Weapons_Monitor_Silverballer.png")
        B.SD_ICON = os.path.join(assets, "icons", "Weapons_Monitor_SilverballerSilenced.png")
        B.FENCE_MOD = os.path.join(assets, "fence", "C4_3.zip")
        B.SILVERBALLER_DONOR = os.path.join(hm_out, "C1_HongKong", "C1_3.zip")
        B.HARDBALLER_DONOR = os.path.join(hm_out, "C1_HongKong", "C1_4.zip")
        B.RELEASE = os.path.join(work, "release")
        argv = sys.argv
        sys.argv = [argv[0], "--no-test-install", "--features", FEATURES]
        try: B.main()
        finally: sys.argv = argv
        # install: release files over the game; files the mod no longer changes go back to original
        shipped = set()
        for d, ds, fs in os.walk(B.RELEASE):
            for f in fs:
                if f == "BUILD_LOG.txt": continue
                p = os.path.join(d, f); rel = os.path.relpath(p, B.RELEASE).replace("\\", "/"); shipped.add(rel)
                dst = os.path.join(game, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(p, dst)
        for d, ds, fs in os.walk(backup):
            for f in fs:
                p = os.path.join(d, f); rel = os.path.relpath(p, backup).replace("\\", "/")
                if rel not in shipped: shutil.copy2(p, os.path.join(game, rel))
        # remember which shipped files had no original; drop ones a previous install added but this one doesn't ship
        now_added = set(r for r in shipped if not os.path.exists(os.path.join(backup, r)))
        for rel in sorted(added - now_added):
            p = os.path.join(game, rel)
            if os.path.exists(p): os.remove(p)
        open(os.path.join(game, ADDED_NAME), "w", encoding="utf-8").write("".join(r + chr(10) for r in sorted(now_added)))
        shutil.copy2(os.path.join(B.RELEASE, "BUILD_LOG.txt"), os.path.join(game, "RemasteredRestored_install_log.txt"))
        max_graphics(game, B)
        if first_install: first_launch_resolution(game)
        sound_channels(game, B)
        eax_reverb(game, B)
        crouch_step(game, work)
        takedown_step(game, work)
        walk_step(game, work)
        print("\nInstalled %d files. Change the switches and install again to adjust; Uninstall restores the originals." % len(shipped))
    finally:
        shutil.rmtree(work, ignore_errors=True)

if __name__ == "__main__":
    if len(sys.argv) == 1:                                   # double-clicked: the checkbox window
        try:
            import c47rr_gui
        except ImportError:
            c47rr_gui = None                                 # no tkinter: fall back to the console flow
        if c47rr_gui:
            c47rr_gui.run(sys.modules[__name__]); sys.exit(0)
    if "--cli" in sys.argv: sys.argv.remove("--cli")
    try: main()
    except SystemExit: raise
    except Exception:
        traceback.print_exc(); print("\nInstall failed; your original files are in the backup folder.")
    if getattr(sys, "frozen", False): input("\nPress Enter to close.")
