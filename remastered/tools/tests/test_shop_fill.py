"""Automated headless test: "[FILL]" in the briefing laptop's shop fills every ticked weapon's ammo to the maximum
(owner 2026-12-16: "next to the ammo count on the laptop screen lets have a button to fill for max ammo for all
currently selected weapons"; c47menu ammo_fill.rs).

Real menu route, C1_2 -> laptop Equipment page, c47menu (default ini: [Menu] AmmoFill=1; `--dual`: DualBuy=1 too, so
the page's Activate hook is chained behind dual_buy's), a private profile copy (own_profile):
  1. the label exists on the page (c47menu_ammo_label: its centre) - screenshot test-results/shop_fill_before.png
  2. a weapon row is ticked (the Hardballer's checkbox is clicked if nothing with ammo is ticked)
  3. the first row's "-" x3 (room to fill), click [FILL] -> no ticked row's count fell, one grew (c47menu_ammo_rows),
     and the fill pressed "+" (c47menu_ammo_fill)
  4. click [FILL] again -> no count changes (already full) - screenshot shop_fill_after.png
`--stock`: the main checkout's plugin (no [FILL]) - expected to FAIL.
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = True      # menu route
OUT = os.path.join(TOOLS, "test-results")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(OUT, "shop_fill_plugin")
CHECKBOX_X, HARDBALLER_Y = 150, 160          # test_shop_buy.ROWS (Equipment page, 640x480)
MUTATE = [("ini", "c47menu", "Menu", "AmmoFill", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
MINUS_X = 433                                # the ammo "-" button of a row (shop_fill_before.png)

def main():
    dual = "--dual" in sys.argv
    src = os.path.join(r"J:\GameDev\C47", "mod", "assets", "plugins", "c47menu.asi") if "--stock" in sys.argv else SRC
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(src, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nAmmoFill=1\nDualBuy=%d\n" % (1 if dual else 0))
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    res = {}
    try:
        def call(name, *a):
            try: return g.plugin_call(asi, name, a)
            except Exception as e: print("%s: %s" % (name, e)); return 0
        buf = g.remote.alloc(bytes(4 * 32))
        def rows():
            n = call("c47menu_ammo_rows", buf)
            v = [g.p.u32(buf + 4 * i) for i in range(2 * min(n, 16))]
            return {"%#x" % v[2 * i]: v[2 * i + 1] for i in range(len(v) // 2)}
        g.menu_start_level("C1_2", laptop_pages=4)                        # .. Equipment page
        g.advance(2)
        lab = call("c47menu_ammo_label")
        lx, ly = lab & 0xffff, lab >> 16
        g.menu_point(320, 330); g.shot(os.path.join(OUT, "shop_fill_before.png"))
        import struct as _st
        call("c47menu_ammo_label_raw", buf)
        print("label centre (page): (%d, %d); raw parent (%.1f, %.1f) own (%.1f, %.1f) half (%.1f, %.1f)" % ((lx, ly) + _st.unpack("<6f", g.p.read(buf, 24))))
        res["label on the page"] = lab != 0 and 440 < lx < 620 and 80 < ly < 125
        r0 = rows()
        if not r0:
            g.menu_click(CHECKBOX_X, HARDBALLER_Y); g.advance(1); r0 = rows()
        full0 = dict(r0)
        for _ in range(3): g.menu_click(MINUS_X, HARDBALLER_Y); g.advance(0.5)          # the first row's "-": room to fill
        r0 = rows()
        print("ticked rows (flags: count) at the start %s, after 3 x '-' on the first row %s" % (full0, r0))
        res["a ticked weapon"] = len(r0) > 0
        d0 = call("c47menu_ammo_fill")
        g.menu_click(lx, ly); g.advance(1)
        r1 = rows(); d1 = call("c47menu_ammo_fill")
        print("after [FILL]: %s; debug %#x -> %#x" % (r1, d0, d1))
        res["no row lost, one grew"] = bool(r0) and set(r1) == set(r0) and all(r1[k] >= r0[k] for k in r0) and any(r1[k] > r0[k] for k in r0)
        res["filled through '+'"] = (d1 >> 8 & 0xff) == (d0 >> 8 & 0xff) + 1 and (d1 >> 24) != (d0 >> 24)
        g.menu_click(lx, ly); g.advance(1)
        r2 = rows()
        g.menu_point(320, 330); g.shot(os.path.join(OUT, "shop_fill_after.png"))
        print("after a second [FILL]: %s" % r2)
        res["second fill: already full"] = r2 == r1
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
