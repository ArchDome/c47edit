"""Scratch (saves-menu, Q52): boot to the main menu and list StateIntro's ZBUTTONs (command id +0xb4, box, label)
plus a screenshot, to place the "Load game" button. Optional arg: --keys "arrowright,enter" pressed afterwards, listing
again. Headless, muted, hidden desktop."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
PREF = 0x0fcc0000

def dump(g, tag):
    p = g.p; dlc = p.modules()["hitmandlc.dlc"]
    sm = g._sysmem(); tab = p.u32(sm + 0xd)
    ptrs = [v for v in struct.unpack("<%dI" % 0x40000, p.read(tab, 0x40000 * 4)) if v and v != 0xffffffff]
    btn, chr_ = dlc + 0x0feb8be8 - PREF, dlc + 0x0feb4b48 - PREF
    rows = []
    for o in ptrs:
        try:
            if p.u32(o) != btn: continue
            par = p.u32(o + 0x44); pn = p.read(p.u32(par + 0x34), 24).split(b"\0")[0]
            x, y = struct.unpack("<2f", p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
            fl = p.u32(o + 0x3c); cid = p.u32(o + 0xb4); nm = p.read(p.u32(o + 0x34), 24).split(b"\0")[0]
            rows.append((pn + (" %x" % par).encode(), cid, nm, x, y, hx, hy, fl, o))
        except Exception: continue
    print("==", tag)
    for pn, cid, nm, x, y, hx, hy, fl, o in sorted(rows):
        print("%-26s id %-5d %-16s at (%.1f, %.1f) half (%.1f, %.1f) flags %#x shown %d obj %#x"
              % (pn.decode(), cid, nm.decode(), x, y, hx, hy, fl, bool(fl & 0x100000), o))
    asi = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
    buf = g.remote.alloc(b"\0" * 16)
    d = g.plugin_call(asi, "c47menu_sm_state", (buf,))
    print("sm_state %#x button/opens/on|why<<4/id %s" % (d, [hex(v) for v in struct.unpack("<4I", p.read(buf, 16))]))
    g.shot(os.path.join(TOOLS, "test-results", "main_menu_buttons_%s.png" % tag))

def main():
    asi = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    try:
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        dump(g, "main")
        if "--click" in sys.argv:
            asi = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
            buf = g.remote.alloc(bytes(16)); g.plugin_call(asi, "c47menu_sm_state", (buf,))
            b = struct.unpack("<I", g.p.read(buf, 4))[0]
            if b:
                x, y = struct.unpack("<2f", g.p.read(b + 8, 8)); hx, hy = struct.unpack("<2f", g.p.read(b + 0x20, 8))
                print("clicking our button at (%.0f, %.0f)" % (x + hx, y + hy))
                g.menu_click(*g.menu_px(x + hx, y + hy)); g.advance(1.0)
                dump(g, "clicked")
        if "--keys" in sys.argv:
            sys.path.insert(0, os.path.join(TOOLS, "tests")); import test_menu_keys as tmk
            print("pointer at the start:", tmk.pointer(g))
            for s in sys.argv[sys.argv.index("--keys") + 1].split(","):
                if s.startswith("w"): g.advance(float(s[1:]))
                else: tmk.keys(g, s); print("after %s: pointer %s" % (s, tmk.pointer(g)))
            dump(g, "after")
    finally:
        g.close()

if __name__ == "__main__":
    main()
