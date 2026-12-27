"""Automated headless test (Q28): our plugins can't crash the game by racing each other on page protection.

Playtest 041 (2026-12-22 12:14:28): the first launch after a crash died in c47gfx at 828 ms (Windows event 1000:
c47gfx.asi+0x9cd2, a write fault in memcpy) while patching HitmanDlc; the next launch worked. Every patch site did
"VirtualProtect(RWX); write; VirtualProtect(old)". Three plugins patch HitmanDlc from their own threads at once: when
two share a page, one puts it back to read-only while the other is still writing. common/vprot.rs: safe_vp never takes
write access away again, and the central patch helpers write through WriteProcessMemory (never faults).

A  C1_2 with c47turn + c47menu + c47gfx + c47hud: c47gfx_vp_race(N) - two threads each run N "unprotect, write, put
   it back" loops on one page through the plugin's VirtualProtect, as two plugins at start-up do. Pass: both finish
   (2 x N), the game is alive, and the wrapper skipped restores (start-up patches + the race).
B  the start-up patches all went in: c47menu_state / c47gfx_state are not 0, c47gfx had no failed write (counts[2]).
exit 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
NAMES = ("c47turn", "c47menu", "c47gfx", "c47hud")
N = 200000
# tests/mutate.py: C47_RAW_VP=1 = the old plain VirtualProtect + plain writes -> the race faults, the game dies (A red)
MUTATE = [("env", "C47_RAW_VP", "1")]

def main():
    gfx = os.path.join(PL, "c47gfx.asi")
    checks = {}
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, timeout=120, cmds=["god 1"], plugins=[os.path.join(PL, n + ".asi") for n in NAMES])
    try:
        g.advance(1.5)
        raw = g.plugin_call(gfx, "c47gfx_vp_counts", (3,))
        skipped0 = g.plugin_call(gfx, "c47gfx_vp_counts", (0,))
        fails = g.plugin_call(gfx, "c47gfx_vp_counts", (2,))
        menu_state = g.plugin_call(os.path.join(PL, "c47menu.asi"), "c47menu_state")
        gfx_state = g.plugin_call(gfx, "c47gfx_state")
        print("raw %d, restores skipped at start-up %d, write failures %d, c47menu_state %#x, c47gfx_state %#x"
              % (raw, skipped0, fails, menu_state, gfx_state))
        try:
            loops = g.plugin_call(gfx, "c47gfx_vp_race", (N,))
            g.advance(0.5)
            alive = g.alive()
        except Exception as e:
            print("race: the game died: %s" % e); loops, alive = 0, False
        skipped1 = g.plugin_call(gfx, "c47gfx_vp_counts", (0,)) if alive else 0
        print("race: %d loops of %d, alive %s, restores skipped %d -> %d" % (loops, 2 * N, alive, skipped0, skipped1))
        checks["A race: both threads finished"] = loops == 2 * N
        checks["A game alive"] = alive
        checks["A restores skipped (wrapper in use)"] = skipped1 >= skipped0 + N
        checks["B start-up patches in (states not 0)"] = menu_state != 0 and gfx_state != 0
        checks["B no failed patch write"] = fails == 0
    finally:
        g.close()
    for k, v in checks.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
