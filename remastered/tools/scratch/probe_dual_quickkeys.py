"""Probe (Coordinator, after the hotkey-order change 0d4efe3): dual wield still works when the pistols are picked with
the quick key. C1_4 + giveall, the built c47menu (mod/assets/plugins). Uzi first (clears dual mode), holster; then
HOLD Tab (the mod's DualKey) and: "2" -> click, "2" -> click; Tab up. Prints the highlighted rows, the item in hand and
the hand slots near hero +0x4c, and fires once. Same with PageDown stepping to the same two rows (the old probe's way)
for comparison. Screens -> test-results/dual_qk_*.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results")
u32 = headless.u32

def hands(g, hero):
    """(right, left) item names: hero vfunc 0x78c / 0x788 (2026-12-10 dual-wield probe), the item's name at +0x34."""
    vt = g.p.u32(hero); out = []
    for vf in (0x78c, 0x788):
        try:
            r = g.remote.call(g.p.u32(vt + vf), (), this=hero)
            out.append(g.p.cstr(g.p.u32(r + 0x34), 40) if r > 0x10000 else "-")
        except Exception as e: out.append("err %s" % e)
    return tuple(out)

g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[Q.ASI])
try:
    g.advance(1.5)
    hero = g.hero()
    def to(want):
        for _ in range(40):
            g.press("pagedown"); g.step(3)
            try: got = Q.bar_row(g)[1]
            except Exception: got = None
            if got == want: return True
        return False
    to("SubUzi"); Q.click(g); g.advance(0.8); g.press("holster"); Q.settle(g, 1.0)   # the plugin runs in wall-clock time
    print("after holster: in hand %s" % Q.in_hand(g, hero))
    g.key_down("map"); g.step(3)                                       # Tab held through both picks
    picks = []
    for k in ("2", "2"):
        g.press(k); Q.settle(g, 2.0)
        lst, row = Q.bar_row(g); is_open = bool(g.p.u32(lst + 0x3c) & 0x100000)
        ql = g.plugin_call(Q.ASI, "c47menu_quick", ())
        print("  Tab + %s: menu open %s, bar on %s; c47menu_quick rows %d target %d flags %#x" % (k, is_open, row, ql & 0xff, (ql >> 8) & 0xff, ql & 0xc0000000))
        picks.append(row); Q.click(g); g.advance(0.4)
    g.key_up("map"); g.step(3); g.advance(1.5)
    g.shot(os.path.join(OUT, "dual_qk_keys.png"))
    print("quick keys: picked %s; in hand %s; hand slots %s" % (picks, Q.in_hand(g, hero), hands(g, hero)))
    c = (240 << 16) | 320
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
    g.shot(os.path.join(OUT, "dual_qk_keys_fired.png"))
    if "--keys-only" in sys.argv: raise SystemExit
    # the same two rows with PageDown stepping (no quick key)
    to("SubUzi"); Q.click(g); g.advance(0.8); g.press("holster"); Q.settle(g, 1.0)   # the plugin runs in wall-clock time
    g.key_down("map"); g.step(3)
    ok = [to(picks[0]) and (Q.click(g) or True), None]; g.advance(0.4)
    ok[1] = to(picks[1]) and (Q.click(g) or True); g.advance(0.4)
    g.key_up("map"); g.step(3); g.advance(1.5)
    g.shot(os.path.join(OUT, "dual_qk_pagedown.png"))
    print("pagedown: found %s; in hand %s; hand slots %s" % (ok, Q.in_hand(g, hero), hands(g, hero)))
    print("alive:", g.alive())
finally:
    g.close()
