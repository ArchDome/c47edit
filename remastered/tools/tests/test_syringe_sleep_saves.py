"""Automated headless test: a syringe sleeper survives a save / load (F6 save screen, c47menu saves.rs + sedative.rs +
tools/rr_sleep.py; tasks/notes/re-weapons-syringe-coin.md).

A load restarts the mission from the INSTALLED level file, so this test patches the worktree's own test install's
C5_1.zip in place (being.sdl: rr_sleep + a test-only "RRDEADSTATE" print at the top of the Dead state) and puts the
original back afterwards. c47menu copied with its own ini: [Syringe] Enabled=1 TargetPolicy=2, [Saves] defaults.
1. C5_1, intro skipped, Easy; the TV-room patient sedated (test_syringe's approach) -> RRSEDATED, body down.
2. F6 -> Enter (save) -> Esc.
3. after the save: he is finished off (the engine's ProjectileHit message from 47: c47menu_syringe_test_hit) ->
   RRSEDKILL + RRDEADSTATE (the world now differs from the save).
4. F6 -> Down -> Enter (load); the briefing laptop's power button starts the mission; the plugin replays the save.
5. after the load: he is asleep again - body down (+0x76e), counted sedated (c47menu_syringe), no RRDEADSTATE since
   the load; 47 takes a gun from the item bar and SHOOTS him: the bullet's own hit (ProjectileHit from 47 with the
   gun and a ray-hit record at the body, see gun_hit) -> RRSEDKILL, RRDEADSTATE, no longer sedated, and the rating
   counts one kill more. --aim: try an aimed shot first.
6. the load keeps the syringe uses left (bughunt-combat.md #1: the load's new CUI refilled them, "2 per mission"
   became "2 per load"): uses left after the load == at the save (1 of 2). [Syringe] KeepOnLoad=0 (the old refill)
   -> FAIL. 9 checks.
"""
import glob, math, os, re, shutil, struct, sys, time, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, testcopy, rr_sleep
import test_syringe as TS
import test_syringe_sleep as SS
import test_checkpoint as tc
import test_saves as ts
import test_saves_ragdoll as rgt

RUN_ALONE = True        # also: patches the TEST install's C5_1.zip in place and empties C47Saves (both put back / cleared at the end)
# tests/mutate.py: TargetPolicy=1 (stock death: no sleeper to save) and [Saves] Enabled=0 (no F6 save screen). The
# core - a loaded sleeper put back in RRSedated (checkpoint.rs sleeper_state) - has no ini switch. KeepOnLoad=0: the
# load refills the syringe (combat-fix).
MUTATE = [("ini", "c47menu", "Syringe", "TargetPolicy", "1"), ("ini", "c47menu", "Saves", "Enabled", "0"),
          ("ini", "c47menu", "Syringe", "KeepOnLoad", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_saves_plugins")
REL = "C5_Sanitarium/C5_1.zip"

def weapon_ref(g):
    """The ref of an item 47 carries whose weapon type is 5 (syringe) or 6 (knife): c47menu_syringe_test_hit needs one."""
    inv = tc.inventory(g)
    for w, nm, _ in inv:
        for o in (w, g.p.u32(w + 0x70)):                 # the wrapper or its model child (the weapon object)
            try: ty = g.p.u32(o + 0xd9)
            except OSError: continue
            if ty in (5, 6): print("   test hit weapon: %s (type %d, %s)" % (nm, ty, "wrapper" if o == w else "+0x70")); return g.p.u32(o - 4)
    print("   no type 5/6 item:", [(nm, g.p.u32(g.p.u32(w + 0x70) + 0xd9) if g.p.u32(w + 0x70) else None) for w, nm, _ in inv][:16])
    return 0

def scene_int(g, name):
    mgr = g.p.u32(g.sysinterface() + 0x59)
    store = g.remote.call(g.p.u32(g.p.u32(mgr) + 0x30), (), this=mgr)
    out = g.remote.alloc(bytes(4))
    g.remote.call(g.p.u32(g.p.u32(store) + 0x9c), (g.remote.alloc(name.encode() + b"\0"), out), this=store)
    return g.p.u32(out)

def gun_hit(g, t):
    """47's held gun hits sleeper t: ProjectileHit through the track-link object's message handler (see main)."""
    # a bullet's block (the projectile's hit, HitmanDlc ~0fdd6a70): [hit record, projectile ref, shooter ref, weapon
    # ref]. The gun branch of 0fdfe170 calls the weapon object's vfuncs 0x4e0 (damage at a distance) and 0x4cc; +0xd9
    # = its type (5 syringe, 6 knife, else a gun).
    # The weapon: the shot routine (0fdb0220) asks the held Item for vfunc 0x4c0 and takes the result's Precision
    # (0x4e4); Item vfunc 0x4c0 (0fdacee0) resolves the ref at Item+0xb9. So the held gun's weapon ref = wrapper+0xb9.
    h = g.hero(); w = g.p.u32(h + 0x4c)
    ref = struct.unpack("<I", g.p.read(w + 0xb9, 4))[0] if w else 0
    gun = g.obj(ref) if ref else 0
    if not gun or g.p.u32(gun + 0xd9) in (5, 6): return "no gun weapon (item %#x, ref %#x, weapon %#x)" % (w, ref, gun)
    dlc = g.p.modules()["hitmandlc.dlc"]
    P = rgt.particles(g, t)
    aim = P.mean(0) if P is not None and np.all(np.isfinite(P)) else np.array(g.char_pos(t)) + [0.0, 20.0, 0.0]
    start = np.array(g.hero_pos()) + [0.0, 140.0, 0.0]
    d = aim - start; n = float(np.linalg.norm(d)) or 1.0
    rec = (struct.pack("<3f", *start) + struct.pack("<3f", *(d / n * 8000.0))).ljust(0x2c, b"\0") + struct.pack("<3f", *aim)
    rec = rec.ljust(0x38, b"\0") + struct.pack("<d", n / 8000.0)
    ray = g.remote.alloc(rec.ljust(0x100, b"\0"))
    blk = g.remote.alloc(struct.pack("<8I", ray, 0, scene_int(g, "HitmanGround"), ref, 0, 0, 0, 0))
    r = g.remote.call(dlc + 0x0fdf34d0 - 0x0fcc0000, (g.p.u32(t + 0x899), blk), this=t)
    try: gname = g.p.cstr(g.p.u32(gun + 0x34), 30)
    except Exception: gname = "?"
    return "weapon ref %#x -> %#x %s type %d, %.0f cm from 47's chest to the body's centre, handler -> %s" % (ref, gun, gname, g.p.u32(gun + 0xd9), n, r)

def main():
    lvl = os.path.join(headless.GAME, *REL.split("/"))
    bak = lvl + ".rrsleep.bak"
    if not os.path.exists(bak): shutil.copy2(lvl, bak)          # a crashed earlier run left the patched one: keep the backup
    shutil.copy2(bak, lvl)
    PLAIN = "--plain" in sys.argv                # bisect: unpatched level, nobody sedated, only the F6 save + load
    # (--nosed: the patched level, nobody sedated)
    if not PLAIN: SS.patch_level(lvl)
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.environ.get("C47_TEST_ASI") or SS.SRC_ASI, os.path.join(PLUG, "c47menu.asi"))   # C47_TEST_ASI: bisect with another build
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Syringe]\nEnabled=1\nUses=2\nTargetPolicy=2\n[Saves]\nEnabled=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    res = {}; logs = []
    # the real route (level list -> briefing laptop -> mission): a load restarts the mission that way, which a level
    # started directly cannot do
    g = headless.Game(None, timeout=240, lock=True, own_profile=True, plugins=[asi], cmds=["god 1", "invisible 1", "giveall"])
    u32 = headless.u32
    def call(n, *a):
        try: return g.plugin_call(asi, n, a)
        except KeyError: return None
    def log():
        new = [l for l in g.take_log() if "RRSED" in l or "RRDEADSTATE" in l]
        for l in new: print("   log:", l.strip())
        logs.extend(new); return new
    def cname(t):
        try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: return "?"
    try:
        g.capture_log(); g.menu_start_level("C5_1")
        def buttons():
            buf = g.remote.alloc(bytes(1024)); nb = call("c47menu_shown_buttons", buf, 1024) or 0
            return "%d %s" % (nb, g.p.read(buf, 1024).split(b"\0")[0].decode("latin-1")[:300])
        print("briefing laptop buttons:", buttons())
        g.briefing_power(); g.advance(8.0)                                              # the laptop's power button
        g.press("esc"); g.advance(3.0)                                                  # the intro cutscene
        for c in ("god 1", "invisible 1", "giveall"): g.cmd(c); g.advance(0.3)
        call("c47menu_sv_set_difficulty", 0)
        lpos, fwd = TS.victim_frame(bak, True)
        byname = {cname(t): t for t in g.characters()}
        victims = [] if PLAIN or "--nosed" in sys.argv else [byname[n] for n in TS.VICTIMS[:1] if n in byname]
        print("in the mission: %d characters, victims %s" % (len(byname), [cname(v) for v in victims]))
        g.shot(os.path.join(OUT, "syringe_saves_start.png"))
        f = np.array([fwd[0], 0.0, fwd[2]]); f /= np.linalg.norm(f)
        import test_quick_items as Q
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        held = None
        for k in range(80):
            if k == 40:                                   # nothing to step through: giveall again (the intro may have eaten it)
                for c in ("god 1", "invisible 1", "giveall"): g.cmd(c); g.advance(0.5)
            g.press("pagedown"); g.step(3)
            try: held = Q.bar_row(g)[1]
            except Exception: held = None
            if held == "PoisonInjection": break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.0)
        print("in hand: %s" % held)
        victim = None; s1 = 0
        for v in victims:
            for off in (90, 0, 180, -90, 45, -45, 135, -135):
                vpos = np.array(g.char_pos(v)); a = math.radians(off)
                d = np.array([f[0] * math.cos(a) - f[2] * math.sin(a), 0.0, f[0] * math.sin(a) + f[2] * math.cos(a)])
                TS.place_live(g, tuple(float(x) for x in vpos - d * 55.0 + np.array([0, 5.0, 0])), math.degrees(math.atan2(d[2], d[0]))); g.advance(0.5)
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
                for _ in range(10):
                    g.advance(0.5); s1 = call("c47menu_syringe") or 0
                    if (s1 >> 8) & 0xff >= 1 or (_ >= 3 and not (s1 >> 16) & 0x7f): break
                print("   strike from %+d: syringe %#x" % (off, s1))
                if (s1 >> 16) & 0x7f: victim = v; break
                g.advance(1.0)
            if victim: break
        g.advance(4.0); log()
        s1 = call("c47menu_syringe") or 0                 # counted once he is down (game time after the strike)
        name = cname(victim) if victim else None
        res["sedated before the save"] = victim is not None and (s1 >> 8) & 0xff == 1 and any("RRSEDATED" in l for l in logs)
        print("sedated: %s" % name)
        # save
        for _try in range(8):                             # C5_1's intro scenes refuse a save (scene_busy) for a while: retry
            g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
            if glob.glob(os.path.join(ts.SAVES, "*.sav")): break
            busy = []
            for t in tc.chars(g).values():
                try:
                    vm = g.p.u32(t + 0xa43); s = g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else ""
                    if any(w in s for w in ("Dialog", "CutSeq", "Cutscene", "CutScene", "sLeaveCar")) and not g.p.read(t + 0x76e, 1)[0]: busy.append((cname(t), s))
                except OSError: pass
            print("   save refused (blocked %s): scene states %s" % (call("c47menu_sv_blocked"), busy))
            tc.run(g, 5.0)
        res["saved"] = len(glob.glob(os.path.join(ts.SAVES, "*.sav"))) >= 1
        try: print("   ammo at the save: %s" % [(nm, a) for _, nm, a in tc.inventory(g) if a])
        except Exception as e: print("   ammo at the save: %r" % e)
        print("save: sedated in the file %s" % ((call("c47menu_sv_extra") or 0) >> 8))
        # change the world: finish him after the save
        if victim: call("c47menu_syringe_test_hit", victim, 0); g.advance(2.0); log()
        res["finished after the save"] = any("RRDEADSTATE" in l for l in logs)
        # load
        loads0 = ((call("c47menu_sv_dbg") or 0) >> 8) & 0xff
        g.press("f6"); tc.run(g, 1.2); g.press("arrowdown"); tc.run(g, 0.4)
        g.take_log(); g.press("enter")
        seen = []
        for i in range(240):
            if i % 8 == 0:
                buf = g.remote.alloc(bytes(1024)); nb = call("c47menu_shown_buttons", buf, 1024) or 0
                print("   loading: restart %#x, checkpoint %#x, buttons %d %s" % (call("c47menu_rs") or 0, call("c47menu_checkpoint") or 0,
                      nb, g.p.read(buf, 1024).split(b"\0")[0].decode("latin-1")[:300]))
            tc.run(g, 0.25); new = g.take_log(); seen += [l for l in new if "cene" in l]
            if any("Prescene push C5_Sanitarium" in l for l in seen) and any(l.rstrip().endswith("C5_1_Laptop") for l in seen[-3:]): break
        print("scenes during the load:", [l.strip()[-60:] for l in seen][-8:])
        # no keys here: the plugin presses the laptop's power itself (restart.rs); a test Esc that beat its 1.5 s poll
        # started the mission behind its back, and it then waited 60 s for a power button already gone (err 7)
        end = time.time() + 90
        nw = 0
        while time.time() < end:
            if (((call("c47menu_sv_dbg") or 0) >> 8) & 0xff) > loads0 and ((call("c47menu_sv_state") or 0) >> 28) == 0: break
            tc.run(g, 0.5); nw += 1
            if nw % 4 == 1: print("   waiting: sv_state %#x, sv_dbg %#x, checkpoint %#x, restart %#x, err %s, buttons %s" % (call("c47menu_sv_state") or 0,
                                  call("c47menu_sv_dbg") or 0, call("c47menu_checkpoint") or 0, call("c47menu_rs") or 0, call("c47menu_sv_err"), buttons()))
            if nw == 20: g.shot(os.path.join(OUT, "syringe_saves_wait.png"))
        tc.run(g, 2.0); g._hero = 0
        g.take_log(); n_before = len(logs)
        for _ in range(6): g.advance(1.0); log()
        byname = {cname(t): t for t in g.characters()}
        v2 = byname.get(name)
        s2 = call("c47menu_syringe") or 0
        down = v2 is not None and g.p.read(v2 + 0x76e, 1)[0] == 1
        print("after the load (loads %d -> %d, err %s): %s found %s, dead flag %s, sedated %d" % (loads0,
              ((call("c47menu_sv_dbg") or 0) >> 8) & 0xff, call("c47menu_sv_err"), name, v2 is not None, down, (s2 >> 8) & 0xff))
        print("restart: power re-presses %d, went in with no \"restart?\" box %d, cutscene skip presses %d" % ((call("c47menu_ck_repower") or 0) & 0xffff, (call("c47menu_ck_repower") or 0) >> 16, call("c47menu_ck_cutskip") or 0))
        g.shot(os.path.join(OUT, "syringe_saves_loaded.png"))
        res["asleep after the load"] = down and (s2 >> 8) & 0xff == 1 and not any("RRDEADSTATE" in l for l in logs[n_before:])
        print("syringe uses left: at the save %d, after the load %d (of 2)" % (s1 & 0xff, s2 & 0xff))
        res["the load keeps the syringe uses left (no refill)"] = victim is not None and s1 & 0xff == 1 and s2 & 0xff == 1
        try: print("after the load: in hand %s, ck_held %s, inventory %s" % (Q.in_hand(g, g.hero()), call("c47menu_ck_held"),
                                                                            [nm for _, nm, _ in tc.inventory(g)]))
        except Exception as e: print("after the load: inventory read failed", e)
        # the item bar after the load (PageDown cycles 47's items; the bar shows rows while it is up)
        bar_ok = False; gun = None
        g.press("pagedown"); g.advance(0.5); g.shot(os.path.join(OUT, "syringe_saves_itembar.png"))
        try:
            lst0 = Q.menu(g)[0]; print("   item list flags %#x, rows %d" % (g.p.u32(lst0 + 0x3c), len(Q.menu(g)[1])))
        except Exception as e: print("   item list: %r" % e)
        for attempt in range(4):             # the click sometimes leaves the old item in hand (~1 run in 3: a bar read / click
            gun = None                       # landing in the wrong frame); check what is in hand and take the gun again
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: row = Q.bar_row(g)[1]
                except Exception: row = None
                bar_ok = bar_ok or row is not None
                if row and row.lower().startswith("gun"): gun = row; break
            if not gun: break
            g.advance(0.3)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(6); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.0)
            try: nm = Q.in_hand(g, g.hero())
            except Exception: nm = "?"
            if nm and not nm.startswith("PoisonInjection") and nm not in ("-", "?", "InvNothing"): break
            print("   gun click %d left %r in hand, again" % (attempt + 1, nm))
        try: print("   ammo after the load: %s" % [(nm, a) for _, nm, a in tc.inventory(g) if a])
        except Exception as e: print("   ammo after the load: %r" % e)
        print("after the load: item bar %s, gun taken %s, in hand %s" % ("up" if bar_ok else "NEVER UP", gun, Q.in_hand(g, g.hero())))
        res["item bar works after the load"] = bar_ok
        # the finishing shot (owner, 2026-12-09: "find a way to shoot a body on the ground to test out the sedated
        # feature"). An aimed shot at a lying ragdoll misses headless (the gun fires, the bullet finds the floor / 47),
        # so the bullet's own hit is delivered: the engine's ProjectileHit message from 47, carrying the gun in his hand
        # and a hit record laid out as a bullet's ray hit (+0 start, +0xc direction x 8000, +0x2c hit point, +0x38 t;
        # cursor_aim.rs builds the same for its scene ray), aimed from 47's chest at the body's centre. It goes through
        # the track-link object's message handler (HitmanDlc 0fdf34d0) -> sedative.rs's finishing hook -> the
        # ProjectileHit routine (0fdfe170, the gun branch reads the hit record) -> the script - the path a real bullet
        # takes after its collision. --aim: the old aimed sweep first (test_syringe_sleep's), the hit only if it missed.
        k = len(logs); killed = False; how = "-"
        # the rating's live kill counts (rating.rs rt_stats each frame: c47menu_rating_get 4 guards, 5 civilians,
        # 6 targets; c47menu_rating_screen is the end-of-mission snapshot)
        kills = lambda: sum((call("c47menu_rating_get", i) or 0) for i in (4, 5, 6))
        kills0 = kills()
        if v2 is not None and gun and "--aim" in sys.argv:
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            import test_saves_drag as DR
            bp = DR.wpos(g, v2); hp = np.array(g.hero_pos()); d = (bp - hp)[[0, 2]]
            d = d / (np.linalg.norm(d) or 1.0)
            spot = (float(bp[0] - d[0] * 150.0), float(bp[1] + 5.0), float(bp[2] - d[1] * 150.0))
            TS.place_live(g, spot, math.degrees(math.atan2(d[1], d[0]))); g.advance(0.8)
            act(); u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.5)
            for dy in (700, 120, 120, 120, -900):
                act(); g.turn(0, dy); g.step(8)
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.5); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(0.6)
                if any("RRSEDKILL" in l for l in log()): killed = True; how = "aimed shot"; break
        if v2 is not None and gun and not killed:
            r = gun_hit(g, v2)
            print("   gun hit: %s" % (r,))
            g.advance(2.0)
            if any("RRSEDKILL" in l for l in log()): killed = True; how = "the gun's ProjectileHit"
        g.advance(2.0); log()
        s3 = call("c47menu_syringe") or 0; p3 = call("c47menu_syringe_sleep") or 0
        hd = call("c47menu_syringe_hitdbg") or 0
        kills1 = kills()
        print("finishing shot after the load: %s (%s); rating kills %d -> %d; sleepers put back in RRSedated by the load %s" % ("hit" if killed else "MISSED", how, kills0, kills1, call("c47menu_ck_sleepers")))
        print("hit hook: calls %d, on bodies %d, on sleepers %d; sedated %d, finished %d" % (hd & 0x3ff, (hd >> 10) & 0x3ff,
              (hd >> 20) & 0x3ff, (s3 >> 8) & 0xff, p3 & 0xffff))
        res["finished after the load (RRSEDKILL + Dead state, no longer sedated)"] = (any("RRSEDKILL" in l for l in logs[k:])
            and any("RRDEADSTATE" in l for l in logs[k:]) and (s3 >> 8) & 0xff == 0)
        res["the rating counts the finished sleeper as a kill"] = kills1 == kills0 + 1
        res["alive"] = g.alive()
    finally:
        try: g.close()
        except Exception: pass
        shutil.copy2(bak, lvl); os.remove(bak)
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    print(res)
    ok = all(res.values()) and len(res) == 9
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
