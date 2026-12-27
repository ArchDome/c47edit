"""Automated headless test: a gun runs dry while 47's left hand holds something that is no gun (dual_reload.rs is_gun).

C1_1 starts with the suitcase in his left hand. Before the fix the game ended (HitmanDlc+0x9fefc) on the click after the
last round: the dual reload took the case for a second gun and asked it for its magazine size.
  case   the level's own start: the Hardballer in the right hand, the suitcase in the left, no spare rounds. 9 clicks on 7
         rounds. PASS: the game lives and all 7 were fired.
  spare  the same with "giveall" (spare rounds). PASS: the game lives and the gun has rounds again.
  other  the case dropped, "giveall": the Hardballer, then each item picked with Tab (the DualKey) held, as a second pistol
         is: the item lands in the right hand and the pistol in the left. For each pair with something else than a firearm (the wire,
         knife and syringe are weapon groups too, the binoculars are not): 1 round, the reload key, 3 clicks. PASS: the game lives, at least 3 pairs tried. Lists them.
--asi PATH: this c47menu.asi instead of the built one. --part case|spare|other. --stock: DualReloadBoth=0 (PASS: the comparison).
Two real guns: test_dual_reload.py.
"""
import os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_quick_items as Q
import test_checkpoint as tc

STOCK = "--stock" in sys.argv
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
ASI = arg("--asi", Q.ASI); PART = arg("--part", "")
PLUG = os.path.join(TOOLS, "test-results", "suitcase_reload_plugin")
LEVEL = "C1_HongKong/C1_1.zip"
GUN = "Hardballer"
WEAPON_GROUP = 0x0fec827c
u32 = headless.u32


def start(cmds):
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nDualReloadBoth=%d\n" % (0 if STOCK else 1))
    g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1"] + cmds, plugins=[asi], timeout=400)
    g.advance(3); g.press("esc"); g.advance(1); return g


class Hands:
    def __init__(s, g):
        s.g = g; s.h = g.hero(); s.vt = g.p.u32(s.h); s.rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    def item(s, slot): return s.g.remote.call(s.g.p.u32(s.vt + slot), (), this=s.h)
    def right(s): return s.item(0x78c)
    def left(s): return s.item(0x788)
    def clip(s, i): return struct.unpack("<i", s.g.p.read(i + 0xed, 4))[0]
    def group(s, i): return s.g.remote.call(s.g.p.u32(s.g.p.u32(i) + 0x4c0), (), this=i)
    def name(s, i):
        t = s.group(i) if i else 0
        return s.g.p.cstr(s.g.p.u32(t + 0x34), 40) if t else "-"
    def is_gun(s, i):
        t = s.group(i)
        return bool(t) and s.g.p.u32(t) - s.rb == WEAPON_GROUP and struct.unpack("<i", s.g.p.read(t + 0x12f, 4))[0] > 0


def pick(g, item, presses=60):
    want = item.lower().replace("_", "")
    for _ in range(presses):
        g.press("pagedown"); g.step(3)
        try: got = (Q.bar_row(g)[1] or "").lower().replace("_", "")
        except Exception: got = ""
        if got and (want in got or got in want): Q.click(g); g.advance(1.2); return True
    return False


def click(g, wait):
    u32.PostMessageW(g.hwnd, 0x0201, 1, (300 << 16) | 400); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0202, 0, (300 << 16) | 400); g.advance(wait)


def own_case(spare=False):
    g = start(["giveall"] if spare else []); c = {}
    try:
        H = Hands(g); pick(g, GUN); r, l = H.right(), H.left(); full = H.clip(r)
        print("hands: right %s (%d rounds), left %s (a gun: %s)" % (H.name(r), full, H.name(l), H.is_gun(l)), flush=True)
        c["a gun right, no gun left"] = H.is_gun(r) and bool(l) and not H.is_gun(l)
        reserve = lambda: g.remote.call(g.p.u32(H.vt + 0x7d8), (r,), this=H.h)
        print("spare rounds: %d" % reserve())
        low = full
        for k in range(full + 2):
            click(g, 1.0); n = H.clip(r); low = min(low, n); print("click %d: %d rounds" % (k + 1, n), flush=True)
        c["every round was fired"] = low <= 0 or spare        # (with spare rounds the reload can come between two looks)
        g.advance(6.0); n = H.clip(r); print("6 s later: %d rounds, %d spare" % (n, reserve()))
        if spare: c["the gun was reloaded"] = n > 0
    except headless.GameGone as e: print("the game ended: %s" % str(e)[:300])
    finally:
        c["the game lives"] = g.alive(); g.close()
    return c


def others():
    """The case is dropped; each item is offered to the left hand the way a second pistol is taken: gun drawn, Tab (the
    DualKey) held, the item picked. Whatever ends up there beside the gun is shot dry with."""
    g = start(["giveall"]); c = {}; found = []; seen = []
    try:
        H = Hands(g); g.press("drop"); g.advance(1.5); inv = []
        for _, n, _ in tc.inventory(g):
            if n not in inv and "Ammo" not in n and n != "Group" and n != GUN: inv.append(n)
        print("items:", inv, flush=True)
        for n in inv:
            g.press("holster"); g.advance(1.2); pick(g, GUN)
            g.key_down("map"); g.step(3); ok = pick(g, n); g.key_up("map"); g.advance(1.0)
            r, l = H.right(), H.left()
            print("%s (picked %s): right %s, left %s" % (n, ok, H.name(r), H.name(l)), flush=True)
            if not r or not l or r == l: continue
            seen.append((H.name(r), H.name(l))); guns = (H.is_gun(r), H.is_gun(l))
            if all(H.name(i).startswith(("Gun", "Sub", "Rifle")) for i in (r, l)): continue      # two guns: test_dual_reload
            found.append((H.name(r), H.name(l)))
            for it, gun in zip((r, l), guns):
                if gun: g.p.write(it + 0xed, struct.pack("<i", 1))
            g.press("reload"); g.advance(3.0); print("   reload key: rounds %d / %d" % (H.clip(r), H.clip(l)), flush=True)
            for _ in range(3): click(g, 1.0)
            g.advance(3.0); print("   3 clicks: rounds %d / %d, the game lives" % (H.clip(r), H.clip(l)), flush=True)
            click(g, 0.5) if "inocular" in n else None      # (out of the binoculars again)
        c["pairs with a non-gun tried"] = len(found) >= 3
    except headless.GameGone as e: print("the game ended: %s" % str(e)[:300])
    finally:
        c["the game lives"] = g.alive(); g.close()
    print("pairs (right, left): %s; with something else than a firearm: %s" % (seen, found))
    return c


def main():
    bad = 0
    for n, f in (("case", own_case), ("spare", lambda: own_case(True)), ("other", others)):
        if PART and n != PART: continue
        for k, v in f().items(): print("%s  %s: %s" % ("ok  " if v else "FAIL", n, k)); bad += not v
    print("PASS" if not bad else "FAIL: %d checks" % bad); sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
