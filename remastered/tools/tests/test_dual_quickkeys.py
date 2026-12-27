"""Automated headless test: dual wield with the quick keys and with clicks (c47menu items.rs quick keys + keys.rs DualKey).

C1_4 + giveall, c47menu. Each round: Uzi first (a single non-pistol gun clears dual mode), Holster key, then HOLD Tab
(the DualKey) and pick two pistols, Tab up. 47's hands are read from hero vfunc 0x78c (right) / 0x788 (left), the
item's mesh name (+0x70 -> +0x34):
  - quick keys: "2" + click, "2" + click -> the first two item-menu rows that quick slot 2 takes (menu order since
    0d4efe3), read from the menu itself: the stock preset gives GunHardBaller, GunDerringer2; the playtest preset (armory
    on) GunHardBaller, GunBeretta92Silenced. One in each hand (hand mesh = item name without "Gun" / a copy's "2")
  - clicks: PageDown to GunBeretta92 + click, PageDown to GunBeretta92Silenced + click -> both in hand
The plugin runs in wall-clock time: real-time waits after every key (a lockstep advance alone let the Holster key's
own pick still be running when "2" came, which dropped the "2").  exit code 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_quick_items as Q
RUN_ALONE = True        # wall-clock plugin timing
MUTATE = [("ini", "c47menu", "Menu", "DualKey", "0")]   # no dual-wield key: Tab is the game's map again

# quick slot 2 = key "2": c47menu's default (lib.rs) unless the ini next to the plugin says otherwise
QUICK2 = "GunBeretta92Silenced,GunBeretta92_Silenced,GunHardBaller,-GunSawnOff*,Gun*"

def quick2_patterns():
    ini = os.path.join(os.path.dirname(Q.ASI), "c47menu.ini")
    if os.path.exists(ini):
        for l in open(ini, encoding="latin-1").read().splitlines():
            if l.strip().lower().startswith("quick2="): return l.split("=", 1)[1].split(";")[0].strip()
    return QUICK2

def slot2(name):
    """items.rs qi_rank: an excluded ("-") pattern wins; '*' only at the end; case-insensitive."""
    hit = False
    for p in quick2_patterns().split(","):
        p = p.strip(); ex = p.startswith("-"); p = p.lstrip("-").lower(); n = name.lower()
        m = n.startswith(p[:-1]) if p.endswith("*") else n == p
        if m and ex: return False
        hit |= m
    return hit

def hand_mesh(item):
    """GunHardBaller -> hardballer, GunDerringer2 -> derringer (a copy's trailing 2), GunBeretta92 stays beretta92."""
    n = item[3:] if item.startswith("Gun") else item
    if len(n) > 1 and n.endswith("2") and not n[-2].isdigit(): n = n[:-1]
    return n.lower()

def mesh(g, it):
    try: return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it > 0x10000 else "-"
    except OSError: return "?"

def hands(g, hero):
    vt = g.p.u32(hero)
    return tuple(mesh(g, g.remote.call(g.p.u32(vt + vf), (), this=hero)) for vf in (0x78c, 0x788))

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[Q.ASI])
    checks = []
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
        def reset():
            to("SubUzi"); Q.click(g); Q.settle(g, 0.8); g.press("holster"); Q.settle(g, 1.0)
        # quick keys
        reset()
        g.key_down("map"); g.step(3)
        picks = []; order = []
        for _ in range(2):
            g.press("2"); Q.settle(g, 2.0)
            if not order: order = [n for _, n in Q.menu(g)[1]]      # the menu's rows, top to bottom (menu is up now)
            picks.append(Q.bar_row(g)[1]); Q.click(g); Q.settle(g, 0.4)
        g.key_up("map"); g.step(3); Q.settle(g, 1.5)
        want = [n for n in order if slot2(n)][:2]
        print("menu rows: %s; slot 2 expects %s" % (", ".join(order), want))
        hk = hands(g, hero)
        checks.append(("Tab + 2 + click, 2 + click: picked", picks, len(want) == 2 and picks == want))
        checks.append(("  hands (right, left)", hk, sorted(h.lower() for h in hk) == sorted(hand_mesh(w) for w in want)))
        # clicks
        reset()
        g.key_down("map"); g.step(3)
        found = [to("GunBeretta92") and (Q.click(g) or True)]; Q.settle(g, 0.4)
        found.append(to("GunBeretta92Silenced") and (Q.click(g) or True)); Q.settle(g, 0.4)
        g.key_up("map"); g.step(3); Q.settle(g, 1.5)
        hc = hands(g, hero)
        checks.append(("Tab + PageDown/click x2: rows found", found, all(found)))
        checks.append(("  hands (right, left)", hc, sorted(hc) == ["Beretta92", "Beretta92Silenced"]))
        g.shot(os.path.join(TOOLS, "test-results", "dual_quickkeys.png"))
    finally:
        g.close()
    for name, got, ok in checks:
        print("%-4s %-42s %s" % ("ok" if ok else "FAIL", name, got))
    ok = len(checks) == 4 and all(c[2] for c in checks)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
