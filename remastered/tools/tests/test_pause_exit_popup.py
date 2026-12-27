"""Automated headless test: the pause menu's SA stats panel is not drawn over the "Exit to main menu" confirm box
(owner, playtest 020: "the 'are you sure' popup is covered by the SA stats popup"; c47menu rating.rs + pause_diff.rs
pd_popup_up: the hub state's +0x57 box pointer, set by the hub's button case 6, cleared by No).

C1_2, Esc = the Options hub with the stats panel right of the buttons. Click "Exit to main menu" (button id 6), then
No through the hub's own button handler (headless clicks / keys on the box are not taken). Stats text pixels in the panel's box (x 330-600, y 160-320 of 640x480): before the click, while
the box is up, after No.
  pass = stats drawn before; the box is up (a shown button with id 7/8) and the stats area changed with the stats
  gone (far fewer stats pixels); after No the stats are back; still in the mission.
Screens: test-results/pause_exit_popup_{hub,box,after}.png
"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "PauseDifficulty", "0")]    # pd_hub_up false: no stats in the hub (the hide-under-the-box fix has no switch)
OUT = os.path.join(TOOLS, "test-results")
VT_BUTTON = 0x0feb8be8

def main():
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[ASI])
    res = {}
    try:
        p = g.p
        def buttons():
            """{id: (centre x, y)} of shown ZBUTTONs (menu coordinates)."""
            vt = p.modules()["hitmandlc.dlc"] + VT_BUTTON - 0x0fcc0000
            out = {}
            raw = struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
            for o in raw:
                if not o or o == 0xffffffff: continue
                try:
                    if p.u32(o) != vt or not p.u32(o + 0x3c) & 0x100000: continue
                    x, y = struct.unpack("<2f", p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
                    ox = oy = 0.0; cur = o
                    for _ in range(8):
                        par = p.u32(cur + 0x44)
                        if not par: break
                        px, py = struct.unpack("<2f", p.read(par + 8, 8)); ox += px; oy += py; cur = par
                    out[p.u32(o + 0xb4)] = (x + ox + hx, y + oy + hy)
                except OSError: continue
            return out
        def objs_by_id():
            vt = p.modules()["hitmandlc.dlc"] + VT_BUTTON - 0x0fcc0000; out = {}
            raw = struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
            for o in raw:
                if not o or o == 0xffffffff: continue
                try:
                    if p.u32(o) == vt and p.u32(o + 0x3c) & 0x100000: out[p.u32(o + 0xb4)] = o
                except OSError: continue
            return out
        def stats_px(name):
            img = g.shot(os.path.join(OUT, "pause_exit_popup_%s.png" % name))
            a = np.asarray(img.convert("RGB"), dtype=int); W, H = img.size
            c = a[int(160 * H / 480):int(320 * H / 480), int(330 * W / 640):int(600 * W / 640)]
            dark = (c.sum(axis=2) < 60)                        # the stats' black outlines / text
            return int(dark.sum()), c
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(10)
        g.press("esc"); g.advance(2.5)
        before, c0 = stats_px("hub")
        b = buttons()
        print("hub buttons %s; stats px %d" % (sorted(b), before))
        res["stats drawn in the hub"] = before > 300
        if 6 not in b: raise SystemExit("no Exit button (id 6)")
        g.menu_click(*b[6]); g.advance(1.5)
        bb = buttons()
        during, c1 = stats_px("box")
        print("after Exit: buttons %s; stats px %d" % (sorted(bb), during))
        res["confirm box up"] = 7 in bb or 8 in bb
        res["stats hidden under the box"] = during < before * 0.5
        # No: posted clicks / keys do not reach the box headless (Esc leaves the whole menu), so press it through the
        # hub's own button handler (vtable +0x94, the slot a click calls) with the box's No button
        out = g.remote.alloc(bytes(8)); hub = g.plugin_call(ASI, "c47menu_pause_hub", (out,))
        print("hub state %#x, popup up %d" % (hub, p.u32(out + 4)))
        no = objs_by_id().get(8)
        if hub and no:
            g.remote.call(p.u32(p.u32(hub) + 0x94), (no, 0), this=hub); g.advance(1.5)
        g.plugin_call(ASI, "c47menu_pause_hub", (out,))
        print("after No: box %s, popup up %d" % ("gone" if 8 not in buttons() else "up", p.u32(out + 4)))
        res["popup flag follows the box"] = p.u32(out + 4) == 0
        after, _ = stats_px("after")
        print("after the box: stats px %d" % after)
        res["stats back after the box"] = after > before * 0.7
        res["still in the mission"] = 6 in buttons() and g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("  %-28s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
