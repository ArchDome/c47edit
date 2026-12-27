"""Automated headless test: no save while 47 is on a ladder (coordinator 2026-12-26). C1_4, the ladder behind Lei Ling's gate (switch
lei_gate), real keys, Easy.

Before: F5 on a ladder kept a point 52 cm ahead of him, in the wall; after F9 he was in the brickwork and no key moved him
(test_saves_stairs_lead.py --place ladder: 10 of 10).
up     W up the ladder; on the way F5: "Not saved - climb off the ladder first", no new file, he climbs on. Then he hangs still, an autosave
       falls due: no file while he hangs there, written once he is off at the top. F5 as soon as he is off: saved; F9: he stands there and walks.
down   the same backwards down (S), F5 refused half way, saved at the bottom, F9 fine.
off    never "on a ladder" while he walks on the floor before, between and after.
Pictures: tools/test-results/saves_ladder_up.png / _down.png (the line on the screen), _top.png / _bottom.png (after F9).
env C47_PLUGIN_DIR: a folder with other builds of the plugins (one without the refusal: FAIL). RUN_ALONE (saves folder)."""
import glob, hashlib, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [TOOLS, os.path.join(TOOLS, "re"), HERE]
import numpy as np
import headless, foot_probe
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al

RUN_ALONE = True
DIR = os.environ.get("C47_PLUGIN_DIR", os.path.dirname(tc.ASI))
PLUGINS = [os.path.join(DIR, n + ".asi") for n in ("c47menu", "c47turn", "c47hud", "c47gfx")]; ASI = PLUGINS[0]
OUT = os.path.join(TOOLS, "test-results"); MSG_LADDER, MSG_QUICK = 40, 12
FOOT, TOP, FLOOR = (4330.0, 12.0, 4250.0), (4165.0, 712.0, 4250.0), 700.0


def body(g): x, y, z = struct.unpack("<3f", g.p.read(g.p.u32(g.hero() + 0x44) + 8, 12)); return np.array((x, y - 100.0, z))
def held(g): h = g.hero(); return g.p.u32(h + 0x2efe) != 0 or g.p.u32(h + 0x3034) & 0x400 != 0            # the ladder, read without the plugin
def files(): return set(glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True))
def off(a): return (a + 180) % 360 - 180


def turn(g, want):
    k = 30.0
    for _ in range(14):
        e = off((g.hero_yaw() + 180) % 360 - want)
        if abs(e) < 4: return
        px = e * k; n = max(1, int(abs(px) // 300) + 1); y0 = g.hero_yaw()
        for _ in range(n): g.turn(px / n, 0, steps=1); g.step(1)
        g.step(40); d = off(g.hero_yaw() - y0); e2 = off((g.hero_yaw() + 180) % 360 - want)
        if abs(e2) > abs(e) + 1: k = -k
        elif abs(d) > 2: k = max(10.0, min(90.0, abs(px / d))) * (1 if k > 0 else -1)


def main():
    print("c47menu sha1", hashlib.sha1(open(ASI, "rb").read()).hexdigest()[:8], ASI); os.makedirs(OUT, exist_ok=True); shutil.rmtree(ts.SAVES, ignore_errors=True); c = {}
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=600, own_profile=True, plugins=PLUGINS); call = lambda n, *a: g.plugin_call(ASI, n, a)
    msg = lambda: call("c47menu_sv_msg") & 0xff
    def tough(): g._hero = 0; g.cmd("god 1"); g.cmd("invisible 1"); g.p.write(g.hero() + 0x3024, struct.pack("<i", 5000))
    def f5(tag):
        """F5 with whatever key is down: (the message, saved)"""
        n = files(); g.press("f5"); m = 0
        for _ in range(30):
            g.step(1); time.sleep(0.02); m = msg() or m
            if m in (MSG_LADDER, MSG_QUICK) or files() - n: break
        if tag: g.step(2); g.shot(os.path.join(OUT, "saves_ladder_%s.png" % tag))
        for _ in range(20): g.step(1); time.sleep(0.02)
        return m, bool(files() - n)
    def climb(key, half, done):
        """Hold the key; at half height F5, then hang still with an autosave due (only on the way up); on until he is off."""
        g.key_down(key); on = False; res = {}; t0 = g.time()
        while g.time() - t0 < 30:
            g.step(2); p = body(g); on = on or held(g)
            if not res and half(p[1]):
                res["f5"] = f5("up" if key == "forward" else "down"); res["y"] = p[1]; res["flag"] = held(g)
                if key == "forward":
                    g.key_up(key); g.step(30); n = files(); call("c47menu_sv_autosave_now"); tc.run(g, 4.0); res["auto"] = not (files() - n); res["n"] = files(); res["hung"] = held(g); g.key_down(key)
                q = body(g); g.step(40); res["on"] = abs(body(g)[1] - q[1]) > 15
            if on and done(p) and not held(g): break
        g.key_up(key); res["off"] = not held(g) and done(body(g)); print("   ", key, {k: v for k, v in res.items() if k != "n"}, "off at", body(g).round().tolist(), "%.1f s" % (g.time() - t0), flush=True); return res
    def load(tag):
        was = body(g); n = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9"); ok = al.wait_load(g, call, n, "C1_4", True, [0])
        c[tag + ": load done"] = ok
        if not ok: return
        tc.run(g, 3.0); tough(); q = body(g); g.shot(os.path.join(OUT, "saves_ladder_%s.png" % tag)); d = float(np.hypot(*(q - was)[[0, 2]])); m = 0.0
        for k in ("left", "right", "back"): a = body(g); g.hold(k, 1.0); tc.run(g, 0.5); m = max(m, float(np.hypot(*(body(g) - a)[[0, 2]])))
        print("    %s: saved at %s, after F9 %s, then moved %d cm" % (tag, was.round().tolist(), q.round().tolist(), m), flush=True)
        c[tag + ": he stands where he saved"] = d < 100 and abs(q[1] - was[1]) < 40; c[tag + ": he can walk"] = m > 60; c[tag + ": not on a ladder"] = not held(g)
    try:
        al.to_level(g, al.ROW["C1_4"], True); call("c47menu_sv_set_difficulty", 0)
        for _ in range(8):
            if np.abs(g.hero_pos()).sum() > 1 and not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 4.0); g._hero = 0
        tc.run(g, 5.0); tough()
        foot_probe.place(g, g.hero(), FOOT, 0.0); tc.run(g, 1.0); turn(g, 180.0); c["foot: not on a ladder"] = not held(g); m, s = f5(None); c["foot: F5 saves"] = m == MSG_QUICK and s
        r = climb("forward", lambda y: y > 300, lambda p: p[1] > FLOOR - 10 and p[0] < 4200)
        c["up: F5 refused with the line"] = r.get("f5") == (MSG_LADDER, False); c["up: he was on the ladder"] = bool(r.get("flag")); c["up: and climbs on"] = bool(r.get("on"))
        c["up: no autosave while he hangs there"] = bool(r.get("auto") and r.get("hung")); c["up: off at the top"] = r["off"]
        m, s = f5(None); print("    top, F5 right away: message %d, saved %s" % (m, s)); c["top: F5 saves right after the step off"] = s
        tc.run(g, 3.0); c["top: the autosave is written now"] = len(files() - r.get("n", set())) >= 2; m, s = f5(None); c["top: F5 saves"] = m == MSG_QUICK and s; load("top")
        tough(); foot_probe.place(g, g.hero(), TOP, 0.0); tc.run(g, 1.0); turn(g, 180.0)
        r = climb("back", lambda y: y < 400, lambda p: p[1] < 25 and p[0] > 4290)
        c["down: F5 refused with the line"] = r.get("f5") == (MSG_LADDER, False); c["down: he was on the ladder"] = bool(r.get("flag")); c["down: and climbs on"] = bool(r.get("on")); c["down: off at the bottom"] = r["off"]
        m, s = f5(None); print("    bottom, F5 right away: message %d, saved %s" % (m, s)); c["bottom: F5 saves right after the step off"] = m == MSG_QUICK and s; load("bottom")
        try: print("  refusals counted:", call("c47menu_sv_ladder") >> 8)
        except KeyError: pass                                   # an older plugin
    except Exception as e: c["the game goes on (%s: %s)" % (type(e).__name__, str(e)[:300])] = False
    finally: g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in c.items(): print("  %-50s %s" % (k, "ok" if v else "FAIL"))
    good = all(c.values()) and "bottom: he can walk" in c; print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
