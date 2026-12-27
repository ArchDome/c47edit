"""One game: buy a pair in C1_2's laptop, follow the plugin's counters until 47 stands in the mission: where the second gun is lost.
Then F5 / F9 with the scene lines."""
import os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "tests"), os.path.join(H, "..", "re"), os.path.join(H, "..")]
import test_shop_dual as T, test_checkpoint as tc
if "--asi" in sys.argv: T.ASSETS = os.path.abspath(sys.argv[sys.argv.index("--asi") + 1])      # another build of the plugins
s = T.Shop("wide_hud", cmds=["god 1", "invisible 1"]); g = s.g
def say(tag):
    v = s.call("c47menu_dual_buy"); b = s.call("c47menu_dual_bits")
    print("%-22s boxes %d flips %d refused %d handed %d; on %#x last %#x; row %s" % (tag, v & 255, v >> 8 & 255, v >> 16 & 255, v >> 24 & 255, b & 0xffff, b >> 16, s.row(1)), flush=True)
def lines():
    for l in g.take_log():
        if any(k in l.lower() for k in ("inventory", "scene", "couldn't")): print("   log", l.strip()[-140:])
try:
    s.to_page(); s.money(50000)
    for b in T.BITS:
        if s.row(b)["ticked"]: s.tick(b)
    say("clean"); s.click_box(1); say("pair"); 
    for _ in range(3): s.mid(s.buttons(1)[2])
    print("rounds", s.rounds(1)); g.take_log()
    for k in range(6):
        if not T.rects(g, s.asi): break
        g.press("enter"); g.advance(1.5); say("enter %d" % (k + 1)); g.shot(os.path.join(T.OUT, "pair_enter%d.png" % (k + 1)))
    g.advance(8); lines(); g._hero = 0
    for _ in range(60):
        try: g.hero(); break
        except RuntimeError: g.press("esc"); tc.run(g, 1.0)
    tc.run(g, 2.0); lines(); say("mission"); print("47 has", sorted(m for _, m in T.items(g))); g.shot(os.path.join(T.OUT, "pair_mission.png"))
    print("limo", tc.wait_limo(g)); g.press("f5"); tc.run(g, 1.5); print("sv_dbg %#x state %#x" % (s.call("c47menu_sv_dbg"), s.call("c47menu_sv_state"))); g.shot(os.path.join(T.OUT, "pair_f5.png"))
    g.take_log(); g.press("f9")
    for k in range(8): tc.run(g, 3.0); lines(); print("  t", k * 3); g.shot(os.path.join(T.OUT, "pair_f9_%d.png" % k))
finally: g.close()
