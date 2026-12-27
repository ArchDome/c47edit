"""Probe (Q44): does a save load's ammo step leave a geom whose extension block (+0x50) is not its own?

Lead (tasks/notes/q44-geom-root.md): both crashing level copies (041 C2_2, 018 C1_4) came from a save load, and the
load's ammo step (checkpoint.rs ammo_pool) sends MSG_ADDITEMTOINVENTORY with the ref of an Items_Group "Ammonition"
MODEL (a ZSTDOBJ), not a template, trying each child until the gun's reserve sticks.
Route: menu -> C2_2 (laptop skipped) with god / invisible / giveall; scene check (geom_ext_check, + shared ext blocks);
reserves set, F5, reserves lowered, F9 (ck_ammo -> ammo_pool); scene check + where each inventory model lives;
then (--direct) every Ammonition model sent to 47 by hand; scene check; then 47 is put at the Doberman spot with health 28 (test_c2_2_dog_death) and dies and the
held end is accepted: Terminatelevel, game alive?, guard drops (c47menu_geom_guard >> 8).
python tests/probe_q44_ammo_ext.py [--direct] [--no-load] [--stock-guard]   (--stock-guard: GeomGuard=0 via C47_MUTATE)
"""
import os, struct, sys, time, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ.setdefault("C47_CRASHLOG", "1")
if "--stock-guard" in sys.argv: os.environ["C47_MUTATE"] = json.dumps([["ini", "c47menu", "Menu", "GeomGuard", "0"]])
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import geom_ext_check

RUN_ALONE = True
ASI = tc.ASI
LEVEL = "C2_2"

def scene(g, tag):
    r = geom_ext_check.check(g)
    print("[%s] geoms %d, with ext %d, with ctrl %d, problems %d" % (tag, r["geoms"], r["with_ext"], r["with_ctrl"], len(r["problems"])))
    for pr in r["problems"][:12]: print("    ", pr)
    return r

def subtree(g, top):
    out = set(); st = [top]
    while st:
        o = st.pop()
        if o in out: continue
        out.add(o)
        try:
            c = g.p.u32(o + 0x74)
            if c and g.p.u32(c + 0x44) == o:
                while c: st.append(c); c = g.p.u32(c + 0x4c)
        except OSError: pass
    return out

def items_group(g):
    mgr = g.p.u32(g.sysinterface() + 0x59); db = g.remote.call(tc._vf(g, mgr, 0x30), (), this=mgr)
    out = g.remote.alloc(bytes(4)); g.remote.call(tc._vf(g, db, 0x9c), (g.remote.alloc(b"Items_Group\0"), out), this=db)
    return g.obj(g.p.u32(out))

def models(g, tag):
    """Each inventory wrapper's model (+0x70): name, its ext, and whether it is an Items_Group geom (a template's)."""
    grp = items_group(g); ig = subtree(g, grp) if grp else set()
    print("[%s] inventory models (Items_Group %#x, %d geoms):" % (tag, grp or 0, len(ig)))
    for w, nm, a in tc.inventory(g):
        m = g.p.u32(w + 0x70)
        print("     wrapper %#x model %#x %-22s ext %#x  in Items_Group %s  parent %#x" % (w, m, nm, g.p.u32(m + 0x50) if m else 0, m in ig, g.p.u32(m + 0x44) if m else 0))

def ammo_models(g):
    grp = items_group(g)
    t = g.remote.call(tc._vf(g, grp, 0x3fc), (g.remote.alloc(b"Ammonition\0"), 0), this=grp)
    out = []; c = g.p.u32(t + 0x70) if t else 0
    while c and len(out) < 32: out.append(c); c = g.p.u32(c + 0x48)
    return t, out

def main():
    direct = "--direct" in sys.argv; load = "--no-load" not in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=300, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    try:
        al.to_level(g, al.ROW[LEVEL], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 3.0)
        stop = tc.keep_alive(g)
        print("guard state %#x" % (call("c47menu_geom_guard") or 0))
        scene(g, "start"); models(g, "start")
        t, am = ammo_models(g)
        print("Ammonition template %#x, models: %s" % (t or 0, [(hex(c), tc._name(g, c), hex(g.p.u32(c + 0x50))) for c in am]))
        if load:
            gs = {nm: w for w, nm, a in tc.inventory(g) if nm.startswith("HK") or nm.startswith("M") or nm.startswith("Gun")}
            for i, (nm, w) in enumerate(sorted(gs.items())): tc.set_reserve(g, w, 50 + i)
            tc.run(g, 0.5)
            g.press("f5"); tc.run(g, 1.5)
            for nm, w in gs.items(): tc.set_reserve(g, w, 3)
            tc.run(g, 0.5)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, call, loads0, LEVEL, True, [0])
            print("load done %s" % bool(done))
            tc.run(g, 3.0); g._hero = 0
            p = call("c47menu_ck_pools") or 0
            print("ck_items %#x, ammo pools made %d, still wrong %d" % (call("c47menu_ck_items") or 0, p & 0xffff, p >> 16))
            scene(g, "after load"); models(g, "after load")
            t, am = ammo_models(g)
            print("Ammonition models now: %s" % [(hex(c), tc._name(g, c), hex(g.p.u32(c + 0x50)), hex(g.p.u32(c + 0x44))) for c in am])
        if direct:
            h = g.hero(); add = tc._msg(g, "MSG_ADDITEMTOINVENTORY")
            for c in am:
                r = g.p.u32(c - 4)
                if r: g.remote.call(tc._vf(g, h, 0x268), (add, r, 0), this=h); tc.run(g, 0.2)
            tc.run(g, 1.0)
            scene(g, "after direct adds"); models(g, "after direct adds")
            t, am2 = ammo_models(g)
            print("Ammonition models now: %s" % [(hex(c), tc._name(g, c), hex(g.p.u32(c + 0x50)), hex(g.p.u32(c + 0x44))) for c in am2])
        d0 = (call("c47menu_geom_guard") or 0) >> 8 & 0xff
        stop(); g.cmd("god 0"); g.cmd("invisible 0"); tc.run(g, 0.5)
        from test_c2_2_water_walk import place
        import test_c2_2_dog_death as dd
        for _ in range(10): place(g, dd.SPOT, 0.0); tc.run(g, 0.2)
        h = g.hero(); g.p.write(h + 0x3024, struct.pack("<i", dd.HP))
        t0 = time.time()
        while time.time() - t0 < 60 and g.alive():
            tc.run(g, 0.5)
            if struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] <= 0: break
        print("47 health %d after %.0f s at the dog spot" % (struct.unpack("<i", g.p.read(h + 0x3024, 4))[0], time.time() - t0))
        ended = None; t0 = time.time(); lost = False
        try:
            while time.time() - t0 < 40 and g.alive():
                tc.run(g, 0.5)
                el = time.time() - t0
                if 1.0 < el < 6.0: g.press("enter")
                for l in g.take_log():
                    if any(k in l for k in ("Terminatelevel", "Pop Scene", "Push Scene")): print("  +%4.1f %s" % (el, l.strip()[:110]))
                    if "Terminatelevel" in l and ended is None: ended = el
                if ended is not None and el > ended + 8: break
        except Exception as e: print("game lost: %s: %s" % (type(e).__name__, e)); lost = True
        if lost or not g.alive():
            t1 = time.time() + 10
            while g.alive() and time.time() < t1: time.sleep(0.2)
        alive = g.alive() and not lost
        d1 = ((call("c47menu_geom_guard") or 0) >> 8 & 0xff) if alive else -1
        print("RESULT: Terminatelevel %s, alive %s, guard drops %d -> %d" % (ended, alive, d0, d1))
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
        shutil.rmtree(ts.SAVES, ignore_errors=True)

if __name__ == "__main__":
    main()
