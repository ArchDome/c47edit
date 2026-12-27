"""Automated headless test: peek through a keyhole (feature `keyhole`, c47menu keyhole.rs; owner 12-23).

C1_4 test copy with 47 placed in the garden in front of the meeting-room door (test_door_guard's DOOR, a closed
DDoor at x -4776; the door's normal runs along +x). c47menu copied with the test install's ini + [Keyhole] Enabled=1.
Angles here are the way he FACES: 0 = +x (the door), 90 = +z. That is hero_yaw + 180: row 0 of his matrix points
backwards (test_syringe.place_live). Until 12-24 this test used hero_yaw itself, so it stood him with his BACK to the
door, and the plugin had the same mistake: green here, dead for a player (tasks/notes/fable-weapons-1224.md 1).
0. Back to the door (180 deg): no door in range and K does nothing.
1. In range: c47menu_keyhole[12] names a door (the prompt's check) facing it from ~75 cm.
2. K: the peek starts (keyhole[0] = 1); the camera the set call carries ([16..19]) is past the door plane
   (x > door x + 10) and within 1 m of the door in y / z; frames are being set.
3. The far room draws: inside the keyhole the picture has detail (std of the grey values > 6, not one colour: a void
   or an unrendered room is flat), it differs from the third-person picture before the peek, and outside the hole the
   mask is black (mean < 12).
4. Look clamp: mouse right 3000 counts -> yaw +25.0, left 6000 -> -25.0, down 3000 -> pitch -15.0; 47 is not turned by
   the look (his yaw within 4 deg of where he faced).
5. W (forward) ends it (reason 2): keyhole[0] = 0, the camera back on 47's side of the door. (47's position is not
   judged here: the W press that ends the peek may move him.)
6. K again peeks, K again ends it (reason 1).
Review fixes (12-23), each with its own MUTATE switch:
7. HUD: hidden while peeking (c47menu_hud_off bit 0), back after.                       mutate HideHud=0
8. Hitman.cfg movement keys: TurnLeft (key 1 in the test cfg, not in the old W A S D list) ends it.  MoveKeysFromCfg=0
9. Hurt: 47's health going down ends it (reason 8).                                    mutate EndOnHurt=0
10. Wall ray: Past set to 30 m: the camera stops 15 cm in front of the room's far wall (ray hit > 0, past < 29.8 m).  WallCheck=0
11. Panel normal: at the axis-aligned patdown door (C1_4 DDoor01_00, 47 teleported to the brothel side), facing 35 deg off
    its normal = no door in range and K does nothing (the old 8-direction snap took the 45 deg diagonal); 10 deg off =
    a peek straight along the axis (normal (0, +1)).                                    mutate Diagonals=1
13. Prompt under a menu: at the door the prompt draws; the console key (scan 0x29; Esc has no pause menu in a level
    loaded from the command line, see test_esc_menu) clears the door in range and the prompt stops drawing
    (keyhole[31] frames unchanged); the console key again brings it back.  mutate PromptClear=1->0
    (Antigravity review of b31f9392: the prompt stayed over the pause menu, laptop, save screen, console, cutscenes.)
14. One camera set per frame: while peeking, frames set ([9]) per overlay frame ([20]) ~ 1 in the default view and in
    first person (F1), and the first-person peek camera is past the door. (Antigravity nit 12-23: fp_record AND fp_clamp
    both set the peek in first person.)                                                  mutate FpTwice=1
12. Load (informational, not judged): F5, peek, F9 - the peek must end (reason 9) when the load starts.
MUTATE: [Keyhole] Sabotage=1 (the camera never moves) -> step 2 fails; the switches above fail their steps.
Muted, hidden desktop. python tests/test_keyhole.py
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import headless, testcopy
from test_checkpoint import move, run

MUTATE = [("ini", "c47menu", "Keyhole", "Sabotage", "1"), ("ini", "c47menu", "Keyhole", "HideHud", "0"),
          ("ini", "c47menu", "Keyhole", "MoveKeysFromCfg", "0"), ("ini", "c47menu", "Keyhole", "EndOnHurt", "0"),
          ("ini", "c47menu", "Keyhole", "WallCheck", "0"), ("ini", "c47menu", "Keyhole", "Diagonals", "1"),
          ("ini", "c47menu", "Keyhole", "PromptClear", "0"), ("ini", "c47menu", "Keyhole", "FpTwice", "1"),
          ("ini", "c47menu", "Keyhole", "SpottedAbsolute", "1")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "keyhole_plugins")
OUT = os.path.join(TOOLS, "test-results", "keyhole")
DOOR = np.array([-4776.0, 279.0, 4126.0])          # DDoor of the meeting room (test_door_guard)
FLOOR = 13.0                                        # the garden's ground (47's y at the bodyguard's post)
START = (DOOR[0] - 75.0, FLOOR, DOOR[2])
PAT_DOOR = np.array([3300.0, 155.0, 1670.0])        # C1_4 DDoor01_00 (test_patdown's DOOR): rows on the world axes
PAT_SPOT = (3300.0, 5.0, 1595.0)                    # its brothel side (the street side is the pimp's frisk box, which
                                                    # turns 47 round - run 12-23), the normal +z (facing +90)

def build(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.place_hero(p, np.array(START))

def plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(os.path.dirname(TOOLS), "build", "Hitman Codename 47 TEST", "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    out, skip = [], False
    for l in text.splitlines():                     # drop an old [Keyhole] section
        t = l.strip()
        if t.startswith("[") and t.endswith("]"): skip = t.lower() == "[keyhole]"
        if not skip: out.append(l)
    out += ["[Keyhole]", "Enabled=1", "Key=75", "Fov=40", "YawMax=25", "PitchMax=15", "SpottedPercent=50", "EndOnHurt=1"]
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write("\n".join(out) + "\n")
    return os.path.join(PLUG, "c47menu.asi")

def facing(g):
    """The way 47 faces, degrees -180..180 (0 = +x, 90 = +z): opposite to hero_yaw (row 0 points backwards)."""
    return (g.hero_yaw() + 360) % 360 - 180

def face(g, deg):
    """Turn 47 to face `deg` (as facing()) by rotating his matrix about the vertical (vfunc 0x5a0, as
    test_checkpoint.move); c47turn's free look follows a jump of his heading."""
    h = g.hero(); m = np.array(struct.unpack("<9f", g.p.read(h + 0x8c4, 36))).reshape(3, 3)
    d = np.radians(deg - facing(g)); c, s = np.cos(d), np.sin(d)
    m2 = m.copy(); m2[:, 0] = m[:, 0] * c - m[:, 2] * s; m2[:, 2] = m[:, 0] * s + m[:, 2] * c
    bm = g.remote.alloc(struct.pack("<9f", *m2.ravel()) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *g.hero_pos()) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)

def main():
    path, rel = headless.cached_level("C1_HongKong", build, key=("keyhole", START), depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
    asi = plugin(); os.makedirs(OUT, exist_ok=True)
    res = {}
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi], timeout=200)
    try:
        g.KEYS["k"] = (0x4B, 0x25)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        kh = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_keyhole\x00")))
        if not kh: print("FAIL: no c47menu_keyhole export"); sys.exit(1)
        def st():
            u = struct.unpack("<32I", g.p.read(kh, 128)); f = struct.unpack("<32f", g.p.read(kh, 128))
            return u, f
        g.advance(5.0)
        # 0. his back to the door: nothing
        face(g, 180.0); g.advance(1.0); run(g, 0.6); g.advance(0.3)
        back = st()[0][12]; g.press("k"); g.advance(0.5); on_back = st()[0][0]
        print("back to the door: facing %.1f, door in range %#x, K -> peek %d" % (facing(g), back, on_back))
        g.shot(os.path.join(OUT, "0_back_to_door.png"))
        res["back_nothing"] = back == 0 and on_back == 0
        if on_back: g.press("k"); g.advance(0.5)
        move(g, g.hero(), START); g.advance(0.8)
        face(g, 0.0); g.advance(1.0); run(g, 0.6); g.advance(0.3)
        h0 = np.array(g.hero_pos()); u, f = st()
        print("47 %s facing %.1f; doors listed %d, door in range %#x (on %d, draw frames %d, in mission %d, checks %d)"
              % (np.round(h0).tolist(), facing(g), u[10], u[12], u[21], u[20], u[22], u[23]))
        res["in_range"] = u[12] != 0
        set0 = u[9]                                  # frames the peek set the camera so far (cumulative)
        before = np.asarray(g.shot(os.path.join(OUT, "1_before.png")).convert("L"), float)
        cam0 = np.array(f[16:19])
        g.press("k"); g.advance(0.5)
        u, f = st(); cam = np.array(f[16:19])
        print("peek: on %d, door %#x, normal (%.2f, %.2f), camera %s (before %s), frames set %d"
              % (u[0], u[11], f[13], f[14], np.round(cam).tolist(), np.round(cam0).tolist(), u[9]))
        if u[11]:
            geo = g.p.u32(u[11] + 0x91); m = g.remote.alloc(bytes(64)); pp = g.remote.alloc(bytes(16))
            g.remote.call(g.p.u32(g.p.u32(geo) + 0x190), (m, pp), this=geo)
            print("  door %s at %s, rows %s" % (g.p.cstr(g.p.u32(geo + 0x34), 48), np.round(struct.unpack("<3f", g.p.read(pp, 12))).tolist(),
                  np.round(struct.unpack("<9f", g.p.read(m, 36)), 2).tolist()))
        res["peek_on"] = u[0] == 1 and u[9] > set0   # on, and frames are being set
        res["camera_past_door"] = bool(cam[0] > DOOR[0] + 10 and abs(cam[2] - DOOR[2]) < 100 and abs(cam[1] - (FLOOR + 100)) < 60)
        img = g.shot(os.path.join(OUT, "2_peek.png")); a = np.asarray(img.convert("L"), float)
        if a.shape != before.shape:                 # (the shot trims black edges: pad back to the full frame)
            b = np.zeros_like(before); b[:a.shape[0], :a.shape[1]] = a[:before.shape[0], :before.shape[1]]; a = b
        H, W = a.shape
        hole = a[int(H * 0.25):int(H * 0.45), int(W * 0.42):int(W * 0.58)]     # the round part of the keyhole
        rim = np.concatenate([a[:, :int(W * 0.12)].ravel(), a[:, int(W * 0.88):].ravel()])
        diff = float(np.abs(a - before)[int(H * 0.25):int(H * 0.45), int(W * 0.42):int(W * 0.58)].mean())
        print("picture: hole std %.1f mean %.1f, differs from before by %.1f, mask edges mean %.1f" % (hole.std(), hole.mean(), diff, rim.mean()))
        res["far_room_drawn"] = hole.std() > 6 and diff > 8
        res["mask_black"] = rim.mean() < 12
        g.turn(3000); g.advance(0.3); y1 = st()[1][4]
        g.turn(-6000); g.advance(0.3); y2 = st()[1][4]
        g.turn(0, 3000); g.advance(0.3); p1 = st()[1][5]
        g.shot(os.path.join(OUT, "3_look_left_down.png"))
        print("look: right -> yaw %.2f, left -> %.2f, down -> pitch %.2f; 47 facing %.1f" % (y1, y2, p1, facing(g)))
        res["clamp"] = abs(y1 - 25) < 0.01 and abs(y2 + 25) < 0.01 and abs(p1 + 15) < 0.01
        res["hero_not_turned"] = abs(facing(g)) < 4
        g.hold("forward", 0.3); g.advance(0.5)
        u, f = st(); cam = np.array(f[16:19])
        print("forward: on %d, reason %d, camera %s" % (u[0], u[8], np.round(cam).tolist()))
        res["move_ends"] = u[0] == 0 and u[8] == 2 and cam[0] < DOOR[0]
        g.advance(1.0)
        g.press("k"); g.advance(0.4); on = st()[0][0]
        g.press("k"); g.advance(0.4); u, f = st()
        print("K twice: on %d then %d, reason %d; peeks %d, ends %d" % (on, u[0], u[8], u[6], u[7]))
        res["key_toggles"] = on == 1 and u[0] == 0 and u[8] == 1
        call = lambda nm, *a: g.plugin_call(asi, nm, a)
        def reset(pos=START, deg=0.0):
            if st()[0][0]: call("c47menu_keyhole_do", 2); g.advance(0.3)     # a peek left over from a failed step
            move(g, g.hero(), pos); g.advance(0.8); face(g, deg); g.advance(0.8)
        # 7. HUD hidden while peeking
        reset(); g.press("k"); g.advance(1.0)
        hud_in = call("c47menu_hud_off", 2) & 1; u, f = st()
        print("HUD: peeking %d, hidden by the peek %d, HUD off %d; door geometry vtable %#x" % (u[0], u[28], hud_in, u[29]))
        g.press("k"); g.advance(1.0); hud_out = call("c47menu_hud_off", 2) & 1
        print("HUD after: off %d" % hud_out)
        res["hud_hidden"] = u[0] == 1 and hud_in == 1 and hud_out == 0
        # 8. a Hitman.cfg movement key not in the old list
        reset(); g.press("k"); g.advance(0.5); on = st()[0][0]
        g.press("turnleft"); g.advance(0.5); u, f = st()
        print("cfg key (TurnLeft): on %d -> %d, reason %d, movement keys read %d" % (on, u[0], u[8], u[25]))
        res["cfg_move_key"] = on == 1 and u[0] == 0 and u[8] == 2
        # 9. hurt
        reset(); g.press("k"); g.advance(0.5); on = st()[0][0]
        h = g.hero(); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        g.p.write(h + 0x3024, struct.pack("<i", hp - 10)); g.advance(0.3); u, f = st()
        print("hurt (hp %d -> %d): on %d -> %d, reason %d" % (hp, hp - 10, on, u[0], u[8]))
        g.p.write(h + 0x3024, struct.pack("<i", hp))
        if u[0]: g.press("k"); g.advance(0.3)
        res["hurt_ends"] = on == 1 and u[0] == 0 and u[8] == 8
        # 10. the wall ray: Past 30 m
        reset(); call("c47menu_keyhole_do", 1000 + 3000); g.press("k"); g.advance(0.5); u, f = st()
        cam = np.array(f[16:19])
        print("Past 3000: on %d, wall hit %.0f cm past the door, camera %.0f cm past it at %s" % (u[0], f[26], f[27], np.round(cam).tolist()))
        g.shot(os.path.join(OUT, "4_far_wall.png"))
        res["wall_ray"] = u[0] == 1 and f[26] > 0 and 0 < f[27] < 2980
        g.press("k"); g.advance(0.3); call("c47menu_keyhole_do", 1000 + 30)
        # 11. the panel normal at an axis-aligned door
        reset(PAT_SPOT, 90.0 + 35.0)
        for _ in range(16):                         # his heading settled at the 35 deg (merged build 12-23: one read
            if abs(facing(g) - 125.0) < 1: break     # said in range while K found no door)
            g.advance(0.25)
        run(g, 0.6)                                 # wall time: the prompt's 200 ms check runs on GetTickCount
        samples = []
        for _ in range(4):
            g.advance(0.3); samples.append((round(facing(g), 1), st()[0][12]))
        print("patdown door, 35 deg off: (facing, door in range) %s" % samples)
        # (lockstep runs faster than the wall clock: without the run() above the first reads still held the value from
        # before the turn - runs 12-23: in range, in range, 0, 0)
        in35 = max(x[1] for x in samples); g.press("k"); g.advance(0.5); u, f = st(); on35 = u[0]
        print("patdown door, 35 deg off: 47 %s facing %.1f, door in range %#x, peek %d, normal (%.2f, %.2f)"
              % (np.round(g.hero_pos()).tolist(), facing(g), in35, on35, f[13], f[14]))
        if on35: g.press("k"); g.advance(0.3)
        face(g, 90.0 + 10.0); g.advance(1.0)
        g.press("k"); g.advance(0.5); u, f = st()
        print("patdown door, 10 deg off: facing %.1f, peek %d, door %#x, normal (%.3f, %.3f), camera %s"
              % (facing(g), u[0], u[11], f[13], f[14], np.round(f[16:19]).tolist()))
        g.shot(os.path.join(OUT, "5_patdown_door.png"))
        res["panel_normal"] = in35 == 0 and on35 == 0 and u[0] == 1 and abs(f[13]) < 0.01 and f[14] > 0.99
        if u[0]: g.press("k"); g.advance(0.3)
        # 13. the prompt goes away under the console (on the wall clock, in case the console holds lockstep time)
        import ctypes
        con = lambda: ctypes.windll.user32.PostMessageW(g.hwnd, 0x0100, 0xC0, 1 | (0x29 << 16))
        reset(); g.advance(0.5); u0 = st()[0]
        con(); run(g, 1.0); u1 = st()[0]; run(g, 1.0); u2 = st()[0]
        g.shot(os.path.join(OUT, "6_console.png"))
        con(); run(g, 1.0); g.advance(0.5); u3 = st()[0]
        print("prompt: at the door in range %#x frames %d; console in range %#x, frames %d -> %d; closed in range %#x frames %d"
              % (u0[12], u0[31], u1[12], u1[31], u2[31], u3[12], u3[31]))
        res["prompt_menu"] = u0[12] != 0 and u1[12] == 0 and u2[31] == u1[31] and u3[12] != 0 and u3[31] > u2[31]
        # 14. one camera set per frame, default view and first person
        def per_frame():
            a = st()[0]; g.advance(1.0); b = st()[0]
            return (b[9] - a[9]) / max(1, b[20] - a[20]), b[0], b[20] - a[20]
        reset(); g.press("k"); g.advance(0.5); r_def, on_def, n_def = per_frame()
        if st()[0][0]: g.press("k"); g.advance(0.3)
        g.press("f1"); g.advance(2.0)
        reset(); g.press("k"); g.advance(0.5); r_fp, on_fp, n_fp = per_frame(); cam = np.array(st()[1][16:19])
        g.shot(os.path.join(OUT, "7_first_person_peek.png"))
        if st()[0][0]: g.press("k"); g.advance(0.3)
        g.press("f1"); g.advance(2.0)
        print("camera sets per frame while peeking: default view %.2f (on %d, %d frames), first person %.2f (on %d, %d frames), "
              "first-person camera %s" % (r_def, on_def, n_def, r_fp, on_fp, n_fp, np.round(cam).tolist()))
        res["once_per_frame"] = bool(on_def and on_fp and 0.7 < r_def < 1.3 and 0.7 < r_fp < 1.3 and cam[0] > DOOR[0] + 10)
        # 15. watched (playtest 043: K = a flash and back, with the meter already full)
        sus = lambda s: call("c47menu_keyhole_do", 2000000 + int(s * 1000))
        reset(); sus(1.0); g.press("k"); g.advance(1.5); full = st()[0][0]
        g.press("k"); g.advance(0.5); sus(0.2); g.press("k"); g.advance(0.5); low = st()[0][0]
        sus(0.6); g.advance(0.3); mid = st()[0][0]; sus(0.75); g.advance(0.3); u = st()[0]
        g.shot(os.path.join(OUT, "8_spotted_line.png")); sus(1.001)
        print("watched: meter full before K -> peek %d; 20 %% -> peek %d, up to 60 %% -> %d, up to 75 %% -> %d, reason %d" % (full, low, mid, u[0], u[8]))
        res["watched"] = full == 1 and low == 1 and mid == 1 and u[0] == 0 and u[8] == 5
        # 16. a second guard (review 12-25): the first is alarmed already, a new one sees 47 -> the peek ends all the same
        sus2 = lambda s: call("c47menu_keyhole_do", 3000000 + int(s * 1000))
        reset(); sus(0.9); sus2(0.0); g.press("k"); g.advance(0.8); a = st()[0][0]
        sus2(0.3); g.advance(0.3); b = st()[0][0]; sus2(0.7); g.advance(0.3); u = st()[0]; sus2(0.0); sus(1.001)
        print("second guard: first at 90 %% -> peek %d; second at 30 %% -> %d, at 70 %% -> %d, reason %d" % (a, b, u[0], u[8]))
        res["second_guard"] = a == 1 and b == 1 and u[0] == 0 and u[8] == 5
        g.advance(1.0)
        # 12. load (informational)
        try:
            g.KEYS["f5"] = (0x74, 0x3F); g.KEYS["f9"] = (0x78, 0x43)
            reset(); g.press("f5"); g.advance(1.5)
            g.press("k"); g.advance(0.5); on = st()[0][0]
            g.press("f9")
            for _ in range(40):
                g.advance(0.25)
                if st()[0][0] == 0: break
            u, f = st()
            print("load (informational): peek %d, F9 -> peek %d, reason %d (9 = load), checkpoint %#x"
                  % (on, u[0], u[8], call("c47menu_checkpoint")))
        except Exception as e:
            print("load (informational): not run (%s)" % e)
    finally:
        g.close()
    for k_, v in res.items(): print("  %-18s %s" % (k_, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 19
    print("%s: keyhole peek (%d/%d checks)" % ("PASS" if ok else "FAIL", sum(res.values()), len(res)))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
