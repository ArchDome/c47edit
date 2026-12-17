"""Static test (no game run): the installer's takedown step (tools/installer/c47rr_install.py takedown_step).

Copies C1_1.zip + Repeat.ANM of the clean install into a scratch "game" folder (tools/_tmp_takedown/inst, git-ignored:
game data stays local), switches takedown_anims on in a scratch features.ini, runs takedown_step, and checks the level
now holds 47's RR_ takedown clips in Skeleton 01 and the victims' in Skeleton 07; a second run must leave it alone
("already in"); with the feature off nothing changes.
Needs the owner's Hitman: Contracts (other ioi games/Hitman Contracts); without it the test prints SKIP and passes.
"""
import os, sys, shutil, zipfile, contextlib, io
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "installer"))
import anm_takedown_port as P
import anm_decode as A
import c47rr_install as I

def clips(zp):
    z = zipfile.ZipFile(zp)
    m = next(n for n in z.namelist() if n.upper().endswith("PACK.ANM"))
    a = A.Anm(z.read(m))
    out = {}
    for tail in ("Skeleton 01\\Skeleton_01.anm", "Skeleton 07\\Skeleton_07.anm"):
        out[tail] = {nm for nm, _ in a.records(P.set_index(a, tail))}
    return out

def main():
    if not os.path.exists(P.CONTRACTS):
        print("SKIP: no Hitman Contracts at %s" % P.CONTRACTS); print("PASS"); return 0
    fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    if not os.path.isdir(fresh):
        fresh = os.path.join(os.path.dirname(C47), "..", "C47", "Hitman Codename 47 GOG FRESH")
    root = os.path.join(TOOLS, "_tmp_takedown", "inst")
    shutil.rmtree(root, ignore_errors=True)
    game = os.path.join(root, "game"); os.makedirs(os.path.join(game, "C1_HongKong"))
    shutil.copy2(os.path.join(fresh, "C1_HongKong", "C1_1.zip"), os.path.join(game, "C1_HongKong", "C1_1.zip"))
    shutil.copy2(os.path.join(fresh, "Repeat.ANM"), os.path.join(game, "Repeat.ANM"))
    lv = os.path.join(game, "C1_HongKong", "C1_1.zip")
    feats = os.path.join(root, "features.ini")
    I.FEATURES = feats
    os.environ["C47RR_CONTRACTS"] = os.path.dirname(os.path.dirname(os.path.dirname(P.CONTRACTS)))
    ok = True
    def step():
        work = os.path.join(root, "work"); os.makedirs(work, exist_ok=True)
        log = io.StringIO()
        with contextlib.redirect_stdout(log): I.takedown_step(game, work)
        return log.getvalue().strip()
    # off: nothing changes
    open(feats, "w").write("[base]\ntakedown_anims = no\n")
    before = open(lv, "rb").read()
    print("off:", step() or "(silent)")
    if open(lv, "rb").read() != before: print("FAIL: changed with the feature off"); ok = False
    # on
    open(feats, "w").write("[base]\ntakedown_anims = yes\n")
    msg = step(); print("on:", msg)
    c = clips(lv)
    want47 = {s[0] for p in P.PAIRS.values() for s in p if "Skeleton 01" in s[3]}
    wantv = {s[0] for p in P.PAIRS.values() for s in p if "Skeleton 07" in s[3]}
    miss = (want47 - c["Skeleton 01\\Skeleton_01.anm"]) | (wantv - c["Skeleton 07\\Skeleton_07.anm"])
    print("47 clips %d, victim clips %d, missing %s" % (len(want47), len(wantv), sorted(miss) or "none"))
    if miss or "added to 1 " not in msg: ok = False
    # again: left alone
    after = open(lv, "rb").read()
    msg = step(); print("again:", msg)
    if open(lv, "rb").read() != after or "failed" in msg: print("FAIL: second run changed it / failed"); ok = False
    shutil.rmtree(root, ignore_errors=True)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
