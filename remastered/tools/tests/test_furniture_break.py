"""Static test (no game run) for the furniture_physics prototype (tools/rr_furniture_break.py): the chairs of C1_4's dining rooms get
the ZGEOM_QRigidBody routine with their own DBL, and nothing else in the level changes.   `--stock` = apply nothing (expected FAIL).
In-game behaviour (does a shot chair react, does it settle at load) is a separate eyes-on / headless step, see
tasks/notes/graphics-research.md section 10.
"""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, TOOLS)
import c47spk as S
import rr_furniture_break as R

SRC = os.path.normpath(os.path.join(TOOLS, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
ROOMS = R.ROOMS
STOCK = "--stock" in sys.argv   # apply nothing; a const sabotage (expected FAIL)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)

def is_target(o):
    return o.classname == "ZSTDOBJ" and o.name.startswith("Chair") and o.path[-1:] and o.path[-1] in ROOMS and "EnemyPoses" not in o.path

def props(o):
    return [(n, t, v) for n, t, v in o.props() if not isinstance(v, (bytes, S.DBL))]

def main():
    stock = STOCK
    base = S.Level(SRC)
    # the copy goes under tools/test-results (tempfile's default is on C:, which must stay clean) and is removed at the end
    res = os.path.join(TOOLS, "test-results"); os.makedirs(res, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="c47_furn_", dir=res)
    try: check(stock, base, os.path.join(tmp, "C1_4.zip"))
    finally: shutil.rmtree(tmp, ignore_errors=True)

def check(stock, base, out):
    lv = S.Level(SRC)
    n = 0 if stock else R.apply(lv)
    lv.save(out)
    new = S.Level(out)
    ok = True
    bmap = {(tuple(o.path), o.name): o for o in base.objects}
    chairs = rigid = changed_other = 0
    for o in new.objects:
        b = bmap[(tuple(o.path), o.name)]
        if is_target(o):
            chairs += 1
            if o.dbl.entries[0][2] == R.ROUTINE and o.get("Create") == 1 and o.get("Shot") == b.get("Shot"): rigid += 1
        elif props(o) != props(b) or o.dbl.entries[0][2:] != b.dbl.entries[0][2:]:
            changed_other += 1
    print("chairs %d, rigid %d (applied %d), other objects changed %d, objects %d / %d" % (chairs, rigid, n, changed_other, len(new.objects), len(base.objects)))
    ok = chairs >= 40 and rigid == chairs and changed_other == 0 and len(new.objects) == len(base.objects)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
