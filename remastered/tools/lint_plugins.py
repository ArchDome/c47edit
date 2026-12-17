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
                   section 8). Known-chained addresses are in CHAINED; known unchained ones in KNOWN_UNCHAINED (still shown).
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
CHAINED = {0x0fd9b030}                       # pickup patch: first_person.rs chains to c47turn's, since fp-jitter 4c36535
KNOWN_UNCHAINED = {0x0fde817b, 0x0fde8198}   # strangle immediates: c47turn PlayThrough vs c47menu takedown.rs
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
        if len(paths) < 2 or v in CHAINED: continue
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
    for p in problems: print("LINT", p)
    if "--quiet" not in sys.argv: print("lint_plugins: %s" % ("%d problem(s)" % len(problems) if problems else "clean"))
    return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main())
