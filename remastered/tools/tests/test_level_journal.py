"""Static test (no game run) for the level editor journal (tools/c47ed.py).

python tools/tests/test_level_journal.py           PASS if every check holds
python tools/tests/test_level_journal.py --stock   the journal's bad op is kept and bisect is skipped -> the build
                                                   must be refused: expected FAIL

A journal on the clean C1_1 (import C3_1's front-door scanner next to 47, rotate, duplicate, move the copy, delete
one lamp, set a property) is built twice: both zips must be byte-identical (replay is deterministic) and pass the
gate. Then a bad op is appended (a ref pointing past the last object): `add` must refuse it; forced into the file,
`build` must be refused by the gate and `bisect` must name that op. `undo` removes it again.
"""
import io, json, os, sys, contextlib, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import c47ed as E, c47lvl as L
# the bad-op check prints c47ed's refusal ("could not convert string to float: 'x'"): expected, not a failure
LOG_OK = ["add refuses a bad op refused: could not convert string to float"]

RUNS = os.path.join(TOOLS, "re", "headless_runs")
J = os.path.join(RUNS, "test_level_journal.json")
SC = "C3_BudapestHotel/C3_1_Facade.zip/C3-1_Facade/Security scanner"


def cli(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = E.main(list(args))
    return rc, buf.getvalue()


def md5(p):
    with open(p, "rb") as f: return hashlib.md5(f.read()).hexdigest()


def main():
    stock = "--stock" in sys.argv
    os.makedirs(RUNS, exist_ok=True)
    for p in (J,):
        if os.path.exists(p): os.remove(p)
    checks = []
    def check(name, ok, detail=""):
        checks.append(ok); print("%-4s %s %s" % ("ok" if ok else "BAD", name, detail))

    rc, out = cli("new", J, "C1_HongKong/C1_1.zip", "C1_HongKong/C1_1_journaltest.zip")
    check("new", rc == 0, out.strip()[-60:])
    lv0 = E.replay(E.load(J)); hp = L.get_pos(lv0, E.resolve(lv0, "Characters/Hero"))
    ops = [
        {"op": "import", "from": "C3_BudapestHotel/C3_1.zip", "obj": SC, "parent": "Characters",
         "pos": [hp[0] + 300, hp[1], hp[2]], "missing": "null"},
        {"op": "rotate", "obj": "Characters/Security scanner", "euler": [0, 45, 0]},
        {"op": "duplicate", "obj": "Characters/Security scanner"},
        {"op": "move", "obj": "Characters/Security scanner1", "pos": [hp[0] - 300, hp[1], hp[2]]},
        {"op": "delete", "obj": "Characters/Security scanner1/LampOff"},
        {"op": "set", "obj": "Characters/Security scanner", "member": "PFResMultiplier", "value": 1.0},
    ]
    added = 0
    for op in ops:
        rc, out = cli("add", J, json.dumps(op)); added += rc == 0
        if rc: print("   ", out.strip()[:200])
    check("6 ops added", added == 6)
    a, b = os.path.join(RUNS, "journal_a.zip"), os.path.join(RUNS, "journal_b.zip")
    rc1, o1 = cli("build", J, a); rc2, o2 = cli("build", J, b)
    check("built twice through the gate", rc1 == 0 and rc2 == 0, (o1 + o2).strip().splitlines()[0][:100])
    check("replay is deterministic", rc1 == 0 and rc2 == 0 and md5(a) == md5(b))

    bad = {"op": "set", "obj": "Characters/Security scanner", "member": "PFResMultiplier", "value": "x"}
    rc, out = cli("add", J, json.dumps(bad))
    check("add refuses a bad op", rc != 0, out.strip()[:80])
    # a ref past the last object: c47spk accepts the set, the gate must refuse the build
    lv = E.replay(E.load(J))
    refmember = None
    for o in lv.objects:
        for name, t, v in o.props():
            if t == 8 and name != "?":                # T_REF
                refmember = (L.path_of(o), name); break
        if refmember: break
    j = E.load(J); j["ops"].append({"op": "set", "obj": refmember[0], "member": refmember[1], "value": 999999})
    j["ops"].append({"op": "move", "obj": "Characters/Security scanner", "pos": [hp[0] + 400, hp[1], hp[2]]})
    E.store(J, j)
    rc, out = cli("build", J, a)
    check("gate refuses the bad journal", rc != 0 or stock, out.strip().splitlines()[0][:90] if out.strip() else "")
    if not stock:
        rc, out = cli("bisect", J)
        check("bisect names op 7", rc == 1 and "first bad op: 7 " in out, out.strip().splitlines()[-1][:120])
        cli("undo", J); cli("undo", J)
        rc, out = cli("build", J, a)
        check("undo x2 -> builds again", rc == 0)
    else:
        rc, out = cli("build", J, a)
        check("stock: bad journal builds", rc == 0, out.strip()[:120])
    for p in (J, a, b):
        try: os.remove(p)
        except OSError: pass
    ok = all(checks)
    print("level journal: %d/%d checks; %s" % (sum(checks), len(checks), "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
