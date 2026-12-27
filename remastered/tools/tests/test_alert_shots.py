"""Automated headless test: alert levels count 47's heard shots once per shot (tasks/notes/bughunt-ai.md 2, branch ai-fix).

The bug: noise.rs added 1 to the alert's "shots heard" for every guard who got the shot's record (Sound.dll gives each
listener within 100 m its own), so ONE shot heard by 3 guards = 3 = Level2HeardShots: lockdown at once; and the count
was a plugin-lifetime counter (never lowered by a load, never reset by a new mission).
Fix: once per shot (shot.rs SHOT_HERO) in the scene int RR_StShotsHeard (per mission, restored by saves).

Level: the TEST install's C1_2 loaded directly, sound=True (the AI hears only through Sound.dll; muted per process by
the harness), god 1, giveall. c47menu copied with the TEST install's ini plus [Menu] Suspicion=1, [Noise] Enabled=1,
[Alert] Enabled=1 Level1HeardShots=1 Level2HeardShots=3 Messages=0.
  1. a semi-automatic pistol in hand (item menu: Beretta92 / Hardballer / DesertEagle, not silenced), 47 moved 3 m from
     the nearest character, then ONE click (clicked again, up to 4 times, until 47's shot code ran).
  2. 3 s later: the shot records from 47 (c47menu_noise_types[11]) outnumber his shots (c47menu_shots >> 16): several
     listeners heard each shot - else the staging proves nothing; shots heard (c47menu_alert[9]) == shots fired; the
     alert level ([1]) is the one the shot count gives (1 for 1-2 shots; 2 only from 3 shots).
`--stock`: the pre-fix plugin (C47_PREFIX_ASI, default J:\\GameDev\\C47-wt\\ai-fix-prefix\\c47menu.asi) - expected FAIL
(heard = listeners, level 2 after one shot).
"""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MUTATE = [("ini", "c47menu", "Alert", "Enabled", "0")]     # tests/mutate.py: no alert module = no level, no count = FAIL
PLUG = os.path.join(TOOLS, "test-results", "alert_shots_plugin")
PREFIX_ASI = os.environ.get("C47_PREFIX_ASI", r"J:\GameDev\C47-wt\ai-fix-prefix\c47menu.asi")
PISTOLS = ("beretta92", "hardballer", "deserteagle")

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(PREFIX_ASI if STOCK else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    ini = headless.ini_set(base, "Menu", {"Suspicion": "1", "Difficulty": "1"})
    ini = headless.ini_set(ini, "Noise", {"Enabled": "1"})
    ini = headless.ini_set(ini, "Alert", {"Enabled": "1", "Level1HeardShots": "1", "Level2HeardShots": "3", "Messages": "0",
                                          "Level1Bodies": "99", "Level2Bodies": "99", "Level2Alarms": "99", "BlowOnWitness": "0"})
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    asi = make_plugin()
    rel = "C1_HongKong/C1_2.zip"
    res = {}
    g = headless.Game(rel, lock=True, timeout=200, cmds=["god 1", "giveall"], plugins=[asi], sound=True)
    u32 = headless.u32
    def call(name, *a):
        try: return g.plugin_call(asi, name, a)
        except KeyError: return None
    def arr(name, n, fmt):
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        b = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\0")))
        return np.array(struct.unpack("<%d%s" % (n, fmt), g.p.read(b, 4 * n)), dtype=np.int64) if b else None
    def in_hand():
        it = g.p.u32(g.hero() + 0x4c)
        return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
    try:
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        g.advance(2); g.press("esc"); g.advance(1)
        import test_quick_items as Q
        held = None
        for k in range(60):                                  # the item menu's bar onto a plain pistol
            g.press("pagedown"); g.step(3)
            try: held = Q.bar_row(g)[1]
            except Exception: held = None
            if held and any(p in held.lower() for p in PISTOLS) and "silen" not in held.lower(): break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        tc.run(g, 2.0)
        hand = in_hand()
        print("item menu bar on %s; in hand %s" % (held, hand))
        res["a plain pistol in hand"] = any(p in hand.lower() for p in PISTOLS) and "silen" not in hand.lower()
        h = np.array(g.hero_pos())
        cs = [np.array(g.char_pos(t)) for t in g.characters() if t != g.hero()]
        c = min((c for c in cs if np.linalg.norm(c - h) > 50), key=lambda c: np.linalg.norm(c - h))
        tc.move(g, g.hero(), tuple(float(x) for x in c + np.array([300.0, 5.0, 0]))); tc.run(g, 1.0)
        h = np.array(g.hero_pos())
        print("characters within 30 / 100 m: %d / %d" % (sum(np.linalg.norm(c - h) < 3000 for c in cs), sum(np.linalg.norm(c - h) < 10000 for c in cs)))
        a0 = arr("c47menu_alert", 12, "i"); t0 = arr("c47menu_noise_types", 20, "I"); s0 = (call("c47menu_shots") or 0) >> 16
        print("before: alert level %d, shots heard %d" % (a0[1], a0[9]))
        for _ in range(4):                                   # a click now and then does not fire
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            tc.run(g, 1.0)
            if ((call("c47menu_shots") or 0) >> 16) != s0: break
        tc.run(g, 3.0)
        a1 = arr("c47menu_alert", 12, "i"); t1 = arr("c47menu_noise_types", 20, "I")
        fired = ((call("c47menu_shots") or 0) >> 16) - s0
        records = int(t1[11] - t0[11]); heard = int(a1[9] - a0[9]); level = int(a1[1])
        want = 2 if heard >= 3 else 1
        print("shots fired %d, shot records from 47 %d, shots heard (alert) %d, alert level %d -> %d (raises %d)"
              % (fired, records, heard, a0[1], level, a1[2] - a0[2]))
        res["one shot fired (1-2 counted frames)"] = 1 <= fired <= 2
        res["several listeners per shot (staging)"] = records > fired
        res["shots heard = shots fired"] = heard == fired
        res["alert level from the shot count"] = level == want and (fired >= 3 or level == 1)
        res["game alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    ok = len(res) == 6 and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
