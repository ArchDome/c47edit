"""Automated headless test: keys cleared on the mod's own panels stay cleared, the "All mod keys" page survives its
longest row list, and a rebind on the game's key list reaches the readers of Hitman.cfg without a restart
(tasks/notes/menus-fix.md; bughunt-menus.md 1, 3, 4, 6).

A private c47menu.ini with every optional key row on (Lean, coin, PlaytestDebug: 33 rows on the All mod keys page)
and DragKey=B; the test install's Hitman.cfg gets RRDragBody = B, EmptyHands = Q, TurnLeft = Left (put back after).
1. Options > Mouse & Keyboard > More settings > All mod keys opens with all its rows (>= 33; the old fixed 32-row
   array panicked there = the game hung).
2. On that page: click "Drag body", Backspace (= none) -> the plugin's DragKey is 0 (c47menu.ini DragKey=0) and
   Hitman.cfg's RRDragBody mapping says none (SCode 511; it used to keep B).
3. Back on the game's own key list (the same Mouse & Keyboard screen): Ok at once. Drag body is still none (the
   page's copy of the mappings, made when the screen opened, still had B: Ok's nk_apply handed it back).
   Then again: the mod's arrows walk the list, Enter = the stock capture: Holster (EmptyHands) -> K, Turn left -> J,
   Save screen (RRSaveScreen) -> L; Ok. Drag body still none, the All mod keys page names K for Holster and Mouse 4
   posts J's scan code (Hitman.cfg is read again after Ok, not only at start), c47menu.ini [Saves] SaveMenuKey=76
   (the section saves.rs reads; it was written to [Menu]).
4. A new start with that ini and Hitman.cfg: Drag body still none.
`--stock` = the main checkout's c47menu.asi.   exit 0 = pass
"""
import contextlib, os, re, sys, shutil, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "NativeKeys", "0")]   # lib.rs nk_init: no Hitman.cfg sync at all
# "" = the built c47menu.asi; a name = tools/test-results/menus_fix/<name>/c47menu.asi (a build with one fix reverted:
# nofix2 rows array, nofix3 clear, nofix4 Hitman.cfg re-read, nofix5 [Saves]; mutate.py --sabotage "const:MENU_ASI:'nofix3'")
MENU_ASI = ""
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "native_keys_clear_plugin")
KEYS_SCREEN = (207, 250)
MORE = (547, 96 + 26 + 19 * 11 + 9)                      # the Item keys panel's last row: "More settings >"
PREF = 0x0fcc0000
VT_PAGE = 0x0feb5aac                                     # HitmanDlc StateConfigControls (native_keys.rs)
SC = {"b": 48, "q": 16, "k": 37, "j": 36, "l": 38}

def all_keys_xy():
    src = open(os.path.join(os.path.dirname(TOOLS), "plugins", "c47menu", "src", "options.rs"), encoding="utf-8").read()
    block = src[src.index("const PAGE_MOD"):]; block = block[:block.index("];")]
    col1 = len([c for c in re.findall(r"col: (\d)", block) if c == "1"])
    return (450, 90 + 16 * (col1 + 1) + 8)               # under "Controller buttons >" (test_keys_page ALL_KEYS)

def ini_sections(path):
    secs, cur = {}, None
    for l in open(path, encoding="latin-1"):
        l = l.strip()
        if l.startswith("[") and l.endswith("]"): cur = secs.setdefault(l[1:-1], {})
        elif "=" in l and cur is not None: k, v = l.split("=", 1); cur[k] = v
    return secs

def cfg_codes(path, action):
    t = open(path, encoding="latin-1").read()
    m = re.findall(r'<Mapping Action="%s">\s*<Key SCode="(\d+)"' % action, t)
    return [int(x) for x in m]

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    src_asi = (os.path.join(r"J:\GameDev\C47", "mod", "assets", "plugins", "c47menu.asi") if stock else
               os.path.join(OUT, "menus_fix", MENU_ASI, "c47menu.asi") if MENU_ASI else os.path.join(G.PLUGINS, "c47menu.asi"))
    print("c47menu.asi:", src_asi)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(src_asi, asi)
    ini = os.path.join(PLUG, "c47menu.ini")
    open(ini, "w").write("[Menu]\nNativeKeys=1\nLean=1\nPlaytestDebug=1\nDragKey=66\n[Coin]\nEnabled=1\nKey=85\n")
    cfg = os.path.join(headless.GAME, "Hitman.cfg")
    for k in ("k", "j", "l"): headless.Game.KEYS.setdefault(k, (ord(k.upper()), SC[k]))
    res = {}
    keys = contextlib.ExitStack()
    keys.enter_context(headless.cfg_keys({"RRDragBody": 0x42, "EmptyHands": 0x51, "TurnLeft": 0x25}))
    try:
        g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[asi])
        try:
            p = g.p
            dlc = p.modules()["hitmandlc.dlc"]
            buf = g.remote.alloc(b"\0" * 4096)
            def opt(): return g.plugin_call(asi, "c47menu_options")
            def page(): return g.plugin_call(asi, "c47menu_page") & 0xf
            def nk():
                n = g.plugin_call(asi, "c47menu_native_keys", (buf, 4096))
                if n & 0xffff == 0: return n, {}                 # not installed ([Menu] NativeKeys=0): buf is untouched
                rows = dict(l.split("=", 1) for l in p.read(buf, 4096).split(b"\0")[0].decode().split("\n") if "=" in l)
                return n, {k: int(v) for k, v in rows.items()}
            def keys_page():
                n = g.plugin_call(asi, "c47menu_keys_page", (buf, 4096))
                t = p.read(buf, 4096).split(b"\0")[0].decode("latin-1")
                return n, [tuple(l.split("=", 1)) for l in t.split("\n") if "=" in l]
            def op_rows():
                n = g.plugin_call(asi, "c47menu_op_rows", (buf, 100, 0))
                v = struct.unpack("<%df" % (5 * min(n, 100)), p.read(buf, 20 * min(n, 100)))
                return [(int(v[5 * i]), v[5 * i + 1], v[5 * i + 2], v[5 * i + 3], v[5 * i + 4]) for i in range(min(n, 100))]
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
            def row_names(pg, n):
                arr = p.u32(pg + 0x48)
                return [p.read(p.u32(arr + 16 * i), 40).split(b"\0")[0].decode("latin-1") for i in range(n)]
            def key_text(pg, i):
                t = p.u32(p.u32(pg + 0x48) + 16 * i + 4)
                return p.read(p.u32(t + 0x10b), 40).split(b"\0")[0].decode("latin-1") if t else ""
            def nav(): return g.plugin_call(asi, "c47menu_nk_nav", (buf,)) & 0xffff
            def walk_to(j, total):
                g.press("arrowdown"); g.advance(0.3)
                for _ in range(total + 12):
                    t = nav()
                    if t == j: return True
                    g.press("arrowdown" if t >= 0x1000 or t < j else "arrowup"); g.advance(0.15)
                return nav() == j
            def open_keys_screen():
                for _ in range(3):
                    g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*KEYS_SCREEN); g.advance(1.5)
                    if G.wait_opt(opt, 3): return True
                    g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
                return False

            G.boot(g)
            res["keys screen"] = open_keys_screen()
            _, nk0 = nk()
            print("plugin keys at start: DragKey %r, RRSaveScreen %r" % (nk0.get("RRDragBody"), nk0.get("RRSaveScreen")))
            # 1. All mod keys with every optional row
            g.menu_click(*MORE); g.advance(1.0)
            g.menu_click(*all_keys_xy()); g.advance(1.0)
            n, rows = keys_page()
            ids = [r for r in op_rows() if 200 <= r[0] < 1000]
            alive = g.alive()
            print("All mod keys: page %d, %d rows (%d row rects), game alive %s" % (page() if alive else -1, n, len(ids), alive))
            res["All mod keys page with 33+ rows (no hang)"] = alive and page() == 4 and n >= 33 and len(ids) == n
            if not alive: raise RuntimeError("the game died / hung on the All mod keys page")
            # 2. clear Drag body there
            names = [r[0] for r in rows]
            i = names.index("Drag body")
            _, x0, y0, x1, y1 = [r for r in ids if r[0] == 200 + i][0]
            g.menu_click((x0 + x1) / 2, (y0 + y1) / 2); g.advance(0.5)
            armed = (opt() >> 12) & 0xf
            g.press("backspace"); g.advance(0.5)
            _, rows2 = keys_page(); _, nk2 = nk()
            dk = ini_sections(ini).get("Menu", {}).get("DragKey")
            cf2 = cfg_codes(cfg, "RRDragBody")
            print("cleared Drag body: capture armed %d, page row %r, plugin %r, ini DragKey=%s, Hitman.cfg RRDragBody %s" % (
                armed, dict(rows2).get("Drag body"), nk2.get("RRDragBody"), dk, cf2))
            res["cleared on the panel (plugin + ini)"] = armed != 0 and "Drag body" not in dict(rows2) and nk2.get("RRDragBody") == 0 and dk == "0"
            res["Hitman.cfg says none (511)"] = cf2 == [511]
            # 3. back to the game's key list: Ok at once
            g.press("esc"); g.advance(0.8); g.press("esc"); g.advance(0.8)
            print("after Esc x2: page %d, screen %d" % (page(), opt() & 0xf))
            g.menu_click(*G.OK); g.advance(1.5)
            _, nk3a = nk()
            dk3a = ini_sections(ini).get("Menu", {}).get("DragKey"); cf3a = cfg_codes(cfg, "RRDragBody")
            print("Ok on the key list: Drag body plugin %r, ini DragKey=%s, Hitman.cfg RRDragBody %s (applies %d)" % (
                nk3a.get("RRDragBody"), dk3a, cf3a, g.plugin_call(asi, "c47menu_native_keys", (0, 0)) >> 16))
            res["Ok right after the clear keeps it"] = nk3a.get("RRDragBody") == 0 and dk3a == "0" and all(c == 511 for c in cf3a)
            # ... and the stock way: three rebinds on the list, Ok
            if not open_keys_screen(): raise RuntimeError("keys screen did not open again")
            pg = find_page()
            if not pg: raise RuntimeError("no stock key page")
            total = g.plugin_call(asi, "c47menu_native_keys", (0, 0)) & 0xffff
            sn = row_names(pg, total)
            done = {}
            for action, key in (("EmptyHands", "k"), ("TurnLeft", "j"), ("RRSaveScreen", "l")):
                j = sn.index(action)
                ok = walk_to(j, total)
                g.press("enter"); g.advance(0.5)
                armed = p.read(pg + 0x47, 1)[0]
                g.press(key); g.advance(0.5)
                done[action] = (ok, armed, key_text(pg, j))
            print("stock rebinds (walked there, capture armed, row text):", done)
            res["stock rebinds made"] = all(v[0] and v[1] == 1 and v[2] == key.upper()
                                            for (a, v), key in zip(done.items(), ("k", "j", "l")))
            g.menu_click(*G.OK); g.advance(1.5)
            _, nk3 = nk(); _, rows3 = keys_page()
            secs = ini_sections(ini)
            mt = g.plugin_call(asi, "c47menu_mouse_turn")
            cf3 = cfg_codes(cfg, "RRDragBody")
            print("after Ok: Drag body plugin %r (ini %s, Hitman.cfg %s); Holster on the page %r; Mouse 4 posts scan %d;"
                  " [Saves] SaveMenuKey=%s, [Menu] SaveMenuKey=%s" % (
                  nk3.get("RRDragBody"), secs.get("Menu", {}).get("DragKey"), cf3, dict(rows3).get("Holster"),
                  (mt >> 20) & 0x7ff, secs.get("Saves", {}).get("SaveMenuKey"), secs.get("Menu", {}).get("SaveMenuKey")))
            res["Ok keeps Drag body cleared"] = nk3.get("RRDragBody") == 0 and secs.get("Menu", {}).get("DragKey") == "0" \
                and all(c == 511 for c in cf3)
            res["Hitman.cfg re-read after Ok (Holster K, Mouse 4 = J)"] = dict(rows3).get("Holster") == "K" and (mt >> 20) & 0x7ff == SC["j"]
            res["Save screen key saved to [Saves]"] = secs.get("Saves", {}).get("SaveMenuKey") == "76"
            res["alive"] = g.alive()
        finally:
            g.close()
        # 4. a new start with what the session left
        if res.get("cleared on the panel (plugin + ini)"):
            g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
            try:
                g.advance(2.0)
                buf = g.remote.alloc(b"\0" * 4096)
                n5 = g.plugin_call(asi, "c47menu_native_keys", (buf, 4096))
                rows5 = {} if n5 & 0xffff == 0 else dict(l.split("=", 1) for l in g.p.read(buf, 4096).split(b"\0")[0].decode().split("\n") if "=" in l)
                g.plugin_call(asi, "c47menu_keys_page", (buf, 4096))
                kp5 = dict(l.split("=", 1) for l in g.p.read(buf, 4096).split(b"\0")[0].decode("latin-1").split("\n") if "=" in l)
                print("next start: plugin RRDragBody %r, All mod keys Drag body %r, Hitman.cfg RRDragBody %s" % (
                    rows5.get("RRDragBody"), kp5.get("Drag body"), cfg_codes(cfg, "RRDragBody")))
                res["next start: Drag body still none"] = rows5.get("RRDragBody", "0") == "0" and "Drag body" not in kp5
            finally:
                g.close()
    except Exception as e:
        print("error:", e); res["ran"] = False
    finally:
        keys.close()
    for k, v in res.items(): print("%-52s %s" % (k, "ok" if v else "FAIL"))
    ok = len(res) >= 10 and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
