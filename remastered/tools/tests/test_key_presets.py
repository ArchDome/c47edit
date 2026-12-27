"""Automated headless test: the game's key list (Options > Mouse & Keyboard, extended by c47menu native_keys.rs) has
no old controls and two presets (Q54, owner 2026-12-22: "lets make sure the new native keybinds page gets rid of old
controls. Such as binoculars being bound to 5 currently. Lets also make it so the two binds presets say WASD
(recommended) - which will be my current keybinds! And then IOI original will replace numpad.").

The test install as a fresh install: its Hitman.cfg (mod/setup/Hitman.cfg, no RR mappings; put back afterwards) and
its own c47menu.ini (a private copy beside a copy of the plugin).
1. The page: no row for the stock actions the mod replaces (Binoculars = the mod's quick slot 8, ToggleMouseControl =
   KeepMouseControl, ShowLaptop = the mod's Laptop inventory key, ShowStatus = F2, the mod's camera mode key: owner,
   playtest 042); 19 stock rows + the mod's. Turn left / right say
   "Mouse 4" / "Mouse 5" while slots 1 / 2 have their keys 1 / 2.
2. The buttons: their text objects read "WASD (recommended)" and "IOI original"; golden picture of the button band
   (key_presets/buttons; bless once with --bless and look at it).
3. Fresh install = WASD (recommended): Ok at once -> Hitman.cfg's stock key lines and the plugin's mod keys = the
   owner's (playtest 041 Hitman.cfg, frozen below as OWNER_041; checked against the file when it is there), except the
   leftovers, which have no key (511): Binoculars (was 5 and numpad *), ToggleMouseControl (was F1 and numpad /) and
   ShowStatus (was F2).
   Compared per action by its LAST mapping, the one that acts in play (mouse_turn.rs: posting the first-listed numpad
   code turns nothing): the page's own duplicate rule (0xd8, after Load default) keeps only the newest mapping of an
   action, so the owner's dead numpad duplicates do not come back; the fresh file keeps them.
4. IOI original, Ok -> the stock actions exactly as the game ships them (EngineData's WSAD table = the GOG
   Hitman.cfg: W Run, S WalkForward, A / D TurnLeft / TurnRight ...; rows say so before Ok); mod rows on those keys
   cleared (511 in the file, key 0 in the plugin), the others at the owner's keys.
5. WASD (recommended), Ok -> the owner's keys again, stock and mod (and the cleared mod keys back in the plugin).
   12-23: Jump on Left Alt and fast forward on the middle mouse button (OWNER_1223) in both presets (the stock game
   uses neither key).
`--stock` = the main checkout's c47menu.asi (expected FAIL before the merge).   exit 0 = pass
"""
import os, sys, re, struct, shutil, ctypes
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem, golden
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "KeyPresets", "0")]   # lib.rs nk_init(presets): the stock rows + buttons
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "key_presets_plugin")
KEYS_SCREEN = (207, 250)
PREF = 0x0fcc0000
VT_PAGE = 0x0feb5aac
VT_BUTTON = 0x0feb8be8
LOAD_WASD, LOAD_IOI = (200, 387), (320, 387)            # Load default 1 (right-aligned, ends ~240) / 2 (from 281)
NO_KEY = 511
HIDDEN = {"Binoculars", "ToggleMouseControl", "ShowLaptop", "ShowStatus"}
LEFTOVERS = {"Binoculars", "ToggleMouseControl", "ShowStatus"}   # no key in WASD (recommended)
OWNER_CFG = os.path.join(C47, "playtests", "041 2026-12-22 Bug hunt fixes - saves movement menus", "Hitman.cfg")
if not os.path.exists(OWNER_CFG): OWNER_CFG = os.path.join(r"J:\GameDev\C47", "playtests", os.path.basename(os.path.dirname(OWNER_CFG)), "Hitman.cfg")
# the owner's binds, playtest 041 Hitman.cfg (2026-12-22), every <Mapping> in file order
OWNER_041 = [("WalkForward", 76), ("WalkBackWard", 80), ("WalkLeft", 79), ("WalkRight", 81), ("Run", 72),
             ("TurnLeft", 75), ("TurnRight", 77), ("LeanOutLeft", 71), ("LeanOutRight", 73), ("Sneak", 78),
             ("ToggleMouseControl", 309), ("FireWeapon", 356), ("ReloadWeapon", 327), ("ToggleWeaponMode", 335),
             ("SelectNext2", 337), ("SelectPrev2", 329), ("DropItemInHand", 74), ("DoAction", 284), ("ShowMap", 50),
             ("ShowLaptop", 59), ("ShowStatus", 60), ("Binoculars", 55), ("EmptyHands", 338), ("WalkForward", 17),
             ("Run", 42), ("WalkLeft", 30), ("WalkRight", 32), ("WalkBackWard", 31), ("TurnLeft", 2), ("TurnRight", 3),
             ("LeanOutLeft", 44), ("LeanOutRight", 46), ("DoAction", 18), ("Sneak", 57), ("ToggleMouseControl", 59),
             ("DropItemInHand", 34), ("EmptyHands", 16), ("ReloadWeapon", 19), ("ToggleWeaponMode", 45),
             ("ShowLaptop", 48), ("Binoculars", 6), ("RRFirstPerson", 59), ("RRCameraMode", 60), ("RRCameraUnlock", 61),
             ("RRCameraDistance", 47), ("RRSwitchShoulder", 35), ("RRHideHUD", 62), ("RRLaptopInventory", 23),
             ("RRQuicksave", 63), ("RRQuickload", 67), ("RRSaveScreen", 64), ("RRRestart", 87), ("RRCrouch", 29),
             ("RRDragBody", 48), ("RRTakeClothes", 20), ("RRBulletTime", 33), ("RRFastForward", 56), ("RRDualWield", 15),
             ("RRSlot1", 2), ("RRSlot2", 3), ("RRSlot3", 4), ("RRSlot4", 5), ("RRSlot5", 6), ("RRSlot6", 7),
             ("RRSlot7", 11), ("RRBinoculars", 10), ("RRGradeToggle", 65), ("RRGradeStrength", 66), ("RRSnapshot", 88),
             ("RRDebugOverlay", 88)]
# owner 2026-12-23: Jump on Left Alt (56), fast forward from Left Alt to the middle mouse button ("Mouse 3" = 0x166)
OWNER_1223 = {"RRJump": 56, "RRFastForward": 0x166}
# the game's own WSAD defaults (EngineData 0x0ff930c8, third column; = the GOG install's Hitman.cfg)
IOI = [("WalkForward", 31), ("WalkBackWard", 45), ("WalkLeft", 44), ("WalkRight", 46), ("Run", 17), ("TurnLeft", 30),
       ("TurnRight", 32), ("LeanOutLeft", 16), ("LeanOutRight", 18), ("Sneak", 5), ("ToggleMouseControl", 4),
       ("FireWeapon", 356), ("ReloadWeapon", 2), ("ToggleWeaponMode", 15), ("SelectNext2", 34), ("SelectPrev2", 20),
       ("DropItemInHand", 33), ("DoAction", 57), ("ShowMap", 50), ("ShowLaptop", 59), ("ShowStatus", 60),
       ("Binoculars", 3), ("EmptyHands", 19)]
u32 = ctypes.windll.user32

def mappings(text):
    """[(action, [scan codes])] of every <Mapping>, in file order."""
    return [(m.group(1), [int(c) for c in re.findall(r'SCode="(\d+)"', m.group(2))])
            for m in re.finditer(r'<Mapping Action="(\w+)"[^>]*>(.*?)</Mapping>', text, re.S)]

def per_action(maps, rr):
    """action -> its mappings' first keys in order (stock actions, or the RR ones)."""
    d = {}
    for a, k in maps:
        if a.startswith("RR") == rr: d.setdefault(a, []).append(k[0] if k else 0)
    return d

def sc_name(sc):
    buf = ctypes.create_unicode_buffer(64)
    u32.GetKeyNameTextW((sc & 0xff) << 16 | (sc & 0x100) << 16, buf, 64)
    return buf.value

def main():
    stock = "--stock" in sys.argv
    src_asi = os.path.join(r"J:\GameDev\C47", "mod", "assets", "plugins", "c47menu.asi") if stock else os.path.join(G.PLUGINS, "c47menu.asi")
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(src_asi, asi)
    ini = os.path.join(PLUG, "c47menu.ini")
    shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), ini)       # the install's own settings
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_bak = os.path.join(OUT, "key_presets_Hitman.cfg.bak")
    shutil.copy2(cfg, cfg_bak)
    res = {}
    # the frozen owner binds = the file (when the playtest folder is there)
    if os.path.exists(OWNER_CFG):
        live = [(a, k[0]) for a, k in mappings(open(OWNER_CFG, encoding="latin-1").read())]
        print("owner's Hitman.cfg (%s): %d mappings, %s OWNER_041" % (OWNER_CFG, len(live), "=" if live == OWNER_041 else "DIFFERS FROM"))
        res["OWNER_041 = the owner's Hitman.cfg"] = live == OWNER_041
    fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "Hitman.cfg")
    if os.path.exists(fresh):
        res["IOI = the GOG Hitman.cfg"] = [(a, k[0]) for a, k in mappings(open(fresh, encoding="latin-1").read())] == IOI
    t = open(cfg, encoding="latin-1").read()
    t2 = re.sub(r'<Mapping Action="RR\w+">\s*(<Key SCode="\d+"/>\s*)*</Mapping>\s*', "", t)
    if t2 != t: open(cfg, "w", encoding="latin-1", newline="").write(t2)
    owner_stock = per_action([(a, [k]) for a, k in OWNER_041], False)
    want_wasd = {a: (NO_KEY if a in LEFTOVERS else v[-1]) for a, v in owner_stock.items()}   # the acting (last) key
    owner_rr = {a: k for a, k in OWNER_041 if a.startswith("RR")}
    owner_rr.update(OWNER_1223)
    want_ioi = per_action([(a, [k]) for a, k in IOI], False)
    ioi_codes = {k for _, k in IOI}
    cleared = {a for a, k in owner_rr.items() if k in ioi_codes}
    print("IOI original clears the mod rows on its keys: %s" % sorted(cleared))
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    try:
        p = g.p
        dlc = p.modules()["hitmandlc.dlc"]
        def txt(o, n=40): return p.read(p.u32(o + 0x10b), n).split(b"\0")[0].decode("latin-1") if o else ""
        buf = g.remote.alloc(b"\0" * 4096)
        def nk():
            try: n = g.plugin_call(asi, "c47menu_native_keys", (buf, 4096))
            except KeyError: return 0, {}
            rows = dict(l.split("=", 1) for l in p.read(buf, 4096).split(b"\0")[0].decode().split("\n") if "=" in l)
            return n, {k: int(v) for k, v in rows.items()}
        def scan_vt(vt, keep):
            pat = np.uint32(dlc + vt - PREF); found = []
            for base, size, typ in mem.regions(p):
                if typ != 0x20000 or size > 64 << 20: continue
                try: raw = np.frombuffer(p.read(base, size), dtype="<u4")
                except OSError: continue
                for i in np.nonzero(raw == pat)[0]:
                    o = base + 4 * int(i)
                    try:
                        if keep(o): found.append(o)
                    except OSError: pass
            return found
        def find_page():
            f = scan_vt(VT_PAGE, lambda o: 0 < p.u32(o + 0x48) and p.u32(o + 8))
            return f[-1] if f else None
        def label(b):
            c = p.u32(b + 0x70) if b else 0                          # a text button's first child = its ZTEXT
            for _ in range(4):
                if not c: break
                if txt(c): return txt(c)
                c = p.u32(c + 0x48)
            return ""
        def page_rows(page, n):
            out = []
            arr = p.u32(page + 0x48)
            for i in range(n):
                name, ktxt, lab, rid = struct.unpack("<4I", p.read(arr + 16 * i, 16))
                out.append((p.read(name, 40).split(b"\0")[0].decode(), label(lab), txt(ktxt)))
            return out
        def open_keys():
            for _ in range(3):
                g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*KEYS_SCREEN); g.advance(1.5)
                pg = find_page()
                if pg: return pg
                g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
            return None
        def saved():
            return mappings(open(cfg, encoding="latin-1").read())
        def judge_wasd(tag, maps, rr=None):
            st = {a: v[-1] for a, v in per_action(maps, False).items()}
            if rr is None: rr = {a: v[-1] for a, v in per_action(maps, True).items()}
            bad = sorted(a for a in set(want_wasd) | set(st) if st.get(a) != want_wasd.get(a))
            rbad = sorted(a for a in owner_rr if a in rr and rr[a] != owner_rr[a])
            extra = sorted(set(rr) - set(owner_rr)); missing = sorted(set(owner_rr) - set(rr))
            for a in bad: print("   %s: %s %s, want %s" % (tag, a, st.get(a), want_wasd.get(a)))
            for a in rbad: print("   %s: %s %s, want %s" % (tag, a, rr[a], owner_rr[a]))
            print("%s: %d stock actions, %d mod rows; %d / %d differ; mod rows not in the owner's file %s, owner's not here %s" % (
                tag, len(st), len(rr), len(bad), len(rbad), extra, missing))
            return not bad and not rbad and len(rr) >= 20
        G.boot(g)
        n0, rows0 = nk()
        page = open_keys()
        print("page object: %s, plugin rows %d" % (hex(page) if page else None, len(rows0)))
        res["page opens"] = page is not None
        if not page or not rows0: raise RuntimeError("no page / plugin rows")
        n = n0 & 0xffff
        rows = page_rows(page, n)
        names = [r[0] for r in rows]
        stock_rows = [r for r in rows if not r[0].startswith("RR")]
        print("stock rows (%d): %s" % (len(stock_rows), ", ".join("%s=%s" % (r[0], r[2]) for r in stock_rows)))
        res["no row for a replaced stock action"] = not (HIDDEN & set(names)) and len(stock_rows) == 23 - len(HIDDEN)
        res["mod rows all there"] = set(rows0) <= set(names) and len(rows0) >= 20
        tl = dict((r[0], r[2]) for r in rows)
        res["turn rows say Mouse 4 / 5 (keys 1 / 2 are slots)"] = tl.get("TurnLeft") == "Mouse 4" and tl.get("TurnRight") == "Mouse 5"
        # 2. the buttons
        btns = {p.u32(b + 0xb4) & 0xffff: b for b in scan_vt(VT_BUTTON, lambda o: p.u32(o + 0xb4) in (0x3ea, 0x3eb) and p.u32(o + 0x70))}
        l1, l2 = label(btns.get(0x3ea)), label(btns.get(0x3eb))
        print("buttons: 0x3ea %r, 0x3eb %r" % (l1, l2))
        res["button labels"] = (l1, l2) == ("WASD (recommended)", "IOI original")
        img = g.shot(os.path.join(OUT, "key_presets_page.png"))
        res["golden: the button band"] = bool(golden.check("key_presets", "buttons", img, region=(0.08, 0.76, 0.72, 0.85)))
        # 3. fresh install = WASD (recommended): the file's stock lines; the mod keys the plugin took from c47menu.ini
        #    (an Ok without a change writes no RR lines), as scan codes
        g.menu_click(*G.OK); g.advance(1.5)
        _, rows3 = nk()
        def vk_sc(vk):
            if vk == 4: return 0x166                                 # the middle mouse button (native_keys.rs SC_MID)
            r = u32.MapVirtualKeyW(vk, 4)
            return (r & 0xff) | (0x100 if r >> 8 in (0xe0, 0xe1) else 0)
        rr3 = {a: vk_sc(v) for a, v in rows3.items() if a != "RRCrouchMode" and v}
        res["fresh install = WASD (recommended)"] = judge_wasd("fresh, Ok", saved(), rr3)
        # 4. IOI original
        page = open_keys()
        if not page: raise RuntimeError("page did not reopen")
        g.menu_click(*LOAD_IOI); g.advance(0.8)
        tl = dict((r[0], r[2]) for r in page_rows(page, n))
        want_txt = {"Run": "W", "WalkForward": "S", "TurnLeft": "A", "TurnRight": "D"}
        print("IOI original on the page: %s" % {a: tl.get(a) for a in want_txt})
        res["IOI rows: W run, S forward, A / D turn"] = all((tl.get(a) or "").upper() == v for a, v in want_txt.items())
        g.menu_click(*G.OK); g.advance(1.5)
        maps = saved()
        st, rr = per_action(maps, False), {a: v[-1] for a, v in per_action(maps, True).items()}
        bad = sorted(a for a in set(want_ioi) | set(st) if st.get(a) != want_ioi.get(a))
        for a in bad: print("   IOI: %s %s, want %s" % (a, st.get(a), want_ioi.get(a)))
        _, rows4 = nk()
        rbad = sorted(a for a in rr if a in owner_rr and rr[a] != (NO_KEY if a in cleared else owner_rr[a]))
        pbad = sorted(a for a in cleared if a in rows4 and rows4[a] != 0)
        print("IOI original, Ok: %d stock differ; mod rows %s; plugin keys of the cleared rows %s" % (
            len(bad), ", ".join("%s=%s" % (a, rr[a]) for a in sorted(rr)), {a: rows4.get(a) for a in sorted(cleared)}))
        res["IOI original = the shipped stock set"] = not bad
        res["IOI: mod rows on its keys cleared, others kept"] = not rbad and not pbad and cleared <= set(rr)
        # 5. WASD (recommended) again
        page = open_keys()
        if not page: raise RuntimeError("page did not reopen")
        g.menu_click(*LOAD_WASD); g.advance(0.8)
        g.menu_click(*G.OK); g.advance(1.5)
        _, rows5 = nk()
        res["WASD (recommended) = the owner's binds"] = judge_wasd("WASD (recommended), Ok", saved())
        print("plugin after WASD: RRSlot1 %r RRFirstPerson %r" % (rows5.get("RRSlot1"), rows5.get("RRFirstPerson")))
        res["WASD gives the cleared mod keys back"] = rows5.get("RRSlot1") == 0x31 and rows5.get("RRFirstPerson") == 0x70
        print("plugin after WASD: RRJump %r RRFastForward %r (want 164 L Alt / 4 middle mouse)" % (rows5.get("RRJump"), rows5.get("RRFastForward")))
        res["Jump = Left Alt, fast forward = middle mouse"] = rows5.get("RRJump") == 0xa4 and rows5.get("RRFastForward") == 4
        res["IOI original keeps Jump on Left Alt (no stock action there)"] = rows4.get("RRJump") == 0xa4 and rr.get("RRJump") == 56
        res["alive"] = g.alive()
    except Exception as e:
        print("error:", e); res["ran"] = False
    finally:
        g.close()
        shutil.copy2(cfg_bak, cfg)
    for k, v in res.items(): print("%-50s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
