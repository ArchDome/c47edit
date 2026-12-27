"""Prove a test can fail: run it under a declared sabotage and require FAIL (tasks/notes/qa-research.md #1).

python tests/mutate.py TEST [--sabotage KIND:ARG[:ARG...]] [--no-baseline] [--only N]
  TEST          test file name or part of it (one test), e.g. perf_overlay
  --sabotage    use this sabotage instead of the test's MUTATE list (repeatable), e.g. --sabotage feature_off:recoil
                --sabotage ini:c47menu:Menu:Recoil:0  --sabotage no_plugin:c47menu  --sabotage const:MAX_COST_MS:0.0
                --sabotage env:C47GFX_POST:0
  --no-baseline skip the normal run (when it just passed elsewhere)
  --only N      only the N-th entry (0-based) of the test's MUTATE list

A test declares its sabotages with one module constant (a Python literal, parsed - the test is not imported):
    MUTATE = [("feature_off", "recoil"), ("const", "MAX_COST_MS", 0.0)]
Kinds:
  feature_off NAME           the mod feature switched off: FEATURES[NAME] below says which plugin ini key that is
  ini PLUGIN SECTION KEY VAL a plugin ini value forced (tightened / loosened / off) - applied by headless.Game when the
                             test starts a game with that plugin (headless.mutate_plugins; it prints "MUTATE applied")
  no_plugin PLUGIN           the plugin is not loaded (headless drops it from Game(plugins=...))
  env NAME VAL               an environment variable for the test process (features a test reads from env)
  const NAME VAL             a top-level constant of the test replaced (e.g. a pass limit made impossible) - the test
                             runs through a loader that rewrites that one assignment
Runs: the baseline (normal; with ini sabotages it uses the same plugin-copy path with a no-op key, so the mechanism
itself is shown to pass) must PASS; every sabotaged run must FAIL - exit non-zero or a FAIL(log) line (run_all's log
guard) - with its "MUTATE applied" line seen (else NOT APPLIED: proves nothing). A sabotaged run that dies with a
Traceback counts as red (crash), a weaker proof than red (verdict). Results go to test-results/mutation.json (last
proven red per test and sabotage). exit 0 = baseline PASS and every sabotage red.
Game rules as for any test: hidden desktop, muted (headless defaults); C47_LOW_PRIO=1 is set for the runs.
"""
import ast, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
TIMEOUT = int(os.environ.get("C47_TEST_TIMEOUT", "900"))

# feature (mod/features.ini) -> the plugin ini key build_mod.py writes for it, and its "off" value
FEATURES = {
    "recoil":       ("c47menu", "Menu", "Recoil", "0"),
    "perf_readout": ("c47menu", "Menu", "PerfOverlayKey", "0"),     # the readout is only shown by its key (P)
    "first_person": ("c47menu", "Menu", "FirstPerson", "0"),
    "saves":        ("c47menu", "Saves", "Enabled", "0"),
    "second_wind":  ("c47menu", "SecondWind", "Enabled", "0"),
    "wall_blood":   ("c47menu", "WallBlood", "Enabled", "0"),
    "cheats":       ("c47menu", "Cheats", "Enabled", "0"),
    "jump":         ("c47menu", "Menu", "JumpKey", "0"),            # jump.rs: no key = no stub (test_jump)
}

def find_test(name):
    import glob
    fs = [f for f in sorted(glob.glob(os.path.join(HERE, "test_*.py"))) if name.lower().replace(".py", "") in os.path.basename(f).lower()]
    exact = [f for f in fs if os.path.basename(f)[:-3].lower() in (name.lower(), "test_" + name.lower())]
    if exact: return exact[0]
    if len(fs) != 1: sys.exit("%d tests match %r: %s" % (len(fs), name, " ".join(os.path.basename(f) for f in fs[:10])))
    return fs[0]

def declared(path):
    for n in ast.parse(open(path, encoding="utf-8").read()).body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "MUTATE" for t in n.targets):
            return [tuple(x) for x in ast.literal_eval(n.value)]
    return []

def parse_cli(s):
    parts = s.split(":"); kind = parts[0]
    if kind == "const":
        try: v = ast.literal_eval(parts[2])
        except (ValueError, SyntaxError): v = parts[2]
        return ("const", parts[1], v)
    return tuple(parts)

def plan(sab):
    """(headless C47_MUTATE list, extra env, const override or None, label)."""
    kind = sab[0]
    if kind == "feature_off":
        if sab[1] not in FEATURES: sys.exit("feature_off %s: not in mutate.FEATURES - add its plugin ini key there or use ini:..." % sab[1])
        return [["ini"] + list(FEATURES[sab[1]])], {}, None, "feature_off %s" % sab[1]
    if kind == "ini": return [["ini"] + [str(x) for x in sab[1:5]]], {}, None, "ini %s [%s] %s=%s" % tuple(sab[1:5])
    if kind == "no_plugin": return [["no_plugin", sab[1]]], {}, None, "no_plugin %s" % sab[1]
    if kind == "env": return [], {sab[1]: str(sab[2])}, None, "env %s=%s" % (sab[1], sab[2])
    if kind == "const": return [], {}, (sab[1], sab[2]), "const %s=%r" % (sab[1], sab[2])
    sys.exit("unknown sabotage kind %r" % (kind,))

def run(path, muts, env_extra, const):
    env = dict(os.environ); env.setdefault("C47_CRASHLOG", "1"); env["C47_LOW_PRIO"] = "1"
    env.pop("C47_MUTATE", None); env["C47_AUTO_LAPTOP"] = "0"    # mutants run HERE (headless.py would hand a busy RUN_ALONE one to the laptop)
    if muts: env["C47_MUTATE"] = json.dumps(muts)
    env.update(env_extra)
    cmd = [sys.executable, path] if const is None else \
        [sys.executable, os.path.abspath(__file__), "--exec-const", path, const[0], json.dumps(const[1])]
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=TOOLS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    try: so, _ = p.communicate(timeout=TIMEOUT); rc = p.returncode
    except subprocess.TimeoutExpired:
        p.kill(); so, _ = p.communicate(); rc = 124; so = (so or "") + "\nTIMEOUT after %d s" % TIMEOUT
    return rc, (so or "").strip().splitlines(), time.time() - t0

def exec_const(path, name, value_json):
    """The loader for `const`: runs the test as __main__ with one top-level assignment replaced."""
    import types
    src = open(path, encoding="utf-8").read(); tree = ast.parse(src)
    value = json.loads(value_json); hit = 0
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            n.value = ast.copy_location(ast.Constant(value), n.value); hit += 1
    print("MUTATE %s: const %s = %r%s" % ("applied" if hit else "not applied", name, value,
                                          "" if hit else " (no top-level assignment of it)"), flush=True)
    ast.fix_missing_locations(tree)
    mod = types.ModuleType("__main__"); mod.__file__ = path; mod.__builtins__ = __builtins__
    sys.modules["__main__"] = mod; sys.argv = [path]; sys.path.insert(0, os.path.dirname(path))
    exec(compile(tree, path, "exec"), mod.__dict__)

def verdict(rc, out, cmd0):
    import run_all
    bad = run_all.log_denied([os.path.relpath(cmd0, TOOLS)], out) if rc == 0 else None
    red = rc != 0 or bad is not None
    crash = any("Traceback (most recent call last)" in l for l in out)
    return red, crash, bad

def main():
    if sys.argv[1:2] == ["--exec-const"]:
        exec_const(*sys.argv[2:5]); return
    args = sys.argv[1:]
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--sabotage", "--only"))]
    if len(names) != 1: sys.exit("one test name, please (see the docstring)")
    path = find_test(names[0]); t = os.path.basename(path)[:-3]
    sabs = [parse_cli(args[i + 1]) for i, a in enumerate(args) if a == "--sabotage"] or declared(path)
    if "--only" in args: sabs = [sabs[int(args[args.index("--only") + 1])]]
    if not sabs: sys.exit("%s declares no MUTATE and no --sabotage was given" % t)
    plans = [plan(s) for s in sabs]
    results = []; ok_all = True
    if "--no-baseline" not in args:
        ini_plugins = sorted({m[1] for muts, _, _, _ in plans for m in muts if m[0] == "ini"})
        noop = [["ini", p, "C47Mutate", "Noop", "1"] for p in ini_plugins]
        rc, out, dt = run(path, noop, {}, None)
        red, crash, bad = verdict(rc, out, path)
        st = "PASS" if not red else "FAIL"
        print("%-6s %6.0f s  baseline%s  | %s" % (st, dt, " (plugin-copy path, no-op key)" if noop else "",
                                                  bad or (out[-1] if out else "")), flush=True)
        if red:
            print("      " + "\n      ".join(out[-10:]))
            ok_all = False
        results.append(("baseline", st))
    rec_path = os.path.join(TOOLS, "test-results", "mutation.json")
    try: rec = json.load(open(rec_path, encoding="utf-8"))
    except (OSError, ValueError): rec = {}
    for muts, env_extra, const, label in plans:
        rc, out, dt = run(path, muts, env_extra, const)
        applied = [l for l in out if l.startswith("MUTATE applied")]
        not_applied = [l for l in out if l.startswith("MUTATE not applied")]
        red, crash, bad = verdict(rc, out, path)
        if (muts or const) and not applied: st = "NOT APPLIED"
        elif not red: st = "STILL PASSES"
        else: st = "red (crash)" if crash else "red (verdict)"
        good = st.startswith("red")
        ok_all &= good
        print("%-13s %5.0f s  %s  rc %d  | %s" % (st, dt, label, rc, bad or (out[-1] if out else "")), flush=True)
        detail = [l for l in out if l.startswith("checks:") or "FAIL" in l][-4:] + not_applied[:2]
        if detail: print("      " + "\n      ".join(x[:200] for x in detail))
        if not good: print("      last lines:\n      " + "\n      ".join(x[:200] for x in out[-8:]))
        results.append((label, st))
        rec.setdefault(t, {})[label] = {"result": st, "date": time.strftime("%Y-%m-%d %H:%M"), "rc": rc}
        if good: rec[t][label]["last_red"] = time.strftime("%Y-%m-%d %H:%M")
    try:
        os.makedirs(os.path.dirname(rec_path), exist_ok=True)
        json.dump(rec, open(rec_path, "w", encoding="utf-8"), indent=1)
    except OSError: pass
    weak = [r[0] for r in results if r[1] == "red (crash)"]
    print("%s: %s" % (t, "proven - passes normally, red under every sabotage" + (
        " (%d only by a crash, not its own verdict: %s - harden the test)" % (len(weak), ", ".join(weak)) if weak else "")
        if ok_all else
                      "NOT proven (" + ", ".join("%s %s" % r for r in results if r[1] not in ("PASS",) and not r[1].startswith("red")) + ")"))
    sys.exit(0 if ok_all else 1)

if __name__ == "__main__":
    main()
