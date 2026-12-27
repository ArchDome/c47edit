"""Static lint of the headless tests (no game, ~2 s): can each test FAIL, and does it check what its docstring promises?

python tests/lint_tests.py [name ...] [--all]
  name   only the test files whose name contains one of these (like run_all.py)
  --all  also print the rows without findings

Checks per tools/tests/test_*.py (parsed with ast, nothing is imported or run):
  no-fail-path   the test can never exit non-zero on its normal path: no sys.exit / exit / os._exit / SystemExit with a
                 non-zero or computed argument, no assert, outside `if "--stock" in sys.argv` branches (those are the
                 expected-FAIL mode, not a verdict). `sys.exit(main())` follows main's returns; `sys.exit(rc)` follows
                 every assignment of rc in that function (all constant 0 = no fail path).
  crash-only     the only ways to a non-zero exit are `raise` statements (an exception = a harness / setup error, not a
                 verdict on the feature).
  fail-printed   a "FAIL" string is printed, but no non-zero exit exists (the log says FAIL, the runner sees PASS).
  tolerance      a tolerance the module docstring promises ("within 16 cm", "+-10 %", "< 5 deg", "<= 2 ms") whose
                 number appears nowhere in the code as a literal (also tried: /100 or 1 +- v/100 for %, /100 for cm -> m,
                 radians for deg, /1000 for ms, *1000, *30, *2, *4 for s - frames, or a loop of advance(0.5) / (0.25) steps). Literals of the test's own helper modules in tools/tests
                 count too. Heuristic: a hit means "look", not "wrong".
Not flagged: measurement-only tests (module constant MEASUREMENT_ONLY = True, or the docstring says "measurement test" /
"measurement only" / "measures only" / "nothing asserts" / "no pass/fail"): shown as MEASURE.
Accepted exceptions: tests/lint_tests_allow.txt, one per line `test_name  check  reason` (check = a finding name above,
or `*`; for tolerance findings `tolerance:<start of its text, spaces written as _>`, e.g. tolerance:within_30, or
`tolerance` for all of that test). A line without a reason is an
error. exit 0 = no unexplained findings, 1 = some (listed).
"""
import ast, glob, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ALLOW = os.path.join(HERE, "lint_tests_allow.txt")

MEASURE_RE = re.compile(r"measurement test|measurement[- ]only|measures only|measure-only|nothing asserts|no pass\s*/\s*fail",
                        re.I)
# a tolerance in prose: a bound word / sign, then a number with a unit
TOL_RE = re.compile(r"(?P<pre>\+-|\+/-|±|within|<=|>=|=<|=>|<|>|under|below|above|over|at most|at least|less than|"
                    r"more than|no more than|max(?:imum)?|min(?:imum)?|limit|tolerance)\s*(?:of\s+)?"
                    r"(?P<num>\d+(?:\.\d+)?)\s*(?P<unit>%|cm|mm|m|deg|degrees?|°|ms|s|secs?|px|frames?)(?![A-Za-z0-9_])",
                    re.I)

def is_stock_test(node):
    """`if "--stock" in sys.argv` (or any test that mentions a "--stock" string)."""
    return any(isinstance(n, ast.Constant) and n.value == "--stock" for n in ast.walk(node))

def const_zero(n):
    """True when the exit argument is surely 0 (success)."""
    if n is None: return True
    if isinstance(n, ast.Constant): return n.value in (0, None, False)
    return False

class Exits(ast.NodeVisitor):
    """Collects exit calls / asserts / raises, with the function they are in and whether they sit in a --stock branch."""
    def __init__(self):
        self.exits = []; self.asserts = []; self.raises = []; self.stack = []; self.stock = 0
        self.funcs = {}; self.fail_prints = []
    def visit_FunctionDef(self, n):
        self.funcs.setdefault(n.name, n); self.stack.append(n); self.generic_visit(n); self.stack.pop()
    visit_AsyncFunctionDef = visit_FunctionDef
    def visit_If(self, n):
        self.visit(n.test)
        st = is_stock_test(n.test)
        self.stock += st
        for b in n.body: self.visit(b)
        self.stock -= st
        # the else branch of `if --stock` is the normal path
        for b in n.orelse: self.visit(b)
    def visit_IfExp(self, n):
        self.generic_visit(n)
    def visit_Assert(self, n):
        if not self.stock: self.asserts.append(n)
        self.generic_visit(n)
    def visit_Raise(self, n):
        if not self.stock:
            ex = n.exc
            if isinstance(ex, ast.Call) and isinstance(ex.func, ast.Name) and ex.func.id == "SystemExit":
                self.exits.append((ex.args[0] if ex.args else None, self.stack[-1] if self.stack else None))
            else: self.raises.append(n)
        self.generic_visit(n)
    def visit_Call(self, n):
        f = n.func
        name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
        owner = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else ""
        if (name == "exit" and owner in ("sys", "")) or (name == "_exit" and owner == "os") or (name == "quit" and not owner):
            if not self.stock: self.exits.append((n.args[0] if n.args else None, self.stack[-1] if self.stack else None))
        if name == "print" and not self.stock:
            for a in ast.walk(n):
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and re.search(r"\bFAIL", a.value):
                    self.fail_prints.append(n); break
        self.generic_visit(n)

def returns_of(fn):
    """The return values of a function (not of functions nested in it)."""
    out = []
    def walk(node):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)): continue
            if isinstance(c, ast.Return): out.append(c.value)
            walk(c)
    walk(fn)
    return out

def assigned(fn, name):
    """Every value assigned to `name` inside fn (or the module), [] if it is augmented / unpacked (= unknown)."""
    vals = []
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id == name: vals.append(n.value)
                elif any(isinstance(x, ast.Name) and x.id == name for x in ast.walk(t)): return None
        elif isinstance(n, (ast.AugAssign, ast.AnnAssign)) and isinstance(n.target, ast.Name) and n.target.id == name:
            return None
        elif isinstance(n, (ast.For, ast.With)) and any(isinstance(x, ast.Name) and x.id == name
                                                        for x in ast.walk(n.target if isinstance(n, ast.For) else n)
                                                        if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)):
            return None
    return vals

def may_fail(arg, fn, ex, tree, depth=0):
    """Can this exit argument be non-zero? Follows local function calls and plain names; unknown = yes."""
    if const_zero(arg): return False
    if depth > 4: return True
    if isinstance(arg, ast.Constant): return True                     # 1, "message" (exit 1)
    if isinstance(arg, ast.IfExp):
        return may_fail(arg.body, fn, ex, tree, depth + 1) or may_fail(arg.orelse, fn, ex, tree, depth + 1)
    if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name) and arg.func.id in ex.funcs:
        f2 = ex.funcs[arg.func.id]
        rets = returns_of(f2)
        if not rets: return False                                      # falls off the end: None = 0
        return any(may_fail(r, f2, ex, tree, depth + 1) for r in rets)
    if isinstance(arg, ast.Name):
        vals = assigned(fn or tree, arg.id)
        if vals is None or not vals: return True                       # parameter / global / unknown
        return any(may_fail(v, fn, ex, tree, depth + 1) for v in vals)
    return True                                                         # comparisons, bool(), len(bad), ...

def docstring_tolerances(doc):
    out = []
    for m in TOL_RE.finditer(doc or ""):
        unit = m.group("unit").lower()
        if unit in ("s", "sec", "secs") and m.group("pre").lower() not in ("+-", "+/-", "±", "within", "<", "<=", ">", ">=",
                                                                            "under", "at most", "less than", "tolerance"):
            continue
        out.append((m.group(0).strip(), float(m.group("num")), unit))
    return out

def literals(tree):
    vals = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            vals.add(float(n.value))
    return vals

def candidates(v, unit):
    c = {v}
    if unit == "%": c |= {v / 100, 1 - v / 100, 1 + v / 100}
    elif unit in ("cm",): c |= {v / 100}
    elif unit == "mm": c |= {v / 10}
    elif unit == "m": c |= {v * 100}
    elif unit.startswith("deg") or unit == "°": c |= {math.radians(v)}
    elif unit == "ms": c |= {v / 1000}
    elif unit in ("s", "sec", "secs"): c |= {v * 1000, v * 30, v * 2, v * 4}   # ms, frames at 30 fps, loops of
                                                                              # advance(0.5) / advance(0.25)
    return c

def has_number(c, lits):
    return any(abs(a - b) <= 1e-6 * max(1.0, abs(b)) or (abs(b) < 10 and abs(a - b) < 5e-4) for a in c for b in lits)

def helper_trees(tree):
    """Parsed helper modules of tools/tests the test imports (from test_x import ..., import post_common)."""
    out = []
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and not n.level: names.add(n.module)
        elif isinstance(n, ast.Import): names |= {a.name for a in n.names}
    for m in names:
        p = os.path.join(HERE, m + ".py")
        if os.path.exists(p):
            try: out.append(ast.parse(open(p, encoding="utf-8").read()))
            except SyntaxError: pass
    return out

def lint(path):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    doc = ast.get_docstring(tree) or ""
    measure = bool(MEASURE_RE.search(doc)) or any(
        isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "MEASUREMENT_ONLY" for t in n.targets)
        and isinstance(n.value, ast.Constant) and n.value.value for n in tree.body)
    ex = Exits(); ex.visit(tree)
    fail_exits = [a for a, fn in ex.exits if may_fail(a, fn, ex, tree)]
    findings = []
    if not fail_exits and not ex.asserts:
        if measure: pass
        elif ex.raises: findings.append(("crash-only", "only `raise` (%d) can end it non-zero; no verdict exit" % len(ex.raises)))
        else: findings.append(("no-fail-path", "no non-zero exit, assert or raise outside --stock"))
        if ex.fail_prints and not measure:
            findings.append(("fail-printed", "prints FAIL (line %d) but always exits 0" % ex.fail_prints[0].lineno))
    lits = literals(tree)
    for h in helper_trees(tree): lits |= literals(h)
    for text, v, unit in sorted(set(docstring_tolerances(doc)), key=lambda x: doc.find(x[0])):
        if not has_number(candidates(v, unit), lits):
            findings.append(("tolerance:" + text, "docstring promises %r; %g%s is not a literal in the code" % (text, v, unit)))
    return measure, findings

def load_allow():
    allow = {}; errors = []
    if not os.path.exists(ALLOW): return allow, errors
    for i, l in enumerate(open(ALLOW, encoding="utf-8").read().splitlines(), 1):
        if not l.strip() or l.lstrip().startswith("#"): continue
        parts = l.split(None, 2)
        if len(parts) < 3 or not parts[2].strip():
            errors.append("%s:%d: needs `test_name  check  reason`" % (os.path.basename(ALLOW), i)); continue
        allow.setdefault(parts[0].replace(".py", ""), []).append((parts[1], parts[2].strip()))
    return allow, errors

def allowed(entries, check):
    for c, reason in entries:
        if c == "*" or c == check or (c == "tolerance" and check.startswith("tolerance:")) \
                or (c.startswith("tolerance:") and check.lower().startswith(c.lower().replace("_", " "))):
            return reason
    return None

def main():
    names = [a.lower().replace(".py", "") for a in sys.argv[1:] if not a.startswith("--")]
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    if names: files = [f for f in files if any(n in os.path.basename(f).lower() for n in names)]
    allow, errors = load_allow()
    rows = []; bad = 0; counts = {"ok": 0, "MEASURE": 0, "allowed": 0, "FINDING": 0}
    for f in files:
        t = os.path.basename(f)[:-3]
        try: measure, findings = lint(f)
        except SyntaxError as e:
            rows.append(("FINDING", t, "syntax", str(e))); bad += 1; continue
        if not findings:
            st = "MEASURE" if measure else "ok"; counts[st] += 1
            rows.append((st, t, "", "measurement-only (declared)" if measure else ""))
            continue
        for check, msg in findings:
            reason = allowed(allow.get(t, []), check)
            if reason: rows.append(("allowed", t, check, reason)); counts["allowed"] += 1
            else: rows.append(("FINDING", t, check, msg)); bad += 1; counts["FINDING"] += 1
        if measure: counts["MEASURE"] += 1
    show = "--all" in sys.argv
    for st, t, check, msg in rows:
        if show or st in ("FINDING", "MEASURE", "allowed"):
            print("%-8s %-34s %-22s %s" % (st, t, check[:22], msg))
    for e in errors: print("ALLOW-ERR " + e)
    print("%d tests: %d ok, %d measurement-only, %d allowed findings, %d unexplained findings"
          % (len(files), counts["ok"], counts["MEASURE"], counts["allowed"], bad))
    sys.exit(1 if bad or errors else 0)

if __name__ == "__main__":
    main()
