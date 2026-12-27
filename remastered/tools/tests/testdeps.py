"""What each headless test depends on, as a content hash - so ship.py can skip tests whose inputs did not change
since they last passed (run_all.py --skip-unchanged). Conservative: when in doubt a test depends on MORE.

A test's fingerprint is the SHA-1 of:
  - py:      its own file + every local module it imports, transitively (tests/, re/, tools/, ../mind palace/tools),
             plus any local file named in a string literal (e.g. a .py it runs, a .pkl / .ini it reads);
  - plugins: the source tree (git ls-files: tracked + untracked, .gitignore'd build output left out) of every
             plugin it names (c47menu, c47hud ...), plus plugins/common, plugins/stublibs, the plugins/ top-level
             files and tools/build_plugins.py. A test naming no plugin but loading "*.asi" / the ASI loader / the
             plugins folder depends on ALL plugins;
  - build:   the built files the game reads - build/release (minus BUILD_LOG.txt and scripts/*.asi, which the
             plugins hash stands for) + mod/setup + mod/test-setup + mod/features.ini. Level files (C1_4.zip,
             C1_4_Laptop.zip, ...) count only for the levels the test names (C1_4 ...); a test naming no level, or
             going through the menus (Game(None), menu_*), depends on every level;
  - env:     C47_WIDE / C47_GAME (they change what a test runs against).
  A test that imports build_mod also depends on mod/handmade (sizes + mtimes: game data, not in git).
ALWAYS-run (never skipped): tests in ALWAYS below, and any test that imports modules dynamically (importlib,
__import__, runpy, exec) - their inputs can't be read off the source.

python tests/testdeps.py [name ...]     print each test's dependencies (no game, a few seconds)
"""
import ast, glob, hashlib, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
RE_DIR = os.path.join(TOOLS, "re")
SEARCH = [HERE, RE_DIR, TOOLS, os.path.join(os.path.dirname(C47), "mind palace", "tools")]
RESULTS = os.path.join(TOOLS, "test-results")
PASS_FILE = os.path.join(RESULTS, "pass_cache.json")
RELEASE = os.path.join(C47, "build", "release")
HASH_CACHE = os.path.join(RESULTS, "hash_cache.json")
PLUGINS = ("c47gfx", "c47hud", "c47load", "c47menu", "c47turn")
PLUGIN_SHARED = ("common", "stublibs")
MAX_AGE_DAYS = float(os.environ.get("C47_SKIP_MAX_DAYS", "7"))   # a skip never trusts a pass older than this

# never skipped (reason): they check the machine / outside state, not only our inputs
ALWAYS = {
    "test_remote_agent.py": "the laptop link (outside state)",
}
LEVEL_RX = re.compile(r"\bC(\d)_(\d)\b")
MENU_RX = re.compile(r"Game\(\s*None|\bmenu_[a-z_]+\(|menu_smoke|start_level|next_level|NextLevel")
ALL_PLUGIN_RX = re.compile(r"\*\.asi|c47load|ASI loader|asi_loader|\"scripts\"|listdir\(\s*PL|glob\([^)]*plugins")
# shared libraries: they mention every level and plugin in comments, so their text is not scanned for those
CORE_LIBS = {"headless.py", "watch.py", "pe_util.py", "mem.py", "inject.py", "gsc.py", "find_nif.py", "c47spk.py", "pscr.py",
             "thread_sampler.py"}   # imported by inject.py; its docstring names c47menu.asi
# the laptop / lane plumbing headless.py imports: it names other tests in its job lists. A test depends on these files
# themselves, not on the tests they name (or every test would depend on every level and plugin)
PLUMBING = {"remote.py", "laptop_jobs.py", "remote_agent.py", "lanes.py"}
CORE_LIBS |= PLUMBING

def _resolve_module(name):
    for d in SEARCH:
        p = os.path.join(d, name + ".py")
        if os.path.isfile(p): return os.path.normpath(p)
    return None

def _resolve_literal(s, base):
    """A string literal that names a local file (by relative path or bare file name) -> its path, else None."""
    if len(s) > 200 or "\n" in s or not re.search(r"\.(py|pkl|json|ini|txt|bin|sdl|csv)$", s, re.I): return None
    cands = [os.path.join(os.path.dirname(base), s), os.path.join(TOOLS, s), os.path.join(C47, s)]
    cands += [os.path.join(d, os.path.basename(s)) for d in SEARCH]
    for p in cands:
        if os.path.isfile(p) and not _scratch(p): return os.path.normpath(p)
    return _tools_index().get(os.path.basename(s).lower())    # os.path.join(TOOLS, "installer", "x.py") etc.

SCRATCH_DIRS = ("__pycache__", "test-results", "dist", "build", "headless_runs", "scratch")
def _scratch(p):
    """Files the tests themselves write (per-run game folders, results): never inputs (2026-12-02: a per-run h47.ini
    in re/headless_runs changed every test's fingerprint)."""
    return any(part.lower() in SCRATCH_DIRS for part in os.path.normpath(os.path.relpath(p, TOOLS)).split(os.sep))

_index = None
def _tools_index():
    """basename -> path of every file under tools/ (first found), for literals built with os.path.join."""
    global _index
    if _index is None:
        _index = {}
        for r, ds, fs in os.walk(TOOLS):
            ds[:] = [d for d in ds if d.lower() not in SCRATCH_DIRS]
            for f in fs: _index.setdefault(f.lower(), os.path.normpath(os.path.join(r, f)))
    return _index

_direct_cache = {}
def _direct(p):
    """(source, [local files it imports or names]) of one file, parsed once per run."""
    if p not in _direct_cache:
        try: src = open(p, encoding="utf-8", errors="replace").read()
        except OSError: _direct_cache[p] = (None, []); return _direct_cache[p]
        out = []
        if p.endswith(".py"):
            try: tree = ast.parse(src)
            except SyntaxError: tree = None
            for n in (ast.walk(tree) if tree else ()):
                mods = []
                if isinstance(n, ast.Import): mods = [a.name.split(".")[0] for a in n.names]
                elif isinstance(n, ast.ImportFrom) and n.module and not n.level: mods = [n.module.split(".")[0]]
                elif isinstance(n, ast.Constant) and isinstance(n.value, str):
                    q = _resolve_literal(n.value, p)
                    if q: out.append(q)
                out += [q for q in map(_resolve_module, mods) if q]
                if isinstance(n, ast.Call) and _is_dynamic(n): DYNAMIC.add(p)
        _direct_cache[p] = (src, out)
    return _direct_cache[p]

DYNAMIC = set()          # files that import by computed name / exec code (their inputs can't be read off the source)
def _is_dynamic(call):
    f = call.func
    name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
    owner = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else ""
    if name in ("exec", "execfile") or owner == "runpy" or (owner == "importlib" and name == "import_module"):
        return True
    if name == "__import__":                       # __import__("shutil") is fine; __import__(variable) is not
        return not (call.args and isinstance(call.args[0], ast.Constant))
    return False

def py_closure(path):
    """{path: source} of a script and everything local it imports or names, transitively."""
    seen = {}; todo = [os.path.normpath(path)]
    while todo:
        p = todo.pop()
        if p in seen: continue
        src, out = _direct(p)
        if src is None: continue
        seen[p] = src
        if os.path.basename(p) not in PLUMBING or p == os.path.normpath(path): todo += out
    return seen

def deps(test_rel):
    """{'py': [paths], 'plugins': [names], 'levels': [names] or None (= all), 'always': reason or None,
    'handmade': bool} for a test given relative to tools/ (tests/test_x.py, re/smoke.py ...)."""
    path = os.path.join(TOOLS, test_rel); base = os.path.basename(test_rel)
    srcs = py_closure(path)
    # the test's own modules and helpers say which levels / plugins it uses (CORE_LIBS left out of that scan)
    own = {p: s for p, s in srcs.items() if p.endswith(".py") and os.path.basename(p) not in CORE_LIBS}
    text = "\n".join(own.values())
    always = ALWAYS.get(base)
    dyn = [os.path.basename(p) for p in own if p in DYNAMIC]
    if not always and dyn: always = "%s imports or runs code dynamically" % ", ".join(dyn)
    plugins = sorted({p for p in PLUGINS if p in text})
    if ALL_PLUGIN_RX.search(text): plugins = list(PLUGINS)
    if base == "smoke.py": plugins = list(PLUGINS)         # run_all passes every shipped .asi
    levels = sorted({"C%s_%s" % m for m in LEVEL_RX.findall(text)})
    if not levels or MENU_RX.search(text) or base in ("smoke.py", "compile_check.py"): levels = None
    return {"py": sorted(srcs), "plugins": plugins, "levels": levels, "always": always,
            "handmade": any(os.path.basename(p) == "build_mod.py" for p in srcs)}

class Hasher:
    """Content hashes with a (size, mtime) cache on disk, so unchanged files are read once."""
    def __init__(self):
        try: self.cache = json.load(open(HASH_CACHE))
        except (OSError, ValueError): self.cache = {}
        self.memo = {}; self.dirty = False

    def file(self, p):
        try: st = os.stat(p)
        except OSError: return "missing"
        key = os.path.normcase(os.path.abspath(p)); c = self.cache.get(key)
        if c and c[0] == st.st_size and c[1] == st.st_mtime_ns: return c[2]
        h = hashlib.sha1()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        self.cache[key] = [st.st_size, st.st_mtime_ns, h.hexdigest()]; self.dirty = True
        return h.hexdigest()

    def files(self, paths, root):
        h = hashlib.sha1()
        for p in sorted(paths, key=lambda x: os.path.relpath(x, root).lower()):
            h.update(("%s\0%s\n" % (os.path.relpath(p, root).replace("\\", "/").lower(), self.file(p))).encode())
        return h.hexdigest()

    def save(self):
        if not self.dirty: return
        try:
            os.makedirs(RESULTS, exist_ok=True); tmp = HASH_CACHE + ".tmp"
            json.dump(self.cache, open(tmp, "w")); os.replace(tmp, HASH_CACHE)
        except OSError: pass

def _git_files(rel_dir):
    """Tracked + untracked (not ignored) files under C47/rel_dir: the git view of a source tree."""
    r = subprocess.run(["git", "-C", C47, "ls-files", "-co", "--exclude-standard", "--", rel_dir],
                       capture_output=True, text=True)
    out = [os.path.normpath(os.path.join(C47, l)) for l in r.stdout.splitlines() if l.strip()]
    return [p for p in out if os.path.isfile(p)]

def _walk(d):
    out = []
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != "__pycache__"]
        out += [os.path.join(r, f) for f in fs]
    return out

class Fingerprints:
    """Fingerprint per test; the shared parts (plugin trees, build output) are hashed once per run."""
    def __init__(self):
        self.h = Hasher(); self._plugin = {}; self._build = None; self._handmade = None

    def plugin(self, name):
        if name not in self._plugin:
            if not hasattr(self, "_plugin_common"):
                top = [p for p in _git_files("plugins") if os.path.dirname(p) == os.path.join(C47, "plugins")]
                common = top + [os.path.join(TOOLS, "build_plugins.py")]
                for s in PLUGIN_SHARED: common += _git_files("plugins/" + s)
                self._plugin_common = self.h.files(common, C47)
            # + the built .asi itself: a partial run with a stale build (sources edited, not rebuilt) must not record
            # its pass against the new sources
            asi = os.path.join(C47, "mod", "assets", "plugins", name + ".asi")
            self._plugin[name] = (self._plugin_common + self.h.files(_git_files("plugins/" + name), C47)
                                  + self.h.file(asi))
        return self._plugin[name]

    def _build_parts(self):
        """(shared hash, {level: hash}) of the built files the game reads."""
        if self._build is None:
            rel = RELEASE; shared = []; per = {}
            for p in _walk(rel):
                b = os.path.basename(p); r = os.path.relpath(p, rel).replace("\\", "/").lower()
                if b == "BUILD_LOG.txt" or (r.startswith("scripts/") and b.lower().endswith(".asi")): continue
                m = re.match(r"(c\d_\d)", b.lower())
                (per.setdefault(m.group(1).upper(), []) if m else shared).append(p)
            extra = _walk(os.path.join(C47, "mod", "setup")) + _walk(os.path.join(C47, "mod", "test-setup"))
            extra.append(os.path.join(C47, "mod", "features.ini"))
            self._build = (self.h.files(shared, rel) + self.h.files(extra, C47) + ("" if os.path.isdir(rel) else "nobuild"),
                           {k: self.h.files(v, rel) for k, v in per.items()})
        return self._build

    def handmade(self):
        if self._handmade is None:      # game data: sizes + mtimes only (cheap; a rebuild of it changes the mtime)
            h = hashlib.sha1()
            for p in sorted(_walk(os.path.join(C47, "mod", "handmade"))):
                try: st = os.stat(p); h.update(("%s %d %d\n" % (os.path.relpath(p, C47).lower(), st.st_size, st.st_mtime_ns)).encode())
                except OSError: pass
            self._handmade = h.hexdigest()
        return self._handmade

    def of(self, test_rel, levels=None):
        """(fingerprint or None for always-run, deps dict). levels: override (run_all's per-level smoke / compile)."""
        d = deps(test_rel)
        if levels: d = dict(d, levels=list(levels))
        if d["always"]: return None, d
        parts = ["py " + self.h.files(d["py"], C47)]
        parts += ["plugin %s %s" % (n, self.plugin(n)) for n in d["plugins"]]
        shared, per = self._build_parts()
        parts.append("build " + shared)
        for lv in (sorted(per) if d["levels"] is None else d["levels"]):
            parts.append("level %s %s" % (lv, per.get(lv, "none")))
        if d["handmade"]: parts.append("handmade " + self.handmade())
        parts.append("env %s %s" % (os.environ.get("C47_WIDE", ""), os.environ.get("C47_GAME", "")))
        return hashlib.sha1("\n".join(parts).encode()).hexdigest(), d

    def save(self): self.h.save()

def load_passes():
    try: return json.load(open(PASS_FILE))
    except (OSError, ValueError): return {}

def save_passes(passes):
    try:
        os.makedirs(RESULTS, exist_ok=True); tmp = PASS_FILE + ".tmp"
        json.dump(passes, open(tmp, "w"), indent=0, sort_keys=True); os.replace(tmp, PASS_FILE)
    except OSError: pass

def unchanged_since_pass(passes, key, fp):
    """True when `key` last passed with exactly this fingerprint, recently enough."""
    e = passes.get(key)
    return bool(fp and e and e.get("fp") == fp and time.time() - e.get("t", 0) < MAX_AGE_DAYS * 86400)

def main():
    names = [a.lower().replace(".py", "") for a in sys.argv[1:] if not a.startswith("--")]
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    if names: files = [f for f in files if any(n in os.path.basename(f).lower() for n in names)]
    for f in files:
        d = deps(os.path.relpath(f, TOOLS))
        local = [os.path.relpath(p, TOOLS).replace("\\", "/") for p in d["py"] if p != os.path.normpath(f)]
        print("%-36s %s | plugins %s | levels %s | %s" % (
            os.path.basename(f), "ALWAYS (%s)" % d["always"] if d["always"] else "skippable",
            ",".join(d["plugins"]) or "-", "ALL" if d["levels"] is None else ",".join(d["levels"]), " ".join(local)))

if __name__ == "__main__":
    main()
