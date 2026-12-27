"""Automated headless test: every plugin hook still goes in when HitmanDlc is NOT at its preferred base 0x0fcc0000
(playtest 004: "disguise still finishes instantly", "picked up the victim's pistol mid-strangle").

Found 2026-11-30: in many runs Windows loads HitmanDlc elsewhere (0x13f90000, 0x0f8b0000 seen; it depends on what
else occupies the range - the ASI plugins, h1w, the crash catcher). Patches compare the site's original bytes first;
c47turn's disguise start sites (`push "Change_Clothes"`) and the pickup refusal (`push 0xfead02b`) compared bytes
holding ABSOLUTE addresses with their preferred-base values, so after a rebase the check failed and the hooks stayed
off: no disguise hold, no pickup refusal during the strangle. Now relocated (c47turn reloc5).
The harness forces the rebase with C47_REBASE_DLC=1 (reserves 64 KB at 0x0fcc0000 before the game runs).
A  C1_2 with c47turn + c47menu + c47gfx + c47hud, once normally and once rebased: c47turn's states (turn, sprint,
   disguise, garrote camera / action, strangle end) must all be "in", and c47menu_state / c47gfx_state the same bits
   in both runs.
B  test_disguise_noskip (forward held through the clothes change) run rebased.
--stock: B without c47turn (expected FAIL; A is skipped).   exit 0 = pass
"""
import os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin
RUN_ALONE = "timing"  # B is test_disguise_noskip (run alone)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
NAMES = ("c47turn", "c47menu", "c47gfx", "c47hud")
# tests/mutate.py (audit batch 9): disguise no-skip off (c47turn lib.rs:1614) in A and in B (C47_MUTATE reaches the
# subprocess). The relocation fix itself has no switch
MUTATE = [("ini", "c47turn", "Move", "DisguiseNoSkip", "0")]

def states(rebase):
    os.environ["C47_REBASE_DLC"] = "1" if rebase else "0"
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[os.path.join(PL, n + ".asi") for n in NAMES])
    try:
        g.advance(1.5)
        m = g.p.modules(); turn = os.path.join(PL, "c47turn.asi")
        out = {"dlc": m["hitmandlc.dlc"]}
        for e in ("c47turn_state", "c47turn_sprint_state", "c47turn_disguise_state"): out[e] = g.plugin_call(turn, e)
        b = Bin(turn)
        rd = lambda e, n: struct.unpack("<%di" % n, g.p.read(m["c47turn.asi"] + b.exports[e] - b.base, 4 * n))
        out["garrote cam/action"] = rd("c47turn_garrote", 2); out["garrote end"] = rd("c47turn_garrote_end", 1)[0]
        out["ragdoll"] = rd("c47turn_ragdoll", 1)[0]
        out["c47menu_state"] = g.plugin_call(os.path.join(PL, "c47menu.asi"), "c47menu_state")
        out["c47gfx_state"] = g.plugin_call(os.path.join(PL, "c47gfx.asi"), "c47gfx_state")
        return out
    finally:
        g.close(); os.environ.pop("C47_REBASE_DLC", None)

def main():
    stock = "--stock" in sys.argv
    ok = True
    if not stock:
        a, r = states(False), states(True)
        for k in a: print("%-22s normal %-12s rebased %s" % (k, hex(a[k]) if k == "dlc" else a[k], hex(r[k]) if k == "dlc" else r[k]))
        turn_in = lambda s: (s["c47turn_state"] == 1 and s["c47turn_sprint_state"] == 1 and s["c47turn_disguise_state"] in (1, 3)
                             and s["garrote cam/action"] == (1, 1) and s["garrote end"] == 1 and s["ragdoll"] == 1)
        ok = (r["dlc"] != 0x0fcc0000 and turn_in(a) and turn_in(r) and a["c47menu_state"] == r["c47menu_state"]
              and a["c47gfx_state"] == r["c47gfx_state"])
        print("A: rebased to %#x; c47turn hooks in both runs %s; c47menu / c47gfx states equal %s" % (
            r["dlc"], turn_in(a) and turn_in(r), a["c47menu_state"] == r["c47menu_state"] and a["c47gfx_state"] == r["c47gfx_state"]))
    env = dict(os.environ, C47_REBASE_DLC="1")
    p = subprocess.run([sys.executable, os.path.join(HERE, "test_disguise_noskip.py")] + (["--stock"] if stock else []),
                       env=env, capture_output=True, text=True)
    print("B (rebased) test_disguise_noskip:"); print("  " + p.stdout.strip().replace("\n", "\n  "))
    ok = ok and p.returncode == 0
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
