"""Automated headless test: Focus (the slow-mo bar, owner 12-23; plugins/c47menu slowmo.rs + c47gfx post.rs FocusLook).
Muted, off-screen, 60 fps lockstep. C1_2 started the real way, c47menu with Rating=1 and [SlowMo] Meter=1 from the
build's own ini (so the shipped numbers are what is tested), c47gfx with only [Post] FocusLook=1:
  1. the shipped refill table is twice the old one: Kill 30, Headshot 70, Takedown 60, Objective 120 (read back from
     the c47menu.ini the build wrote) and Regen 45 / 150 / 0 s.
  2. passive refill by difficulty, in game time (the mission clock RR_StPlayMs, so the fps doesn't matter):
     Easy fills an empty bar at 100 % / 45 s, Normal at 100 % / 150 s, Professional not at all.
  3. regen pauses while Focus is in use (bullet time).
  4. the look: c47gfx's Focus amount is 0 before, 1.0 during bullet time and 0 after; the picture's centre is bluer
     during it (its blue / red ratio over 6 % above the plain picture's before and after) and back within 3 % of the
     plain picture after. Its colourfulness (max - min channel) is printed, not judged: the Cool look's blue tint adds
     chroma back after its desaturation (post.rs FOCUS_PRESETS, variant 1 Cool), so "less saturated" is not a safe pixel check.
  5. variant screenshots (forced on at one game instant: off, 1 Cool, 2 Drained, 3 Dream) -> tasks/notes/focus-look/.
  6. with a CRT preset on (CrtOnHud=1: a CRT-only pass at each frame's end) the trail still runs: nearly every Focus
     pass gets a fresh history (a4f75b37: that end pass used to clear it every frame, so no trail with any CRT).
  7. the trail is applied last (review 12-23): with Vignette and a CRT in the scene pass (CrtOnHud=0) a still frame
     looks the same with the trail as without it (the old order fed the vignette / scanlines back in every frame:
     edges ~20 % darker, scanlines doubled).
`--stock`: no plugins -> expected FAIL.   exit 0 = pass
"""
import os, shutil, struct, sys, time, configparser
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from PIL import Image
import test_checkpoint as tc
import gfx_common as G

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "focus")
PLUG = os.path.join(OUT, "plugin")
NOTES = os.path.join(os.path.dirname(TOOLS), "tasks", "notes", "focus-look")
MUTATE = [("ini", "c47menu", "SlowMo", "RegenEasy", "0"),       # no Easy regen -> step 2 fails
          ("ini", "c47menu", "SlowMo", "Headshot", "35"),       # the old refill -> step 1 fails
          ("ini", "c47gfx", "Post", "FocusLook", "0"),          # no look -> step 4 fails
          ("env", "C47GFX_FOCUS_HISTFIX", "0"),                 # the pre-a4f75b37 history clear -> step 6 fails
          ("env", "C47GFX_FOCUS_TRAILLAST", "0")]               # the trail inside the composite again -> step 7 fails
headless.Game.KEYS.setdefault("f", (0x46, 0x21))
OLD = {"Kill": 15, "Headshot": 35, "Takedown": 30, "Objective": 60}
WANT_REGEN = {"RegenEasy": 45, "RegenNormal": 150, "RegenPro": 0}


def make_plugins():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    shutil.copy2(os.path.join(G.PLUGINS, "c47gfx.asi"), os.path.join(PLUG, "c47gfx.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "Rating=1\nRatingScreen=1\nRatingCircle=1\nLiveTimer=1\nLiveStats=1\nBulletTimeKey=70\n",
            "[SlowMo]": "Meter=1\nStart=100\nSeconds=3\n"}
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    open(os.path.join(PLUG, "c47gfx.ini"), "w").write("[Post]\nFocusLook=1\nFocusFadeMs=200\n")
    return os.path.join(PLUG, "c47menu.asi"), os.path.join(PLUG, "c47gfx.asi")


def slowmo_ini():
    """[SlowMo] as the plugin will read it (first occurrence of each key wins, like GetPrivateProfileInt)."""
    vals = {}
    sect = None
    for line in open(os.path.join(PLUG, "c47menu.ini"), encoding="latin-1"):
        line = line.strip()
        if line.startswith("["): sect = line[1:-1]; continue
        if sect == "SlowMo" and "=" in line and not line.startswith(";"):
            k, v = line.split("=", 1)
            vals.setdefault(k.strip(), v.strip())
    return vals


def main():
    stock = "--stock" in sys.argv
    menu, gfx = make_plugins()
    g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=[] if stock else [menu, gfx])
    call = (lambda asi, name, *a: -1) if stock else (lambda asi, name, *a: g.plugin_call(asi, name, a))
    s32 = lambda v: struct.unpack("<i", struct.pack("<I", v & 0xffffffff))[0]
    sm = lambda op, v=0: s32(call(menu, "c47menu_slowmo_test", op, v))
    fill = lambda: sm(0, 1) / 10.0
    scale = lambda: sm(2) / 1000.0
    play_s = lambda: call(menu, "c47menu_badass_get", 11) / 1000.0
    look = lambda: call(gfx, "c47gfx_post_focus", 9) & 0x7ff
    res = {}
    os.makedirs(NOTES, exist_ok=True)
    try:
        # 1. the shipped numbers (read back after mutate.py's edits too: what the plugin reads)
        ini = slowmo_ini()
        got = {k: int(ini.get(k, -1)) for k in list(OLD) + list(WANT_REGEN)}
        print("[SlowMo] as shipped: %s" % got)
        res["refills are 2x the old table"] = all(got[k] == 2 * v for k, v in OLD.items())
        res["regen 45 / 150 / 0 s"] = all(got[k] == v for k, v in WANT_REGEN.items())

        tc.to_mission(g); tc.run(g, 3.0)
        tc.wait_limo(g)
        tc.run(g, 3.0)
        # 2. passive refill per difficulty (game time: the mission clock)
        rates = {}
        for diff, name in ((0, "Easy"), (1, "Normal"), (2, "Professional")):
            call(menu, "c47menu_sv_set_difficulty", diff); tc.run(g, 0.3)
            sm(1, 0); sm(5); tc.run(g, 0.1)                  # (the bar's read-back is updated by the next frame)
            t0 = play_s(); f0 = fill()
            tc.run(g, 9.0)
            dt = play_s() - t0; df = fill() - f0
            rate = df / dt if dt > 0 else 0.0
            rates[name] = (dt, df, rate, sm(0, 9))
            print("%-12s game %.2f s: fill %.1f -> %.1f (+%.2f %%), %.3f %%/s = full in %s s (regen counter %.2f, diff %d)"
                  % (name, dt, f0, fill(), df, rate, ("%.0f" % (100.0 / rate)) if rate > 0 else "never",
                     sm(0, 8) / 1000.0, sm(0, 9)))
        def near(name, secs):
            dt, df, rate, d = rates[name]
            return dt > 6.0 and abs(rate - 100.0 / secs) < 0.12 * 100.0 / secs
        res["Easy: empty -> full in 45 s"] = near("Easy", 45)
        res["Normal: empty -> full in 150 s"] = near("Normal", 150)
        res["Professional: no regen"] = rates["Professional"][0] > 6.0 and rates["Professional"][1] == 0.0

        # 3 + 4. bullet time: regen pauses, the look is on; after: off
        call(menu, "c47menu_sv_set_difficulty", 0); tc.run(g, 0.2)
        sm(1, 100); tc.run(g, 0.3)
        tc.run(g, 0.5)
        k_before = look()
        a_off = np.asarray(g.shot(os.path.join(OUT, "plain.png")).convert("RGB"), dtype=np.float64)
        g.press("f"); tc.run(g, 0.4)
        sm(5); r0 = sm(0, 8)
        tc.run(g, 0.4)
        s_on = scale(); k_on = look(); r1 = sm(0, 8)
        a_on = np.asarray(g.shot(os.path.join(OUT, "focus_on.png")).convert("RGB"), dtype=np.float64)
        print("bullet time: scale %.2f, look %.3f (before %.3f), regen during it +%.3f %%, fill %.1f"
              % (s_on, k_on / 1000.0, k_before / 1000.0, (r1 - r0) / 1000.0, fill()))
        res["bullet time runs"] = abs(s_on - 0.1) < 0.01
        res["regen pauses in bullet time"] = r1 == r0
        if abs(scale() - 0.1) < 0.01: g.press("f")
        end = time.time() + 6
        while time.time() < end and scale() < 0.5 and not stock: tc.run(g, 0.1)
        tc.run(g, 0.6)
        k_after = look()
        a_back = np.asarray(g.shot(os.path.join(OUT, "after.png")).convert("RGB"), dtype=np.float64)
        def stats(a):
            h, w = a.shape[:2]
            c = a[h // 5: h * 4 // 5, w // 5: w * 4 // 5]
            mx, mn = c.max(2), c.min(2)
            return c[..., 2].mean() / max(c[..., 0].mean(), 1.0), float((mx - mn).mean())
        (b0, s0), (b1, s1), (b2, s2) = stats(a_off), stats(a_on), stats(a_back)
        print("centre blue/red, colourfulness: plain %.3f %.1f | focus %.3f %.1f | after %.3f %.1f; look after %.3f"
              % (b0, s0, b1, s1, b2, s2, k_after / 1000.0))
        res["look on in bullet time (amount 1)"] = k_on == 1000 and k_before == 0
        res["picture cooler (bluer centre) in bullet time"] = b1 > b0 * 1.06 and b1 > b2 * 1.06
        res["look off after (amount 0, picture back)"] = k_after == 0 and abs(b2 - b0) < 0.03 * b0

        # 5. variants at one game instant (shots run frames with dt = 0)
        if not stock:
            call(gfx, "c47gfx_post_focus", 3)
            g.shot(os.path.join(NOTES, "0_off.png"))
            for n, tag in ((1, "1_cool"), (2, "2_drained"), (3, "3_dream")):
                call(gfx, "c47gfx_post_focus_variant", n); call(gfx, "c47gfx_post_focus", 2)
                g.shot(os.path.join(NOTES, tag + ".png"))
            call(gfx, "c47gfx_post_focus", 3); call(gfx, "c47gfx_post_focus_variant", 1)
            print("variant shots in %s" % NOTES)
        # 6. the trail with a CRT preset over the HUD
        frames = lambda: (call(gfx, "c47gfx_post_focus", 9) >> 12) & 0xfffff
        trails = lambda: call(gfx, "c47gfx_post_focus_trail")
        crt_end = lambda: (call(gfx, "c47gfx_post_crt_hud", 9) >> 8) & 0xffffff
        call(gfx, "c47gfx_post_crt_hud", 1); call(gfx, "c47gfx_post_crt", 1); call(gfx, "c47gfx_post_focus", 2)
        tc.run(g, 0.3)
        f0, t0, e0 = frames(), trails(), crt_end()
        tc.run(g, 1.5)
        f1, t1, e1 = frames(), trails(), crt_end()
        if not stock: g.shot(os.path.join(OUT, "focus_crt.png"))
        call(gfx, "c47gfx_post_focus", 3); call(gfx, "c47gfx_post_crt", 0)
        print("CRT 1 + CrtOnHud: Focus passes %d, with a trail %d, CRT end passes %d" % (f1 - f0, t1 - t0, e1 - e0))
        res["CRT on the HUD ran"] = e1 - e0 > 10
        res["trail runs with a CRT on"] = f1 - f0 > 10 and (t1 - t0) >= 0.9 * (f1 - f0)
        # 7. still frame (shots run frames with dt = 0), Vignette + CRT 1 in the scene pass: trail 0 vs the variant's
        def still(tag, n=3):
            for i in range(n): img = g.shot(os.path.join(OUT, tag + ".png"))
            return np.asarray(Image.open(os.path.join(OUT, tag + ".png")).convert("RGB"), dtype=np.float64)
        call(gfx, "c47gfx_post_crt_hud", 0); call(gfx, "c47gfx_post_set", 0x100); call(gfx, "c47gfx_post_crt", 1)
        call(gfx, "c47gfx_post_focus_trail_set", 0); call(gfx, "c47gfx_post_focus", 2)
        a_nt = still("trail0_vig_crt")
        call(gfx, "c47gfx_post_focus_trail_set", 101)
        tr0 = trails(); a_tr = still("trail_vig_crt", 4); tr1 = trails()
        call(gfx, "c47gfx_post_focus", 3); call(gfx, "c47gfx_post_crt", 0); call(gfx, "c47gfx_post_set", 0)
        call(gfx, "c47gfx_post_crt_hud", 1)
        h, w = a_nt.shape[:2]
        band = np.zeros((h, w), bool); band[h // 10: h * 9 // 10, : w // 8] = True; band[h // 10: h * 9 // 10, -w // 8:] = True
        e_nt, e_tr = a_nt[band].mean(), a_tr[band].mean()
        c_nt = a_nt[h // 3: h * 2 // 3, w // 3: w * 2 // 3].mean(); c_tr = a_tr[h // 3: h * 2 // 3, w // 3: w * 2 // 3].mean()
        diff = float(np.abs(a_tr - a_nt).mean())
        print("still, Vignette + CRT in the scene pass: edges %.1f -> %.1f with the trail, centre %.1f -> %.1f, mean |diff| %.2f, trail passes %d"
              % (e_nt, e_tr, c_nt, c_tr, diff, tr1 - tr0))
        res["trail ran on the still frame"] = tr1 - tr0 > 3
        res["trail adds no extra vignette / scanlines"] = e_tr > 0.97 * e_nt and c_tr > 0.97 * c_nt and diff < 3.0
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
