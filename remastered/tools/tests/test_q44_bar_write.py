"""Automated headless test (Q44): a quick key never writes into another object's memory through the item menu's bar.

Cause of the teardown crash HitmanDlc+0x9f710 (tasks/notes/q44-geom-root.md): c47menu's quick keys (items.rs phase 6,
wheel.rs state 5) wrote the highlight bar's y (row y + 4 = 14 + 16 k) straight to QI_SELBAR + 0xc, QI_SELBAR = the last
object-table entry named "Inventory_Select" under the InventoryList, found from the worker thread and checked only for
being readable. When that address is not the live bar, the y lands in whatever memory is there; in both owner crashes
it was a geom's extension block: [ext+0xc] (the controller slot) = 46.0 / 14.0, read only when the level ends.
The write was redundant (the jump's stub already runs the engine's bar mover, selection vfunc 0xa4 = 0x0fd16970), so
[Menu] BarViaEngine=1 (default) leaves the bar to the engine.
This test makes QI_SELBAR alias a geom's extension block, as a freed-and-reused bar would: a real engine heap block F
(SysMem vfunc 0x2c) becomes the extension block of a static ZSTDOBJ (a copy of its own, which has no controller; the old one is put back
at the end) and also looks like an Inventory_Select (+0x34 name, +0x44 = the InventoryList), registered in a free
object-table slot after the real bar. Then quick key 3 (SMGs) jumps the bar.
C1_4 direct start, god / invisible / giveall, c47menu copy. PASS = the key jumped (c47menu_quick bit 30) and the menu
is open, the live InventoryList's ref resolves to it (items.rs qi_list's cache check), the geom's controller slot is still 0 and the scene check (geom_ext_check) finds no problem.
mutate: [Menu] BarViaEngine=0 = the old write -> [ext+0xc] = the bar's y -> red.
python tests/test_q44_bar_write.py
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ.setdefault("C47_CRASHLOG", "1")
import numpy as np
import headless
import geom_ext_check
import test_quick_items as Q

MUTATE = [("ini", "c47menu", "Menu", "BarViaEngine", "0")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "q44_bar_plugin")
PREF = 0x0fcc0000
VT_ZSTDOBJ = 0x0fec46c8

def settle(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.015)

def victim(g):
    """A static ZSTDOBJ of the live scene whose extension block has no controller (+0xc) and none of the blocks the
    destructors free or follow (+4 components, +8, +0x1c): its 0x20 bytes can move to another block and back."""
    p = g.p; vt = p.modules()["hitmandlc.dlc"] + (VT_ZSTDOBJ - PREF)
    si = g.sysinterface(); root = p.u32(p.u32(si + 0x59) + 0x10a)
    st = [root]; seen = set()
    while st:
        o = st.pop()
        if o in seen: continue
        seen.add(o)
        try:
            e = p.u32(o + 0x50)
            if p.u32(o) == vt and e and all(p.u32(e + k) == 0 for k in (4, 8, 0xc, 0x1c)): return o, e
            c = p.u32(o + 0x74)
            if c and p.u32(c + 0x44) == o:
                while c: st.append(c); c = p.u32(c + 0x4c)
        except OSError: pass
    return 0, 0

def main():
    shutil.rmtree(PLUG, ignore_errors=True); os.makedirs(PLUG)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\n")
    plug = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[plug])
    res = {}; slot = None; tab = 0; geom = old = 0
    try:
        g.advance(1.5)
        p = g.p; rb = p.modules()["hitmandlc.dlc"] - PREF
        Q.held(g); settle(g, 0.5)                                 # the menu built once (opened and closed)
        sm = g._sysmem(); tab = p.u32(sm + 0xd)
        raw = np.frombuffer(p.read(tab, 0x40000 * 4), dtype="<u4")
        lst = 0; real = []
        for i in np.nonzero((raw != 0) & (raw != 0xffffffff))[0]:
            o = int(raw[i])
            try:
                if p.u32(o) == Q.VT_INVLIST + rb and p.cstr(p.u32(o + 0x34), 20) == "InventoryList": lst = o
            except OSError: pass
        for i in np.nonzero((raw != 0) & (raw != 0xffffffff))[0]:
            o = int(raw[i])
            try:
                if lst and p.u32(o + 0x44) == lst and p.cstr(p.u32(o + 0x34), 20) == "Inventory_Select": real.append(int(i))
            except OSError: pass
        geom, old = victim(g)
        print("InventoryList %#x, Inventory_Select slots %s, victim ZSTDOBJ %#x %r ext %#x"
              % (lst, real, geom, p.cstr(p.u32(geom + 0x34), 40) if geom else "", old))
        res["menu objects and a victim geom found"] = bool(lst and real and geom)
        # items.rs qi_list keeps its cached InventoryList only while its ref (at -4) resolves to it: must hold for a live one
        res["the live InventoryList's ref resolves to it (qi_list's cache holds)"] = bool(lst) and g.obj(p.u32(lst - 4)) == lst
        if res["menu objects and a victim geom found"]:
            F = g.remote.call(p.u32(p.u32(sm) + 0x2c), (0x60,), this=sm)     # an engine heap block, like the ext's own
            name = g.remote.alloc(b"Inventory_Select\0")
            p.write(F, p.read(old, 0x20) + bytes(0x40)); p.write(F + 0x34, struct.pack("<I", name)); p.write(F + 0x44, struct.pack("<I", lst))
            p.write(geom + 0x50, struct.pack("<I", F))                       # F is now the geom's extension block
            free = [int(i) for i in np.nonzero(raw == 0)[0] if i > max(real)]
            slot = free[-1]; p.write(tab + 4 * slot, struct.pack("<I", F))    # ... and the last "Inventory_Select"
            print("planted: ext block %#x (engine heap) in object-table slot %d" % (F, slot))
            q0 = g.plugin_call(plug, "c47menu_quick", ())
            g.press("3"); settle(g, 2.5)
            q1 = g.plugin_call(plug, "c47menu_quick", ())
            is_open = bool(p.u32(lst + 0x3c) & 0x100000)
            ctrl = p.u32(F + 0xc)
            print("quick key 3: c47menu_quick %#x -> %#x, menu open %s, the geom's [ext+0xc] = %#x (%r)"
                  % (q0 or 0, q1 or 0, is_open, ctrl, struct.unpack("<f", struct.pack("<I", ctrl))[0]))
            res["the key jumped the bar (c47menu_quick bit 30), menu open"] = q1 != q0 and bool((q1 or 0) & 0x4000_0000) and is_open
            res["the geom's controller slot is untouched"] = ctrl == 0
            r = geom_ext_check.check(g)
            print("scene check: geoms %d, with ext %d, problems %d %s" % (r["geoms"], r["with_ext"], len(r["problems"]), r["problems"][:3]))
            res["scene check clean"] = not r["problems"]
            p.write(tab + 4 * slot, struct.pack("<I", 0)); slot = None      # put everything back
            p.write(geom + 0x50, struct.pack("<I", old))
            g.remote.call(p.u32(p.u32(sm) + 0x34), (F,), this=sm)
            Q.click(g); settle(g, 1.0)
        res["game alive"] = g.alive()
    finally:
        try:
            if slot is not None and g.alive(): g.p.write(tab + 4 * slot, struct.pack("<I", 0))
            if geom and old and g.alive(): g.p.write(geom + 0x50, struct.pack("<I", old))
        except Exception: pass
        try: g.close()
        except Exception as e: print("close:", e)
    ok = bool(res) and all(res.values()) and len(res) == 6
    for k, v in res.items(): print("%-4s %s" % ("ok" if v else "FAIL", k))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
