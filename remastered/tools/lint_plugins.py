"""Static lint for the bug classes that cost the project hours (2 s, no game, no build).

    python tools/lint_plugins.py            lint the working tree (tracked .rs / .py files), exit 1 on a problem
    python tools/lint_plugins.py --quiet    print only the problems

Checks (each one is a function taking (path, text-or-bytes) and returning problem strings, so the unit test
tests/test_lint_plugins.py can feed it deliberately bad samples):
  a. array size:   in a .rs file, a `static mut ..IDX..: [T; N]` (an index table) smaller than the longest
                   `const X: [T; M]` of the same file (PG_IDX 16 vs PAGE_MOD 17 panicked and hung the game).
  b. duplicate ids: `const L_*: u8 = n` (live ids) or `const R_*: usize = n` (row ids) with equal values in options.rs.
  c. bare percent:  in tools/build_mod.py a string that is %-formatted (`"..." % x`) whose number of conversions is
                   not the number of arguments (a lone `%` in an ini comment: "30 % at" read as a conversion).
  d. raw NUL bytes: in a tracked .rs / .py file (a heredoc turned "\\0" into a real NUL; git then sees the file as
                   binary and every merge conflicts with no markers).
  e. duplicates:   `mod X;` declared twice in lib.rs, or one tick / draw call twice in a line (bad merge of a list).
  f. conflict markers left in a file.
  g. (warning only) patch-address collisions: the same HitmanDlc address (0x0fcc0000..0x0fff0000) named in a patch
                   context (push / patch / hook / write / jmp / site / immediate) in more than one plugin source file:
                   two writers on one site silently overwrite each other unless one chains to the other (fp-jitter.md
                   section 8). Known-safe addresses are in CHAINED (they chain, or one file writes and the others only name the
                   address; an entry with a file set stays quiet only while no OTHER file names it); known unchained
                   ones in KNOWN_UNCHAINED (still shown).
  h. export names:  a b"name\\0" passed to a plugin's `export(module, name)` or to a wrapper of it (`fn gfx_fn(name:
                   &[u8])` calling export(m, name)) in a crate whose export() wants the BARE name (it checks that the byte
                   after the given bytes is the NUL): with the \\0 the lookup never matches and returns 0, so the call is
                   silently skipped (options.rs c47gfx_preset: the Graphics preset row only applied after a restart;
                   modern.rs before playtest 016). Crates whose export() strips a trailing NUL (c47gfx) are left alone.
  i. (warning only) tick | 1 stamps: a "when" stamp stored as the current GetTickCount ORed with 1 (`now | 1`, `t() as
                   usize | 1`) so that 0 can mean "none". For an even tick the stamp is one ms AHEAD of now, so a read in
                   the same 15.6 ms tick sees now.wrapping_sub(at) = u32::MAX: "too old" at once, about half the time
                   (Q55: takedown victim clips, F9 quick reloads, early cutscene presses, the pad's look dt). Store
                   now.max(1) instead. A future deadline (`now.wrapping_add(ms) | 1`) is not flagged.
  j. code in a comment: an end-of-line `//` comment (not `///`) that holds a whole call statement - a transmute'd
                   engine / Windows call or put32 / store / fetch_add / write ...(...); - i.e. code that was meant to run
                   (playtest.rs's GetCursorInfo sat after a comment from 3ba83a77 until a3-hunt 12-24: never called).
"""
import ast, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)


# ---------------------------------------------------------------- a. array sizes
def check_array_sizes(path, text):
    out = []
    consts = [(m.group(1), int(m.group(2))) for m in re.finditer(r"^\s*(?:pub(?:\([a-z]+\))?\s+)?const\s+(\w+)\s*:\s*\[[^;\]]+;\s*(\d+)\s*\]", text, re.M)]
    if not consts: return out
    longest = max(consts, key=lambda c: c[1])
    for m in re.finditer(r"^\s*(?:pub(?:\([a-z]+\))?\s+)?static\s+mut\s+(\w*(?:IDX|INDEX)\w*)\s*:\s*\[[^;\]]+;\s*(\d+)\s*\]", text, re.M):
        name, n = m.group(1), int(m.group(2))
        if n < longest[1]:
            line = text.count("\n", 0, m.start()) + 1
            out.append("%s:%d: static mut %s has %d entries but const %s has %d (an index table must cover the longest table)"
                       % (path, line, name, n, longest[0], longest[1]))
    return out


# ---------------------------------------------------------------- b. duplicate ids
def check_duplicate_ids(path, text):
    out = []
    for prefix, ty in (("L_", "u8"), ("R_", "usize")):
        seen = {}
        for m in re.finditer(r"\bconst\s+(%s\w+)\s*:\s*%s\s*=\s*(\d+)\s*;" % (prefix, ty), text):
            name, val = m.group(1), int(m.group(2))
            line = text.count("\n", 0, m.start()) + 1
            if val in seen:
                out.append("%s:%d: %s and %s are both %d (ids must be unique)" % (path, line, seen[val], name, val))
            else:
                seen[val] = name
    return out


# ---------------------------------------------------------------- c. bare percent in %-formatted ini strings
_SPEC = re.compile(r"%(?:\([^)]*\))?[-#0 +]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlL]?([diouxXeEfFgGcrsa%])")

def _spec_count(fmt):
    n = 0
    for m in _SPEC.finditer(fmt):
        if m.group(1) != "%": n += 1
    return n

def check_percent(path, text):
    out = []
    try: tree = ast.parse(text)
    except SyntaxError as e: return ["%s:%s: does not parse: %s" % (path, e.lineno, e.msg)]
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod) and isinstance(node.left, ast.Constant) \
                and isinstance(node.left.value, str):
            fmt = node.left.value
            if isinstance(node.right, ast.Tuple): args = len(node.right.elts)
            elif isinstance(node.right, ast.Dict): continue
            else: args = 1
            want = _spec_count(fmt)
            covered = set()
            for m in _SPEC.finditer(fmt): covered.update(range(m.start(), m.end()))
            stray = [i for i, c in enumerate(fmt) if c == "%" and i not in covered]
            if stray:
                ctx = fmt[max(0, stray[0] - 12):stray[0] + 12].replace("\n", " ")
                out.append("%s:%d: %%-formatted string has a percent sign that is not a valid conversion (near \"%s\"): "
                           "write %%%% for a literal percent" % (path, node.lineno, ctx))
            elif want != args:
                out.append("%s:%d: %%-formatted string takes %d argument(s) but contains %d conversion(s): a lone percent sign "
                           "in an ini comment must be written %%%%" % (path, node.lineno, args, want))
    return out


# ---------------------------------------------------------------- d. NUL bytes
def check_nul(path, data):
    if isinstance(data, str): data = data.encode("latin-1", "replace")
    out = []
    pos = data.find(b"\x00")
    while pos != -1:
        line = data.count(b"\n", 0, pos) + 1
        out.append("%s:%d: raw NUL byte (write the escape \\0 instead; the file is binary to git otherwise)" % (path, line))
        pos = data.find(b"\x00", pos + 1)
    return out


# ---------------------------------------------------------------- e. duplicate mods / calls
def check_duplicates(path, text):
    out = []
    mods = {}
    for i, l in enumerate(text.split("\n"), 1):
        m = re.match(r"\s*(?:pub(?:\([a-z]+\))?\s+)?mod\s+(\w+)\s*;", l)
        if m:
            if m.group(1) in mods: out.append("%s:%d: mod %s declared twice (first at line %d)" % (path, i, m.group(1), mods[m.group(1)]))
            else: mods[m.group(1)] = i
        calls = re.findall(r"\b(\w+_(?:tick|draw|init|install))\s*\(", l)
        if len(calls) > 2:
            seen = set()
            for c in calls:
                if c in seen:
                    out.append("%s:%d: %s() is called twice in one line (a merge kept both sides of the list)" % (path, i, c)); break
                seen.add(c)
    return out


# ---------------------------------------------------------------- f. conflict markers
def check_markers(path, text):
    out = []
    for i, l in enumerate(text.split("\n"), 1):
        if re.match(r"^(<{7}|>{7})( |$)", l) or (l.rstrip("\r") == "=======" and path.endswith((".rs", ".py"))):
            out.append("%s:%d: merge conflict marker left in" % (path, i))
    return out


# ---------------------------------------------------------------- j. a call statement inside an end-of-line comment
_EOL_COMMENT = re.compile(r"//(?!/)(.*)$")
_CALL_STMT = re.compile(r"(core::mem::transmute::<[^>]+>\([^)]*\)\(|\b(?:put32|write|store|fetch_add|press|post|call)\s*\().*\);\s*$")

def check_code_in_comment(path, text):
    out = []
    for i, l in enumerate(text.split("\n"), 1):
        l = l.rstrip("\r")
        if l.lstrip().startswith("//"): continue                  # a whole-line comment may quote code on purpose
        m = _EOL_COMMENT.search(l)
        if not m or l[:m.start()].count('"') % 2: continue          # (a // inside a string literal)
        if _CALL_STMT.search(m.group(1)):
            out.append("%s:%d: a call statement inside an end-of-line comment (put it on its own line): %s" % (path, i, m.group(1).strip()[:80]))
    return out


# ---------------------------------------------------------------- h. export names with a trailing \0
_EXPORT_DEF = re.compile(r"\bfn\s+export\s*\([^)]*\)\s*->\s*usize\s*\{")
_WRAPPER_DEF = re.compile(r"\bfn\s+(\w+)\s*\(\s*name\s*:\s*&\[u8\]\s*\)\s*->\s*usize\s*\{")

def export_conventions(crate_texts):
    """(bare, wrappers) for one crate's sources {path: text}: bare = its export() wants the name without the NUL (it
    does not strip a trailing one); wrappers = names of `fn w(name: &[u8]) -> usize` that pass `name` on to export()
    unchanged (no strip of their own)."""
    bare = False; wrappers = set()
    strip = re.compile(r"name\.last\(\)\s*==\s*Some\(&0\)")
    for text in crate_texts.values():
        m = _EXPORT_DEF.search(text)
        if m:
            body = text[m.end():m.end() + 900]
            body = body[:body.find("\n}")] if "\n}" in body else body
            bare = "name.len()) == 0" in body.replace(" ", "").replace("name.len())==0", "name.len()) == 0") and not strip.search(body)
        for w in _WRAPPER_DEF.finditer(text):
            body = text[w.end():w.end() + 600]
            end = body.find("\n}"); nl = body.find("\n")
            body = body[:end] if end != -1 and (nl == -1 or "}" not in body[:nl]) else body[:nl if nl != -1 else len(body)]
            if re.search(r"\bexport\s*\([^;]*\bname\b", body) and not strip.search(body): wrappers.add(w.group(1))
    return bare, wrappers

def check_export_nul(path, text, bare=True, wrappers=()):
    out = []
    if not bare: return out
    names = ["export"] + sorted(wrappers)
    call = re.compile(r"\b(%s)\s*\(" % "|".join(map(re.escape, names)))
    lit = re.compile(r'b"([^"\\]*)\\0"')
    for i, l in enumerate(text.split("\n"), 1):
        for m in call.finditer(l):
            # the call's arguments: up to its closing parenthesis on this line
            depth, j = 1, m.end()
            while j < len(l) and depth:
                depth += {"(": 1, ")": -1}.get(l[j], 0); j += 1
            args = l[m.end():j - 1]
            if m.group(1) == "export":                  # the name is the second argument
                d, k = 0, 0
                while k < len(args) and not (args[k] == "," and d == 0):
                    d += {"(": 1, ")": -1, "[": 1, "]": -1}.get(args[k], 0); k += 1
                args = args[k + 1:]
            a = lit.search(args)
            if a and not args[:a.start()].strip().strip("&") and args[a.end():].strip() in ("", "[..]"):
                out.append('%s:%d: %s(b"%s\\0") - this crate\'s export() wants the bare name: drop the \\0 (the lookup '
                           'returns 0 and the call is skipped)' % (path, i, m.group(1), a.group(1)))
    return out


# ---------------------------------------------------------------- driver
def tracked_files():
    try:
        r = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True, check=True)
        return [f for f in r.stdout.split("\n") if f]
    except Exception:
        out = []
        for d, _, fs in os.walk(ROOT):
            if any(p in d for p in (os.sep + "build", os.sep + "target", os.sep + ".git", "test-results")): continue
            out += [os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/") for f in fs]
        return out

# ---------------------------------------------------------------- g. patch-address collisions (warning only)
# address -> files allowed to name it (None = any) ; why it is safe. Checked 2026-12-21 (cleanups branch).
_TD, _TL, _TC = "plugins/c47menu/src/takedown.rs", "plugins/c47turn/src/lib.rs", "plugins/c47turn/src/camera.rs"
CHAINED = {
    0x0fd9b030: None,             # pickup patch: first_person.rs chains to c47turn's, since fp-jitter 4c36535
    # strangle end-frame `push imm` sites: c47turn PlayThrough (GE_SITES) puts a jmp to `push dword [c47turn_ge_end+4k]`;
    # takedown.rs accepts either form (unlock_site_ok) and, on a jump, writes the exported float instead of the
    # immediate (set_unlock / ge_slot), restoring it after the strike. Either install order; test_takedown_garrote_coop.
    0x0fde817b: {_TD, _TL},       # Poison / syringe (k 2)
    0x0fde8198: {_TD, _TL},       # Carrot / wire (k 0)
    0x0fde7d33: {_TD, _TL},       # Carrot_Dummy (k 1): only c47turn patches it; takedown.rs just maps it in ge_slot
    # one writer, the other file only names the address in a comment
    0x0fdf118b: {_TL, _TC},       # 47's input handler: lib.rs IN_SITE (sprint_fix) is the only patch; it calls
                                  # camera::rel_keys, camera.rs's doc comment describes that call
    0x0fce7259: {_TL, _TC},       # follow-camera hook: lib.rs GC_SITE; camera.rs's doc says it shares that hook
    0x0fde7d70: {_TD, _TL},       # the strangle's unlock callback (a function address), named in comments, never patched
    0x0fdb07fc: {"plugins/c47menu/src/disarm.rs", "plugins/c47menu/src/shot.rs"},   # shot.rs FS_SITE; disarm.rs doc only
}
KNOWN_UNCHAINED = set()                       # none known (2026-12-21)
_ADDR = re.compile(r"\b0x([0-9a-fA-F][0-9a-fA-F_]{5,9})\b")
_PATCH_CTX = re.compile(r"\b(push|patch|patches|hook|hooked|write|jmp|site|immediate|imm)\b|_SITE|_AT\b", re.I)

def check_patch_collisions(sources):
    """sources: {path: text}. Returns (new collisions, known unchained collisions) as lists of strings."""
    seen = {}
    for path, text in sources.items():
        for line in text.split("\n"):
            if not _PATCH_CTX.search(line): continue
            for m in _ADDR.finditer(line):
                v = int(m.group(1).replace("_", ""), 16)
                if 0x0fcc0000 <= v < 0x0fff0000: seen.setdefault(v, set()).add(path)
    new, known = [], []
    for v, paths in sorted(seen.items()):
        if len(paths) < 2 or (v in CHAINED and (CHAINED[v] is None or paths <= CHAINED[v])): continue
        msg = "patch address %#x is named in %s" % (v, ", ".join(sorted(paths)))
        (known if v in KNOWN_UNCHAINED else new).append(msg)
    return new, known

def patch_warnings():
    srcs = {}
    for rel in tracked_files():
        if rel.endswith(".rs") and rel.startswith("plugins/") and "/src/" in rel:
            try: srcs[rel] = open(os.path.join(ROOT, rel), "rb").read().decode("latin-1")
            except OSError: pass
    return check_patch_collisions(srcs)


# ---------------------------------------------------------------- i. tick | 1 stamps (warning only)
_STAMP = re.compile(r"(?<![\w.])(now|now_t|t|tk|gms|t\(\)|tick\(\))\s*(?:as\s+usize\s*)?\|\s*1\b")

def check_tick_stamps(path, text):
    """Lines storing the current tick | 1 (code only: comments are skipped). Returns warning strings."""
    out = []
    for i, line in enumerate(text.split("\n"), 1):
        code = line.split("//", 1)[0]
        if _STAMP.search(code): out.append("%s:%d: tick | 1 stamp (store now.max(1): Q55): %s" % (path, i, code.strip()[:90]))
    return out

def stamp_warnings():
    out = []
    for rel in tracked_files():
        if rel.endswith(".rs") and rel.startswith("plugins/") and "/src/" in rel:
            try: out += check_tick_stamps(rel, open(os.path.join(ROOT, rel), "rb").read().decode("latin-1"))
            except OSError: pass
    return out


_CRATES = {}
def crate_conventions(rel):
    """export_conventions of the crate a plugins/<crate>/src/*.rs file belongs to (all its .rs files, cached)."""
    parts = rel.replace("\\", "/").split("/")
    if len(parts) < 4 or parts[0] != "plugins" or parts[2] != "src": return False, set()
    if parts[1] not in _CRATES:
        d = os.path.join(ROOT, "plugins", parts[1], "src"); texts = {}
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.endswith(".rs"): texts[f] = open(os.path.join(d, f), "rb").read().decode("latin-1")
        _CRATES[parts[1]] = export_conventions(texts)
    return _CRATES[parts[1]]

def lint(files=None):
    problems = []
    for rel in (files if files is not None else tracked_files()):
        if not rel.endswith((".rs", ".py")): continue
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p): continue
        data = open(p, "rb").read()
        text = data.decode("latin-1")
        problems += check_nul(rel, data)
        problems += check_markers(rel, text)
        if rel.endswith(".rs"):
            problems += check_array_sizes(rel, text)
            problems += check_code_in_comment(rel, text)
            bare, wrappers = crate_conventions(rel)
            problems += check_export_nul(rel, text, bare, wrappers)
            if rel.endswith("options.rs"): problems += check_duplicate_ids(rel, text)
            if rel.endswith(("lib.rs", "overlay.rs")): problems += check_duplicates(rel, text)
        if rel.replace("\\", "/") == "tools/build_mod.py":
            problems += check_percent(rel, text)
    return problems

def main():
    problems = lint()
    new, known = patch_warnings()
    for w in new: print("WARN (check that one chains to the other)", w)
    for w in known: print("WARN (known, unchained)", w)
    for w in stamp_warnings(): print("WARN", w)
    for p in problems: print("LINT", p)
    if "--quiet" not in sys.argv: print("lint_plugins: %s" % ("%d problem(s)" % len(problems) if problems else "clean"))
    return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main())
