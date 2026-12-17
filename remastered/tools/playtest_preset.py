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
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
PRESETS = os.path.join(HERE, "presets", "playtest")
VARIANT_DIR = os.path.join(HERE, "presets")
INSTALLERS = os.path.join(C47, "build", "playtest_installers")
EXE_NAME = "C47 Remastered and Restored.exe"
CHOICE = "playtest-preset.txt"
STATE = "playtest-preset-applied.json"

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

def run_installer(inst, game, contracts=None):
    args = [os.path.join(inst, EXE_NAME), game] + (["--contracts", contracts] if contracts and os.path.isdir(contracts) else [])
    r = subprocess.run(args, cwd=inst, input="\n", capture_output=True, text=True, timeout=1200)
    out = (r.stdout + r.stderr).strip()
    if "Installed" not in out: sys.exit("install failed:\n" + out[-2000:])
    return out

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
    if not installed and game_running(game): sys.exit("the game is running from this folder - close it first")
    undo_plugin_keys(game, st)
    if pr["features"] and feats is None:
        sys.exit("this playtest has no installer copy (build/playtest_installers) - switches need a new playtest:"
                 " make_playtest.py quick \"<title>\" --preset " + pr["name"])
    if feats is not None and feats != st.get("features") and not installed:
        for f in os.listdir(os.path.join(game, "scripts")):
            if f.endswith(".ini"): shutil.copy2(os.path.join(game, "scripts", f), os.path.join(game, "scripts", f + ".before-preset"))
        write_features(inst, feats)
        print("re-installing this build with the preset's switches (a few minutes)...", flush=True)
        run_installer(inst, game, contracts or st.get("contracts"))
        pt = os.path.join(game, "scripts", "c47menu.ini")      # playtest builds keep the debug mode on (make_playtest)
        if os.path.exists(pt):
            t = open(pt, "rb").read(); open(pt, "wb").write(t.replace(b"PlaytestDebug=0", b"PlaytestDebug=1"))
    if feats is not None: st["features"] = feats
    set_plugin_keys(game, pr, st)
    st["preset"] = pr["name"]; write_state(game, st); write_choice(game, pr["name"])
    print("preset %s applied to %s - start the game." % (pr["name"], os.path.basename(game)))
    return pr

def main():
    a = sys.argv[1:]
    if a == ["list"]:
        for n in names(): print(describe(load(n)).splitlines()[0])
        return
    if len(a) == 2 and a[0] == "show": return print(describe(load(a[1])))
    if len(a) == 2 and a[0] == "apply" and os.path.isdir(a[1]):
        apply(a[1])
        if os.environ.get("C47_PRESET_PAUSE"): input("\npress Enter to close")
        return
    sys.exit(__doc__.strip() + "\n\nusage: playtest_preset.py list | show <name> | apply \"<playtest dir>\"")

if __name__ == "__main__":
    main()
