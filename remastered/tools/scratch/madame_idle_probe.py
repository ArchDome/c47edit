"""Probe: the C1_4 Madam with bDialogMode (+0x2a0) = 0 switched to C1_4_Madame.Idle - does her Talk action
(rDialog +0xec) go away? (saves.rs guard_state maps her IdleOriginal / DialogEnd to Idle for that.)"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_checkpoint as tc, test_saves_alert as ta, test_saves_c1_4 as t14
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g); tc.run(g, 3.0)
    m = tc.chars(g)["BrothelMadame"]; b = g.p.u32(g.p.u32(m + 0xa43) + 0xe0)
    print("start: rDialog %#x bDialogMode %d state %s" % (g.p.u32(b + 0xec), g.p.u32(b + 0x2a0), ta.state(g, m)))
    g.p.write(b + 0x2a0, struct.pack("<I", 0))
    n0 = g.p.u32(g.p.u32(m + 0xa43) + 0xe4) - b; before = g.p.read(b, n0)
    for nm in ("C1_4_Madame.Idle",):
        ta.set_state(g, m, nm); tc.run(g, 1.0)
        print("after %s: rDialog %#x bDialogMode %d state %s" % (nm, g.p.u32(b + 0xec), g.p.u32(b + 0x2a0), ta.state(g, m)))
    after = g.p.read(b, n0)
    print("words changed by Idle:", [(hex(o), hex(struct.unpack_from("<I", before, o)[0]), hex(struct.unpack_from("<I", after, o)[0])) for o in range(0, n0, 4) if before[o:o+4] != after[o:o+4]])
    vm = g.p.u32(m + 0xa43); tab = g.p.u32(vm + 0x5d); n = g.p.u32(vm + 0x65)
    print("states:", [g.p.cstr(g.p.u32(g.p.u32(tab + 4 * i) + 8), 60) for i in range(n) if "Idle" in (g.p.cstr(g.p.u32(g.p.u32(tab + 4 * i) + 8), 60) or "")])
finally:
    g.close()
