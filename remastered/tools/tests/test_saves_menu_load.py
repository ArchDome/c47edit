"""Headless test: a save picked in the save screen OVER the pause menu loads (saves.rs SV_MENU_OFF; tasks/notes/menu-load-lock.md).

Playtest 045: Esc, "Save / Load", a save, Enter -> "Loading", then 8 s in which nothing answered, then "That save could not be
loaded", every time. The load waits until the menu has closed, and the input lock, on from that moment, swallowed the Esc that
would close it. Now the plugin closes the menu itself. C1_2, real route, Easy, the input lock as shipped; after F5:
  row    Esc, a click on the menu's Save / Load row, the save, Enter, no key after that
  f6     the same with F6 over the menu
  page   F6 over a page of the menu (one Esc more to close)
  key    as row, and the player presses Esc himself 0.3 s after the Enter
Each: 47 is back at the save, no menu is up 4 s later, no "could not be loaded".
C47_OLD_ASI=<c47menu.asi from before>: expected FAIL in all four.
Muted, hidden desktop. RUN_ALONE (saves folder, real route).   exit 0 = pass
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
SAVES = os.path.join(headless.GAME, "C47Saves")
SRC = os.environ.get("C47_OLD_ASI") or tc.ASI
WM_SV = 0x8000 + 0x0c49
AUTO = 3                                               # sv_message: the autosave
FAILED, BUSY = 9, 29                                   # MSG_*
SAVE_ROW = 0x5253                                      # pause_diff.rs SAVE_ID
headless.Game.KEYS.setdefault("f6", (0x75, 0x40)); headless.Game.KEYS.setdefault("f11", (0x7a, 0x57))
WAYS = ("row", "f6", "page", "key")
checks = {}

def check(k, ok, note=""):
    checks[k] = bool(ok); print("  %-4s %-66s %s" % ("ok" if ok else "FAIL", k, note), flush=True)

class M:
    """C1_2 up, 47 beside the car."""
    def __init__(self, part, ini=""):
        shutil.rmtree(SAVES, ignore_errors=True)
        d = os.path.join(TOOLS, "test-results", "load_waits_" + part); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        self.asi = os.path.join(d, "c47menu.asi"); shutil.copy2(SRC, self.asi)
        with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Saves]\n" + ini)
        self.g = g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[self.asi])
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        self.call("c47menu_sv_set_difficulty", 0)
        tc.move(g, g.hero(), np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
    def call(self, n, *a):
        for _ in range(5):
            try: return self.g.plugin_call(self.asi, n, a)
            except TimeoutError: self.g.step(3)
        return self.g.plugin_call(self.asi, n, a)
    def screen(self): return self.call("c47menu_sv_state") & 1
    def menu(self): return self.call("c47menu_sv_state") >> 1 & 1
    def msg(self): return self.call("c47menu_sv_msg") & 0xff
    def loads(self): return self.call("c47menu_sv_dbg") >> 8 & 0xff
    def post(self, k): headless.u32.PostMessageW(self.g.hwnd, WM_SV, k, 0)
    def f9_esc(self):
        """F9 and Esc right behind it (the game polls Esc: it has to stay down for some frames)."""
        self.g.key_down("f9"); self.g.press("esc"); self.g.key_up("f9");
    def tap(self, *keys):
        """All of them in one message pump."""
        for k in keys: self.g.key_down(k); self.g.key_up(k)
    def until(self, f, secs):
        t0 = time.time()
        while time.time() - t0 < secs:
            if f(): return True
            tc.run(self.g, 0.1)
        return bool(f())
    def files(self): return sorted(glob.glob(os.path.join(SAVES, "**", "m*.sav"), recursive=True))
    def laptop(self):
        buf = self.g.remote.alloc(bytes(1024)); self.call("c47menu_shown_buttons", buf, 1024)
        return b"ButtonPower" in self.g.p.read(buf, 1024).split(b"\0")[0]
    def leave_laptop(self):
        """The briefing: Esc until its power button has really gone."""
        self.until(self.laptop, 40); tc.run(self.g, 3.0)
        for _ in range(6):
            if not self.laptop(): break
            self.g.press("esc"); self.until(lambda: not self.laptop(), 6)
        tc.run(self.g, 2.0)
    def close_all(self):
        for _ in range(5):
            if self.call("c47menu_sv_state") & 3 == 0: return
            self.g.press("esc"); tc.run(self.g, 1.5)

    def row(self):
        """Click the pause menu's Save / Load row."""
        g = self.g; p = g.p
        for o in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4)):
            if not o or o == 0xffffffff: continue
            try:
                if p.u32(o + 0xb4) != SAVE_ROW or p.read(p.u32(o + 0x34), 8) != b"RRSaves\0": continue
                x, y = struct.unpack("<2f", p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
            except OSError: continue
            g.menu_click(x + hx, y + hy); return True
        return False

def main():
    ways = [a for a in sys.argv[1:] if a in WAYS] or list(WAYS)
    m = M("over_menu"); g = m.g
    try:
        g.press("f5"); tc.run(g, 1.5); at = np.array(g.hero_pos()); check("the quicksave is there", len(m.files()) == 1)
        def off():
            try: g._hero = 0; return float(np.linalg.norm(np.array(g.hero_pos()) - at))
            except RuntimeError: return 9999.0
        for w in ways:
            m.close_all(); g._hero = 0; tc.move(g, g.hero(), at + np.array([-600.0, 10.0, 0.0])); tc.run(g, 1.0)
            n = m.loads(); g.press("esc"); m.until(m.menu, 4); tc.run(g, 1.0)
            if w == "page": g.press("arrowdown"); g.advance(0.4); g.press("enter"); tc.run(g, 1.5)
            if w in ("f6", "page"): g.press("f6")
            else: m.row()
            tc.run(g, 1.0); s = m.screen(); g.press("arrowdown"); tc.run(g, 0.4)
            g.shot(os.path.join(TOOLS, "test-results", "menu_load_%s.png" % w), blank_ok=True)
            far = off(); g.press("enter"); t0 = time.time(); fail = began = None
            if w == "key": tc.run(g, 0.3); g.press("esc")
            while time.time() - t0 < 120:
                st = m.call("c47menu_sv_state") >> 28
                if st and began is None: began = time.time() - t0
                if m.msg() == FAILED: fail = time.time() - t0; break
                if m.loads() != n and not st and off() < 100: break
                tc.run(g, 0.1)
            back = off(); tc.run(g, 4.0)
            check("%s: the save loads" % w, s and far > 300 and back < 100 and fail is None and m.loads() == n + 1,
                  "screen %d, load began %s, failed %s, 47 %d cm off" % (s, began and "%.1f s" % began, fail and "%.1f s" % fail, back))
            check("%s: no menu, no save screen afterwards" % w, m.call("c47menu_sv_state") & 3 == 0)
    finally: g.close(); shutil.rmtree(SAVES, ignore_errors=True)
    ok = len(checks) == 1 + 2 * len(ways) and all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
