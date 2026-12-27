"""Automated headless test: the pause menu shows the mission's difficulty and a click changes it (owner, playtest 015;
c47menu pause_diff.rs, native ZBUTTON "RRDifficulty" in the Options hub's StateMainMenu; respawn.rs rp_set_difficulty).

1. Main menu -> Options: the hub there has NO difficulty row (not a mission).
2. C1_2 started the real way, Esc -> the Options hub: one ZBUTTON (vtable 0xfeb8be8) "RRDifficulty", a child of
   StateMainMenu, shown, at y 285 in the stock column, label "Difficulty: <the mission's difficulty>", no overlap with
   the stock buttons; the label is drawn (text pixels in its box).
3. Click it (the harness' menu pointer, the game's own hit test): the difficulty steps to the next one (saves.rs'
   value), the label says so, and the private profile (Hitman.sav copy) holds the new difficulty; two more clicks
   go round to where it started.
A "Save / Load" row (pause_diff.rs SAVE_ID, saves on) sits at y 365 under "Exit to main menu" without overlap; a click
opens the save screen (c47menu_sv_state bit 0). Screenshots: tools/test-results/pause_difficulty_{menu_hub,hub,clicked}.png,
pause_saves_clicked.png.   `--stock` = no plugin (expected FAIL).
"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "PauseDifficulty", "0"), ("ini", "c47menu", "Menu", "PauseSaves", "0")]    # pause_diff.rs pd_init: no row / no Save row
OUT = os.path.join(TOOLS, "test-results")
PREF = 0x0fcc0000
NAMES = ["Easy", "Normal", "Professional"]

def main():
    stock = "--stock" in sys.argv
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[] if stock else [ASI])
    ok = False
    res = {}
    try:
        p = g.p
        def objs():
            return [v for v in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
                    if v and v != 0xffffffff]
        def name(o):
            try: return p.read(p.u32(o + 0x34), 24).split(b"\0")[0]
            except OSError: return b""
        def ours():
            if stock: return 0, [0, 0, 0]
            buf = g.remote.alloc(b"\0" * 12)
            b = g.plugin_call(ASI, "c47menu_pause_diff", (buf,))
            return b, list(struct.unpack("<3I", p.read(buf, 12)))
        def profile_difficulty():
            """(read back through the game's own profile loader, a hash of the encrypted file)"""
            raw = open(os.path.join(headless.GAME, g.profile), "rb").read()
            return g.plugin_call(ASI, "c47menu_profile_difficulty"), hash(raw) & 0xffff
        # 1. the main menu's Options hub
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        for k in ("arrowright", "arrowright", "arrowright", "enter"): g.press(k); g.advance(0.4)
        g.advance(2); g.shot(os.path.join(OUT, "pause_difficulty_menu_hub.png"))
        b0, st0 = ours()
        res["main menu hub: no row"] = b0 == 0
        print("main menu hub: our button %#x %s" % (b0, st0))
        g.press("esc"); g.advance(3)
        # 2. a mission's hub
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(10)
        g.press("esc"); g.advance(2.0)
        img = g.shot(os.path.join(OUT, "pause_difficulty_hub.png"))
        b, st = ours()
        if stock or not b:
            print("no difficulty button in the mission hub: dbg %#x nb %#x" % (st[2], st[1])); raise SystemExit
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda v: v - dlc + PREF
        lab = st[1]; d0 = st[2] & 0xff
        txt = lambda: p.read(p.u32(lab + 0x10b), 48).split(b"\0")[0].decode("latin-1")
        par = p.u32(b + 0x44)
        x, y = struct.unpack("<2f", p.read(b + 8, 8)); hx, hy = struct.unpack("<2f", p.read(b + 0x20, 8))
        print("button %#x vt %#x name %r id %#x flags %#x parent %r box (%.0f,%.0f)-(%.0f,%.0f) label %r difficulty %d"
              % (b, R(p.u32(b)), name(b), p.u32(b + 0xb4), p.u32(b + 0x3c), name(par), x, y, x + 2 * hx, y + 2 * hy,
                 txt(), d0))
        over = []
        for o in objs():
            try:
                if o == b or p.u32(o) != p.u32(b) or p.u32(o + 0x44) != par: continue
                bx, by = struct.unpack("<2f", p.read(o + 8, 8)); bhx, bhy = struct.unpack("<2f", p.read(o + 0x20, 8))
            except OSError: continue
            if bx < x + 2 * hx and x < bx + 2 * bhx and by < y + 2 * hy and y < by + 2 * bhy: over.append(p.u32(o + 0xb4))
        x0, y0 = g.menu_px(x, y, img.size); x1, y1 = g.menu_px(x + 2 * hx, y + 2 * hy, img.size)
        # (2026-12-11 one alone run on main: row made + shown, but no label pixels in the 2 s shot; passes on re-runs: shoot
        # again up to 3 times 1 s apart - a row that is never drawn still fails)
        for shots in range(1, 5):
            a = np.asarray(img.convert("L"), dtype=int)
            c = a[y0:y1, x0:x1]; lit = int(((c > 110) & (c < 235)).sum())
            if lit > 60 or shots == 4: break
            g.advance(1.0); img = g.shot(os.path.join(OUT, "pause_difficulty_hub.png"))
        print("overlapping stock buttons: %s; label pixels in its box: %d (shot %d)" % (over, lit, shots))
        res["row made"] = (st[0] & 0xff) == 1 and R(p.u32(b)) == 0x0feb8be8 and name(b) == b"RRDifficulty"
        res["in StateMainMenu, shown"] = name(par) == b"StateMainMenu" and bool(p.u32(b + 0x3c) & 0x100000)
        res["at y 285, no overlap"] = abs(y - 285) < 1 and not over
        res["label = difficulty"] = txt() == "Difficulty: " + NAMES[d0]
        res["label drawn"] = lit > 60
        # 3. clicks
        before = profile_difficulty()
        print("profile before: %r" % (before,))
        seen = []
        for i in range(3):
            g.menu_click(x + hx, y + hy); g.advance(1.0)
            _, st = ours(); seen.append((st[2] & 0xff, txt(), st[0] >> 8 & 0xff, st[0] >> 16 & 0xff, profile_difficulty()))
            print("click %d: difficulty %d label %r clicks %d profile writes %d profile (read back, file hash) %r" % ((i + 1,) + seen[-1]))
            if i == 0: g.shot(os.path.join(OUT, "pause_difficulty_clicked.png"))
        d1 = (d0 + 1) % 3
        res["click: next difficulty"] = seen[0][0] == d1 and seen[0][1] == "Difficulty: " + NAMES[d1]
        res["click: profile written"] = (seen[0][3] == 1 and seen[0][4][0] == d1 and seen[0][4][1] != before[1]
                                         and seen[2][4][0] == d0)
        res["3 clicks: back"] = seen[2][0] == d0 and seen[2][2] == 3
        # 4. the "Save / Load" row (id 0x5253) below "Exit to main menu": a click opens the save screen (as F6 there)
        sv = [o for o in objs() if p.u32(o) == p.u32(b) and p.u32(o + 0x44) == par and p.u32(o + 0xb4) == 0x5253]
        if sv:
            s_ = sv[0]; sx, sy = struct.unpack("<2f", p.read(s_ + 8, 8)); shx, shy = struct.unpack("<2f", p.read(s_ + 0x20, 8))
            sover = []
            for o in objs():
                try:
                    if o == s_ or p.u32(o) != p.u32(b) or p.u32(o + 0x44) != par: continue
                    bx, by = struct.unpack("<2f", p.read(o + 8, 8)); bhx, bhy = struct.unpack("<2f", p.read(o + 0x20, 8))
                except OSError: continue
                if bx < sx + 2 * shx and sx < bx + 2 * bhx and by < sy + 2 * shy and sy < by + 2 * bhy: sover.append(p.u32(o + 0xb4))
            if seen[2][0] == 2: g.menu_click(x + hx, y + hy); g.advance(1.0)   # Professional has no saves: Easy first
            st0 = g.plugin_call(ASI, "c47menu_sv_state")
            g.menu_click(sx + shx, sy + shy); g.advance(1.5)
            st1 = g.plugin_call(ASI, "c47menu_sv_state")
            g.shot(os.path.join(OUT, "pause_saves_clicked.png"))
            print("save row %#x name %r at y %.0f, overlaps %s; save screen up before %d after %d" % (
                s_, name(s_), sy, sover, st0 & 1, st1 & 1))
            res["save row: y 365, no overlap"] = abs(sy - 365) < 1 and not sover and name(s_) == b"RRSaves"
            res["save row: click opens saves"] = st0 & 1 == 0 and st1 & 1 == 1
            g.press("esc"); g.advance(1.0)
        else:
            res["save row made"] = False
        ok = g.alive() and all(res.values())
    except SystemExit:
        ok = False
    finally:
        g.close()
    for k, v in res.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
