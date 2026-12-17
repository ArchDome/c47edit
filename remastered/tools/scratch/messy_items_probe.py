"""Soak A2 2026-12-12 probe: C5_1 (the messy soak's setup: [Syringe] on, rr_sleep level), the AntiDope / PoisonInjection
item wrappers (holder, parent, spot) at F5 and after each of --loads F9s. [--kill: the soak's knife attempt on the
nearest SWAT man first (its syringe hit)]. Muted headless, posted keys only."""
import os, sys, struct, shutil, random
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
sys.argv += ["--levels", "C5_1"]
import numpy as np, headless
import test_playthrough_messy as M
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
from world_items_probe import wrappers
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
WANT = ("AntiDope", "PoisonInjection")
def dump(c, tag):
    g = c.g; g._hero = 0; h = g.hero()
    rows = sorted((model, "47" if holder == h else hex(holder), pname, pos, (o - 0) & 0xffffff) for o, holder, model, pname, pos, *_ in wrappers(g)
                  if model.startswith(WANT))
    print("%s: %d  (inventory %s, hand %r)" % (tag, len(rows), [n for _, n, _ in M.inv(g) if n.startswith(WANT)], M.held(g)[0]))
    for r in rows: print("    %-22s holder %-10s parent %-18r pos %s" % r[:4])
    return rows
def hand_dump(c, tag):
    g = c.g; p = g.p; g._hero = 0; h = g.hero(); w = p.u32(h + 0x4c)
    nm = lambda o: (p.cstr(p.u32(o + 0x34), 40) if o and p.u32(o + 0x34) else "")
    try: print("  %s: hero %#x +0x4c %#x vt %#x name %r +0x70 %#x (%r) +0x44 parent %r | ck_held %s" % (tag, h, w, p.u32(w), nm(w),
               p.u32(w + 0x70), nm(p.u32(w + 0x70)), nm(p.u32(w + 0x44)), c.call("c47menu_ck_held")))
    except OSError as e: print("  %s: hero %#x +0x4c %#x unreadable %r" % (tag, h, w, e))
    chain = []; x = w
    for _ in range(8):
        if not x: break
        try: chain.append("%#x %r m=%r" % (x, nm(x), nm(p.u32(x + 0x70)) if p.u32(x + 0x70) else "")); x = p.u32(x + 0x48)
        except OSError: chain.append("%#x ?" % x); break
    print("    chain +0x4c / +0x48:", " -> ".join(chain))
    for o, holder, model, pname, pos, *_ in wrappers(g):
        if pname == "Hero": print("    wrapper +0x48 %#x +0x4c %#x; Hero group %#x: +0x4c %#x +0x70 %#x" % (p.u32(o + 0x48), p.u32(o + 0x4c), p.u32(o + 0x44), p.u32(p.u32(o + 0x44) + 0x4c), p.u32(p.u32(o + 0x44) + 0x70)))
        if pname == "Hero": print("    held-parented %r wrapper %#x ref %#x holder %#x parent obj %#x" % (model, o, p.u32(o - 4), holder, p.u32(o + 0x44)))
def main():
    lvl = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip"); bak = lvl + ".rrsleep.bak"
    import test_syringe_sleep as SSL
    M.write_plugin("C5_1")
    if not os.path.exists(bak): shutil.copy2(lvl, bak)
    shutil.copy2(bak, lvl); SSL.patch_level(lvl)
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[M.ASI], cmds=["giveall"])
    c = M.Ctx(g); c.level = "C5_1"; c.saved_fire = False; c.spotted_at = 0.0; M.R.level = "C5_1"
    try:
        M.enter_level(c); dump(c, "in mission"); hand_dump(c, "start")
        if "--hold" in sys.argv:
            print("took", M.take_item(g, lambda n: n.startswith(arg("--hold", "PoisonInjection")))); tc.run(g, 1.5); dump(c, "holding"); hand_dump(c, "holding")
        if "--kill" in sys.argv: M.act_kill(c, random.Random(1), "knife"); dump(c, "after knife")
        M.act_save(c, random.Random(1)); a = dump(c, "after F5")
        for k in range(int(arg("--loads", "2"))):
            loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            print("load done", al.wait_load(g, c.call, loads0, "C5_1", True, [0]) and g.alive()); g._hero = 0
            tc.run(g, 6.0); b = dump(c, "after F9 %d" % (k + 1)); hand_dump(c, "after F9")
            k_ = lambda rs: sorted((r[0], r[2], r[3]) for r in rs); print("SAME" if k_(a) == k_(b) else "DIFFERENT")
    finally:
        g.close()
        try: shutil.copy2(bak, lvl)
        except OSError: pass
if __name__ == "__main__": main()
