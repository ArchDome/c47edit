"""Automated headless test: a save that cannot take its slot leaves the older save there (saves.rs sv_save_now;
tasks/notes/a3-review2.md finding 2).

A save is written as m<level>_<slot>.tmp and then given the slot's name. The older save of the slot used to be moved to
archive\\ first: when the rename then failed (antivirus or an indexer holding the file) the slot was empty, F9 had nothing
to load and the player read "That save could not be loaded".

C1_2, Easy, one quicksave slot ([Saves] QuickNewSlot=0, so the second F5 overwrites the first). F5 at A, walk, then F5
with the rename failing on purpose (c47menu_sv_skip 8192), then a normal F5. Expected:
  - after the failed one: the slot's .sav, .bmp and .json are byte for byte the first save's, no .tmp is left, the
    message is "Could not save" (c47menu_sv_msg 20) and no save is counted;
  - after the normal one: the slot holds a new save, the first one is whole in archive\\, "Quicksaved" (12).
MUTATE: [Saves] SkipCutFiles=0 = written straight into the slot, no rename -> red (the slot is overwritten).
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder, real route). Exit 0 = PASS.
"""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "SkipCutFiles", "0")]
SAVES = os.path.join(headless.GAME, "C47Saves")
MSG_QUICK, MSG_NOT_SAVED = 12, 20
RENAME_FAILS = 8192


def plugin():
    d = os.path.join(TOOLS, "test-results", "saves_rename_fail"); os.makedirs(d, exist_ok=True)
    asi = shutil.copy2(tc.ASI, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Saves]\nQuickNewSlot=0\n")
    return asi


def slot_files():
    """{file name: bytes} of the slot's files (not archive\\)."""
    return {os.path.basename(f): open(f, "rb").read() for f in glob.glob(os.path.join(SAVES, "**", "m*_*.*"), recursive=True)
            if os.path.basename(os.path.dirname(f)) != "archive"}


def archived():
    return [open(f, "rb").read() for f in glob.glob(os.path.join(SAVES, "**", "archive", "*.sav"), recursive=True)]


def main():
    checks = {}
    shutil.rmtree(SAVES, ignore_errors=True)
    asi = plugin()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda n, *a: g.plugin_call(asi, n, a)
    def f5(dx):
        tc.move(g, g.hero(), np.array(g.hero_pos()) + np.array([dx, 10.0, 0.0])); tc.run(g, 1.5)
        n = call("c47menu_sv_dbg") & 0xff
        g.press("f5"); msgs = set()
        for _ in range(10): tc.run(g, 0.2); msgs.add(call("c47menu_sv_msg") & 0xff)    # a message stands for 2 s
        r = slot_files(), msgs - {0}, (call("c47menu_sv_dbg") & 0xff) - n
        print("  F5: files %s, messages %s, saves counted %d, archived .sav %d" % ({k: len(v) for k, v in r[0].items()}, r[1], r[2], len(archived())))
        return r
    ext = lambda files, e: next((v for k, v in files.items() if k.endswith(e)), None)
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 0)
        first, msg, n = f5(150.0)
        checks["the first save is there"] = len(ext(first, ".sav") or b"") > 100_000 and msg == {MSG_QUICK} and n == 1
        call("c47menu_sv_skip", RENAME_FAILS)
        failed, msg, n = f5(100.0)
        call("c47menu_sv_skip", 0)
        checks["rename failed: the slot still holds the first save"] = bool(ext(first, ".sav")) and ext(failed, ".sav") == ext(first, ".sav")
        checks["rename failed: its picture and sidecar too, no .tmp left"] = failed == first
        checks["rename failed: 'Could not save', none counted"] = msg == {MSG_NOT_SAVED} and n == 0
        good, msg, n = f5(100.0)
        checks["next F5: a new save in the slot, 'Quicksaved'"] = len(ext(good, ".sav") or b"") > 100_000 and ext(good, ".sav") != ext(first, ".sav") \
            and set(good) == set(first) and msg == {MSG_QUICK} and n == 1
        checks["next F5: the first save is whole in archive\\"] = ext(first, ".sav") in archived()
    finally:
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-62s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 6 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
