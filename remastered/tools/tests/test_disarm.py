"""Automated headless test: disarm by shooting, stage 1 (feature `disarm`; c47menu disarm.rs + tools/rr_disarm.py;
tasks/notes/disarm-pickup.md). Muted, off-screen, mouse never clipped (headless.Game).

C1_2 copy (test_throwing_knives' level: 47 placed 6 m from the door guard RedDragonMember#door0). Default: 47 is
seen, armed (giveall, the Uzi) and in god mode, so the guards really fight (the firing checks need it); --hidden =
stage 1's "invisible 1" set-up (no firing checks pass then). c47menu copied with [Disarm] Enabled=1 Chance=100
PickupCm=250. The test can't aim at an arm, so it sends the engine's own ProjectileHit message (the TLO handler, as
knives / syringe tests do) with a weapon ref, and c47menu_disarm_test_hit sets scene int RR_DisarmTestLink = 4 (right
arm) for that hit only.
0. his skeleton has 47's pick-up clip RR_PickUp_Gun (rr_pickup_anim.py);
1. a hit with no link override: the guard is attacked and draws his gun (+0x7d2 != 0, drawn), nothing dropped;
   control: that gun is the engine's hand item (TLO vfunc 0x78c) and he FIRES it (shot.rs's shot hook counts shots of
   that gun object: c47menu_disarm_watch / _shots);
2. a right-arm hit: script log RRDISARM, plugin drop done, his hand slot empty within 1.5 s, the gun is a level item
   on the floor (its world position moved away from his hand / down);
3. he fetches it with 47's pick-up (shots test-results/disarm_after_pick_NN.png): RRFETCH, then RRREARMED; his hand
   slot holds THE SAME item ref, under his group again; guns of that kind within 3 m of him (held by him or loose) stay
   1 (no second gun from PullWeapon);
4. the owner's bug (playtests 020 / 021): after the re-arm the gun is the engine's hand item, drawn, its geom flags as
   when he first drew it (printed), and he fires it at 47 (shot hook; state names printed);
   refusal: with the clip lookup forced to fail (c47menu_disarm_test_noclip(1)) an arm hit drops nothing (RRNODISARM);
5. no script compile errors; the game is alive.
--before: the old crouch (clip hidden, check off), for before / after pick-up shots only.
--stock: [Disarm] Enabled=0 (scripts off: RR_DisarmOn never set) -> expected FAIL.
--level C1_4 --post AsianBodyguardRest2NearBar2: another level / guard (playtest 022's invisible guard: C1_4 only);
--shoot-during: a torso hit every 0.6 s while he fetches (47 shooting at him: the fetch must not restart).
The level comes from build/release: rebuild it (build_mod.patch_level, disarm = yes) after rr_disarm.py changes, or
rr_disarm.patch leaves the disarm scripts that are already there.
Re-pickup check (playtest 022): from the first frame he holds the gun again, it is where he is (within 1.5 m).
Prints the numbers it judges by.
"""
import os, re, shutil, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy, zipfile
import numpy as np
import rr_disarm, rr_pickup_anim

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "disarm_plugins")
# --level C1_4 --post NAME: another level / guard (playtest 022's invisible guard was in C1_4's restaurant)
LEVEL = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
POST = sys.argv[sys.argv.index("--post") + 1] if "--post" in sys.argv else "RedDragonMember#door0"
DIST = 600
MUTATE = [("ini", "c47menu", "Disarm", "Enabled", "0")]   # = --stock: RR_DisarmOn never set (disarm.rs)

def build_level(before=False):
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/%s.zip" % LEVEL, POST,
                        "--dist", str(DIST), "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
        z = zipfile.ZipFile(p); out = rr_disarm.patch(LEVEL, z.read, z.namelist()); z.close()
        print("disarm scripts patched:", sorted(os.path.basename(n) for n in out))
        testcopy.make(p, p, drop=("",), scripts=out)
        # 47's floor pick-up on the NPC skeletons (a disarm = yes build has it already: then nothing to do)
        print("pick-up clips:", rr_pickup_anim.apply_zip(p, headless.GAME) or "already there")
        if before:                     # --before: hide the clip under another name -> the script's old Crouch_Down
            z = zipfile.ZipFile(p); m = [n for n in z.namelist() if n.lower().endswith("pack.anm")][0]
            data = z.read(m).replace(rr_pickup_anim.NEW.encode(), rr_pickup_anim.NEW[:-1].encode() + b"x"); z.close()
            tmp = p + ".before.zip"
            with zipfile.ZipFile(p) as zi, zipfile.ZipFile(tmp, "w") as zo:
                for info in zi.infolist(): zo.writestr(info, data if info.filename == m else zi.read(info.filename))
            os.replace(tmp, p)
    src = os.path.join(headless.GAME, "C1_HongKong", LEVEL + ".zip")
    return headless.cached_level("C1_HongKong", build, key=("disarm", LEVEL, POST, DIST, before, os.path.getmtime(rr_disarm.__file__),
        os.path.getmtime(rr_pickup_anim.__file__)),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), rr_disarm.__file__, rr_pickup_anim.__file__])

def main():
    stock = "--stock" in sys.argv
    before = "--before" in sys.argv     # the old crouch pick-up (clip hidden, plugin check off): before shots only
    tag = "before" if before else "after"
    visible = "--hidden" not in sys.argv   # default: 47 seen, armed (Uzi), god mode; --hidden = stage 1's invisible 47          # 47 seen (god mode, armed): the guards fight - the firing checks
    path, rel = build_level(before)
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Disarm]\nEnabled=%d\nChance=100\nLeftArm=0\nPickupCm=250\n" % (0 if stock else 1)
)
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=(["god 1"] if visible else ["invisible 1"]) + ["giveall"], plugins=[asi], timeout=150,
                          res=(sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "640x480"))
        try:
            call = lambda e, a=(): g.plugin_call(asi, e, a)
            def dbg():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_disarm\x00")))
                return struct.unpack("<20I", g.p.read(base, 80)) if base else (0,) * 20
            f32 = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
            logs = []
            take = lambda: logs.extend(l.strip() for l in g.take_log())
            g.capture_log()
            g.advance(2); g.press("esc"); g.advance(1); take()
            # 47 armed (guards only fire at an ARMED 47 in his suit): giveall, quick key 3 = the Uzi, a click draws it
            # (test_fire_mode_label's way)
            headless.Game.KEYS.setdefault("three", (0x33, 0x04))
            g.press("three")
            for _ in range(60): g.step(1)
            g.advance(1.0)
            headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
            headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(2.0)
            print("log lines in the first second: %d" % len(logs))
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
            def gname(t):
                try: return g.p.read(g.p.u32(g.p.u32(t + 0x44) + 0x34), 48).split(b"\0")[0].decode("latin-1")
                except Exception: return "?"
            named = [t for t in others if POST.split("#")[0].lower() in gname(t).lower()]
            guard = min(named or others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            print("guard %r; scripts compiled %s" % (gname(guard), getattr(g, "scripts", "?")))
            pstart = np.array(g.char_pos(guard))
            # hits must not kill him: his SetDmgMult factors (TLO +0x1fa la, ra, ll, rl, torso, head; vfunc 0x6c8) -> 0.01
            for k in range(6): g.p.write(guard + 0x1fa + 4 * k, struct.pack("<f", 0.01))
            print("guard %#x at %.0f cm" % (guard, np.linalg.norm(np.array(g.char_pos(guard)) - h)))
            res["installed"] = dbg()[0] == 1
            def skel():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                b_ = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_disarm_skel" + bytes(1))))
                return struct.unpack("<4I", g.p.read(b_, 16)) if b_ else (0,) * 4
            clip_h = call("c47menu_disarm_clip", (guard, g.remote.alloc(rr_pickup_anim.NEW.encode() + bytes(1))))
            stock_h = call("c47menu_disarm_clip", (guard, g.remote.alloc(b"Crouch_Down" + bytes(1))))
            print("his clips: %s %#x, Crouch_Down %#x" % (rr_pickup_anim.NEW, clip_h, stock_h))
            if before: call("c47menu_disarm_test_noclip", (2,))
            # (the guards have no Crouch_Down clip at all: stage 1's crouch played nothing - he just stood over the gun)
            else: res["he has 47's pick-up clip (RR_PickUp_Gun)"] = clip_h != 0
            hand = lambda: call("c47menu_disarm_hand", (guard,))
            alive = lambda: g.p.read(guard + 0x76e, 1)[0] != 1
            buf = g.remote.alloc(bytes(16))
            def item_at(r):
                o = call("c47menu_disarm_item", (r, buf))
                return o, np.array(struct.unpack("<3f", g.p.read(buf, 12)))

            # 1. make him draw: an ordinary hit (the engine's zone; nothing overridden)
            w0 = call("c47menu_disarm_gunref", (guard,))
            print("weapon ref for the hits %#x, his hand %#x" % (w0, hand()))
            r = call("c47menu_disarm_test_hit", (guard, w0, 0)); g.advance(4.0); take()
            hd = hand()
            print("hit 1 (plain): handler %s, alive %s, hand %#x drawn %d" % (r, alive(), hd & 0x7fffffff, hd >> 31))
            for l in [l for l in logs if "RR" in l or "WARN" in l or "rror" in l][-20:]: print("   log1:", l[:140])
            res["hit 1: he survives and draws his gun"] = alive() and (hd & 0x7fffffff) != 0
            iref = hd & 0x7fffffff
            gref = call("c47menu_disarm_gunref", (guard,))
            o0, p0 = item_at(iref)
            g.shot(os.path.join(TOOLS, "test-results", "disarm_1_drawn.png"))
            vt = g.p.u32(o0) if o0 else 0
            count = lambda: call("c47menu_disarm_count", (gref, vt, guard, 300))
            n0 = count()
            par = lambda: g.p.u32(o0 + 0x44) if o0 else 0
            print("his gun's parent while drawn %#x (his group %#x)" % (par(), g.p.u32(guard + 0x44)))
            print("his gun: ref %#x object %#x vtable %#x group %#x at %s; guns of that kind within 3 m: %d"
                  % (iref, o0, vt, gref, np.round(p0), n0))
            d0 = dbg()

            # 1b. control: does he fire this gun at a visible 47? Its object's dwords before / after a window where he
            # sees 47; a dword that drops (an ammo count) is this gun's shot counter (attribution: other guards' guns
            # are other objects). 47 kept alive (health topped up), then invisible again.
            hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
            def top_up(): g.p.write(g.hero() + 0x3024, struct.pack("<2i", 5000, 5000))     # health + armour (+0x3028)
            def fire_window(secs):
                print("  47 holds item %#x; guard %.0f cm away" % (g.p.u32(g.hero() + 0x4c),
                      np.linalg.norm(np.array(g.char_pos(guard)) - np.array(g.hero_pos()))))
                if not visible: g.cmd("invisible 0")
                g.step(2); lost = 0; states = []
                sbuf = g.remote.alloc(bytes(64))
                for k_ in range(int(secs * 4)):
                    top_up(); g.advance(0.25)
                    if k_ % 2 == 0:
                        n_ = call("c47menu_disarm_state", (guard, sbuf, 64))
                        s_ = g.p.read(sbuf, n_).decode("latin-1") if n_ else "?"
                        if not states or states[-1] != s_: states.append(s_)
                    h_, a_ = struct.unpack("<2i", g.p.read(g.hero() + 0x3024, 8)); lost += 10000 - h_ - a_
                top_up()
                if not visible: g.cmd("invisible 1")
                g.step(2)
                print("  his states: %s" % " > ".join(states))
                return lost
            dwords = lambda o: struct.unpack("<128i", g.p.read(o, 512))
            handitem = lambda: call("c47menu_disarm_handitem", (guard,))
            b0 = dwords(o0); h_before = handitem()
            gobj = call("c47menu_disarm_item", (gref, 0)) if gref else 0      # his gun's weapon group object
            gb0 = dwords(gobj) if gobj else None
            call("c47menu_disarm_watch", (o0,))
            lost0 = fire_window(8.0); b1 = dwords(o0); gb1 = dwords(gobj) if gobj else None
            shots0 = call("c47menu_disarm_shots")
            tlo_firing = struct.unpack("<256I", g.p.read(guard + 0x700, 1024)); gun_firing = dwords(o0)
            ammo = [k * 4 for k in range(128) if 0 < b0[k] < 1000 and 0 <= b1[k] < b0[k]]
            changed = lambda a, b: ["+%#x %d->%d" % (k * 4, a[k], b[k]) for k in range(128) if a[k] != b[k]]
            print("control: gun dwords changed %s" % changed(b0, b1)[:12])
            if gobj: print("control: weapon group %#x dwords changed %s" % (gobj, changed(gb0, gb1)[:12]))
            print("control (never disarmed): hand item %#x (his gun %#x); %d shots fired with that gun in 8 s; 47 lost %d health + armour"
                  % (h_before, o0, shots0, lost0))
            res["control: the gun is his hand item and he fires it (shot hook)"] = h_before == o0 and shots0 > 0
            base_room = []
            for _ in range(20):
                g.advance(0.25); grp_ = g.p.u32(guard + 0x44)
                base_room.append((g.p.u32(o0 + 0x3c) & 0x102000, g.p.u32(grp_ + 0x3c) & 0x102000, g.p.u32(guard + 0x3c) & 0x102000))
            print("room bits before the disarm (gun / group / TLO, 0.25 s): %s" % " ".join("%x/%x/%x" % b_ for b_ in base_room))

            # every gun object of his kind in the level, just before the disarm: a second gun is a NEW object that
            # nobody else holds (another guard drawing for the first time makes a new one in HIS hand; a dead guard's
            # dropped gun is an old object - both can lie within 3 m of him, so a distance count alone is flaky)
            gbuf = g.remote.alloc(bytes(64 * 24))
            def guns():
                n = call("c47menu_disarm_guns", (gref, vt, guard, gbuf, 64))
                raw = struct.unpack("<%dI" % (6 * min(n, 64)), g.p.read(gbuf, 24 * min(n, 64))) if n else ()
                return [(raw[6 * k], raw[6 * k + 1], np.round(np.array(struct.unpack("<3f", struct.pack("<3I", *raw[6 * k + 2:6 * k + 5])))),
                         raw[6 * k + 5]) for k in range(min(n, 64))]
            guns0 = guns(); before_set = {x[0] for x in guns0}

            # visibility probe (owner, playtest 022: "after the pick-up animation he turned invisible"): his group's and
            # his TLO's geom flags (+0x3c; 0x400 = hidden, the level's own hidden items) and his script state over time
            sbuf = g.remote.alloc(bytes(96))
            def sstate():
                n_ = call("c47menu_disarm_state", (guard, sbuf, 96))
                return g.p.read(sbuf, n_).decode("latin-1") if n_ else "?"
            def vis():
                grp = g.p.u32(guard + 0x44)
                return (g.p.u32(grp + 0x3c), g.p.u32(guard + 0x3c), sstate())
            vis0 = vis(); vtl = []
            print("visibility before the disarm: group +0x3c %#x, TLO +0x3c %#x, state %s" % vis0)
            def vnote(t_):
                v = vis()
                if not vtl or vtl[-1][1] != v: vtl.append((t_, v))
                return v

            # 2. the right-arm hit
            r = call("c47menu_disarm_test_hit", (guard, gref or w0, 4))
            emptied = None
            for i in range(15):
                g.advance(0.1)
                if emptied is None and (hand() & 0x7fffffff) == 0: emptied = (i + 1) * 0.1
            g.advance(1.5); take()
            d1 = dbg(); o1, p1 = item_at(iref)
            print("hit 2 (right arm): handler %s, alive %s; plugin requests +%d drops +%d no-gun +%d; hand empty after %s s"
                  % (r, alive(), d1[1] - d0[1], d1[2] - d0[2], d1[3] - d0[3], emptied))
            print("  item lState before %d, parent after %#x, now at %s (moved %.0f cm)" % (d1[11], d1[18], np.round(p1), np.linalg.norm(p1 - p0)))
            res["hit 2: RRDISARM in the script log"] = any(re.search(r"RRDISARM \d", l) for l in logs)
            res["hit 2: the plugin dropped his gun"] = d1[2] == d0[2] + 1 and emptied is not None and emptied <= 1.5
            res["hit 2: the gun left his hand (moved > 20 cm)"] = o1 == o0 and np.linalg.norm(p1 - p0) > 20

            # 3. he fetches it
            back = None; shots = 0; t_fetch = None; early_far = []
            shoot_during = "--shoot-during" in sys.argv
            for i in range(200):
                g.advance(0.125); take(); vnote(i * 0.125)
                if shoot_during and back is None and i % 5 == 4: call("c47menu_disarm_test_hit", (guard, gref or w0, 2))
                if t_fetch is None and any("RRFETCH" in l for l in logs): t_fetch = i
                # the pick-up: from his arrival (he is next to the gun) a shot every 0.25 s
                if t_fetch is not None and shots < 14 and i % 2 == 0:
                    gp = np.array(g.char_pos(guard)); _, ip = item_at(iref)
                    if np.linalg.norm((gp - ip)[[0, 2]]) < 120 or shots:
                        g.shot(os.path.join(TOOLS, "test-results", "disarm_%s_pick_%02d.png" % (tag, shots))); shots += 1
                if back is None and (hand() & 0x7fffffff) == iref and any("RRREARMED" in l for l in logs): back = (i + 1) * 0.125; i_back = i
                if back is not None:           # from the first frame he holds it again: where is the gun?
                    _, gq = item_at(iref); early_far.append(float(np.linalg.norm((gq - np.array(g.char_pos(guard)))[[0, 2]])))
                if back is not None and (i > i_back + 16 or shots >= 14): break      # the clip's stand-up: 2 s more of shots
            print("pick-up shots: %d (test-results/disarm_%s_pick_NN.png)" % (shots, tag))
            d2 = dbg(); n1 = count()
            print("fetch: spot messages %d, pickup requests %d, re-armed %d, refused gone %d / far %d, last pickup %d cm; back after %s s"
                  % (d2[4] - d1[4], d2[5] - d1[5], d2[6] - d1[6], d2[7] - d1[7], d2[8] - d1[8], d2[17], back))
            print("  last spot sent %s; guard at %s" % (np.round([f32(d2[12]), f32(d2[13]), f32(d2[14])]), np.round(g.char_pos(guard))))
            track = []
            ROOM = 0x100000 | 0x2000          # +0x3c bits the room / cell lists the renderer walks set (disarm.rs pickup)
            # (the bits are 0 in places that are in no room - C1_2's street; then he is drawn all the same: what the
            # owner's bug broke is the gun's / his filing against where they really are)
            gun_room = []; me_room = []; gun_far = []
            for k_ in range(20):
                g.advance(0.25); v_ = vnote(100 + k_ * 0.25); gun_room.append(g.p.u32(o0 + 0x3c) & ROOM)
                me_room.append((v_[0] & ROOM, v_[1] & ROOM))
                _, gq = item_at(iref); gun_far.append(float(np.linalg.norm((gq - np.array(g.char_pos(guard)))[[0, 2]])))   # across the floor
                if k_ % 4 == 3: o2, p2 = item_at(iref); track.append((np.round(p2), np.round(g.char_pos(guard)), o2 == o0))
            for t_, v in vtl: print("  vis t=%6.2f group %#x TLO %#x state %s" % ((t_,) + v))
            t_re = (i_back * 0.125) if back is not None else 1e9
            after = [v for t_, v in vtl if t_ >= t_re] + [vis()]
            lost = [(t_, v) for t_, v in vtl if t_ >= t_re and (v[0] & ROOM != vis0[0] & ROOM or v[1] & ROOM != vis0[1] & ROOM)]
            # the owner's bug (playtest 022, C1_4): the picked-up gun's local position was the floor spot in WORLD numbers,
            # read under his group = twice the spot; re-filed there it left the room lists (and, for a frame, so did he).
            # In his hand the gun must be where he is (within 1.5 m) and in the same room lists as him (his group's and
            # TLO's bits agree with the gun's), every sample for 5 s; a doorway crossing may differ for one sample.
            odd = [k_ for k_ in range(20) if not (gun_room[k_] == me_room[k_][0] == me_room[k_][1])]
            print("  room bits after the re-arm (gun / group / TLO, 0.25 s): %s" % " ".join(
                  "%x/%x/%x" % (gun_room[k_], me_room[k_][0], me_room[k_][1]) for k_ in range(20)))
            # (room bits are no drawn flag: 0 on guards drawn and fighting before any disarm - printed for reference only)
            print("  gun to him (across the floor): first frames after the pick-up %s, then over 5 s max %.0f cm; room-bit samples that differ %s"
                  % ([round(x) for x in early_far[:8]], max(gun_far), odd))
            print("visible after the re-pickup: room bits (group, TLO) before %#x %#x; samples after the re-arm %d, without them %d %s; gun room bits %s"
                  % (vis0[0] & ROOM, vis0[1] & ROOM, len(after), len(lost), lost[:3], sorted(set(hex(x) for x in gun_room))))
            take(); n2 = count(); hd2 = hand(); guns2 = guns()
            print("his gun's parent after re-arm %#x (his group %#x)" % (par(), g.p.u32(guard + 0x44)))
            try:
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                pb = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_disarm_ph" + bytes(1))))
                ph = struct.unpack("<16I", g.p.read(pb, 64))
                print("  parent history (1 = right after our re-parent, 2 = a later frame): " +
                      ", ".join("%d@f%d %#x" % (ph[2 * i] >> 28, ph[2 * i] & 0xfffffff, ph[2 * i + 1]) for i in range(8) if ph[2 * i]))
            except Exception as e: print("  parent history: ?", e)
            for a_, b_, s_ in track: print("  after re-arm: item at %s, guard at %s, same object %s" % (a_, b_, s_))
            print("guns of that kind within 3 m: before %d, after re-arm %d, 5 s later %d; hand %#x drawn %d"
                  % (n0, n1, n2, hd2 & 0x7fffffff, hd2 >> 31))
            print("guard moved %.0f cm since the start; log lines in all %d" % (np.linalg.norm(np.array(g.char_pos(guard)) - pstart), len(logs)))
            for l in logs[:12]: print("   first log:", l[:120])
            res["fetch: RRFETCH then RRREARMED"] = any("RRFETCH" in l for l in logs) and back is not None
            res["fetch: the same gun is back in his hand"] = (hd2 & 0x7fffffff) == iref
            res["fetch: the gun is under his group again (as while drawn)"] = par() == g.p.u32(guard + 0x44)
            # a second gun from PullWeapon would make MORE guns of his kind near him than before (n0 can be 2 when another
            # loose one lies within 3 m)
            who = {0: "loose", 1: "his", 2: "other's"}
            gp_ = np.array(g.char_pos(guard))
            print("guns of his kind in the level: before the disarm %d, after re-arm %d" % (len(guns0), len(guns2)))
            for o_, par_, pos_, w_ in guns2:
                print("  gun %#x parent %#x at %s (%.0f cm from him) %s%s" % (o_, par_, pos_, np.linalg.norm(pos_ - gp_),
                      who.get(w_, w_), "" if o_ in before_set else " NEW"))
            new_guns = [x for x in guns2 if x[0] not in before_set and x[3] != 2]
            if n2 > n0: print("  (more guns within 3 m than before: %d -> %d; new unheld objects: %d)" % (n0, n2, len(new_guns)))
            # owner, playtest 022 (C1_4): "after the pick-up animation he turned invisible". The picked-up gun's local position
            # was the floor spot in world numbers, read under his group = twice the spot (50 m off in C1_4), and was
            # filed there with him. In his hand it must be where he is: within 1.5 m across the floor on every sample,
            # from the first frame after the pick-up to 7 s later.
            res["re-pickup: his gun is where he is (not filed at twice its spot)"] = (back is not None and bool(early_far)
                and max(early_far + gun_far) < 150)
            res["fetch: no second gun"] = n0 >= 1 and bool(guns0) and not new_guns and (hd2 & 0x7fffffff) == iref
            for l in logs:
                if re.search(r"RR(DISARM|FETCH|REARM|UNARMED|NODISARM)", l): print("   log:", l[:120])
            errs = [l for l in logs if re.search(r"(?i)compile|syntax|parse error|unknown (function|state|member)", l)]
            for l in errs[:8]: print("   script error?", l[:160])
            res["no script errors"] = not errs
            g.shot(os.path.join(TOOLS, "test-results", "disarm_rearmed.png"))
            # 4. the owner's bug (playtest 020/021, C1_4: "picks up a gun, but it is invisible and he can't fire"):
            # after the re-arm the engine must hold THIS gun in his hand (vfunc 0x78c), drawn, and he must fire it
            if not before and not stock:
                h_after = handitem(); b2 = dwords(o0)
                fs = []
                for _ in range(6): g.step(3); fs.append(g.p.u32(o0 + 0x3c))
                print("after re-arm: gun +0x3c over 6 samples %s (drawn before the disarm %#x)" % ([hex(x) for x in fs], b0[0xf] & 0xffffffff))
                flags = ["+%#x %#x->%#x" % (k * 4, b0[k] & 0xffffffff, b2[k] & 0xffffffff) for k in range(0, 0x80 // 4)
                         if b0[k] != b2[k] and k * 4 not in (8, 0xc, 0x10)]
                print("after re-arm: hand item %#x (his gun %#x), drawn %d; changed dwords below +0x80 vs drawn before: %s"
                      % (h_after, o0, hand() >> 31, flags))
                res["re-armed: the gun is his hand item (attached to the hand), drawn"] = h_after == o0 and hand() >> 31 == 1
                call("c47menu_disarm_watch", (o0,)); lost1 = fire_window(20.0); shots1 = call("c47menu_disarm_shots"); take()
                tlo_now = struct.unpack("<256I", g.p.read(guard + 0x700, 1024)); gun_now = dwords(o0)
                print("  TLO dwords +0x700.. differing (firing control -> after re-arm): %s" % ["+%#x %#x->%#x" % (0x700 + 4 * k,
                      tlo_firing[k], tlo_now[k]) for k in range(256) if tlo_firing[k] != tlo_now[k]][:40])
                print("  gun dwords differing: %s" % ["+%#x %#x->%#x" % (4 * k, gun_firing[k] & 0xffffffff, gun_now[k] & 0xffffffff)
                      for k in range(128) if gun_firing[k] != gun_now[k] and 4 * k not in (8, 0xc, 0x10)][:40])
                print("re-armed fire: %d shots fired with that gun in 20 s; 47 lost %d health + armour; RRREARMATTACK logged: %s"
                      % (shots1, lost1, any("RRREARMATTACK" in l for l in logs)))
                res["re-armed: he fires that gun at 47 (shot hook)"] = shots1 > 0
                g.shot(os.path.join(TOOLS, "test-results", "disarm_rearmed_firing.png"))
                # close-up: 47 turns to face HIS guard (test_throwing_knives' turning), so he is mid-frame; centre crop x3
                import math
                from headless import u32 as U
                act = lambda: (U.PostMessageW(g.hwnd, 0x001C, 1, 0), U.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
                p0_ = np.array(g.hero_pos()); g.hold("forward", 0.3); dd = np.array(g.hero_pos()) - p0_
                off = math.degrees(math.atan2(dd[2], dd[0])) - g.hero_yaw()
                def herr():
                    h_ = np.array(g.hero_pos()); gp_ = np.array(g.char_pos(guard))
                    return (math.degrees(math.atan2(gp_[2] - h_[2], gp_[0] - h_[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
                for _ in range(40):
                    e = herr()
                    if abs(e) < 3: break
                    act(); g.turn(-e * 4, 0); g.step(4)
                    if abs(herr()) > abs(e): g.turn(e * 8, 0); g.step(4)
                print("close-up: heading error %.0f deg, guard %.0f cm away, his hand item %#x (his gun %#x)" % (
                      herr(), np.linalg.norm(np.array(g.char_pos(guard)) - np.array(g.hero_pos())), handitem(), o0))
                cp = os.path.join(TOOLS, "test-results", "disarm_rearmed_center.png"); g.shot(cp)
                try:
                    from PIL import Image
                    (lambda im: im.crop((im.width * 11 // 32, im.height // 6, im.width * 21 // 32, im.height * 5 // 6)))(Image.open(cp).convert("RGB")).save(
                        os.path.join(TOOLS, "test-results", "disarm_rearmed_closeup.png"))
                except Exception as e: print("close-up crop:", e)
            if not before and not stock:
                # (last: its stock "attacked" reaction kept him from firing for the whole fire window once)
                # refusal: a skeleton without the clip keeps his gun (no drop, no fetch), cleanly
                call("c47menu_disarm_test_noclip", (1,))
                s0, d3 = skel(), dbg(); nlog = len(logs)
                call("c47menu_disarm_test_hit", (guard, gref or w0, 4)); g.advance(3.0); take()
                s1, d4 = skel(), dbg(); hd3 = hand()
                new_l = logs[nlog:]
                print("refusal: refusals +%d, drops +%d, hand %#x drawn %d, logs %s" % (s1[0] - s0[0], d4[2] - d3[2],
                      hd3 & 0x7fffffff, hd3 >> 31, [l.split(":")[-1].strip() for l in new_l if "RR" in l]))
                res["refusal: no clip -> no drop, gun still in his hand (RRNODISARM)"] = (s1[0] >= s0[0] + 1 and d4[2] == d3[2]
                    and (hd3 & 0x7fffffff) == iref and any("RRNODISARM" in l for l in new_l) and not any("RRFETCH" in l for l in new_l))
                call("c47menu_disarm_test_noclip", (0,))
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    for k, v in res.items(): print("%-55s %s" % (k, "PASS" if v else "FAIL"))
    ok = all(res.values())
    print("RESULT", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
