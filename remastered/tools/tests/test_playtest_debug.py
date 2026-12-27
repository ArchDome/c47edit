"""Automated headless test: PLAYTEST DEBUG MODE (c47menu playtest.rs; ini [Menu] PlaytestDebug=1).

C1_2 (real game, OpenGL, c47menu with PlaytestDebug=1), then:
  1. F12 -> <game>\\Feedback\\001_C1_2_<hhmmss>.png + .json: the PNG is a valid image of the game (not black, 640x480),
     the JSON names the level, has 47's position (within 60 cm of the real one), health 150, the camera mode, the inventory,
     characters within 30 m, events and the mod switches
  2. a guard is killed (Die native) and 47's health lowered: the session log gets "kill" and "hit" events, and a second
     F12 (the next second, snapshot 002) has them in its last-30-s events
  3. Esc (the pause menu is up): F12 still saves, flagged menu_or_laptop_up and with the last clean frame
  4. Ctrl+Shift+F12 = the overlay (Ctrl+F12 alone does nothing): frames drawn, and 47's screen position (the game's camera through the glFrustum /
     glMultMatrixf hooks) lands inside the window; a screenshot with the overlay is kept for the owner
  5. session_<date>.jsonl exists with position lines about once a second, no crash logged
  6. the launch timer (playtest 018): c47menu_pt_uptime = seconds since the game process started (within 5 s of the
     game process's age from Windows GetProcessTimes); snapshot 1's "since_launch" (HH:MM:SS) matches it, and
     every session log line has an "up" time that never goes back. The overlay draws it as "since launch HH:MM:SS".
`--stock`: PlaytestDebug=0 (expected to FAIL: no Feedback files).
"""
import os, sys, json, glob, shutil, struct, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # wall-clock plugin timing (poll / grab intervals), a real menu
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]    # lib.rs:613 = its --stock
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "playtest_debug_plugin")
OUT = os.path.join(TOOLS, "test-results", "playtest_debug")
DIE = 0xfe009c0
headless.Game.KEYS["f12"] = (0x7B, 0x58); headless.Game.KEYS["f2"] = (0x71, 0x3C); headless.Game.KEYS["f11"] = (0x7A, 0x57)
headless.Game.KEYS["d1"] = (0x31, 0x02); headless.Game.KEYS["d2"] = (0x32, 0x03); headless.Game.KEYS["d4"] = (0x34, 0x05)

def settle(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.015)

def sym(g, name):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    return g.remote.call(k, (g.plugin_handles[PLUG_ASI], g.remote.alloc(name.encode() + b"\0")))

def png_ok(path):
    """(width, height, mean brightness) of a PNG we wrote (stored deflate, truecolour), CRCs checked."""
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n": return None
    pos = 8; idat = b""; w = h = 0
    while pos < len(d):
        n = struct.unpack(">I", d[pos:pos + 4])[0]; t = d[pos + 4:pos + 8]; body = d[pos + 8:pos + 8 + n]
        if zlib.crc32(t + body) & 0xffffffff != struct.unpack(">I", d[pos + 8 + n:pos + 12 + n])[0]: return None
        if t == b"IHDR": w, h = struct.unpack(">II", body[:8])
        if t == b"IDAT": idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    if len(raw) != h * (1 + 3 * w): return None
    a = np.frombuffer(raw, dtype=np.uint8).reshape(h, 1 + 3 * w)[:, 1:]
    return w, h, float(a.mean())

def newest(feed, ext, n):
    # not <name>_save.*: a snapshot also copies the newest save, when an earlier test left one in C47Saves (12-24: that json was read)
    f = sorted(p for p in glob.glob(os.path.join(feed, "%03d_*.%s" % (n, ext))) if "_save." not in os.path.basename(p))
    return f[-1] if f else None

PLUG_ASI = os.path.join(PLUG, "c47menu.asi")

def proc_age(g):
    """Seconds since the test game's process was created (Windows GetProcessTimes on its handle)."""
    import ctypes
    k = ctypes.windll.kernel32; c, e, kt, ut, now = (ctypes.c_uint64() for _ in range(5))
    k.GetProcessTimes(ctypes.c_void_p(int(g.hproc)), ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut))
    k.GetSystemTimeAsFileTime(ctypes.byref(now))
    return (now.value - c.value) / 1e7

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    shutil.copy2(ASI, PLUG_ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=%d\n" % (0 if stock else 1))
    feed = os.path.join(headless.GAME, "Feedback")
    if os.path.isdir(feed): shutil.rmtree(feed)
    g = headless.Game("C1_2", cmds=["god 1"], lock=True, timeout=150, plugins=[PLUG_ASI])
    checks = {}
    try:
        g.advance(12.0); g.hold("forward", 1.0); settle(g, 2.5)                # the limo scene is over; keys work
        pt = sym(g, "c47menu_pt") if not stock else 0
        rd = lambda i: struct.unpack("<i", g.p.read(pt + 4 * i, 4))[0] if pt else 0
        h = g.hero(); hp0 = np.array(g.hero_pos())
        # 1. F12
        g.press("f12"); settle(g, 1.0)
        up_now = g.plugin_call(os.path.join(PLUG, "c47menu.asi"), "c47menu_pt_uptime", ()); wall_now = proc_age(g)
        print("  launch timer: plugin %d s, test clock %.1f s" % (up_now, wall_now))
        checks["launch timer counts from the game's start"] = up_now > 5 and abs(up_now - wall_now) < 5
        pj = newest(feed, "json", 1); pp = newest(feed, "png", 1)
        checks["snapshot files written"] = bool(pj and pp)
        if pj and pp:
            j = json.load(open(pj)); im = png_ok(pp)
            print("  snapshot 1: png %s, level %s, build %s, hero %s, camera %s, inventory %d, %d characters, %d events"
                  % (im, j["level"], j["build"], j["hero"].get("pos"), j["hero"].get("camera"), len(j["hero"].get("inventory", [])),
                     len(j["characters_within_30m"]), len(j["events_last_30s"])))
            shutil.copy2(pp, os.path.join(OUT, "snapshot_001.png")); shutil.copy2(pj, os.path.join(OUT, "snapshot_001.json"))
            checks["PNG valid, not black"] = bool(im) and im[2] > 5 and im[0] >= 320
            checks["JSON: level C1_2"] = j["level"] == "C1_2"
            checks["JSON: 47 within 60 cm, health 150"] = (np.linalg.norm(np.array(j["hero"]["pos"]) - np.array(g.hero_pos())) < 60
                                                            and j["hero"]["health"] == 150)
            checks["JSON: inventory, characters, mods, wall clock"] = ("inventory" in j["hero"] and len(j["characters_within_30m"]) > 0
                                                                       and any("PlaytestDebug" in s for s in j["mods"]["c47menu_ini"]) and "wall_clock" in j)
            sl = j.get("since_launch", ""); hms = sl.split(":")
            secs = int(hms[0]) * 3600 + int(hms[1]) * 60 + int(hms[2]) if len(hms) == 3 and all(x.isdigit() for x in hms) else -99
            print("  snapshot 1 since_launch %r (%d s)" % (sl, secs))
            checks["JSON: since_launch HH:MM:SS matches the timer"] = abs(secs - up_now) <= 3
            lk = j.get("look_last_2s", {})                                   # per-frame view deltas (jitter evidence for the owner)
            print("  look_last_2s: %s frames, %s fps, dt %s..%s ms, max dyaw %s cdeg, eye step %s cm" % (lk.get("frames"), lk.get("fps"), lk.get("dt_ms_min"), lk.get("dt_ms_max"), lk.get("max_dyaw_cdeg"), lk.get("max_eye_step_cm")))
            checks["JSON: look_last_2s per-frame deltas"] = (lk.get("frames", 0) > 5 and len(lk.get("per_frame", [])) == lk["frames"] - 1
                                                            and all(len(e) == 4 for e in lk["per_frame"]))
            checks["on-screen toast counter"] = rd(0) == 1
        # 2. a kill and a hit
        tl = [t for t in g.characters() if t != h]
        hp = np.array(g.hero_pos()); near = sorted(tl, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp))
        die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
        killed = near[0]; kname = g.p.cstr(g.p.u32(g.p.u32(killed + 0x44) + 0x34), 60)
        g.remote.call(die, (), this=killed)
        g.p.write(h + 0x3024, struct.pack("<i", 120))
        settle(g, 2.5)
        g.press("f12"); settle(g, 1.0)
        pj2 = newest(feed, "json", 2)
        checks["second snapshot"] = bool(pj2)
        if pj2:
            j2 = json.load(open(pj2)); kinds = [(e["kind"], e["text"]) for e in j2["events_last_30s"]]
            print("  killed %s; events in snapshot 2: %s" % (kname, kinds))
            checks["events: kill + hit"] = any(k == "kill" and kname[:10] in t for k, t in kinds) and any(k == "hit" for k, t in kinds)
            checks["events: the first snapshot is in the log of events"] = any(k == "snapshot" for k, t in kinds)
        # 3. pause menu
        # headless has no menu pointer: the test says a menu is up, together with Esc as the game's pointer would. Set 1.5 s
        # after Esc (until Q53), the plugin's 2-s periodic grab could fall in between and keep the dimmed pause menu as the
        # "clean" frame (12-18 08:41 FAIL: brightness 38.95, frame age 47 ms - the same with the old grab order)
        g.p.write(pt + 4 * 15, struct.pack("<i", 1))
        g.press("esc"); settle(g, 1.5)                               # the pause menu darkens the frame
        g.press("f12"); settle(g, 1.0)
        pj3 = newest(feed, "json", 3); pp3 = newest(feed, "png", 3)
        checks["snapshot over the pause menu"] = bool(pj3 and pp3)
        if pj3 and pp3:
            j3 = json.load(open(pj3)); im3 = png_ok(pp3)
            print("  snapshot 3 (pause menu): menu flag %s, frame age %s ms, png %s" % (j3["menu_or_laptop_up"], j3["frame_age_ms"], im3))
            shutil.copy2(pp3, os.path.join(OUT, "snapshot_003_menu.png"))
            checks["menu flagged, the clean (undimmed) frame kept"] = j3["menu_or_laptop_up"] is True and im3 is not None and 0 < j3["frame_age_ms"] < 6000 and im3[2] > 44
        # 3b. a menu up for long (the debrief laptop): the old clean frame is stale, so the screen as it is now (playtest 031)
        settle(g, 9.0); g.press("f12"); settle(g, 1.0)
        pj3b = newest(feed, "json", 4)
        if pj3b:
            j3b = json.load(open(pj3b))
            print("  snapshot 4 (menu up 10 s): frame age %s ms" % j3b["frame_age_ms"])
        checks["menu up > 8 s: a fresh frame, not a stale one"] = bool(pj3b) and json.load(open(pj3b))["frame_age_ms"] < 1500
        g.p.write(pt + 4 * 15, struct.pack("<i", 0)); g.press("esc"); settle(g, 2.0)   # Esc closes it
        # 4. overlay
        g.key_down("ctrl"); g.step(3); g.press("f12"); g.step(3); g.key_up("ctrl"); settle(g, 1.0)
        frames_ctrl_only = rd(4)
        print("  Ctrl+F12 alone: %d overlay frames" % frames_ctrl_only)
        checks["Ctrl+F12 alone does not show the overlay"] = frames_ctrl_only == 0
        g.key_down("ctrl"); g.key_down("run"); g.step(3); g.press("f12"); g.step(3); g.key_up("run"); g.key_up("ctrl"); settle(g, 1.5)
        frames = rd(4); sx, sy = rd(7) / 10.0, rd(8) / 10.0
        print("  overlay: %d frames, hero on screen at (%.1f, %.1f), hooks %d, camera seen %d, frustum calls %d" % (frames, sx, sy, rd(6), rd(11), rd(14)))
        g.shot(os.path.join(OUT, "overlay.png"))
        checks["overlay drawn"] = frames > 5
        checks["camera: glFrustum hook installed, frustum seen"] = rd(6) == 1 and rd(11) == 1
        checks["47 projects inside the window"] = 0 <= sx <= 640 and 0 <= sy <= 480 and rd(7) != -1
        # 5. round 2: script prints, script states, the debug views menu (Ctrl+F11)
        p2 = sym(g, "c47menu_pt2") if not stock else 0
        rd2 = lambda i: struct.unpack("<i", g.p.read(p2 + 4 * i, 4))[0] if p2 else 0
        def mean_diff(a, b):
            from PIL import Image
            A = np.asarray(Image.open(a).convert("L"), dtype=float); B = np.asarray(Image.open(b).convert("L"), dtype=float)
            return float(np.abs(A - B).mean())
        base = os.path.join(OUT, "views_0_base.png"); g.shot(base)
        g.key_down("ctrl"); g.step(3); g.press("f11"); g.step(3); g.key_up("ctrl"); settle(g, 0.5)
        menu_up = rd2(6)
        g.press("d1"); settle(g, 1.0); wire = os.path.join(OUT, "views_1_wireframe.png"); g.shot(wire)
        mask1, a075 = rd2(2), rd2(3)
        g.press("d1"); settle(g, 1.0)
        mask2, a075b = rd2(2), rd2(3)
        g.press("d2"); settle(g, 1.0); thru = os.path.join(OUT, "views_2_through_walls.png"); g.shot(thru)
        g.press("d2"); settle(g, 0.5); g.press("d4"); settle(g, 0.5); g.press("d4"); settle(g, 0.5)
        g.press("esc"); settle(g, 0.5)
        dw, dt = mean_diff(base, wire), mean_diff(base, thru)
        print("  debug menu: open %d, mask after T %d (ip_debug bits %#x), after T again %d (ip_debug bits %#x); picture change: wireframe %.1f, through walls %.1f; closed %d"
              % (menu_up, mask1, a075, mask2, a075b, dw, dt, rd2(6)))
        checks["debug menu: Ctrl+F11 opens it"] = menu_up == 1
        checks["debug views: T = wireframe (the picture changes), again = off, ip_debug back to 0"] = mask1 == 1 and dw > 3 and mask2 == 0 and a075b == 0
        checks["debug views: Y changes the picture too"] = dt > 1.0
        checks["debug menu: Esc closes it"] = rd2(6) == 0
        print("  log state %d; script / log lines captured %d, script state changes logged %d, scene value changes %d" % (rd2(1), rd2(0), rd2(4), rd2(5)))
        checks["engine log: the log gates are patched and lines arrive"] = rd2(1) == 2 and rd2(0) > 0
        jx = json.load(open(newest(feed, "json", 2)))
        checks["JSON: characters have a script state"] = any(c.get("script_state") for c in jx["characters_within_30m"])
        # 6. the session log
        logs = glob.glob(os.path.join(feed, "session_*.jsonl"))
        lines = [json.loads(l) for l in open(logs[0], encoding="latin-1")] if logs else []
        pos = [l for l in lines if l.get("e") == "pos"]
        print("  session log: %d lines, %d position lines, kinds %s" % (len(lines), len(pos), sorted({l.get("e") for l in lines})))
        checks["session log: positions about every second"] = len(pos) >= 8
        ups = []
        for l in lines:
            u = str(l.get("up", "")).split(":")
            ups.append(int(u[0]) * 3600 + int(u[1]) * 60 + int(u[2]) if len(u) == 3 and all(x.isdigit() for x in u) else -1)
        print("  session log up times: first %s, last %s" % (lines[0].get("up") if lines else None, lines[-1].get("up") if lines else None))
        checks["session log: every line has an 'up' time, never going back"] = bool(ups) and min(ups) >= 0 and all(b >= a for a, b in zip(ups, ups[1:]))
        checks["session log: kill, hit, snapshot, no crash"] = ({"kill", "hit", "snapshot"} <= {l.get("e") for l in lines} and "crash" not in {l.get("e") for l in lines})
    except Exception as e:
        import traceback; traceback.print_exc(); checks["no exception"] = False
    finally:
        g.close()
    bad = [k for k, v in checks.items() if not v]
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if not bad else "FAIL: " + "; ".join(bad))
    return 0 if not bad else 1

if __name__ == "__main__":
    sys.exit(main())
