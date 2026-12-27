"""Automated headless test: the fibre wire is in view in first person while primed (c47menu fp_hands.rs, ini [Menu]
FirstPersonWireBack=35 / FirstPersonWireDrop=-20).

C1_4, giveall, god 1, invisible 1. The wire (quick key 1) in first person (F1); fire held 2 s (primes it: hero+0x789 = 1,
the engine's vfunc 0x8b8): the eye must ease back to FirstPersonWireBack (c47menu_hands[4] within 2 cm of 35) while the
flag is set, and back to 0 within 1 s of the release. Screenshots (test-results/fp_wire_view/): before.png (wire in hand,
not primed), primed.png, after.png - the primed one should show 47's hands and the wire at the bottom of the view.
`-iFirstPersonWireBack=0` etc.: c47menu.ini override.   exit 0 = pass
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from test_quick_items import settle, click
from test_suspicion import sym
from test_fp_always_aim import plugin_dir

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "FirstPersonWireBack", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
headless.Game.KEYS.update({"1": (0x31, 0x02)})

def main():
    extra = [tuple(a[2:].split("=", 1)) for a in sys.argv if a.startswith("-i")]
    want = float(dict(extra).get("FirstPersonWireBack", "35"))
    asi = plugin_dir("wire", extra)
    out = os.path.join(TOOLS, "test-results", "fp_wire_view"); os.makedirs(out, exist_ok=True)
    g = headless.Game("C1_HongKong/C1_4.zip", cmds=["god 1", "invisible 1", "giveall"], lock=True, plugins=[asi])
    ok = False
    try:
        hands = sym(g, asi, "c47menu_hands")
        rd = lambda: struct.unpack("<8f", g.p.read(hands, 32))
        h = g.hero(); primed = lambda: g.p.read(h + 0x789, 1)[0]
        g.advance(3.0)
        import garrote_setup as T; T.to_wire(g); click(g); g.advance(1.5)   # quick key 1 = the first close-combat row (sword / Persuader since daf41e6)
        g.press("f1"); g.advance(1.5)
        g.shot(os.path.join(out, "before.png"))
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c)
        flags = []; back = []
        for i in range(20):
            g.advance(0.1); flags.append(primed()); back.append(rd()[4])
        g.shot(os.path.join(out, "primed.png"))
        u32.PostMessageW(g.hwnd, 0x0202, 0, c)
        after = []
        for i in range(10):
            g.advance(0.1); after.append((primed(), rd()[4]))
        g.shot(os.path.join(out, "after.png"))
        print("primed flag %s; eye back cm %s; after release %s; hands %s" % (
            "".join(str(f) for f in flags), [round(b, 1) for b in back[::4]], [(p, round(b, 1)) for p, b in after[::3]],
            [round(v, 1) for v in rd()]))
        held = [b for f, b in zip(flags, back) if f]
        ok = len(held) >= 5 and abs(held[-1] - want) <= 2.0 and after[-1][0] == 0 and after[-1][1] <= 0.5
        print("screenshots:", out)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
