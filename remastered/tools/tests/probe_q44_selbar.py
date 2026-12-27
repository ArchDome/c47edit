"""Probe (Q44): after save loads, which objects does the quick-item code take for the item menu's highlight bar?

c47menu items.rs qi_rows sets QI_SELBAR = the LAST object in the engine's object table whose parent (+0x44) is the
InventoryList and whose name is "Inventory_Select", and items.rs phase 6 / wheel.rs state 5 write the bar's y (row y
+ 4 = 14 + 16 k) to QI_SELBAR + 0xc. Both crash records (041 C2_2 [ext+0xc] = 46.0, 018 C1_4 = 14.0) hold such a y.
This lists every candidate (address, vtable, +0xc, whether it is a live scene geom or some geom's extension block)
at the level start, after each of N F5/F9 loads, and runs the quick keys after the loads with a scene check after
each (geom_ext_check: a float in an extension's controller slot shows as "bad controller").
python tests/probe_q44_selbar.py [--level C2_2] [--loads 2] [--keys 3,4,6,3,4]
"""
import os, struct, sys, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ.setdefault("C47_CRASHLOG", "1")
import numpy as np
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import geom_ext_check

RUN_ALONE = True
ASI = tc.ASI
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LEVEL = arg("--level", "C2_2"); LOADS = int(arg("--loads", "2")); KEYS = arg("--keys", "3,4,6,3,4").split(",")
VT_INVLIST = 0x0feb41c8

def table(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    return [int(p) for p in raw if p != 0 and p != 0xffffffff]

def scene_index(g):
    """(geom set, {ext: geom}) of the live scene tree."""
    si = g.sysinterface(); root = g.p.u32(g.p.u32(si + 0x59) + 0x10a)
    geoms = set(); exts = {}; st = [root]
    while st:
        o = st.pop()
        if o in geoms: continue
        geoms.add(o)
        try:
            e = g.p.u32(o + 0x50)
            if e: exts[e] = o
            c = g.p.u32(o + 0x74)
            if c and g.p.u32(c + 0x44) == o:
                while c: st.append(c); c = g.p.u32(c + 0x4c)
        except OSError: pass
    return geoms, exts

def candidates(g, tag):
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    objs = table(g)
    lists = []
    for p in objs:
        try:
            if g.p.u32(p) == VT_INVLIST + rb and g.p.cstr(g.p.u32(p + 0x34), 20) == "InventoryList": lists.append(p)
        except OSError: pass
    geoms, exts = scene_index(g)
    print("[%s] object table %d entries, InventoryList %s" % (tag, len(objs), [hex(x) for x in lists]))
    last = None
    for p in objs:                                   # table order = qi_rows' order: the last match wins
        try:
            if g.p.u32(p + 0x44) not in lists: continue
            if g.p.cstr(g.p.u32(p + 0x34), 20) != "Inventory_Select": continue
        except OSError: continue
        y = struct.unpack("<f", g.p.read(p + 0xc, 4))[0]
        inside = [hex(e) for e in exts if e <= p < e + 0x20 or e <= p + 0xc < e + 0x20]
        print("    Inventory_Select %#x vt %#x y %r parent %#x  in scene %s  ext block of a geom: %s"
              % (p, g.p.u32(p) - rb, y, g.p.u32(p + 0x44), p in geoms, inside or "-"))
        last = p
    print("    -> qi_rows would take %s" % (hex(last) if last else None))
    return last

def check(g, tag):
    r = geom_ext_check.check(g)
    print("[%s] scene: geoms %d, with ext %d, with ctrl %d, problems %d" % (tag, r["geoms"], r["with_ext"], r["with_ctrl"], len(r["problems"])))
    for pr in r["problems"][:10]: print("     ", pr)
    return r

def main():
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
        candidates(g, "start"); check(g, "start")
        for k in KEYS[:2]:
            g.press(k); tc.run(g, 2.5)
        candidates(g, "start, after keys"); check(g, "start, after keys")
        for n in range(LOADS):
            g.press("f5"); tc.run(g, 1.5)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, call, loads0, LEVEL, True, [0])
            tc.run(g, 3.0); g._hero = 0
            print("load %d done %s" % (n + 1, bool(done)))
            candidates(g, "after load %d" % (n + 1)); check(g, "after load %d" % (n + 1))
        for k in KEYS:
            g.press(k); tc.run(g, 2.5)
            candidates(g, "after key %s" % k); check(g, "after key %s" % k)
        stop()
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
        shutil.rmtree(ts.SAVES, ignore_errors=True)

if __name__ == "__main__":
    main()
