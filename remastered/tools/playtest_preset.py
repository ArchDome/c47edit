"""Playtest presets: flip feature switches and plugin settings on an installed playtest - no ship, no rebuild.

python playtest_preset.py list                    the presets (tools/presets/playtest/*.ini) and what each is for
python playtest_preset.py show <name>             what a preset sets
python playtest_preset.py apply "<playtest dir>"  apply the preset named in <dir>/playtest-preset.txt
                                                  (what "Apply preset.bat" in every playtest folder runs)

A preset file (tools/presets/playtest/<name>.ini):
  [preset]                      about = one line; variants = <file in tools/presets> <prefix> -> <ini> <section>
                                take = <file in tools/presets> <section>... -> <ini>; tune = <ini> <section>...
                                guide = <text file in tools/presets>: copied into PLAYTEST NOTES
  [features.ini <section>]      feature switches (yes / no): applied by re-running THIS playtest's installer copy
                                (build/playtest_installers/NNN, hard links to the package it was made from) with
                                features.ini = as packaged + these keys. Same build, other switches: no rebuild.
  [<plugin>.ini <section>]      keys set in scripts/<plugin>.ini after the install (restart the game to see them)
"<name>.<variant>" also copies section <prefix>.<Variant> of the variants file into <ini> [<section>]
(suspicion.forgiving = the suspicion preset + tools/presets/suspicion.ini [Detection.Forgiving] as c47menu.ini [Detection]).

Switching presets undoes the previous preset's plugin keys (back to the values they had before it) and installs
with the new preset's switches; keys no preset touches - your own edits - are left alone. The scripts/*.ini files
are copied to *.ini.before-preset before a re-install (the installer rewrites them).
"none" in playtest-preset.txt = the build as packaged. Unknown arguments are refused (acting tool: no --help probe).
"""
import hashlib, json, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
PRESETS = os.path.join(HERE, "presets", "playtest")
VARIANT_DIR = os.path.join(HERE, "presets")
INSTALLERS = os.path.join(C47, "build", "playtest_installers")
EXE_NAME = "C47 Remastered and Restored.exe"
CHOICE = "playtest-preset.txt"
STATE = "playtest-preset-applied.json"
LOG = "playtest-preset-log.txt"            # what the installer said the last time "Apply preset.bat" ran it
LOCK = "playtest-preset.lock"              # held while a preset is being applied: a second window on the same folder is refused
NOT_DONE = []                              # parts of a preset that did not go in, in plain words: the last lines of the window

# ---------------------------------------------------------------- ini text, edited line by line (comments + CRLF kept)
def sections(text):
    """{section: {key: value}} of an ini text (keys keep their case; later duplicates win)."""
    out = {}; cur = None
    for line in text.splitlines():
        s = line.strip()
        if not s or s[0] in ";#": continue
        m = re.match(r"\[(.+)\]$", s)
        if m: cur = m.group(1).strip(); out.setdefault(cur, {}); continue
        if cur is not None and "=" in s:
            k, v = s.split("=", 1); out[cur][k.strip()] = v.strip()
    return out

def get_key(text, section, key):
    return sections(text).get(section, {}).get(key)

def set_keys(text, section, values, sep="="):
    """text with section's keys set (value None = the key's line removed); missing keys are added at the end of the
    section, a missing section at the end of the file. Line endings follow the file."""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl); todo = dict(values); cur = None; last = {}   # section -> index of its last key line
    out = []
    for line in lines:
        s = line.strip()
        m = re.match(r"\[(.+)\]$", s)
        if m: cur = m.group(1).strip(); last.setdefault(cur, len(out)); out.append(line); continue
        if cur == section and s and s[0] not in ";#" and "=" in s:
            k = s.split("=", 1)[0].strip()
            hit = next((x for x in todo if x.lower() == k.lower()), None)
            if hit is not None:
                v = todo.pop(hit)
                if v is None: continue
                line = "%s%s%s" % (k, " = " if " = " in line else sep, v)
        out.append(line)
        if cur is not None and s and s[0] not in ";#": last[cur] = len(out) - 1
    if all(v is None for v in values.values()) and section in last:     # undo: a section left with no lines at all
        i = next(j for j, l in enumerate(out) if re.match(r"\[(.+)\]$", l.strip()) and l.strip()[1:-1].strip() == section)
        j = i + 1
        while j < len(out) and not out[j].strip(): j += 1
        if j >= len(out) or re.match(r"\[(.+)\]$", out[j].strip()):
            del out[i:j]
            if i == len(out):                              # it was the last section: drop the blank lines before it
                while out and not out[-1].strip(): out.pop()
                if lines and lines[-1] == "": out.append("")   # keep the file's final line break
            else:
                while i > 0 and not out[i - 1].strip() and not out[i].strip(): del out[i - 1]; i -= 1
    add = ["%s%s%s" % (k, sep, v) for k, v in todo.items() if v is not None]
    if add:
        if section in last: out[last[section] + 1:last[section] + 1] = add
        else:
            while out and out[-1] == "": out.pop()
            out += ["", "[%s]" % section] + add + [""]
    return nl.join(out)

# ---------------------------------------------------------------- presets
def names():
    return sorted(f[:-4] for f in os.listdir(PRESETS) if f.endswith(".ini")) if os.path.isdir(PRESETS) else []

def load(name):
    """{"name", "about", "features": {section: {k: v}}, "inis": {ini: {section: {k: v}}}} - SystemExit if unknown."""
    if name.lower() == "none": return {"name": "none", "about": "the build as packaged", "features": {}, "inis": {}}
    base, _, variant = name.partition(".")
    p = os.path.join(PRESETS, base.lower() + ".ini")
    if not re.match(r"^[A-Za-z0-9_-]+$", base) or not os.path.exists(p):
        sys.exit("unknown preset %r - presets: %s" % (name, ", ".join(names() + ["none"])))
    secs = sections(open(p, encoding="utf-8").read())
    head = secs.pop("preset", {})
    pr = {"name": name.lower(), "about": head.get("about", ""), "features": {}, "inis": {},
          "tune": head.get("tune", "").split(),                # [ini, section, section...]: listed in the notes
          "guide": head.get("guide", "")}                      # a text file in tools/presets: copied into the notes
    if pr["guide"] and (not re.match(r"^[A-Za-z0-9_.-]+$", pr["guide"]) or not os.path.exists(os.path.join(VARIANT_DIR, pr["guide"]))):
        sys.exit("%s: guide = %s - no such file in tools/presets" % (p, pr["guide"]))
    for sec, kv in secs.items():
        f, _, s = sec.partition(" ")
        if not f.lower().endswith(".ini") or not s: sys.exit("%s: section [%s] should be [<file>.ini <section>]" % (p, sec))
        if f.lower() == "features.ini": pr["features"].setdefault(s, {}).update(kv)
        else: pr["inis"].setdefault(f.lower(), {}).setdefault(s, {}).update(kv)
    # take = <file in tools/presets> <section> [<section>...] -> <ini>: those sections' keys, same section names
    m = re.match(r"(\S+)((?:\s+[^\s>-]\S*)+)\s*->\s*(\S+)$", head.get("take", ""))
    if head.get("take") and not m: sys.exit("%s: take = <file> <section>... -> <ini>" % p)
    if m:
        tf, secs_, ini = m.group(1), m.group(2).split(), m.group(3).lower()
        ts = sections(open(os.path.join(VARIANT_DIR, tf), encoding="utf-8", errors="replace").read())
        for s in secs_:
            if s not in ts: sys.exit("%s has no [%s]" % (tf, s))
            pr["inis"].setdefault(ini, {}).setdefault(s, {}).update(ts[s])
    if variant:
        m = re.match(r"(\S+)\s+(\S+)\s*->\s*(\S+)\s+(\S+)$", head.get("variants", ""))
        if not m: sys.exit("preset %s has no variants" % base)
        vf, prefix, ini, target = m.groups()
        vs = sections(open(os.path.join(VARIANT_DIR, vf), encoding="utf-8").read())
        hit = next((s for s in vs if s.lower() == ("%s.%s" % (prefix, variant)).lower()), None)
        if not hit:
            sys.exit("no variant %r - %s variants: %s" % (variant, base, ", ".join(
                "%s.%s" % (base, s.split(".", 1)[1].lower()) for s in vs if s.startswith(prefix + "."))))
        pr["inis"].setdefault(ini.lower(), {}).setdefault(target, {}).update(vs[hit])
    return pr

def describe(pr):
    lines = ["%s: %s" % (pr["name"], pr["about"] or "-")]
    for s, kv in sorted(pr["features"].items()):
        lines.append("  features.ini [%s] %s" % (s, " ".join("%s=%s" % x for x in kv.items())))
    for ini, secs in sorted(pr["inis"].items()):
        for s, kv in secs.items():
            lines.append("  scripts\\%s [%s] %s" % (ini, s, " ".join("%s=%s" % x for x in kv.items())))
    return "\n".join(lines)

def guide_text(pr):
    """The preset's guide file (what to look at, what's experimental, the ini key that turns each off), or ""."""
    if not pr.get("guide"): return ""
    return open(os.path.join(VARIANT_DIR, pr["guide"]), encoding="utf-8").read().strip()

def tune_text(game, pr):
    """The numbers to tune for this preset, as installed in the playtest: one block per section of the `tune` line."""
    if len(pr.get("tune") or []) < 2: return ""
    ini, secs = pr["tune"][0], pr["tune"][1:]
    p = os.path.join(game, "scripts", ini)
    if not os.path.exists(p): return ""
    have = sections(open(p, encoding="latin-1").read())
    lines = ["NUMBERS TO TUNE (scripts\\%s in the game folder - edit, save, restart the game; a preset switch puts its own"
             " keys back)" % ini]
    for s in secs:
        kv = next((v for k, v in have.items() if k.lower() == s.lower()), None)
        if kv is None: lines.append("  [%s] - not in this build" % s); continue
        lines.append("  [%s]" % s)
        row = ""
        for k, v in kv.items():
            item = "%s=%s" % (k, v)
            if len(row) + len(item) > 100: lines.append("    " + row.rstrip()); row = ""
            row += item + "  "
        if row: lines.append("    " + row.rstrip())
    return "\n".join(lines)

def features_text(base_text, pr):
    t = base_text
    for s, kv in pr["features"].items(): t = set_keys(t, s, kv, sep=" = ")
    return t

# ---------------------------------------------------------------- the installer copy a playtest keeps
def link_installer(pkg, num, keep=3):
    """build/playtest_installers/NNN = hard links to the package (0 bytes extra; package_nexus deletes and rewrites its
    folder, so the links keep THIS build). Only the newest `keep` are kept. Returns the folder or None (no hard links)."""
    dst = os.path.join(INSTALLERS, "%03d" % num)
    if os.path.isdir(dst): shutil.rmtree(dst)
    try:
        for d, ds, fs in os.walk(pkg):
            o = os.path.join(dst, os.path.relpath(d, pkg)); os.makedirs(o, exist_ok=True)
            for f in fs:
                if f == "features.ini": shutil.copy2(os.path.join(d, f), os.path.join(o, f))   # a real copy: we rewrite it
                else: os.link(os.path.join(d, f), os.path.join(o, f))
    except OSError as e:
        print("  (no installer copy for presets: %s)" % e); shutil.rmtree(dst, ignore_errors=True); return None
    olds = sorted(x for x in os.listdir(INSTALLERS) if re.match(r"\d{3}$", x))
    for x in olds[:-keep]: shutil.rmtree(os.path.join(INSTALLERS, x), ignore_errors=True)
    return dst

def write_features(inst, text):
    p = os.path.join(inst, "features.ini")
    if os.path.exists(p): os.remove(p)                     # never write through a hard link
    open(p, "w", encoding="utf-8", newline="").write(text)

def packaged_features(inst):
    p = os.path.join(inst, "features.packaged.ini")
    if not os.path.exists(p): shutil.copy2(os.path.join(inst, "features.ini"), p)
    return open(p, encoding="utf-8", newline="").read()

def run_installer(inst, game, contracts=None, show=False):
    """Run the installer copy; returns what it said. show=True ("Apply preset.bat"): a line per finished level, and what it said goes to
    LOG in the game folder. Exits with a plain sentence if it failed."""
    args = [os.path.join(inst, EXE_NAME), game] + (["--contracts", contracts] if contracts and os.path.isdir(contracts) else [])
    if show: code, out = watched(args, inst, game)
    else:
        r = subprocess.run(args, cwd=inst, input="\n", capture_output=True, text=True, timeout=7200)   # 12-25 night: the Contracts walk took 1303 s on a busy PC
        code, out = r.returncode, (r.stdout + r.stderr).strip()
    if code or "Installed" not in out: raise InstallFailed(out)
    for l in out.splitlines():                                  # "Contracts walk: ... in 12 mission levels; failed: C1_4.zip (...)"
        if re.match(r"(Crouch walk|Contracts walk|Takedowns): .*(failed: |not found)", l): NOT_DONE.append(l.strip())
    return out

class InstallFailed(SystemExit):
    """The installer did not get to its end. text = its own words for the player, without the Python lines (those are in LOG)."""
    def __init__(self, out):
        t = out.replace("Press Enter to close.", "").strip()
        i = t.rfind("Install failed (")
        self.nothing_changed = "Nothing was changed" in t[-1500:]
        self.text = (t[t.rfind("\n", 0, i - 2) + 1:i] if i > 0 else "\n".join(t.splitlines()[-8:])).strip()
        super().__init__("install failed:\n" + out[-2000:])

# ---------------------------------------------------------------- the window's progress lines
def level_files(d):
    """Mission levels (C1_2.zip) in d and one folder below; not laptops, cutscenes or a file still being written under another name."""
    n = set()
    for r, ds, fs in os.walk(d):
        if r != d: ds[:] = []
        n |= {f for f in fs if re.match(r"C\d_\d\.zip$", f)}
    return n

def work_folders(game): return {x for x in os.listdir(game) if x.startswith("_c47rr_work_")}

def progress(game, old=()):
    """[(what, levels done)] of the running installer, read from its work folder in the game folder (c47rr_install: release\\, then crouch\\,
    takedown\\, walk\\, one level after the other). The newest file may still be being written: it counts once something follows it.
    old = the folders a closed window left behind: the installer clears them away only after its first checks."""
    works = [os.path.join(game, x) for x in work_folders(game) - set(old)]
    if not works: return []
    w = max(works, key=os.path.getmtime); out = []
    steps = [(d, t) for d, t in (("release", "Building the levels"), ("crouch", "Adding 47's crouch moves"), ("takedown", "Adding the takedown moves"),
                                 ("walk", "Adding 47's new walk")) if os.path.isdir(os.path.join(w, d))]
    for i, (d, t) in enumerate(steps):
        n = len(level_files(os.path.join(w, d)))
        over = i + 1 < len(steps) or (d == "release" and os.path.exists(os.path.join(w, d, "Intro.zip")))
        out.append((t, n if over else max(0, n - 1)))
    return out

def kill_with_me(p):
    """Tie the installer (and the second process its exe starts) to this window: closing it, or this script dying, ends both. Else it went
    on unseen and a second "Apply preset.bat" worked in the same folder at the same time. Returns the job handle (keep it) or None."""
    import ctypes
    from ctypes import wintypes as W
    class Limits(ctypes.Structure):                             # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("flags", W.DWORD), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", W.DWORD),
                    ("d", ctypes.c_size_t), ("e", W.DWORD), ("f", W.DWORD), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateJobObjectW.restype = W.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, W.LPCWSTR]; k.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
    k.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]; k.CloseHandle.argtypes = [W.HANDLE]
    job = k.CreateJobObjectW(None, None); i = Limits(); i.flags = 0x2000          # KILL_ON_JOB_CLOSE
    if not job or not k.SetInformationJobObject(job, 9, ctypes.byref(i), ctypes.sizeof(i)) or not k.AssignProcessToJobObject(job, int(p._handle)): return None
    return lambda: k.CloseHandle(job)

def watched(args, inst, game):
    log = os.path.join(game, LOG); said = {}; old = work_folders(game)
    with open(log, "wb") as f:
        p = subprocess.Popen(args, cwd=inst, stdin=subprocess.PIPE, stdout=f, stderr=subprocess.STDOUT)
        end = kill_with_me(p)
        try:
            try: p.stdin.write(b"\n"); p.stdin.close()             # its "Press Enter to close."
            except OSError: pass
            total = len(level_files(game)) or 13
            while True:
                code = p.poll()
                try: now = progress(game, old)
                except OSError: now = []                         # a folder that went away while it was read
                for what, n in now:
                    for k in range(said.get(what, 0) + 1, n + 1): print("  %s: %d of %d levels done" % (what, k, total), flush=True)
                    said[what] = max(n, said.get(what, 0))
                if code is not None: break
                time.sleep(0.5)
        finally:
            if end: end()
            elif p.poll() is None: p.kill()
    return code, open(log, encoding="utf-8", errors="replace").read().strip()

def lock(game):
    """The open lock file, or None when another window is at work in this folder. Windows lets go of it when the process ends, however it ends."""
    import msvcrt
    f = open(os.path.join(game, LOCK), "a+")
    try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
    except OSError: f.close(); return None

# ---------------------------------------------------------------- the owner's own files: never in the packaged installer
def switches(feats):
    """{switch: True / False} of a features.ini text (inline comments off; a later line wins, as in build_mod.load_features)."""
    return {k: v.split(";")[0].strip().lower() in ("yes", "true", "1", "on") for s in sections(feats).values() for k, v in s.items()}

def own_sounds(game, feats):
    """fight_music's track. build_mod copies it from music-preview, but the packaged installer has no music-preview and build/release
    is built with mod/features.ini (fight_music = no): a preset that switched it on got a feature that never made a sound (12-25)."""
    if not switches(feats).get("fight_music"): return
    src = os.path.join(C47, "music-preview", "Romania", "Mellow Fighting.wav")
    if not os.path.exists(src): print("  (fight_music: %s is missing - no fight music)" % src); NOT_DONE.append("The fight music: its sound file is missing."); return
    os.makedirs(os.path.join(game, "Sounds"), exist_ok=True); shutil.copy2(src, os.path.join(game, "Sounds", "FightMusic.wav"))
    print("Sounds/FightMusic.wav (fight_music)")

TEX_SWITCHES = ("fine_dirt", "smooth_signs", "sharp_theatre_walls")
def digest(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None

def own_textures(game, pr, feats, before=None, strict=True):
    """The upscaled pack with this playtest's own texture switches, into an empty texture folder. Into a full one go only the pictures of
    the switches that changed since they were last put there: playtest-preset-applied.json keeps those switches ("tex_switches") and the pictures
    they made ("tex_files") - not the last features text, which also moves on under a preset without upscaled textures (review 2026-12-25).
    A picture that is neither the pack's nor ours is the player's and stays. before: the features text to go by in an older playtest without
    that note. strict=False ("Apply preset.bat"): a change that can't be made is a plain message; the next Apply tries it again."""
    import c47_tex_options as T
    cfg = pr["inis"].get("c47gfx.ini", {}).get("Render", {})
    if cfg.get("TextureReplace") != "1": return
    tdir = os.path.join(game, "scripts", cfg.get("TextureFolder", "textures")); src = os.path.join(C47, "mod", "assets", "textures")
    if not (os.path.isdir(src) and os.listdir(src)): return
    sw = {k: switches(feats).get(k) is True for k in TEX_SWITCHES}; st = read_state(game); made = dict(st.get("tex_files") or {})
    if not (os.path.isdir(tdir) and os.listdir(tdir)):
        for line in T.fill(src, tdir, {}): print("scripts/textures: " + line, flush=True)
        have = {k: False for k in TEX_SWITCHES}; made = {}
    else:
        have = st.get("tex_switches")
        if have is None:
            if before is None: return
            have = {k: switches(before).get(k) is True for k in TEX_SWITCHES}
    pack = lambda n: os.path.join(src, n + ".png")
    for k in TEX_SWITCHES:
        if sw[k] == bool(have.get(k)): continue
        tmp = os.path.join(game, "scripts", "textures_new"); shutil.rmtree(tmp, ignore_errors=True)
        try:
            os.makedirs(tmp); names = T.files(k); kept = []
            for n in names:
                if os.path.exists(pack(n)): shutil.copyfile(pack(n), os.path.join(tmp, n + ".png"))
            if sw[k]:
                if not strict and k == "sharp_theatre_walls" and os.path.exists(T.U.LOCK): raise RuntimeError("the PC is busy with a build")   # it would wait for hours
                T.apply(tmp, [k])
            for n in names:
                new, cur = os.path.join(tmp, n + ".png"), os.path.join(tdir, n + ".png"); d = digest(cur)
                ours = d in (digest(pack(n)), digest(new)) or (n in made and made[n] == d) or (d is None and have.get(k) and n not in made)
                if not ours: kept.append(n); continue
                if os.path.exists(new): os.replace(new, cur)
                elif d is not None: os.remove(cur)
                made[n] = digest(cur)
            have[k] = sw[k]
            print("scripts/textures: %s %s (%d textures%s)" % (k, "on" if sw[k] else "off", len(names) - len(kept),
                  "; your own kept: " + ", ".join(kept) if kept else ""), flush=True)
        except (Exception, SystemExit, KeyboardInterrupt) as e:
            if strict: raise
            NOT_DONE.append("The textures of %s." % k)
            print("  (%s could not be changed: %s. The game works with the textures it has; \"Apply preset.bat\" tries it again next time.)"
                  % (k, str(e) or type(e).__name__), flush=True)
        finally: shutil.rmtree(tmp, ignore_errors=True)
    st = read_state(game); st["tex_switches"], st["tex_files"] = have, made; write_state(game, st)

# ---------------------------------------------------------------- apply
def set_plugin_keys(game, pr, state):
    """Set the preset's plugin ini keys; state["orig"] remembers each key's value before (None = wasn't there)."""
    orig = {}
    for ini, secs in pr["inis"].items():
        p = os.path.join(game, "scripts", ini)
        if not os.path.exists(p): print("  (no scripts\\%s - skipped)" % ini); continue
        t = open(p, encoding="latin-1", newline="").read()
        for s, kv in secs.items():
            for k in kv: orig.setdefault(ini, {}).setdefault(s, {})[k] = get_key(t, s, k)
            t = set_keys(t, s, kv)
        open(p, "w", encoding="latin-1", newline="").write(t)
    state["orig"] = orig

def undo_plugin_keys(game, state):
    for ini, secs in (state.get("orig") or {}).items():
        p = os.path.join(game, "scripts", ini)
        if not os.path.exists(p): continue
        t = open(p, encoding="latin-1", newline="").read()
        for s, kv in secs.items(): t = set_keys(t, s, kv)
        open(p, "w", encoding="latin-1", newline="").write(t)
    state["orig"] = {}

def read_state(game):
    try: return json.load(open(os.path.join(game, STATE)))
    except (OSError, ValueError): return {}

def write_state(game, st):
    json.dump(st, open(os.path.join(game, STATE), "w"), indent=1)

def write_choice(game, name):
    open(os.path.join(game, CHOICE), "w").write(
        "%s\n\n; The preset for this playtest: one of %s (suspicion.<variant>: stock / forgiving / harder).\n"
        "; Change the first line, close the game, then double-click \"Apply preset.bat\" - no new build needed.\n"
        "; What each one sets: \"Apply preset.bat\" prints it; the files are in tools\\presets\\playtest.\n"
        % (name, ", ".join(names() + ["none"])))

def game_running(game):
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='hitman.exe'\" | ForEach-Object { $_.ExecutablePath }"],
                       capture_output=True, text=True)
    g = os.path.normcase(os.path.abspath(game)) + os.sep
    return any(os.path.normcase(p.strip()).startswith(g) for p in r.stdout.splitlines() if p.strip())

def apply(game, name=None, installed=False, contracts=None):
    """Apply preset `name` (default: the playtest's playtest-preset.txt) to an installed playtest. installed=True:
    the install that just ran already used this preset's switches (make_playtest), only plugin keys are left."""
    game = os.path.abspath(game)
    if name is None:
        p = os.path.join(game, CHOICE)
        if not os.path.exists(p): sys.exit("no %s in %s" % (CHOICE, game))
        name = next((l.strip() for l in open(p) if l.strip() and not l.lstrip().startswith(";")), "none")
    pr = load(name)
    st = read_state(game)
    inst = st.get("installer") or ""
    feats = features_text(packaged_features(inst), pr) if inst and os.path.isdir(inst) else None
    print(describe(pr))
    if not installed and game_running(game): sys.exit("The game is still running from this folder. Close it, then start \"Apply preset.bat\" again. Nothing was changed.")
    inis = {f: open(os.path.join(game, "scripts", f), "rb").read() for f in os.listdir(os.path.join(game, "scripts")) if f.endswith(".ini")}
    if pr["features"] and feats is None:
        sys.exit("this playtest has no installer copy (build/playtest_installers) - switches need a new playtest:"
                 " make_playtest.py quick \"<title>\" --preset " + pr["name"])
    undo_plugin_keys(game, st)
    if st.get("unfinished") and not installed: print("The last change did not get to its end. It is done again from the start.")
    if feats is not None and (feats != st.get("features") or st.get("unfinished")) and not installed:
        for f in os.listdir(os.path.join(game, "scripts")):
            if f.endswith(".ini"): shutil.copy2(os.path.join(game, "scripts", f), os.path.join(game, "scripts", f + ".before-preset"))
        write_features(inst, feats)
        # noted before the first file changes: a closed window leaves old and new levels side by side, and going back to the preset
        # that was on found "its" switches in the note and installed nothing
        s2 = read_state(game); s2["unfinished"] = pr["name"]; write_state(game, s2)
        print("\nThis takes up to 25 minutes. Please leave this window open, and do not start the game yet.", flush=True)
        try: run_installer(inst, game, contracts or st.get("contracts"), show=True)
        except InstallFailed as e:
            if e.nothing_changed:
                for f, b in inis.items(): open(os.path.join(game, "scripts", f), "wb").write(b)
                s2.pop("unfinished"); s2.update({"unfinished": st["unfinished"]} if st.get("unfinished") else {}); write_state(game, s2)
            sys.exit("\nIt did not work: the installer stopped.\n%s\n\n%s\nEverything it said is in %s in the game folder."
                     % (e.text, "The game is as it was before." if e.nothing_changed else
                        "Do not start the game yet: some levels may be new and others old. Start \"Apply preset.bat\" again, it does the whole change over.", LOG))
        pt = os.path.join(game, "scripts", "c47menu.ini")      # playtest builds keep the debug mode on (make_playtest)
        if os.path.exists(pt):
            t = open(pt, "rb").read(); open(pt, "wb").write(t.replace(b"PlaytestDebug=0", b"PlaytestDebug=1"))
        own_sounds(game, feats)
    before = st.get("features") or (packaged_features(inst) if feats is not None else None)
    if feats is not None: st["features"] = feats
    set_plugin_keys(game, pr, st)
    st.pop("unfinished", None)
    st["preset"] = pr["name"]; write_state(game, st); write_choice(game, pr["name"])
    if feats is not None and not installed:             # last: the settings are in and noted, whatever happens to a picture (review 2026-12-25)
        try: own_textures(game, pr, feats, before, strict=False)
        except (Exception, KeyboardInterrupt) as e: NOT_DONE.append("The textures."); print("  (the textures were not changed: %s)" % (str(e) or type(e).__name__))
    if installed: print("preset %s applied to %s" % (pr["name"], os.path.basename(game)))
    elif NOT_DONE: print("\nThe preset %s is in, but this part did not work:\n  %s\nYou can start the game; it runs without that part." % (pr["name"], "\n  ".join(NOT_DONE)))
    else: print("\nDone. You can start the game. (preset: %s)" % pr["name"])
    return pr

def main():
    a = sys.argv[1:]
    if a == ["list"]:
        for n in names(): print(describe(load(n)).splitlines()[0])
        return
    if len(a) == 2 and a[0] == "show": return print(describe(load(a[1])))
    if len(a) == 2 and a[0] == "apply" and os.path.isdir(a[1]):
        held = lock(a[1])
        if not held: sys.exit("Another window is already changing this playtest. Wait until that one says Done. Nothing was changed here.")
        try: apply(a[1])
        except OSError as e:                                    # a full disk, a file held open by another program
            sys.exit("\nIt did not work: %s\nStart \"Apply preset.bat\" again; if the same line comes back, restart the PC first." % e)
        held.close()
        if os.environ.get("C47_PRESET_PAUSE"):
            try: input("\nPress Enter to close this window.")
            except EOFError: pass
        return
    sys.exit(__doc__.strip() + "\n\nusage: playtest_preset.py list | show <name> | apply \"<playtest dir>\"")

if __name__ == "__main__":
    main()
