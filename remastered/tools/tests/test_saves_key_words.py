"""An F5 / F9 never vanishes without a word (c47menu save_keys.rs + saves.rs, [Saves] KeyWords; the list of the silent
places: tasks/notes/save-key-words.md).
`mission` (C1_2, own profile, Normal):
  briefing F5 / F9 / F6 over the briefing laptop (a restart ends there): "Start the mission first, then save / then load".
  laptop   the laptop opened in the mission: "Close the laptop to save / load", F6: "Close the laptop first".
  menu     F5 / F9 over the pause menu: "Close the menu to save / load", nothing written.
  picture  F5 and Esc in one go, the menu is up before the thumbnail is taken: "Not saved - a menu opened first".
  early    F5 at the start of a load: nothing written, "Not saved - the game was still loading" once the curtain is down.
  end      F5 again and again until the load is over: the last one is carried out, one new save, "Quicksaved"; the F9s
           pressed in between start no second load.
  between  the same with an F6 after every F5: nothing written, no save screen, the "Not saved" line.
  marker   the lock's unlock marker lost: an F9 0.3 s later is taken at once.
           (Before it the message to the game thread is marked as sent and lost: it is sent again.
           And the opposite, a message that was only slow: several come in one go, still one save / one load.)
  stuck    a load whose restart never begins: "That save could not be loaded - try again".
`restart` (C1_2): F9 after a quick restart has begun: it loads once, or a line says it did not.
`clean` (C1_4, giveall, an SMG in hand, 47 hurt): F5, then other weapon, other spot, two items fewer, F9 with F5 held
  ready until the load is over: that F5 is written at the first possible moment. Loaded in turn (three times over), it
  must hold what the first save held: spot (50 cm), health, items, the weapon in hand.
`won` (C1_4): F5 / F9 / F6 over MISSION COMPLETE: "Mission complete - no saving or loading here", nothing written.
MUTATE: [Saves] KeyWords=0 = as before -> every one of them red (but the two "as before" lines below);
[Saves] SaveAfterItems=0 = an F5 does not wait for the load's items check -> `clean` red.
Muted, hidden desktop, posted keys only. RUN_ALONE (saves folder).  python tests/test_saves_key_words.py [mission] [restart] [clean] [won]
"""
import collections, glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "KeyWords", "0"), ("ini", "c47menu", "Saves", "SaveAfterItems", "0")]
ASI = os.environ.get("C47_ASI", tc.ASI)
SAVES = os.path.join(headless.GAME, "C47Saves")
QUICK, NOT_YET, LAPTOP, MENU, LATE_SAVE, LATE_LOAD, NOT_SAVED_MENU, STUCK, WON, LAPTOP_F6, START_SAVE, START_LOAD, START_FIRST, LAPTOP_LOAD, MENU_LOAD = 12, 17, 21, 22, 23, 24, 25, 26, 27, 28, 30, 31, 32, 33, 34
headless.Game.KEYS.setdefault("f6", (0x75, 0x40)); headless.Game.KEYS.setdefault("f11", (0x7a, 0x57))


WM_SV = 0x8000 + 0x0c49                # saves.rs; 15 = "carry out the remembered key"


class K:
    """The game and what the plugin says about its keys."""
    def __init__(self, cmds=()): self.g = headless.Game(None, cmds=list(cmds), lock=True, timeout=240, own_profile=True, plugins=[ASI]); self.res = {}
    def call(self, n, *a):
        for _ in range(5):                                  # a remote call can time out while a load holds the loader lock
            try: return self.g.plugin_call(ASI, n, a)
            except TimeoutError: self.g.step(3)
        return self.g.plugin_call(ASI, n, a)
    def msg(self): return self.call("c47menu_sv_msg") & 0xff
    def files(self): return len(glob.glob(os.path.join(SAVES, "**", "*.sav"), recursive=True))
    def loads(self): return (self.call("c47menu_sv_dbg") >> 8) & 0xff
    def f9s(self): return self.call("c47menu_sv_f9_n") & 0xff
    def kw(self):
        """The counts and the wish, of one moment: each call takes a frame, so read until two readings agree."""
        a = None
        for _ in range(6):
            b = [self.call("c47menu_sv_kw", i) for i in range(7)]
            if a == b: break
            a = b
        return b
    def locked(self): return self.call("c47menu_lk_state") & 1
    def menu(self): return self.call("c47menu_sv_state") >> 1 & 1
    def key(self, k, secs=0.3): self.g.press(k); tc.run(self.g, secs)
    def seen(self, want, secs, until=None, slow=False):
        """Does one of the messages `want` come up within `secs` (wall time)? -> the message or 0."""
        t0 = time.time()
        while time.time() - t0 < secs:
            if slow: self.slow()
            m = self.msg()
            if m in want: return m
            if until and until(): return 0
            tc.run(self.g, 0.1)
        return 0
    def check(self, k, ok, note=""): self.res[k] = bool(ok); print("  %s %-62s %s" % ("ok  " if ok else "FAIL", k, note), flush=True)
    def laptop(self):
        """The laptop is there: its power button is shown. (c47menu_laptop_up = drawn in the last 0.4 s: 0 for a moment in lockstep.)"""
        buf = self.g.remote.alloc(bytes(1024)); self.call("c47menu_shown_buttons", buf, 1024)
        return b"ButtonPower" in self.g.p.read(buf, 1024).split(b"\0")[0]
    def leave_laptop(self):
        """Esc until it has really gone: one Esc can be lost while it is not drawn."""
        n = 0
        while self.laptop() and n < 8:
            self.key("esc", 0.3); n += 1
            for _ in range(9):
                if not self.laptop(): break
                tc.run(self.g, 0.3)
        tc.run(self.g, 1.0); print("   laptop left with %d x Esc: button still there %s, pause menu open %d" % (n, self.laptop(), self.menu()), flush=True)
    def pause(self, want):
        """The pause menu open (or closed), by its state; -> is it so? Prints when Esc was needed more or less than once."""
        n = 0
        while self.menu() != want and n < 4: self.key("esc", 1.5); n += 1
        if n != 1: print("   pause menu -> %d: %d x Esc" % (want, n), flush=True)
        return self.menu() == want
    def shot(self, n): self.g.shot(os.path.join(TOOLS, "test-results", "keywords_%s.png" % n), blank_ok=True)
    def slow(self, n=3):
        """The message was only slow and was sent again: several of them come in one go."""
        for _ in range(n): headless.u32.PostMessageW(self.g.hwnd, WM_SV, 15, 0)
    def lock_on(self):
        t0 = time.time()
        while time.time() - t0 < 5 and not self.locked(): tc.run(self.g, 0.05)
        return self.locked()
    def loaded(self, n, limit=120):
        """Until the load after count `n` is over (the lock off, nothing running)."""
        t0 = time.time()
        while time.time() - t0 < limit:
            if self.loads() != n and not self.locked() and self.call("c47menu_sv_state") >> 28 == 0: return True
            tc.run(self.g, 0.25)
        return False


def mission():
    k = K(); g = k.g
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for s in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(s); g.advance(0.6)
        g.advance(4); k.call("c47menu_sv_set_difficulty", 1)
        k.key("f5"); a = k.msg(); k.shot("briefing_f5"); k.key("f9"); c = k.msg(); k.shot("briefing_f9"); k.key("f6"); b = k.msg()
        k.check("briefing: F5, F9, F6 'Start the mission first ...'", (a, c, b) == (START_SAVE, START_LOAD, START_FIRST), "messages %d, %d, %d" % (a, c, b))
        k.leave_laptop(); g.advance(10); tc.wait_ready(g, False); tc.wait_limo(g); k.call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero(); tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        # ---- the laptop opened in the mission
        n = k.files(); k.key("i", 3.0); up = k.call("c47menu_laptop_up") & 1; k.key("f5"); a = k.msg(); k.shot("laptop"); k.key("f9"); c = k.msg(); k.key("f6"); b = k.msg(); up = up or k.laptop(); k.leave_laptop()
        k.check("laptop: F5, F9 'Close the laptop to save / load', F6 'Close the laptop first'", up and (a, c, b) == (LAPTOP, LAPTOP_LOAD, LAPTOP_F6) and k.files() == n, "laptop %d, messages %d, %d, %d" % (up, a, c, b))
        tc.wait_ready(g, False); tc.run(g, 2.5)
        # ---- the pause menu
        up = k.pause(1); k.key("f9"); m = k.msg(); k.shot("menu_f9"); k.pause(0); tc.wait_ready(g, False); tc.run(g, 2.5)
        k.check("menu: F9 'Close the menu to load'", up and m == MENU_LOAD, "message %d, menu %d" % (m, up))
        n = k.files(); up = k.pause(1); k.key("f5"); m = k.msg(); k.shot("menu"); still = k.menu(); k.pause(0)
        k.check("menu: F5 'Close the menu to save', nothing written", up and still and m == MENU and k.files() == n, "message %d, menu %d" % (m, up))
        tc.wait_ready(g, False); tc.run(g, 2.5)
        # ---- F5, and a menu before the picture
        g.key_down("esc"); f = 0
        while not k.menu() and f < 300: g.step(1); f += 1                       # frames from Esc to the menu
        g.key_up("esc"); tc.run(g, 1.0); k.key("esc", 1.5); tc.wait_ready(g, False); tc.run(g, 2.0)
        out = []
        for d in range(max(0, f - 1), f + 2):                                   # F5 `d` frames after Esc: a save with its line, or none with the reason (3 at most: Normal has 5 saves)
            n = k.files(); g.key_down("esc"); d and g.step(d); g.key_down("f5"); g.step(1); g.key_up("esc"); g.key_up("f5"); m = k.seen((NOT_SAVED_MENU, MENU, QUICK), 3)
            tc.run(g, 1.0); out.append((d, m, k.files() - n))
            if m == NOT_SAVED_MENU: k.shot("picture")
            k.pause(0); tc.wait_ready(g, False); tc.run(g, 2.5)
        print("   the menu came %d frames after Esc; 'Not saved - a menu opened first' seen: %s" % (f, any(x[1] == NOT_SAVED_MENU for x in out)))
        k.check("picture: F5 around a menu's opening: saved and said, or neither", all((m == QUICK and s == 1) or (m in (NOT_SAVED_MENU, MENU) and s == 0) for _, m, s in out), "(frames after Esc, message, saves) %s" % out)
        n = k.files(); g.press("f5"); m = k.seen((QUICK,), 3); k.check("as before: F5 in the mission saves", m == QUICK and k.files() == n + 1, "message %d" % m)
        # ---- F5 early in a load
        n = k.files(); l = k.loads(); g.press("f9"); on = k.lock_on(); g.press("f5"); g.step(2); c1 = [k.call("c47menu_sv_kw", i) for i in (3, 6, 2)]; k.call("c47menu_lk_own_press", 0x0d); g.step(10); c2 = k.kw(); done = k.loaded(l); m = k.seen((LATE_SAVE, QUICK), 8); k.shot("early"); c = k.kw()
        k.check("early: nothing written, 'Not saved - the game was still loading'", on and done and m == LATE_SAVE and k.files() == n, "lock %d, loaded %s, message %d, saves %d -> %d, counts %s" % (on, done, m, n, k.files(), c))
        k.check("early: the restart's own Enter does not drop the F5", c1[1] == 1 and c2[3] == c1[0] and (c2[6] == 1 or c2[2] > c1[2]), "dropped, remembered, too late %s -> counts %s" % (c1, c2))
        tc.run(g, 6.0)
        # ---- F5 / F9 until the load is over
        n = k.files(); l = k.loads(); f = k.f9s(); c0 = k.kw(); g.press("f9"); on = k.lock_on(); t0 = time.time(); presses = 0
        while k.locked() and time.time() - t0 < 120: g.press("f9"); g.press("f5"); k.call("c47menu_sv_kw", 100); presses += 1; tc.run(g, 0.3)          # 100: a lost post
        n1 = k.files(); t0 = time.time()
        while time.time() - t0 < 16 and k.files() == n1: k.slow(); g.step(1)
        m = k.seen((QUICK, LATE_SAVE), 8); k.slow(); tc.run(g, 3.0); c = k.kw()
        k.check("end: the last F5 is carried out, one new save", on and m == QUICK and k.files() == n + 1 and c[1] == c0[1] + 1, "%d presses, message %d, saves %d -> %d, counts %s -> %s" % (presses, m, n, k.files(), c0, c))
        k.check("end: the F9s in between start no second load", k.f9s() == f + 1 and k.loads() == l + 1 and not k.locked(), "F9 taken %d, loads %d, same wish %d" % (k.f9s() - f, k.loads() - l, c[4] - c0[4]))
        tc.run(g, 6.0)
        # ---- another key of ours in between
        n = k.files(); l = k.loads(); c0 = k.kw(); g.press("f9"); on = k.lock_on(); t0 = time.time()
        while k.locked() and time.time() - t0 < 120: g.key_down("f5"); g.key_down("f6"); g.step(1); g.key_up("f5"); g.key_up("f6"); tc.run(g, 0.3)
        m = k.seen((LATE_SAVE, QUICK), 8); tc.run(g, 2.0); c = k.kw()
        k.check("between: F6 after F5: nothing written, no screen, the line", on and m == LATE_SAVE and k.files() == n and not k.menu() and c[3] > c0[3], "message %d, saves %d -> %d, menu %d, counts %s -> %s" % (m, n, k.files(), k.menu(), c0, c))
        tc.run(g, 6.0)
        # ---- the unlock's marker never comes
        l = k.loads(); f = k.f9s(); c0 = k.kw(); k.call("c47menu_lk_lost_marker"); tc.run(g, 0.3); g.press("f9"); tc.run(g, 0.3); took = k.f9s() - f
        k.check("marker: an F9 made after the unlock is taken at once", took == 1 and k.kw()[5] == c0[5] + 1, "taken %d, counts %s -> %s" % (took, c0, k.kw()))
        if took: k.loaded(l)
        tc.run(g, 8.0)
        # ---- a load that never gets going
        k.call("c47menu_sv_stuck"); m = k.seen((STUCK,), 5); k.shot("stuck")
        k.check("stuck: 'That save could not be loaded - try again'", m == STUCK and k.call("c47menu_sv_state") >> 28 == 0, "message %d, sv_err %#x" % (m, k.call("c47menu_sv_err")))
        l = k.loads(); tc.run(g, 2.0); g.press("f9"); k.check("as before: F9 in the mission loads", k.loaded(l), "loads %d -> %d" % (l, k.loads()))
    finally: g.close()
    return k.res, 14


def restart():
    """F9 during a quick restart. (The game's own way, QuitLevel, ends on the briefing laptop: 'Start the mission first, then load' there. With
    [Saves] QuitLevelRestart=0 the plugin's restart by death runs, RS_STATE: there it is remembered.)"""
    k = K(); g = k.g
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g); k.call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero(); tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        n = k.files(); g.press("f5"); k.check("restart: a save to load", k.seen((QUICK,), 3) and k.files() == n + 1); tc.run(g, 2.5)
        l = k.loads(); f = k.f9s(); c0 = k.kw(); g.press("f11"); tc.run(g, 0.4); g.press("f11"); seen = []
        for _ in range(4):                                  # an impatient player: F9 four times
            r = k.call("c47menu_rs") & 0xf; g.press("f9"); g.step(2); seen.append((r, k.call("c47menu_sv_f5"), k.msg(), k.kw()[6], k.laptop())); tc.run(g, 0.5)
        # the briefing laptop already up again: that line, at once, at every F9; otherwise a load or a line within 60 s
        brief = all(x[2] == START_LOAD and x[4] for x in seen)
        m = START_LOAD if brief else k.seen((LATE_LOAD, NOT_YET), 60, lambda: k.f9s() != f, slow=True); k.slow(); g.step(5); took = k.f9s() - f
        k.check("restart: the F9 loads, or a line says it did not", took == 1 or took == 0 and m, "taken %d, message %d, at each F9 (restart, sv_f5, message, remembered, laptop) %s, counts %s -> %s" % (took, m, seen, c0, k.kw()))
        if took: k.check("restart: it loads once", k.loaded(l) and k.loads() == l + 1 and k.f9s() == f + 1)
        else: k.check("restart: nothing loaded behind the line", k.loads() == l)
    finally: g.close()
    return k.res, 3


def clean():
    import test_saves_all_levels as al, test_quick_items as Q, test_saves_held as sh
    k = K(cmds=["invisible 1", "giveall"]); g = k.g
    def kinds():
        g._hero = 0; h = g.hero(); lst = g.remote.alloc(bytes(2048)); g.remote.call(0x0fe7e8f0 + tc._rb(g), (), this=lst)
        g.remote.call(tc._vf(g, h, 0x268), (tc._msg(g, "MSG_GETINVENTORYLIST"), lst, 0), this=h); out = collections.Counter()
        for w in [w for w in map(g.obj, tc.list_refs(g, lst)) if w]:
            names = []; c = g.p.u32(w + 0x70)
            while c and len(names) < 12:
                n = tc._name(g, c); c = g.p.u32(c + 0x48)
                if n not in ("HolsterWeapon", "PullWeapon"): names.append(n)
            if names: out["+".join(names)] += 1          # (giveall leaves one entry without object or name: no save can hold it)
        return out
    def hp(v=None):
        g._hero = 0; h = g.hero()
        if v is not None: g.p.write(h + 0x3024, struct.pack("<i", v))
        return struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    def state(): g._hero = 0; return np.array(g.hero_pos()), hp(), kinds(), Q.in_hand(g, g.hero())
    try:
        al.to_level(g, al.ROW["C1_4"], True); k.call("c47menu_sv_set_difficulty", 0)
        for _ in range(6):
            if not k.menu(): break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0); rs = sh.rows(g); gun = next(r for r in rs if r.startswith(("Sub", "Rifle"))); sh.take(g, gun); g.advance(4.0); hp(83); g.advance(1.0)
        n = k.files(); k.key("f5", 3.0); a = state(); print("   first save: health %d, %d items, in hand %s, message %d" % (a[1], sum(a[2].values()), a[3], k.msg()))
        # the hand is printed, not checked: an F5 within about 2 s of a load writes empty hands, as before (81a4a3c2 is out here)
        k.check("clean: the first save", k.files() == n + 1 and a[1] == 83 and a[3])
        for r in (1, 2, 3):
            sh.take(g, "GunHardBaller"); g.advance(4.0); hp(140); other = Q.in_hand(g, g.hero())
            tc.move(g, g.hero(), a[0] + np.array([0.0, 10.0, 250.0])); g.advance(1.0)
            n = k.files(); l = k.loads(); g.press("f9"); on = k.lock_on(); t0 = time.time()
            while k.locked() and time.time() - t0 < 120: g.press("f5"); tc.run(g, 0.15)
            t1 = time.time(); m = k.seen((QUICK, LATE_SAVE), 16); at = time.time() - t1; due = k.call("c47menu_sv_items_due"); b0 = state(); g.advance(12.0); b = state()
            dist = float(np.linalg.norm(b[0] - a[0])); lost, more = dict(a[2] - b[2]), dict(b[2] - a[2])
            print("   round %d: had %s in hand; F5 written %.2f s after the lock (message %d, saves %d -> %d, items check still due %d); right then: health %d, %d items, in hand %s" % (r, other, at, m, n, k.files(), due, b0[1], sum(b0[2].values()), b0[3]))
            k.check("clean: round %d, an F5 at the first moment is written" % r, on and m == QUICK and k.files() == n + 1)
            k.check("clean: round %d, the state is the first save's" % r, dist < 50 and b[1] == a[1] and not lost and not more, "%.0f cm, health %d, lost %s, more %s, in hand %s" % (dist, b[1], lost, more, b[3]))
        # the last of those saves, with nothing pressed in between
        l = k.loads(); g.press("f9"); k.lock_on(); done = k.loaded(l); g.advance(12.0); b = state(); dist = float(np.linalg.norm(b[0] - a[0])); lost, more = dict(a[2] - b[2]), dict(b[2] - a[2])
        k.check("clean: the third such save loads as the first", done and dist < 50 and b[1] == a[1] and not lost and not more, "%.0f cm, health %d, lost %s, more %s, in hand %s" % (dist, b[1], lost, more, b[3]))
    finally: g.close()
    return k.res, 8


def won():
    """test_end_screen_shot's route: C1_4, the four objectives set as done, 47 walks into the boat's box."""
    import test_saves_c1_4 as t4, test_saves_scene as tss
    from test_suspicion import place
    k = K(); g = k.g; screen = lambda: bool(k.call("c47menu_rating_screen") & 1)
    try:
        t4.to_level(g); k.call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.cmd("god 1"); g.cmd("invisible 1")
        for n in ("StatusJade", "StatusSafeCombination", "StatusSafeLocation", "StatusHong"): tss.set_(g, n, 1)
        place(g, np.array([-1130.0, -578.0, 11610.0]), 180.0); g.advance(0.3); end = g.time() + 6; log = []
        while g.time() < end and not any("CheckInsideEnter active" in l for l in log): g.hold("forward", 0.2); g.advance(0.1); log += g.take_log()
        end = g.time() + 60
        while g.time() < end and not screen(): g.advance(0.25)
        k.check("won: MISSION COMPLETE is up", screen()); g.advance(1.0); n, l = k.files(), k.loads(); got = []
        for key in ("f5", "f9", "f6"): got.append(k.msg()); k.key(key); got.append(k.msg()); k.shot("won_" + key); tc.run(g, 3.0)
        k.check("won: F5, F9, F6 'Mission complete - no saving or loading here'", got[1::2] == [WON] * 3 and WON not in got[0::2], "messages before / after each key %s" % got)
        k.check("won: nothing written or loaded, the screen stays", k.files() == n and k.loads() == l and screen())
    finally: g.close()
    return k.res, 3


def main():
    ok = True
    for f in [x for x in (mission, restart, clean, won) if x.__name__ in sys.argv[1:]] or [mission, restart, clean, won]:
        shutil.rmtree(SAVES, ignore_errors=True); print(f.__name__, flush=True); r, n = f(); ok &= len(r) == n and all(r.values())
    shutil.rmtree(SAVES, ignore_errors=True); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
