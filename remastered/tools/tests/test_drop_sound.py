"""Automated headless test / RE probe (rank 9, the thrown-item lure; tasks/notes/noise.md): which sounds of 47's reach
the guards - a gunshot (baseline: the pipeline works) and a dropped item (does a drop make a sound record at all?).

Needs sound=True (the AI hears only through Sound.dll). Own c47menu.ini: [Noise] Enabled=1 (the stub that counts the
records: c47menu_noise_types, [t] = records of type t, [10 + t] = those from 47; types 1 shot, 4 footstep, 5 door,
6 bullet impact, 7 die, 8 strangled, 9 silent shot).
  1. the real route into C1_2; "giveall"; the item menu stepped until a gun ("Gun*" / "Sub*") is in hand.
  2. 47 is moved 3 m from the nearest character, fires once -> a type-1 record from 47 reaches someone (baseline).
  3. 47 is moved next to someone again and drops the gun (G): every type whose count rises is printed.
Pass = the baseline (2). The drop result (3) is the RE answer, printed, not judged:
  - a type rises with the drop -> rank 9 is a new sound case in Guard.sdl (no emitter work);
  - nothing rises -> a drop makes no sound record: rank 9 needs the emitter (noise.md recipe, step 5).
Sound.dll also brings the ASI loader, which loads the install's scripts\\c47menu.asi FIRST (this copy then found the
game patched and stayed off: the test never passed): headless skips the install's copy (skip_scripts_asi), so this
copy's ini is the install's c47menu.ini with [Noise] Enabled=1.
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Noise", "Enabled", "0")]   # noise.rs: no record counting (the baseline it judges)
PLUG = os.path.join(TOOLS, "test-results", "drop_sound_plugin")
NAMES = {0: "other", 1: "shot", 2: "gun empty", 3: "pain", 4: "footstep", 5: "door", 6: "impact", 7: "die",
         8: "strangled", 9: "silent shot"}

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(headless.ini_set(base, "Noise", {"Enabled": "1"}))
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[asi], sound=True)
    def types():
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_noise_types\x00")))
        return np.array(struct.unpack("<20I", g.p.read(base, 80)), dtype=np.int64) if base else None
    def by_someone():
        h = np.array(g.hero_pos())
        cs = [np.array(g.char_pos(t)) for t in g.characters()]
        c = min((c for c in cs if np.linalg.norm(c - h) > 50), key=lambda c: np.linalg.norm(c - h))
        tc.move(g, g.hero(), tuple(float(x) for x in c + np.array([300.0, 5.0, 0]))); tc.run(g, 0.5)
    def rises(a, b, label):
        d = b - a
        out = ["%s %d (47: %d)" % (NAMES[t], d[t], d[10 + t]) for t in range(10) if d[t] or d[10 + t]]
        print("%s: %s" % (label, ", ".join(out) if out else "nothing"))
        return d
    ok = False
    try:
        tc.run(g, 1.0)
        tc.to_mission(g); tc.run(g, 2.0)
        g.cmd("giveall"); tc.run(g, 1.0)
        import test_quick_items as Q
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        held = None
        for k in range(40):
            g.press("pagedown"); g.step(3)
            try: held = Q.bar_row(g)[1]
            except Exception: held = None
            if held and held.lower().startswith(("gun", "sub")): break
        u32 = headless.u32
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        tc.run(g, 1.0)
        print("in hand: %s" % held)
        by_someone(); t0 = types()
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        tc.run(g, 1.5); t1 = types()
        d = rises(t0, t1, "fire")
        ok = t0 is not None and d[11] > 0
        by_someone(); t2 = types()
        g.press("drop"); tc.run(g, 2.5); t3 = types()
        rises(t2, t3, "drop")
    finally:
        g.close()
    print("baseline (a shot from 47 reaches someone): %s" % ("ok" if ok else "FAIL"))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
