"""Automated headless test: the mod's keys are rows of the GAME'S OWN key list, Options > Mouse & Keyboard (owner
2026-12-19 "ALL MOD KEYS NATIVE"; c47menu native_keys.rs, tasks/notes/native-keys.md).

Menu -> Options -> Mouse & Keyboard (a private c47menu.ini; the test install's Hitman.cfg without RR mappings, put
back afterwards):
1. the page (StateConfigControls, HitmanDlc vtable 0xfeb5aac) has the 23 stock rows plus one per mod key
   (c47menu_native_keys), each with the label from the locale (build_mod.py NK_LOCALE) and the plugin's current key
   name (the game's own key names); the "Crouch key" row says Hold.
2. drawn: the list scrolled to the bottom -> tools/test-results/native_keys_list.png (text pixels in the rows' band).
3. rebound the stock way: click "Grade strength / CRT" (F8), press K -> the row says K; Ok -> the plugin's key is K
   (c47menu_native_keys, the "All mod keys" page c47menu_keys_page), c47menu.ini GradeStrengthKey=75 and Hitman.cfg
   has <Mapping Action="RRGradeStrength"> with K's scan code (37).
4. the "Crouch key" row: a click -> Toggle (plugin, ini CrouchToggle=1), no key capture. Load default "WSAD" puts
   the mod's default back on the mod's rows (Grade strength F8); Cancel leaves the plugin on K.
5. a new start with an ini without GradeStrengthKey: the plugin takes K from Hitman.cfg.
`--stock` = the main checkout's c47menu.asi (expected FAIL before the merge).   exit 0 = pass
"""
import os, sys, re, struct, shutil, ctypes
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
import gfx_common as G

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "native_keys_plugin")
KEYS_SCREEN = (207, 250)
PREF = 0x0fcc0000
VT_PAGE = 0x0feb5aac
VT_WINDOWS = 0x0feb86e8
SCROLL_TOP, SCROLL_BOTTOM = (436, 150), (436, 420)       # the list's scroll knob: drag it down to the end
STOCK_ROWS = 23
LOAD_WSAD = (350, 387)                                   # Load default "WSAD"
u32 = ctypes.windll.user32

def nk_labels():
    src = open(os.path.join(TOOLS, "build_mod.py"), encoding="utf-8").read()
    block = src[src.index("NK_LOCALE = ["):]; block = block[:block.index("]\n")]
    return dict(re.findall(r'\("(RR\w+)", "([^"]+)"\)', block))

def key_name(vk):
    """The game's name for the key (system.dll: GetKeyNameTextA of the scan code; bit 8 = extended)."""
    r = u32.MapVirtualKeyW(vk, 4)
    sc = (r & 0xff) | (0x100 if r >> 8 in (0xe0, 0xe1) else 0)
    buf = ctypes.create_unicode_buffer(64)
    u32.GetKeyNameTextW((sc & 0xff) << 16 | (sc & 0x100) << 16, buf, 64)
    return buf.value, sc

def main():
    stock = "--stock" in sys.argv
    src_asi = os.path.join(r"J:\GameDev\C47", "mod", "assets", "plugins", "c47menu.asi") if stock else os.path.join(G.PLUGINS, "c47menu.asi")
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(src_asi, asi)
    ini = os.path.join(PLUG, "c47menu.ini")
    open(ini, "w").write("[Menu]\nNativeKeys=1\nCrouchToggle=0\n")
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_bak = os.path.join(OUT, "native_keys_Hitman.cfg.bak")
    shutil.copy2(cfg, cfg_bak)
    t = open(cfg, encoding="latin-1").read()
    t2 = re.sub(r'<Mapping Action="RR\w+">\s*(<Key SCode="\d+"/>\s*)*</Mapping>\s*', "", t)
    if t2 != t: open(cfg, "w", encoding="latin-1", newline="").write(t2)
    labels = nk_labels()
    headless.Game.KEYS.setdefault("k", (0x4b, 0x25))
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    res = {}
    try:
        p = g.p
        dlc = p.modules()["hitmandlc.dlc"]
        def txt(o, n=40): return p.read(p.u32(o + 0x10b), n).split(b"\0")[0].decode("latin-1") if o else ""
        def f32(a): return struct.unpack("<f", p.read(a, 4))[0]
        buf = g.remote.alloc(b"\0" * 4096)
        def nk():
            try: n = g.plugin_call(asi, "c47menu_native_keys", (buf, 4096))
            except KeyError: return 0, {}
            rows = dict(l.split("=", 1) for l in p.read(buf, 4096).split(b"\0")[0].decode().split("\n") if "=" in l)
            return n, {k: int(v) for k, v in rows.items()}
        def keys_page():
            try: g.plugin_call(asi, "c47menu_keys_page", (buf, 4096))
            except KeyError: return {}
            return dict(l.split("=", 1) for l in p.read(buf, 4096).split(b"\0")[0].decode("latin-1").split("\n") if "=" in l)
        def find_page():
            pat = np.uint32(dlc + VT_PAGE - PREF); found = []
            for base, size, typ in mem.regions(p):
                if typ != 0x20000 or size > 64 << 20: continue
                try: raw = np.frombuffer(p.read(base, size), dtype="<u4")
                except OSError: continue
                for i in np.nonzero(raw == pat)[0]:
                    o = base + 4 * int(i)
                    try:
                        if 0 < p.u32(o + 0x48) and p.u32(o + 8): found.append(o)
                    except OSError: pass
            return found[-1] if found else None
        def page_rows(page, n):
            out = []
            arr = p.u32(page + 0x48)
            for i in range(n):
                name, ktxt, lab, rid = struct.unpack("<4I", p.read(arr + 16 * i, 16))
                lt = ""
                c = p.u32(lab + 0x70) if lab else 0                      # the label button's first child = its ZTEXT
                for _ in range(4):
                    if not c: break
                    if txt(c): lt = txt(c); break
                    c = p.u32(c + 0x48)
                out.append((p.read(name, 40).split(b"\0")[0].decode(), lt, txt(ktxt), lab, rid))
            return out
        def screen_pos(b):
            x, y = f32(b + 8) + f32(b + 0x20), f32(b + 0xc) + f32(b + 0x24); o = b
            for _ in range(24):
                par = p.u32(o + 0x44)
                if not par or p.u32(par) == dlc + VT_WINDOWS - PREF: break
                x += f32(par + 8); y += f32(par + 0xc); o = par
            return x, y
        def open_keys():
            for _ in range(3):
                g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*KEYS_SCREEN); g.advance(1.5)
                pg = find_page()
                if pg: return pg
                g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
            return None

        G.boot(g)
        n0, rows0 = nk()
        print("plugin: %d names on the page (%d of ours): %s" % (n0 & 0xffff, len(rows0), rows0))
        page = open_keys()
        print("page object: %s" % (hex(page) if page else None))
        res["page opens"] = page is not None
        if not page or not rows0: raise RuntimeError("no page / plugin rows")
        rows = page_rows(page, n0 & 0xffff)
        bad = []
        for name, lab, ktxt, _, _ in rows[STOCK_ROWS:]:
            if name == "RRCrouchMode": want = "Hold"
            else: want = key_name(rows0.get(name, 0))[0]
            ok = lab == labels.get(name) and ktxt.lower() == want.lower()
            print("   %-18s %-28r %-12r %s" % (name, lab, ktxt, "" if ok else "WANT %r / %r" % (labels.get(name), want)))
            if not ok: bad.append(name)
        res["every mod key a row, label + current key"] = len(rows) == STOCK_ROWS + len(rows0) and len(rows0) >= 20 and not bad
        res["stock rows first"] = [r[0] for r in rows[:3]] == ["WalkForward", "Run", "WalkLeft"]
        # 2. the end of the list on screen
        g.menu_drag(*SCROLL_TOP, *SCROLL_BOTTOM); g.advance(0.5)
        img = g.shot(os.path.join(OUT, "native_keys_list.png"))
        a = np.asarray(img.convert("L"), dtype=int)
        (X0, Y0), (X1, Y1) = g.menu_px(90, 150, img.size), g.menu_px(420, 350, img.size)
        lit = int((a[Y0:Y1, X0:X1] < 200).sum())
        print("text pixels in the list band: %d" % lit)
        res["list drawn"] = lit > 1500
        # 3. rebind Grade strength / CRT the stock way
        names = [r[0] for r in rows]
        i = names.index("RRGradeStrength")
        bx, by = screen_pos(rows[i][3])
        print("Grade strength row at (%.0f, %.0f)" % (bx, by))
        g.menu_click(200, by); g.advance(0.5)
        armed = p.read(page + 0x47, 1)[0]
        g.press("k"); g.advance(0.5)
        k_txt = page_rows(page, len(rows))[i][2]
        print("capture armed %d, row now %r" % (armed, k_txt))
        g.menu_click(*G.OK); g.advance(1.5)
        n1, rows1 = nk()
        kp = keys_page().get("Grade strength / CRT")
        inis = open(ini, encoding="latin-1").read()
        cf = open(cfg, encoding="latin-1").read()
        m = re.findall(r'<Mapping Action="RRGradeStrength">\s*<Key SCode="(\d+)"', cf)
        print("after Ok: plugin %r (applies %d), All mod keys page %r, ini %s, Hitman.cfg %s" % (
            rows1.get("RRGradeStrength"), n1 >> 16, kp, re.findall(r"GradeStrengthKey=\d+", inis), m))
        res["rebound on the page"] = armed == 1 and k_txt == "K"
        res["plugin uses the new key"] = rows1.get("RRGradeStrength") == 0x4b and kp == "K"
        res["saved (ini + Hitman.cfg)"] = "GradeStrengthKey=75" in inis and m == ["37"]
        # 4. the Crouch key row (Hold / Toggle)
        page = open_keys()
        ok4 = False
        if page:
            rows = page_rows(page, len(rows))
            j = [r[0] for r in rows].index("RRCrouchMode")
            g.menu_drag(*SCROLL_TOP, *SCROLL_BOTTOM); g.advance(0.3)
            knob = SCROLL_BOTTOM[1] - 60
            for _ in range(12):                                       # scroll up until the row is in the list's window
                cx, cy = screen_pos(rows[j][3])
                if 160 <= cy <= 340: break
                g.menu_drag(SCROLL_TOP[0], knob, SCROLL_TOP[0], knob - 20); knob -= 20; g.advance(0.2)
            cx, cy = screen_pos(rows[j][3])
            print("Crouch key row at (%.0f, %.0f)" % (cx, cy))
            g.menu_click(200, cy); g.advance(0.5)
            armed = p.read(page + 0x47, 1)[0]
            t4 = page_rows(page, len(rows))[j][2]
            _, rows4 = nk()
            inis = open(ini, encoding="latin-1").read()
            print("crouch row: %r, capture armed %d, plugin %r, ini %s" % (t4, armed, rows4.get("RRCrouchMode"),
                  re.findall(r"CrouchToggle=\d+", inis)))
            ok4 = t4 == "Toggle" and armed == 0 and rows4.get("RRCrouchMode") == 1 and "CrouchToggle=1" in inis
            # Load default "WSAD": the mod's rows get the mod's defaults too (Grade strength back to F8); Cancel keeps K
            g.menu_click(*LOAD_WSAD); g.advance(0.5)
            t5 = page_rows(page, len(rows))[i][2]
            g.menu_click(*G.CANCEL); g.advance(1.0)
            _, rows5 = nk()
            print("Load default WSAD: Grade strength row %r; after Cancel the plugin keeps %r" % (t5, rows5.get("RRGradeStrength")))
            res["load default -> mod defaults, Cancel keeps"] = t5 == "F8" and rows5.get("RRGradeStrength") == 0x4b
        res["crouch hold / toggle row"] = ok4
        res["alive"] = g.alive()
    except Exception as e:
        print("error:", e); res["ran"] = False
    finally:
        g.close()
    try:
        # 5. next start: Hitman.cfg's binding wins over c47menu.ini (an ini without the key = the default F8)
        if res.get("saved (ini + Hitman.cfg)"):
            open(ini, "w").write("[Menu]\nNativeKeys=1\n")
            g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
            try:
                g.advance(2.0)
                buf = g.remote.alloc(b"\0" * 4096)
                g.plugin_call(asi, "c47menu_native_keys", (buf, 4096))
                rows5 = dict(l.split("=", 1) for l in g.p.read(buf, 4096).split(b"\0")[0].decode().split("\n") if "=" in l)
                print("next start, ini without GradeStrengthKey: plugin %r (Hitman.cfg K = 75)" % rows5.get("RRGradeStrength"))
                res["next start follows Hitman.cfg"] = rows5.get("RRGradeStrength") == "75"
            finally:
                g.close()
    finally:
        shutil.copy2(cfg_bak, cfg)
    for k, v in res.items(): print("%-42s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
