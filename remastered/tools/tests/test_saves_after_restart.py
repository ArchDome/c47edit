"""F5, restart, start the mission, F9: the F9 loads, however soon it comes; and a real menu still refuses (12-26).
`matrix` [LEVEL] (default C1_2): F5, then 3 x (F9 0, 1 and 3 s after the briefing laptop has gone, a quick restart before each):
  each loads once; an F5 at 0 s three times: one new save each, or "Cannot save now" in a level that begins with a cut sequence.
  "Gone" is the engine's own word: its log pops the "<level>_Laptop" scene. c47menu_laptop_up only means "drawn in the last
  0.4 s" and reads 0 for a moment in lockstep with the laptop still there: a first version of this test, and two probes, took
  that for "gone" and reported lost F9s that were pressed on the laptop. All three signs are printed.
`menus` (C1_2): the pause menu, a page of it, the laptop in the mission refuse F5 / F9 (the briefing: test_saves_key_words; a
  dialogue: test_saves_no_dialog_save).
C47_ASI = another plugin.   MUTATE: saves off -> red.
Muted, hidden desktop, posted keys only. RUN_ALONE (saves folder).  python tests/test_saves_after_restart.py [matrix [LEVEL]] [menus]
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("feature_off", "saves")]
ASI = os.environ.get("C47_ASI", tc.ASI)
SAVES = os.path.join(headless.GAME, "C47Saves")
QUICK, NOT_NOW = 12, 15
headless.Game.KEYS.setdefault("f6", (0x75, 0x40)); headless.Game.KEYS.setdefault("f11", (0x7a, 0x57))


class K:
    def __init__(self):
        shutil.rmtree(SAVES, ignore_errors=True); self.res = {}; self.stack = []; self.note = ""
        self.g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI], cmds=["god 1", "invisible 1"]); self.g.capture_log()
    def call(self, n, *a):
        for _ in range(5):                                  # a remote call can time out while a load holds the loader lock
            try: return self.g.plugin_call(ASI, n, a)
            except TimeoutError: self.g.step(3)
        return self.g.plugin_call(ASI, n, a)
    def msg(self): return self.call("c47menu_sv_msg") & 0xff
    def loads(self): return self.call("c47menu_sv_dbg") >> 8 & 0xff
    def f9s(self): return self.call("c47menu_sv_f9_n") & 0xff
    def drawn(self): return self.call("c47menu_laptop_up") & 1
    def live(self):
        try: return self.call("c47menu_ptr_live")
        except KeyError: return "?"                         # a plugin from before
    def files(self): return sum(f.endswith(".sav") for _, _, fs in os.walk(SAVES) for f in fs)
    def check(self, k, ok, note=""): self.res[k] = bool(ok); print("  %s %-58s %s" % ("ok  " if ok else "FAIL", k, note), flush=True)
    def idle(self):
        g = self.g; tc.wait_ready(g, False); tc.run(g, 6.0)
    def scene(self):
        """The engine log's Push Scene / Pop Scene lines since the start (pops carry no name). -> the top scene."""
        for x in self.g.take_log():
            low = x.rstrip().lower()
            if "execute push scene " in low: self.stack.append(low.rsplit("execute push scene ", 1)[1])
            elif "execute pop scene" in low and self.stack: self.stack.pop()
        return self.stack[-1] if self.stack else ""
    def buttons(self):
        buf = self.g.remote.alloc(bytes(1024)); self.call("c47menu_shown_buttons", buf, 1024)
        return self.g.p.read(buf, 1024).split(b"\0")[0].decode("latin-1")
    def laptop(self): return "ButtonPower" in self.buttons()
    def restart(self):
        """Quick restart, then the mission started from the briefing. -> the laptop's scene has gone (the engine's word)."""
        g = self.g; self.scene(); self.stack.clear(); g.press("f11"); tc.run(g, 0.4); g.press("f11"); t0 = time.time(); on = lambda: "_laptop" in self.scene()
        while not on() and time.time() - t0 < 60: tc.run(g, 0.2)
        if not on(): print("   the restart's laptop scene was not seen: %s" % self.stack); return False
        tc.run(g, 3.0); t0 = time.time(); last = 0; blinks = 0
        while on() and time.time() - t0 < 60:
            blinks += not self.drawn()
            if time.time() - last > 8: g.press("sneak" if g._laptop_state()[0] else "esc"); last = time.time()
            tc.run(g, 0.05)
        self.note = "scene %r, laptop drawn %d, its button %s, read as gone while there %d times" % (self.scene(), self.drawn(), self.laptop(), blinks)
        return not on()
    def outcome(self, l, n, secs):
        """What the key did within `secs`: (message seen, loads done, saves written, F9s taken since `n0`)."""
        g = self.g; seen = set(); t0 = time.time()
        while time.time() - t0 < secs or self.call("c47menu_sv_state") >> 28 and time.time() - t0 < 120:
            m = self.msg(); m and seen.add(m); tc.run(g, 0.1)
        return sorted(seen), self.loads() - l, self.files() - n


def matrix(level):
    k = K(); g = k.g; tries = 0
    try:
        if level == "C1_2": tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        else:
            import test_saves_all_levels as al
            al.to_level(g, al.ROW[level], True)
            for _ in range(6):
                if not k.call("c47menu_sv_state") >> 1 & 1: break
                g.briefing_power(); tc.run(g, 5.0)
        k.call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.press("f5"); tc.run(g, 3.0); k.check("%s: a save" % level, k.files() == 1)
        for r in (1, 2, 3):
            for key, wait in (("f9", 0.0), ("f9", 1.0), ("f9", 3.0), ("f5", 0.0)):
                gone = k.restart(); tc.run(g, wait) if wait else None
                n, l, f = k.files(), k.loads(), k.f9s(); up = k.call("c47menu_sv_state") >> 1 & 1; live = k.live()
                g.press(key); g.step(2); how = k.call("c47menu_sv_f5"); (tries in (0, 3)) and g.shot(os.path.join(TOOLS, "test-results", "after_restart_%s_%s.png" % (level, key)), blank_ok=True); seen, dl, dn = k.outcome(l, n, 12.0); df = k.f9s() - f
                ok = gone and ((dl, df, dn) == (1, 1, 0) if key == "f9" else dl == 0 and ((dn, QUICK in seen) == (1, True) or (dn, NOT_NOW in seen) == (0, True)))   # (C1_2 begins with a cut sequence: no saving in it, and it says so)
                k.check("%s: round %d, %s %.0f s after the laptop" % (level, r, key.upper(), wait), ok, "%s; pointer %d (%s), sv_f5 %d, messages %s, loads +%d, F9s +%d, saves +%d" % (k.note, up, live, how, seen, dl, df, dn))
                tries += 1; k.idle()
    finally: g.close()
    return k.res, 13


def menus():
    """A real menu still refuses: the pause menu and a page under it, the laptop in the mission. The item menu
    is no menu to F5 / F9 (no pointer): what they do there is printed and must be the same as with a plugin from before."""
    k = K(); g = k.g
    def keys(where, inside):
        n, l, f = k.files(), k.loads(), k.f9s(); up = k.call("c47menu_sv_state") >> 1 & 1; live = k.live(); out = []
        for key in ("f5", "f9"):
            g.press(key); tc.run(g, 1.5); out.append((key, k.call("c47menu_sv_f5"), k.msg()))
        dl, dn, df = k.loads() - l, k.files() - n, k.f9s() - f; still = inside()
        k.check("menus: %s: F5, F9 refused" % where, (dl, dn, df) == (0, 0, 0) and still and live in ("?", 2, 3), "pointer %d (remembered | in the table %s), key / sv_f5 / message %s, still open %s" % (up, live, out, bool(still)))
    menu = lambda: k.call("c47menu_sv_state") >> 1 & 1
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g); k.call("c47menu_sv_set_difficulty", 0); tc.run(g, 1.0)
        g.press("f5"); tc.run(g, 3.0); k.check("menus: a save", k.files() == 1)
        g.press("esc"); tc.run(g, 2.0); keys("pause menu", menu)
        g.press("f6"); tc.run(g, 1.0); a = k.call("c47menu_sv_state") & 1; g.press("esc"); tc.run(g, 1.0); k.check("menus: F6 over the pause menu opens the save screen", a and menu())
        for x in ("arrowdown", "enter"): g.press(x); tc.run(g, 1.0)
        g.shot(os.path.join(TOOLS, "test-results", "pointer_page.png"), blank_ok=True); keys("a page of the pause menu", menu)
        for _ in range(3):
            if menu(): g.press("esc"); tc.run(g, 1.5)
        k.check("menus: back in the mission", not menu()); k.idle()
        g.press("i"); tc.run(g, 3.0); keys("the laptop in the mission", k.laptop)
        for _ in range(8):
            if not k.laptop(): break
            g.press("esc"); tc.run(g, 3.0)
        k.idle()
        g.press("pagedown"); g.step(5); n, l = k.files(), k.loads(); live = k.live(); g.press("f5"); g.step(2); a = k.call("c47menu_sv_f5"); seen, dl, dn = k.outcome(l, n, 4.0)
        print("   item menu: remembered | in the table %s, F5: sv_f5 %d, messages %s, saves +%d" % (live, a, seen, dn)); g.shot(os.path.join(TOOLS, "test-results", "pointer_items.png"), blank_ok=True)
    finally: g.close()
    return k.res, 6


def main():
    a = sys.argv[1:] or ["matrix", "menus"]; ok = True; lv = [x for x in a if x.startswith("C")] or ["C1_2"]
    jobs = [(matrix, (x,)) for x in lv if "matrix" in a or a == lv] + [(menus, ())] * ("menus" in a)
    for f, v in jobs:
        print(f.__name__, *v, flush=True); r, n = f(*v); ok &= len(r) == n and all(r.values())
    shutil.rmtree(SAVES, ignore_errors=True); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
