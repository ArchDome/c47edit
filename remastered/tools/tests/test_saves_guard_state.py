"""A load's state guard (c47menu saves.rs guard_state) with long script class names (plugin audit, 2026-12-24).
guard_state renames the last part of a saved state ("X.Patrol" -> "X.Initialization") in a 64-byte field. The new name was
written before its length was checked: a class name of 50+ characters ran past the field = a panic, the game frozen in the
load. Calls the plugin's own function (c47menu_sv_guard_state) in a running C1_2: short names are renamed, names that
do not fit any more stay as saved, and the game still answers and runs frames afterwards.
Without the length checks the first long name never returns: FAIL. Muted, hidden desktop. Exit 0 = PASS.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc

RUN_ALONE = False
ASI = tc.ASI
def cls(tag, n): return (tag + "_" * n)[:n]            # a class name of n characters
CASES = [("C4_1_PatrolOfficer.Patrol", "C4_1_PatrolOfficer.Initialization"),
         ("C4_1_PatrolSoldier.WalkToLeader", "C4_1_PatrolSoldier.WaitForLeader"),
         ("Being.Dialog", "Being.DialogEnd"), ("Being.DialogRun", "Being.DialogEnd"), ("Guard.Guard", "Guard.Guard"),
         # the longest that fits (63 characters + 0), then one more, then the longest a save can hold
         (cls("PatrolOfficer", 48) + ".Patrol", cls("PatrolOfficer", 48) + ".Initialization"),
         (cls("PatrolSoldier", 49) + ".WalkToLeader", cls("PatrolSoldier", 49) + ".WaitForLeader"),
         (cls("Being", 53) + ".Dialog", cls("Being", 53) + ".DialogEnd"),
         (cls("PatrolOfficer", 49) + ".Patrol",) * 2, (cls("PatrolOfficer", 56) + ".Patrol",) * 2,
         (cls("PatrolSoldier", 50) + ".WalkToLeader",) * 2,
         (cls("Being", 54) + ".Dialog",) * 2, (cls("Being", 56) + ".Dialog",) * 2]

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, plugins=[ASI])
    bad = []; done = 0
    try:
        g.advance(2)
        for src, want in CASES:
            assert len(src) < 64 and len(want) < 64, (src, want)
            buf = g.remote.alloc(src.encode().ljust(64, b"\0"))
            try: r = g.plugin_call(ASI, "c47menu_sv_guard_state", (buf,))
            except Exception as e: bad.append(src); print("  %s: no answer (%s: %s)" % (src, type(e).__name__, e)); break
            got = g.p.read(buf, 64).split(b"\0")[0].decode("latin-1"); done += 1
            if r != 1 or got != want: bad.append(src)
            print("  %-62s -> %-62s %s" % (src, got, "ok" if got == want else "WRONG, want " + want))
        if not bad: g.advance(1)
        alive = g.alive()
    finally:
        g.close()
    ok = not bad and done == len(CASES) and alive
    print("  %d of %d names right, game alive %s" % (done - len(bad), len(CASES), alive))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
