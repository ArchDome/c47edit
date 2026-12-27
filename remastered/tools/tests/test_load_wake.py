"""Automated test: after a load nobody stands asleep in the state the load put him back into (switch load_wake, tools/rr_load_wake.py;
C3_1's hotel guests, C5_2's clones).

A load switches a script to its saved state but leaves the time the FRESH script sleeps until (vm +0xfb, mode +0xff 2 = asleep).
  static  (always, no game) the clean level's script: patched once, parses, no sleep over 1 s left in the state a fresh copy waits in
  C3_1    real route, F5 over a minute in, at least 3 guests on their way (not in StartPause / Room), F9. Of those guests, right after the load:
          the saved state is back and his script wakes within 1.5 s
  C5_2    the same with 3 clones put into MoveAround before the save (the state of a clone let out)
python tests/test_load_wake.py [static] [C3_1] [C5_2]   none named = all     exit 0 = pass
A build with load_wake = no is expected to FAIL (C3_1: up to 120 s asleep, C5_2: up to 100 s).
"""
import os, shutil, struct, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import gsc_parse as G, rr_load_wake as LW

RUN_ALL_SPLIT = [["static"], ["C3_1"], ["C5_2"]]
RUN_ALONE = True                                    # the real menu route, F5 / F9
LEVELS = {"C3_1": ("C3_BudapestHotel", "HotelGuest", "startpause"), "C5_2": ("C5_Sanitarium", "Clone4801", "registerme")}
MAX_SLEEP = 1.5

def sleeps(n, out):
    """Every constant (or random * constant) a Sleep in this part of the tree can take."""
    if isinstance(n, G.Node) and n[0] == "call" and n[1][0] == "id" and str(n[1][1]).lower() == "sleep":
        nums = []
        def walk(e):
            if isinstance(e, tuple):
                if e and e[0] == "num": nums.append(float(str(e[1]).rstrip("f")))
                for c in e: walk(c)
            elif isinstance(e, list): [walk(c) for c in e]
        walk(n[2]); out.append(max(nums or [0.0]))
    if isinstance(n, (tuple, list)):
        for c in n: sleeps(c, out)
    return out

def static():
    res = {}
    for tag, (folder, _, state) in LEVELS.items():
        z = zipfile.ZipFile(os.path.join(ROOT, "Hitman Codename 47 GOG FRESH", folder, tag + ".zip")); T = {n.replace("\\", "/").split("/")[-1].lower(): z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".sdl")}
        def longest(text):
            f = G.parse(text.replace("\r\n", "\n"), tag, lambda p: T[p.replace("\\", "/").split("/")[-1].lower()].replace("\r\n", "\n"))
            s = list(f.scripts.values())[0] if isinstance(f.scripts, dict) else f.scripts[0]
            return len(f.errors), max(sleeps(s.states[state].body, []))
        old = z.read(LW.PATCHES[tag][0]).decode("latin-1"); new = LW.patch_text(tag, old); a, b = longest(old), longest(new)
        print("  %s: longest sleep in %s %.2f -> %.2f s, parse errors %d -> %d" % (tag, state, a[1], b[1], a[0], b[0]))
        res["%s patched, parses" % tag] = new != old and b[0] == 0
        res["%s no long sleep left (was there)" % tag] = a[1] > 20 and b[1] <= 1.0
        res["%s patched once only" % tag] = LW.patch_text(tag, new) == new
    return res

def game(tag):
    import headless, test_checkpoint as tc, test_saves as ts, test_saves_alert as ta, test_saves_all_levels as sal
    cls, wait = LEVELS[tag][1:]; asi = sal.ASI; res = {}; shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[asi]); call = lambda n, *a: g.plugin_call(asi, n, a)
    def men():
        """{(name, k-th of that name): (object, state without the class)} of the living men of this script."""
        out = {}; seen = {}
        for t in g.characters():
            s = ta.state(g, t) or ""
            if not s.startswith(cls + ".") or sal.dead(g, t): continue
            nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60); k = seen[nm] = seen.get(nm, 0) + 1; out[nm, k] = (t, s[len(cls) + 1:])
        return out
    def asleep(t):
        """Seconds until his script wakes (0 = awake or waiting for something else)."""
        vm = g.p.u32(t + 0xa43); wake, mode = struct.unpack("<fI", g.p.read(vm + 0xfb, 8)); now = struct.unpack("<d", g.p.read(g.sysinterface() + 0x37c5, 8))[0]
        return max(0.0, wake - now)
    busy = lambda: {n: v for n, v in men().items() if v[1].lower() not in (wait, "room")}
    try:
        sal.to_level(g, sal.ROW[tag], sal.has_laptop(tag)); call("c47menu_sv_set_difficulty", 0)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 5.0); print("  %d men of %s" % (len(men()), cls))
        if tag == "C5_2":
            for t, _ in list(men().values())[:3]: ta.set_state(g, t, cls + ".MoveAround")
            tc.run(g, 0.5)
        else:
            t0 = g.time()
            # (the test games have a fixed random seed: the first men to go are those with the shortest pauses, on the load too.
            #  So a minute more: men with long pauses are on their way as well)
            while g.time() - t0 < 70 or g.time() - t0 < 150 and len(busy()) < 3: tc.run(g, 2.0)
        res["three men busy before the save"] = len(busy()) >= 3
        n0 = len(ts.quick_saves())
        for _ in range(20):
            g.press("f5"); tc.run(g, 1.5)
            if len(ts.quick_saves()) > n0: break
        res["saved"] = len(ts.quick_saves()) > n0; was = {n: v[1] for n, v in busy().items()}; print("  saved: %s" % was)
        if not res["saved"] or not was: return res
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9"); tc.run(g, 0.3)
        res["loaded"] = sal.wait_load(g, call, loads0, tag, sal.has_laptop(tag), [0])
        if not res["loaded"]: return res
        now = men(); back = {n: now[n] for n in was if n in now}
        z = {n: asleep(t) for n, (t, _) in back.items()}
        for n in back: print("  %-28s saved %-14s now %-14s asleep for %6.1f s" % ("%s #%d" % n, was[n], back[n][1], z[n]))
        res["the saved men are there"] = len(back) == len(was)
        res["awake within %.1f s" % MAX_SLEEP] = bool(z) and max(z.values()) <= MAX_SLEEP
        tc.run(g, 6.0); print("  6 s later: %s" % {("%s #%d" % n): v[1] for n, v in men().items() if n in was}); res["the game lives"] = g.alive()
    finally: g.close()
    return res

def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["static", "C3_1", "C5_2"]; ok = True
    for w in want:
        print("== " + w); sys.stdout.flush(); r = static() if w == "static" else game(w)
        for k, v in r.items(): print("  %-44s %s" % (k, "ok" if v else "FAIL"))
        ok &= bool(r) and all(r.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main()
