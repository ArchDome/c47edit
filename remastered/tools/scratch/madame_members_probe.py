"""Probe (saves, Talk-prompt flag): where are the C1_4 Madam's own members (iHitmanDialog, bDialogMode)? Real route into
C1_4; her member block is read, then her state is switched to C1_4_Madame.Dialog three times (each pass: iHitmanDialog
0 -> 1 -> 2 -> 3, the third also bDialogMode = false + DisableDialog -> rDialog +0xec = 0); the words that change are
printed after each pass."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_alert as ta
import test_saves_c1_4 as t14

def block(g, t):
    vm = g.p.u32(t + 0xa43); b, e = g.p.u32(vm + 0xe0), g.p.u32(vm + 0xe4)
    return g.p.read(b, e - b)

g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g); tc.run(g, 3.0)
    m = tc.chars(g)["BrothelMadame"]
    prev = block(g, m)
    print("block %d bytes; words == 1 at the start:" % len(prev), [hex(o) for o in range(0, len(prev), 4) if struct.unpack_from("<I", prev, o)[0] == 1])
    for k in range(3):
        ta.set_state(g, m, "C1_4_Madame.Dialog"); tc.run(g, 1.5)
        cur = block(g, m)
        ch = [(hex(o), hex(struct.unpack_from("<I", prev, o)[0]), hex(struct.unpack_from("<I", cur, o)[0]))
              for o in range(0, len(cur), 4) if prev[o:o + 4] != cur[o:o + 4]]
        print("pass %d: state %s, changed %s" % (k + 1, ta.state(g, m), ch))
        prev = cur
finally:
    g.close()
