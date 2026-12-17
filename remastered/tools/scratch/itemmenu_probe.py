"""Probe (saves): the item menu (PageDown) before / after F5 + F9 in C1_4 (RE session's repro_itemmenu.py, with this
worktree's c47menu.asi). Uses the walkthrough worktree's walk_c1_4 / walklib (read only). --nobuy: default kit."""
import os, sys
WT = r"J:\GameDev\C47-wt\walkthrough\tools"
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(WT, "re")); sys.path.insert(0, os.path.join(WT, "tests"))
import walk_c1_4 as W, walklib as L
W.ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results")
g, call = W.start_game()
try:
    w = W.Walk(g, call); w.run(2)
    def menu(tag):
        seen = []
        for _ in range(12):
            g.press("pagedown"); g.step(3)
            try: b = w.item_bar()
            except Exception as e: b = "ERR %s" % e
            if b not in seen: seen.append(b)
        import test_quick_items as Q
        try:
            lst, rows = Q.menu(g); print("  %s: open rows %s" % (tag, rows))
            rbb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        except Exception as e: print("  rows err", e)
        Q.click(g); g.advance(0.5)
        inv_comp(tag)
        print(tag, "inventory", w.inventory(), "item menu", seen); sys.stdout.flush(); g.shot(os.path.join(OUT, "itemmenu_%s.png" % tag))
    def listctl(tag):
        import mem, numpy as np
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; vc = 0x0feb3a3c + rb
        for base, size, _t in mem.regions(g.p):
            if size > 64 << 20: continue
            try: b = g.p.read(base, size)
            except OSError: continue
            a = np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4")
            for i in np.nonzero(a == vc)[0]:
                q = base + 4 * int(i)
                if q < 0x10000000 and q > 0x0fc00000: continue
                try:
                    w = [g.p.u32(q + 4 * k) for k in range(0x40)]
                    own = w[2]; nm = g.p.cstr(g.p.u32(own + 0x34), 30) if own else "-"
                    print("  %s listctl %08x owner '%s': %s" % (tag, q, nm, " ".join("%x" % x for x in w)))
                    L3 = w[3]
                    try:
                        lw = [g.p.u32(L3 + 4 * k) for k in range(8)]
                        print("     entries list %08x: %s" % (L3, " ".join("%x" % x for x in lw)))
                        arr = lw[1]
                        if arr: print("     array: %s" % " ".join("%x" % g.p.u32(arr + 4 * k) for k in range(10)))
                        def nm2(o):
                            try: return g.p.cstr(g.p.u32(g.p.u32(o + 8) + 0x34), 30)
                            except OSError: return "?"
                        print("     current +0x50 %08x -> owner '%s'; fixed: %s" % (w[0x14], nm2(w[0x14]), [(hex(x), nm2(x)) for x in w[0x17:0x1c]]))
                        if arr: print("     array names: %s" % [nm2(g.p.u32(arr + 4 * k)) for k in range(min(lw[2] if lw[2] < 20 else 6, 12))])
                    except OSError as e: print("     err", e)
                    lst = w[4]
                    if lst: print("     list[4] %08x: %s" % (lst, " ".join("%x" % g.p.u32(lst + 4 * k) for k in range(8))))
                except OSError: pass
    CUIS = []
    def find_ctl():
        import mem, numpy as np
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; vc = 0x0feb3a3c + rb; out = []
        for base, size, _t in mem.regions(g.p):
            if size > 64 << 20 or 0x0fc00000 <= base < 0x10000000: continue
            try: b = g.p.read(base, size)
            except OSError: continue
            a = np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4")
            out += [base + 4 * int(i) for i in np.nonzero(a == vc)[0]]
        return out
    def state(ctls):
        c = None
        for x in reversed(CUIS):
            try: g.p.read(g.p.u32(x + 0xc) + 4, 1); c = x; break
            except OSError: pass
        s = "act %08x (sel %08x m0 %08x m0+4 %d)" % (g.p.u32(c + 0x5c), g.p.u32(c + 0x10), g.p.u32(c + 0xc), g.p.read(g.p.u32(c + 0xc) + 4, 1)[0])
        for q in ctls:
            try:
                r = g.p.u32(q + 0x3f); o = g.obj(r) if r else 0
                s += " | ctl %08x shown %d cur %08x bar ref %08x -> %s" % (q, g.p.read(q + 0x24, 1)[0], g.p.u32(q + 0x50), r, (hex(o) + " " + g.p.cstr(g.p.u32(o + 0x34), 30)) if o else "NONE")
            except OSError: pass
        return s
    def cui_dump(tag):
        import mem, numpy as np
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; vc = 0x0feb1fb4 + rb
        for base, size, _t in mem.regions(g.p):
            if size > 64 << 20 or 0x0fc00000 <= base < 0x10000000: continue
            try: b = g.p.read(base, size)
            except OSError: continue
            a = np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4")
            for i in np.nonzero(a == vc)[0]:
                c = base + 4 * int(i)
                try:
                    m0, sel, act = g.p.u32(c + 0xc), g.p.u32(c + 0x10), g.p.u32(c + 0x5c); CUIS.append(c)
                    print("  %s CUI %08x: +0xc %08x (+4 byte %d, vt %08x) +0x10 %08x (count %d, vt %08x) +0x5c %08x; +0x50 %d +0x54 %d" % (
                        tag, c, m0, g.p.read(m0 + 4, 1)[0], g.p.u32(m0) - rb, sel, g.p.u32(sel + 4), g.p.u32(sel) - rb, act, g.p.u32(c + 0x50), g.p.u32(c + 0x54)))
                except OSError as e: print("  cui err", e)
    def inv_comp(tag):
        cui_dump(tag)
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; h = g.hero()
        for off in range(0, 0x900, 4):
            try:
                q = g.p.u32(h + off)
                if q and g.p.u32(q) == 0x0feb2010 + rb:
                    cui = g.p.u32(q + 0x28)
                    o = g.obj(cui) if cui else 0
                    if o:
                        import struct as _s
                        try: blk = g.p.read(o, 0x4000)
                        except OSError: blk = g.p.read(o, 0x900)
                        vc = 0x0feb1fb4 + rb
                        for k in range(0, len(blk), 4):
                            q = _s.unpack_from("<I", blk, k)[0]
                            if 0x01000000 < q < 0x7fff0000:
                                try:
                                    if g.p.u32(q) == vc: print("  %s: CUI direct at obj+%#x" % (tag, k))
                                    for k2 in range(0, 0x100, 4):
                                        q2 = g.p.u32(q + k2)
                                        if q2 > 0x01000000 and g.p.u32(q2) == vc: print("  %s: CUI at [obj+%#x]+%#x = %08x +0x48 %08x +0x4c %08x" % (tag, k, k2, q2, g.p.u32(q2 + 0x48), g.p.u32(q2 + 0x4c)))
                                except OSError: pass
                        for k in range(0, 0x900, 4):
                            try:
                                c = g.p.u32(o + k)
                                if c and g.p.u32(c) == 0x0feb1fb4 + rb: print("  %s: CUI at obj+%#x = %08x: +0x48 %08x +0x4c %08x +0x50 %d +0x54 %d" % (tag, k, c, g.p.u32(c + 0x48), g.p.u32(c + 0x4c), g.p.u32(c + 0x50), g.p.u32(c + 0x54)))
                            except OSError: pass
                    if o: print("  %s: cui obj %08x vt %08x +0x48 %08x +0x4c %08x +0x50 %08x +0x54 %08x; hero ref %08x" % (tag, o, g.p.u32(o), g.p.u32(o + 0x48), g.p.u32(o + 0x4c), g.p.u32(o + 0x50), g.p.u32(o + 0x54), g.p.u32(h - 4)))
                    print("  %s: inventory component at hero+%#x = %08x: owner %08x (hero %08x) cui ref %08x -> obj %s" % (tag, off, q, g.p.u32(q + 8), h, cui, hex(g.obj(cui) or 0) if cui else "-"))
            except OSError: pass
    menu("fresh")
    if "--restart" in sys.argv:
        import test_checkpoint as tc
        g.KEYS.setdefault("f11", (0x7A, 0x57))
        h0 = g.hero(); g.press("f11"); tc.run(g, 0.5); g.press("f11"); tc.run(g, 8.0)
        for i in range(12):
            if not (call("c47menu_sv_state") >> 1) & 1 and i > 2: break
            g.press("esc"); tc.run(g, 4.0)
        tc.run(g, 3.0); g._hero = 0; w.off = None
        print("hero %08x -> %08x" % (h0, g.hero())); menu("after_restart")
        import test_quick_items as Q
        g.press("pagedown"); g.step(3); a = Q.bar_row(g)[1]
        ctls = find_ctl(); print("   ctls", [hex(x) for x in ctls]); print("   open:", state(ctls))
        seq = [a]
        for k in ["pageup", "pageup", "pagedown", "pagedown"]:
            g.press(k); g.step(3); seq.append((k, Q.bar_row(g)[1])); print("   %s: %s" % (k, state(ctls)))
        print("after_restart up/down sequence", seq); Q.click(g); g.advance(0.5)
        def selpos():
            o = [x for x in Q.menu(g)[0:1]]
            return None
        g.press("pagedown"); g.step(3)
        ctl = ctls[0]; cur = g.p.u32(ctl + 0x50); r = g.p.u32(ctl + 0x3f); bo = g.obj(r)
        import struct as _s
        def pos(o):
            try: return [round(x, 1) for x in _s.unpack("<3f", g.p.read(o + 0xc, 12))]
            except OSError: return None
        print("   menu open: cur %08x, bar obj pos %s, list +0xd4 %s" % (cur, pos(bo), _s.unpack("<f", g.p.read(Q.menu(g)[0] + 0xd4, 4))[0]))
        g.press("pagedown"); g.step(3)
        cur = g.p.u32(ctl + 0x50)
        print("   after one pagedown: cur %08x, bar obj pos %s, list +0xd4 %s, bar row %s" % (cur, pos(bo), _s.unpack("<f", g.p.read(Q.menu(g)[0] + 0xd4, 4))[0], Q.bar_row(g)[1]))
        Q.click(g); g.advance(1.0)
        print("   in hand after the click:", Q.in_hand(g, g.hero()))
        if "--readd" in sys.argv:
            h = g.hero(); f = tc._vf(g, h, 0x268)
            for wr, nm, _ in tc.inventory(g):
                r = g.p.u32(wr - 4)
                g.remote.call(f, (tc._msg(g, "MSG_REMOVEITEMFROMINVENTORY"), r, 0), this=h); g.step(2)
                g.remote.call(f, (tc._msg(g, "MSG_ADDITEMTOINVENTORY"), r, 0), this=h); g.step(2)
            tc.run(g, 1.0); menu("after_readd")
        raise SystemExit
    L.save(w, call); menu("after_f5")
    if "--skip" in sys.argv: print("skip mask", int(sys.argv[sys.argv.index("--skip") + 1])); call("c47menu_sv_skip", int(sys.argv[sys.argv.index("--skip") + 1]))
    L.load(w, call); menu("after_f9")
    print("menu rebuilds %#x" % call("c47menu_sv_menu_rebuild"))
    c = call("c47menu_sv_cui")
    if c:
        sel = g.p.u32(c + 0x10)
        import numpy as np
        rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); objs = {}
        for q in raw[(raw != 0) & (raw != 0xffffffff)]:
            q = int(q)
            try: objs[q] = (g.p.u32(q) - rb, g.p.cstr(g.p.u32(q + 0x34), 40), g.p.u32(q + 0x44), g.p.u32(q + 0x3c))
            except OSError: pass
        for q, v in objs.items():
            if v[1] == "InventoryList":
                kids = [(w[1], hex(w[3])) for w2, w in objs.items() if w[2] == q]
                print("InventoryList %08x vt %08x flags %08x kids %s" % (q, v[0], v[3], kids[:12]))
        print("CUI +0x14 %08x +0x18 %08x +0x1c %08x" % (g.p.u32(c + 0x14), g.p.u32(c + 0x18), g.p.u32(c + 0x1c)))
        print("CUI %08x: +0x48 %08x +0x4c %08x +0x50 %d +0x54 %d; selection %08x count %d +0x51 %08x" % (c, g.p.u32(c + 0x48), g.p.u32(c + 0x4c), g.p.u32(c + 0x50), g.p.u32(c + 0x54), sel, g.p.u32(sel + 4), g.p.u32(sel + 0x51)))
finally:
    g.close()
