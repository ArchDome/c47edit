"""Automated headless test: load a save from the MAIN MENU (Q52, owner 12-22: "start working on being able to load
saves from the main menu too"; tasks/notes/saves-menu.md).

Game 1 (real route to C1_2, Easy, past the limo window): 47 moved 3 m, health 70, an Uzi given, F5. The
game is closed. Game 2 boots to the main menu:
  - the main menu shows our "Load game" button (c47menu_sm_state: a ZBUTTON with our command id in the StateIntro
    window, shown, inside the page, overlapping no stock button);
  - a mouse click on it opens the save list
    (c47menu_sv_state bit 0, all-missions mode bit 27, >= 1 row);
  - Enter, Enter, Enter (the browser: the mission, its playthrough, the newest save) loads it: the mod walks the game's menus into C1_2 (Start game -> the
    profile -> the level list row -> Ok), then applies the save.
Checks after the load: 47 within 50 cm of the saved spot, health 70, the Uzi in his inventory; the main menu's
stock buttons were left alone (4, ids 1 2 3 6); levels.ini names the save's mission.
Variants (review 12-23):
  - test_saves_main_menu_load_c5.py: C5_2 (the level list's last row, below the test profile's greyed C5_1; no Uzi
    there): the route's row choice (checkpoint.rs menu_screen) for a mission other than C1_2;
  - test_saves_main_menu_load_guard.py: the route goes wrong on purpose (c47menu_sv_skip 2048: it clicks the row
    below the save's, C1_3). The replay must not run there (checkpoint.rs: the mission reached is not the one the
    route went for -> CK_END_LEVEL, c47menu_sv_err 0x90a); levels.ini keeps its (right) name for the save; the
    plugin's difficulty is back to what it was before the load (the save's is Easy, the ini's Normal).
Muted, hidden desktop, no real mouse. RUN_ALONE (menus, saves folder). Exit 0 = PASS.
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "MainMenuLoad", "0")]   # saves_menu.rs sm_init: no button -> red
ASI = tc.ASI
BOTTLE = "SubUzi"                                # an item C1_2 has (test_checkpoint gives it there)
PREF = 0x0fcc0000
VT_BUTTON = 0x0feb8be8
SM_ID = 0x4c47                                 # saves_menu.rs: our button's command id

def to_main_menu(g):
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s)

def intro_buttons(g, win):
    """[(id, x, y, hx, hy, shown)] of the ZBUTTONs in window `win`."""
    p = g.p; dlc = p.modules()["hitmandlc.dlc"]
    sm = g._sysmem(); tab = p.u32(sm + 0xd)
    ptrs = [v for v in struct.unpack("<%dI" % 0x40000, p.read(tab, 0x40000 * 4)) if v and v != 0xffffffff]
    out = []
    for o in ptrs:
        try:
            if p.u32(o) != dlc + VT_BUTTON - PREF or p.u32(o + 0x44) != win: continue
            x, y = struct.unpack("<2f", p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
            out.append((p.u32(o + 0xb4), x, y, hx, hy, bool(p.u32(o + 0x3c) & 0x100000)))
        except Exception: continue
    return out

def main(level="C1_2", guard=False):
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    checks = {}
    saved = None
    c12 = level == "C1_2"
    laptop = al.has_laptop(level)
    # ---- game 1: make a save in `level`
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    try:
        if c12: tc.to_mission(g)
        else: al.to_level(g, al.ROW[level], laptop)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 3.0)
        if c12: tc.wait_limo(g)
        # his body's place (TLO 0x190), not +0x8e8: C4_1's +0x8e8 is 0 0 0 until he takes a step (12-26); the move
        # takes feet, 100 cm under the body's point
        h = g.hero(); p0 = np.array(al.wpos(g, h)) - np.array([0.0, 100.0, 0.0])
        # C1_2: 3 m (past the limo window); elsewhere 60 cm (no drop near any start)
        tc.move(g, h, p0 + (np.array([300.0, 10.0, 150.0]) if c12 else np.array([60.0, 10.0, 0.0])))
        g.p.write(h + 0x3024, struct.pack("<i", 70))
        if c12: tc.give(g, BOTTLE)
        tc.run(g, 1.5)
        n0 = call("c47menu_sv_dbg") & 0xff
        g.press("f5")
        for _ in range(20):
            tc.run(g, 0.25)
            if (call("c47menu_sv_dbg") & 0xff) > n0: break
        saved = np.array(al.wpos(g, g.hero()))
        checks["game 1: F5 saved"] = (call("c47menu_sv_dbg") & 0xff) == n0 + 1
        print("game 1: saved at %s, health 70, bottle given; files %s" % (saved.round(),
              [os.path.basename(f) for f in glob.glob(os.path.join(ts.SAVES, "**", "*.*"), recursive=True)]))
    except (OSError, RuntimeError, TimeoutError):
        import traceback; traceback.print_exc(); checks["game 1 ran"] = False
    finally:
        try: g.close()
        except Exception: pass
    # ---- game 2: main menu -> Load game -> the save
    if all(checks.values()):
        g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
        call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
        try:
            g.capture_log()
            to_main_menu(g)
            buf = g.remote.alloc(b"\0" * 16)
            dbg = call("c47menu_sm_state", buf)
            btn, opens, hooked, win0 = struct.unpack("<4I", g.p.read(buf, 16)); our_id = SM_ID
            print("main menu: sm dbg %#x button %#x hook %d" % (dbg, btn, hooked))
            box = None
            if btn:
                win = g.p.u32(btn + 0x44)
                bs = intro_buttons(g, win)
                for b in sorted(bs): print("  button id %d at (%.0f, %.0f) size (%.0f, %.0f) shown %s" % (b[0], b[1], b[2], 2 * b[3], 2 * b[4], b[5]))
                ours = [b for b in bs if b[0] == our_id]
                stock = [b for b in bs if b[0] != our_id]
                if ours:
                    _, x, y, hx, hy, sh = ours[0]; box = (x, y, x + 2 * hx, y + 2 * hy)
                    over = [s for s in stock if s[1] < box[2] and box[0] < s[1] + 2 * s[3] and s[2] < box[3] and box[1] < s[2] + 2 * s[4]]
                    checks["Load game button shown, inside the page, no overlap"] = (sh and 0 <= box[0] and box[2] <= 640
                                                                                   and 0 <= box[1] and box[3] <= 480 and not over)
                checks["stock buttons left alone"] = sorted(b[0] for b in stock) == [1, 2, 3, 6]
            else:
                checks["Load game button shown, inside the page, no overlap"] = False
            g.shot(os.path.join(TOOLS, "test-results", "saves_main_menu_load_menu.png"))
            if box:
                cx, cy = g.menu_px((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
                g.menu_click(cx, cy); g.advance(1.0)
            st = call("c47menu_sv_state")
            dbg = call("c47menu_sm_state", buf)
            print("after the click: sm dbg %#x, save screen state %#x (up %d, all missions %d, rows %d)"
                  % (dbg, st, st & 1, (st >> 27) & 1, (st >> 16) & 0xff))
            g.shot(os.path.join(TOOLS, "test-results", "saves_main_menu_load_list.png"))
            checks["the list opens (all missions, >= 1 row)"] = st & 1 == 1 and (st >> 27) & 1 == 1 and (st >> 16) & 0xff >= 1
            if not checks["the list opens (all missions, >= 1 row)"]:      # nothing to load from: fail fast, no crash
                checks["loaded: 47's spot, health 70, the Uzi"] = False
                raise StopIteration
            # the save browser (12-23): Enter opens the mission, Enter its playthrough, Enter loads the save
            for _ in range(2): g.press("enter"); tc.run(g, 0.5)
            if guard: call("c47menu_sv_skip", 2048)              # the route clicks the row below the save's
            g.take_log(); g.press("enter"); tc.run(g, 0.5)
            if guard:
                wrong = al.LEVELS[al.LEVELS.index(level) + 1]
                al.wait_load(g, call, 0, wrong, al.has_laptop(wrong), [0])   # no load done: returns after 240 s at most
                err = 0
                for _ in range(60):
                    try: err = call("c47menu_sv_err")
                    except TimeoutError: err = 0
                    if err == 0x90a: break
                    tc.run(g, 1.0)
                txt = "".join(open(f, errors="replace").read() for f in glob.glob(os.path.join(ts.SAVES, "**", "levels.ini"), recursive=True))
                print("guard: sv_err %#x (0x90a = CK_END_LEVEL), ck prints %#x; levels.ini now %r" % (err, call("c47menu_ck_prints"), txt.strip()))
                checks["guard: no replay in the wrong mission (sv_err 0x90a)"] = err == 0x90a
                checks["guard: levels.ini keeps the save's name"] = ("=" + level) in txt
                d_now = call("c47menu_sv_set_difficulty", 1)        # (swap: returns the plugin's difficulty, sets the ini's 1)
                print("guard: the plugin's difficulty after the refusal %d (before the load 1, the save's 0)" % d_now)
                checks["guard: the difficulty as before the load"] = d_now == 1
                checks["game alive at the end"] = g.alive()
                raise StopIteration
            ok = al.wait_load(g, call, 0, level, laptop, [0])
            tc.run(g, 1.0); g._hero = 0
            p = np.array(al.wpos(g, g.hero())); hv = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
            bt = any("uzi" in nm.lower() for _, nm, _ in tc.inventory(g))
            d = float(np.linalg.norm(p - saved))
            print("after the load: done %s, 47 %.0f cm from the saved spot, health %d, bottle %s; menu route %#x; sv_err %#x, ck_end %d, ck prints %#x"
                  % (ok, d, hv, bt, call("c47menu_ck_menu_route"), call("c47menu_sv_err"), call("c47menu_ck_end"), call("c47menu_ck_prints")))
            g.shot(os.path.join(TOOLS, "test-results", "saves_main_menu_load_after.png"))
            checks["loaded: 47's spot, health 70, the Uzi"] = ok and d < 50 and hv == 70 and (bt or not c12)
            txt = "".join(open(f, errors="replace").read() for f in glob.glob(os.path.join(ts.SAVES, "**", "levels.ini"), recursive=True))
            print("levels.ini after the list: %r" % txt.strip())
            checks["levels.ini names the save's mission again"] = ("=" + level) in txt
            checks["game alive at the end"] = g.alive()
        except StopIteration: pass
        except (OSError, RuntimeError, TimeoutError):
            import traceback; traceback.print_exc(); checks["game 2 ran"] = False
        finally:
            try: g.close()
            except Exception: pass
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-52s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    return ok

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
