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
INI_RECORD = "_RemasteredRestored_inis"          # each .ini the mod ships, as the last install wrote it (merge_ini)
WORK_PREFIX = "_c47rr_work_"                     # the build's work folder in the game folder (removed after; a stale one too)
PART = ".c47rr_part"                             # a file being copied: renamed to its real name only once complete
MANIFEST = "MANIFEST.txt"                        # data\MANIFEST.txt: "<size><TAB><path>" of every file of data\ (package_nexus)

class InstallError(Exception):
    """A problem the player can fix (game running, folder not writable, download not extracted ...): the message is
    shown on its own, without a traceback."""

def copy_file(src, dst):
    """Copy src to dst so dst is never left half-written: an interrupted copy (window closed, power cut, disk full)
    leaves only dst + PART, never a truncated dst - a truncated file in the backup folder would be taken for the
    player's original on every later run. A read-only dst (a game copied from CD) is made writable first."""
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    if os.path.exists(dst) and not os.access(dst, os.W_OK):
        os.chmod(dst, 0o666)
    tmp = dst + PART
    if os.path.exists(tmp): os.chmod(tmp, 0o666); os.remove(tmp)     # a cut-off copy's leftover (copy2 keeps read-only)
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)

def write_text_file(path, text):
    """Write text (latin-1, newlines as given) the same never-half-written way as copy_file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if os.path.exists(path) and not os.access(path, os.W_OK):
        os.chmod(path, 0o666)
    with open(path + PART, "w", encoding="latin-1", newline="") as f: f.write(text)
    os.replace(path + PART, path)

def clean_leftovers(game):
    """Work folders and half-copied files of an install that was cut off (closed window, crash): hundreds of MB that
    nothing else would ever remove."""
    for d in os.listdir(game):
        if d.startswith(WORK_PREFIX) and os.path.isdir(os.path.join(game, d)):
            shutil.rmtree(os.path.join(game, d), ignore_errors=True)
    for d, ds, fs in os.walk(game):
        for f in fs:
            if f.endswith(PART):
                try: os.chmod(os.path.join(d, f), 0o666); os.remove(os.path.join(d, f))
                except OSError: pass

def preflight(game):
    """Checks before anything in the game folder changes: the folder can be written, the game is not running."""
    probe = os.path.join(game, "_c47rr_write_test.tmp")
    try:
        open(probe, "w").close(); os.remove(probe)
    except OSError:
        raise InstallError("Windows does not let the installer change files in\n  %s\n"
                           "Right-click the installer and pick 'Run as administrator', or move the game out of"
                           " 'Program Files'. Nothing was changed." % game)
    exe = os.path.join(game, "hitman.exe")
    if os.path.exists(exe) and os.access(exe, os.W_OK):         # (a read-only hitman.exe can't tell us anything)
        try:
            open(exe, "r+b").close()
        except OSError:
            raise InstallError("Hitman: Codename 47 is running (hitman.exe is in use). Close the game, then try again."
                               " Nothing was changed.")
    clean_leftovers(game)

def check_package():
    """The installer's own folder must hold features.ini and data\\ (the whole download, extracted). Run straight out of
    the .zip in Explorer, Windows unpacks only the exe into a temporary folder."""
    if not os.path.isfile(FEATURES) or not os.path.isdir(os.path.join(DATA, "assets")):
        raise InstallError("The installer's files were not found next to it (features.ini and the data folder).\n"
                           "Extract the whole download first (right-click the .zip > Extract All), then run\n"
                           "\"C47 Remastered and Restored.exe\" from the extracted folder.")
    # every file of data\ as packaged (package_nexus writes MANIFEST.txt): an antivirus often quarantines the mod's
    # DLLs (unsigned: c47load.dll, dsoal.dll, the .asi plugins) and a cut-off download / extraction leaves files out;
    # the build then went ahead without them and the game started with features silently missing
    man = os.path.join(DATA, MANIFEST)
    if os.path.isfile(man):
        bad = []
        for line in open(man, encoding="utf-8"):
            size, _, rel = line.rstrip("\n").partition("\t")
            p = os.path.join(DATA, rel)
            if rel and (not os.path.isfile(p) or str(os.path.getsize(p)) != size): bad.append(rel.replace("/", "\\"))
        if bad:
            raise InstallError("%d of the installer's own files are missing or damaged, e.g.\n  %s\n"
                               "Your antivirus may have taken them (the mod's DLL and .asi files are unsigned): restore them\n"
                               "from its quarantine and allow this folder, or extract the download again. Nothing was changed."
                               % (len(bad), "\n  ".join("data\\" + b for b in bad[:8])))

def check_space(game, backup, rels):
    """Enough free space on the game's drive for the install (refused before anything changes, not half way through
    with "No space left on device"): the originals still to back up + the build's work copy of data\\ + the release
    it writes (~300 MB) - about 1 GB the first time, a little less later."""
    need = sum(os.path.getsize(os.path.join(game, r)) for r in rels
               if os.path.isfile(os.path.join(game, r)) and not os.path.exists(os.path.join(backup, r)))
    need += sum(os.path.getsize(os.path.join(d, f)) for d, ds, fs in os.walk(DATA) for f in fs) + 300 * 2**20
    free = shutil.disk_usage(game).free
    if free < need:
        raise InstallError("Not enough free space on the game's drive: the install needs about %.1f GB while it runs,"
                           " %.1f GB is free.\nFree some space, then try again. Nothing was changed." % (need / 2**30, free / 2**30))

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

KEYS_NOTE = "Hitman.cfg.Controls_before_RemasteredRestored"   # default_keys: your key lines before the mod, verbatim
# The game's own key set as shipped (EngineData's WSAD default table 0x0ff930c8 = the GOG Hitman.cfg; the key list's
# "IOI original" button): W run, S walk forward, A / D turn ...
STOCK_KEYS = [("WalkForward", 31), ("WalkBackWard", 45), ("WalkLeft", 44), ("WalkRight", 46), ("Run", 17), ("TurnLeft", 30),
              ("TurnRight", 32), ("LeanOutLeft", 16), ("LeanOutRight", 18), ("Sneak", 5), ("ToggleMouseControl", 4),
              ("FireWeapon", 356), ("ReloadWeapon", 2), ("ToggleWeaponMode", 15), ("SelectNext2", 34), ("SelectPrev2", 20),
              ("DropItemInHand", 33), ("DoAction", 57), ("ShowMap", 50), ("ShowLaptop", 59), ("ShowStatus", 60),
              ("Binoculars", 3), ("EmptyHands", 19)]
# "WASD (recommended)" (owner 2026-12-22, Q54 / Q54b: the default on new installs) = mod/setup/Hitman.cfg's key lines
# (test_install_cli checks they are the same): the numpad set, then the WASD key per action (only an action's last
# mapping acts), Binoculars / ToggleMouseControl / ShowStatus without a key (the mod replaces them; c47menu native_keys.rs).
RECOMMENDED_KEYS = [("WalkForward", 76), ("WalkBackWard", 80), ("WalkLeft", 79), ("WalkRight", 81), ("Run", 72),
                    ("TurnLeft", 75), ("TurnRight", 77), ("LeanOutLeft", 71), ("LeanOutRight", 73), ("Sneak", 78),
                    ("ToggleMouseControl", 511), ("FireWeapon", 356), ("ReloadWeapon", 327), ("ToggleWeaponMode", 335),
                    ("SelectNext2", 337), ("SelectPrev2", 329), ("DropItemInHand", 74), ("DoAction", 284), ("ShowMap", 50),
                    ("ShowLaptop", 59), ("ShowStatus", 511), ("Binoculars", 511), ("EmptyHands", 338), ("WalkForward", 17),
                    ("Run", 42), ("WalkLeft", 30), ("WalkRight", 32), ("WalkBackWard", 31), ("TurnLeft", 2),
                    ("TurnRight", 3), ("LeanOutLeft", 44), ("LeanOutRight", 46), ("DoAction", 18), ("Sneak", 57),
                    ("DropItemInHand", 34), ("EmptyHands", 16), ("ReloadWeapon", 19), ("ToggleWeaponMode", 45),
                    ("ShowLaptop", 48)]
_MAPPING = re.compile(r'<Mapping Action="(\w+)"([^>]*)>(.*?)</Mapping>[ \t]*(?:\r?\n)?', re.S)

def _mappings(text):
    """[(action, attributes, scan codes, match)] of every <Mapping> in Hitman.cfg text, in order."""
    return [(m.group(1), m.group(2).strip(), tuple(int(c) for c in re.findall(r'SCode="(\d+)"', m.group(3))), m)
            for m in _MAPPING.finditer(text)]

def _acting(maps):
    """Stock action -> the keys of its LAST mapping (the one the game uses)."""
    return {a: k for a, _, k, _ in maps if not a.startswith("RR")}

def default_keys(game, uninstall=False):
    """New installs start on the mod's "WASD (recommended)" keys (owner 2026-12-22, Q54b). Only a Hitman.cfg whose stock
    key lines are exactly the game's own shipped set (never changed) is rewritten: its key lines are saved verbatim in
    KEYS_NOTE, then they become RECOMMENDED_KEYS (the mod's own RR... lines, if any, are kept). Changed keys, reinstalls
    and updates (KEYS_NOTE there) are left alone. Uninstall puts the saved lines back - unless the keys were changed
    since (then the player's keys stay). env C47RR_DEFAULT_KEYS=0: skipped (the tests' sabotage)."""
    cfg, note = os.path.join(game, "Hitman.cfg"), os.path.join(game, KEYS_NOTE)
    if not os.path.exists(cfg): return                       # (Steam ships none: the game makes its own at first start)
    text = open(cfg, encoding="latin-1", newline="").read()
    maps = _mappings(text)
    span = (maps[0][3].start(), maps[-1][3].end()) if maps else None
    rec = [(a, "", (k,), None) for a, k in RECOMMENDED_KEYS]
    if uninstall:
        if not os.path.exists(note): return
        if span and _acting(maps) == _acting(rec):
            old = open(note, encoding="latin-1", newline="").read()
            open(cfg, "w", encoding="latin-1", newline="").write(text[:span[0]] + old + text[span[1]:])
            print("Hitman.cfg: your keys from before the mod are back")
        else:
            print("Hitman.cfg: keys changed since the install - kept as they are")
        os.remove(note); return
    if os.environ.get("C47RR_DEFAULT_KEYS") == "0" or os.path.exists(note) or not span: return
    stock = sorted((a, at, k) for a, at, k, _ in maps if not a.startswith("RR"))
    if stock != sorted((a, "", (k,)) for a, k in STOCK_KEYS): return      # the player's own keys: never touched
    nl = "\r\n" if "\r\n" in text else "\n"
    block = "".join('<Mapping Action="%s">%s<Key SCode="%d"/>%s</Mapping>%s' % (a, nl, k, nl, nl) for a, k in RECOMMENDED_KEYS)
    block += "".join(m.group(0) for a, _, _, m in maps if a.startswith("RR"))
    open(note, "w", encoding="latin-1", newline="").write(text[span[0]:span[1]])
    open(cfg, "w", encoding="latin-1", newline="").write(text[:span[0]] + block + text[span[1]:])
    print("Hitman.cfg: keys set to the mod's WASD (recommended); the game's own set is one click away in Options >"
          " Mouse & Keyboard (IOI original)")

EAX_NOTE = "_RemasteredRestored_eax.txt"                # eax_reverb: the files that step created (uninstall / switching off removes them)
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

_SECTION = re.compile(r"^\[([^\]]*)\]")

def _ini_values(text):
    """{(section, key) lower case: (key, value)} of the Key=value lines; the FIRST one counts, as for Windows'
    GetPrivateProfileString, which the plugins read and write their ini files with."""
    out = {}; sec = name = ""
    for line in text.splitlines():
        s = line.strip(); m = _SECTION.match(s)
        if m: name = m.group(1).strip(); sec = name.lower(); continue
        if not s or s[0] in ";#" or s.startswith("//") or "=" not in s: continue
        k, v = s.split("=", 1)
        out.setdefault((sec, k.strip().lower()), (name, k.strip(), v.strip()))
    return out

def merge_ini(new, installed, current):
    """An update / reinstall writes the plugins' ini files anew (new keys, new defaults), but the player's own choices
    in them (Options menu keys, subtitles, HUD size, the settings window's boxes ...) must stay. installed = the file as
    the last install wrote it, current = the file now: every value that differs from installed (or a key the game or
    the player added) is the player's and goes into new; everything else takes new's value."""
    inst, cur = _ini_values(installed), _ini_values(current)
    keep = {sk: kv for sk, kv in cur.items() if sk not in inst or inst[sk][2] != kv[2]}
    if not keep: return new
    nl = "\r\n" if "\r\n" in new else "\n"
    lines = new.split(nl); sec = ""; seen = set(); anchor = {}; done = set()
    for i, line in enumerate(lines):
        s = line.strip(); m = _SECTION.match(s)
        if m:
            sec = m.group(1).strip().lower()
            if sec in seen: sec = "\0dup"                         # a repeated section: Windows reads the first one
            else: seen.add(sec); anchor[sec] = i
            continue
        if not s or s[0] in ";#" or s.startswith("//") or "=" not in s: continue
        if sec in anchor: anchor[sec] = i
        sk = (sec, s.split("=", 1)[0].strip().lower())
        if sk in keep and sk not in done:
            lines[i] = line[:line.index("=") + 1] + keep[sk][2]; done.add(sk)
    adds, names = {}, {}
    for (sec, k), (name, key, val) in keep.items():
        if (sec, k) not in done: adds.setdefault(sec, []).append("%s=%s" % (key, val)); names[sec] = name
    for sec in sorted((s for s in adds if s in anchor), key=lambda s: -anchor[s]):    # bottom up: indexes stay right
        lines[anchor[sec] + 1:anchor[sec] + 1] = adds[sec]
    tail = [s for s in adds if s not in anchor and s]        # (keys above every section: Windows never reads them)
    if tail:
        while lines and lines[-1] == "": lines.pop()
        for sec in tail: lines += ["[%s]" % names[sec]] + adds[sec]
        lines.append("")
    return nl.join(lines)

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

def path_argument(argv):
    """The game folder given on the command line: the first argument that is not an option (--uninstall may come
    first) and not the value of --contracts. Quotes and a trailing backslash are dropped ("D:\\Games\\Hitman\\" reaches
    Python as D:\\Games\\Hitman")."""
    args = list(argv[1:])
    while args:
        a = args.pop(0)
        if a == "--contracts": args[:1] = []; continue
        if a.startswith("--"): continue
        return a.strip().strip('"').rstrip("\\/") or a
    return None

def find_game():
    given = path_argument(sys.argv)
    if given is not None:                       # a folder was named: never quietly install into a different one
        if is_game(given): return os.path.abspath(given)
        raise InstallError("hitman.exe was not found in\n  %s\nGive the folder that holds hitman.exe." % given)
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
                copy_file(out, p); n += 1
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
                copy_file(out, p); n += 1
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
                copy_file(out, p); n += 1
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
    if not uninstall: check_package()
    preflight(game)                                            # writable, game not running; a cut-off run's leftovers go
    backup = os.path.join(game, BACKUP_NAME)
    first_install = not os.path.isdir(backup)                  # first_launch_resolution: only the very first time
    if first_install and os.path.exists(os.path.join(game, ADDED_NAME)):
        # the mod is in, its backup is gone (deleted to save space?): the files here now are the MOD's, and taking
        # them for the originals would build the mod on top of itself and make uninstall "restore" modded files
        raise InstallError("The mod is installed here, but its backup of your original game files (%s) is gone,\n"
                           "so the installer can't tell your originals from the mod's files. Nothing was changed.\n"
                           "Restore the original game first (Steam: Properties > Installed Files > Verify integrity;\n"
                           "GOG Galaxy: Manage installation > Verify / Repair), then delete %s in the game folder\n"
                           "and run the installer again." % (BACKUP_NAME, ADDED_NAME))
    if first_install and uninstall:          # never installed here: nothing to restore (it used to "back up" ~100 MB
        print("Nothing to uninstall: the mod was never installed in this folder."); return   # and then skip the first-install steps)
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
    added = read_added(game)
    if not uninstall: check_space(game, backup, rels - added)
    os.makedirs(backup, exist_ok=True)
    new_backups = 0
    for rel in sorted(rels - added):          # never back up a file the mod itself added (e.g. BARCODE.txt)
        src, dst = os.path.join(game, rel), os.path.join(backup, rel)
        if os.path.exists(src) and not os.path.exists(dst):
            copy_file(src, dst); new_backups += 1
    print("Backup: %d new original files saved in %s" % (new_backups, BACKUP_NAME))

    if uninstall:
        for d, ds, fs in os.walk(backup):
            for f in fs:
                p = os.path.join(d, f); copy_file(p, os.path.join(game, os.path.relpath(p, backup)))
        for rel in sorted(added):
            p = os.path.join(game, rel)
            if os.path.exists(p): os.remove(p)
        restore_ini_files(game)                                    # h47.ini / Hitman.ini back as they were
        sound_channels(game, None, uninstall=True)                 # Hitman.cfg NumBuffers back as it was
        default_keys(game, uninstall=True)                         # Hitman.cfg key lines back (if untouched since)
        eax_reverb(game, None, uninstall=True)                     # dsound.dll back (DSOAL out, ASI loader's extra winmm.dll out)
        for extra in (ADDED_NAME, "RemasteredRestored_install_log.txt", "c47_checkpoint.bin", os.path.join("scripts", "c47campaign.ini"),   # + the F5 checkpoint
                      "C47Settings.log"):                          # (the settings window's report file, older versions wrote it on every start)
            if os.path.exists(os.path.join(game, extra)): os.remove(os.path.join(game, extra))
        shutil.rmtree(os.path.join(game, INI_RECORD), ignore_errors=True)
        # c47gfx's decoded-texture cache (TextureCache=1): made by the game at run time, so it is not in the added list
        shutil.rmtree(os.path.join(game, "scripts", "textures", "cache"), ignore_errors=True)
        print("Original files restored%s." % (", %d added files removed" % len(added) if added else "")); return

    # work files next to the game, not in %TEMP%: hundreds of MB on C: per install (owner: never fill C:)
    work = tempfile.mkdtemp(prefix=WORK_PREFIX, dir=game)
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
        B.OWN_CLIPS = False                                    # crouch_step adds C47's own clips after the build (Q23)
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
        shipped = set()
        for d, ds, fs in os.walk(B.RELEASE):
            for f in fs:
                if f != "BUILD_LOG.txt": shipped.add(os.path.relpath(os.path.join(d, f), B.RELEASE).replace("\\", "/"))
        # every file the release overwrites that has an original here is backed up first, not only the ones listed
        # above: one the list missed was recorded as "added" and uninstall DELETED the player's original
        for rel in sorted(shipped - added):
            src, dst = os.path.join(game, rel), os.path.join(backup, rel)
            if os.path.isfile(src) and not os.path.exists(dst): copy_file(src, dst); print("Backup: " + rel)
        now_added = set(r for r in shipped if not os.path.exists(os.path.join(backup, r)))
        # written BEFORE the copy: an install cut off half way still lets uninstall find every file it put in
        write_text_file(os.path.join(game, ADDED_NAME), "".join(r + chr(10) for r in sorted(added | now_added)))
        # install: release files over the game (the player's own ini values kept); files the mod no longer changes
        # go back to original
        record = os.path.join(game, INI_RECORD); kept = 0
        for rel in sorted(shipped):
            p, dst, rec = os.path.join(B.RELEASE, rel), os.path.join(game, rel), os.path.join(record, rel)
            if rel.lower().endswith(".ini") and os.path.isfile(dst) and os.path.isfile(rec):
                rd = lambda q: open(q, encoding="latin-1", newline="").read()
                new, cur = rd(p), rd(dst); merged = merge_ini(new, rd(rec), cur)
                kept += merged != new
                write_text_file(dst, merged)
            else:
                copy_file(p, dst)
            if rel.lower().endswith(".ini"): copy_file(p, rec)       # the mod's own text, to tell the player's changes by
        if os.path.isdir(record):
            for d, ds, fs in os.walk(record):
                for f in fs:
                    rel = os.path.relpath(os.path.join(d, f), record).replace("\\", "/")
                    if rel not in shipped: os.remove(os.path.join(d, f))
        if kept: print("Settings: your own choices kept in %d ini file%s" % (kept, "s" if kept > 1 else ""))
        for d, ds, fs in os.walk(backup):
            for f in fs:
                p = os.path.join(d, f); rel = os.path.relpath(p, backup).replace("\\", "/")
                if rel not in shipped: copy_file(p, os.path.join(game, rel))
        # drop files a previous install added but this one doesn't ship
        for rel in sorted(added - now_added):
            p = os.path.join(game, rel)
            if os.path.exists(p): os.remove(p)
        write_text_file(os.path.join(game, ADDED_NAME), "".join(r + chr(10) for r in sorted(now_added)))
        shutil.copy2(os.path.join(B.RELEASE, "BUILD_LOG.txt"), os.path.join(game, "RemasteredRestored_install_log.txt"))
        max_graphics(game, B)
        if first_install: first_launch_resolution(game)
        sound_channels(game, B)
        default_keys(game)                                         # an untouched stock key set -> WASD (recommended)
        eax_reverb(game, B)
        crouch_step(game, work)
        takedown_step(game, work)
        walk_step(game, work)
        # an antivirus may delete a fresh DLL / .asi right after it was written: say so instead of "Installed"
        gone = sorted(r for r in shipped if not os.path.isfile(os.path.join(game, r)))
        if gone:
            raise InstallError("The mod was copied in, but %d of its files are gone again, e.g.\n  %s\n"
                               "Your antivirus probably removed them: restore them from its quarantine and allow the game\n"
                               "folder, then install again (your original files are safe in %s)."
                               % (len(gone), "\n  ".join(gone[:8]), BACKUP_NAME))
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
    failed = True
    try: main(); failed = False
    except SystemExit: raise
    except InstallError as e:
        print("\n" + str(e))
    except Exception:
        traceback.print_exc()
        print("\nInstall failed (the lines above say where). Your original files are safe in the %s folder: run the"
              " installer again, or run it with --uninstall to put them back." % BACKUP_NAME)
    if getattr(sys, "frozen", False):
        try: input("\nPress Enter to close.")
        except EOFError: pass
    sys.exit(1 if failed else 0)
