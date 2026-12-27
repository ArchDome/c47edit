"""C1_4 variant (gun storage spot Storage07 by the Bar2 bar, rr_secure.STORAGE["C1_4"]): the restaurant guard AsianBodyguardRest2NearBar2
carries the gun to (-223, 100, 2778) and it rests there (does not roll or fall). Copy of test_throw_secure.py.

Original: an idle guard secures a loose gun (feature `throw_any`, stage 4; c47menu secure_gun.rs +
tools/rr_secure.py (Guard.sdl, after rr_coin); tasks/notes/bm-throw.md 5).

C1_2 test copy (47 6 m from the door guard RedDragonMember#door0), "invisible 1" + giveall, muted, lockstep. c47menu with its
own ini: [Throw] Enabled=1 Secure=1 NoiseCm=0 (no landing noise: the coin lure would keep the guard busy), quick key 2 = a pistol.
47 turned to face the guard, pistol thrown with G held 0.32 s (~780 cm, the target search shifted 300 cm aside so nobody is hit):
the gun lands ~1.8 m past the guard.
1. the plugin offers the gun to the guard and he accepts (script log RRSEC, ack counted);
2. he walks to it, crouches (RRSECPICK) and the gun is carried: its parent is his group (not a level group, not 47's), the
   plugin counted a pickup, and 47's pickup attempt (MSG_PICKUPITEM) does not get it;
3. he stores it (RRSECSTORE, RRSECPUT, no storage list in this level = his post): the same gun is a level item again (parent
   a level group, not his), within 4 m of the post, put-down counted;
4. it stays put: no second offer in 10 s more (the secured gun is ignored), the guard's own gun is still the same item.
--stock: [Throw] Secure=0 -> expected FAIL (no offer).
"""
import math, os, re, shutil, struct, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
from headless import u32
import numpy as np
import rr_coin, rr_secure
from test_quick_items import settle, click
from test_checkpoint import chars, move

RUN_ALONE = False
# judges nothing in run_all while build_mod ships [Throw] Secure=0 (it SKIPs with exit 0); prove it with
# C47_SECURE_TEST=1 python tests/mutate.py throw_secure_c1_4
MUTATE = [("ini", "c47menu", "Throw", "Secure", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "throw_secure_c14_plugins")
POST = "AsianBodyguardRest2NearBar2"
SPOT = (-223.0, 100.0, 2778.0)
DIST = 600
for k, v in {"two": (0x32, 0x03), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def build_level():
    # 47's start is NOT moved in the copy (re/place_near_post.py): started inside the restaurant he holds an 'OutLine'
    # item and the item menu never opens (no pistol; probe 2026-12-07). He is moved next to the guard in game instead.
    def build(p):
        shutil.copy2(os.path.join(os.path.dirname(TOOLS), "build", "release", "C1_HongKong", "C1_4.zip"), p)
        z = zipfile.ZipFile(p); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
        t = z.read(m).decode("latin-1"); z.close()
        t = rr_coin.patch_guard(t); t = rr_secure.patch_guard("C1_4", t)
        testcopy.make(p, p, drop=("",), scripts={m: t.encode("latin-1")})
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    return headless.cached_level("C1_HongKong", build, key=("secure-nomove", os.path.getmtime(rr_secure.__file__)),
        depends=[src, os.path.join(TOOLS, "rr_coin.py"), rr_secure.__file__])

_gp = []
def guard_point():
    """POST's GuardPoint position in the built C1_4 (as re/place_near_post.py finds it)."""
    if not _gp:
        import c47spk, place_near_post
        lv = c47spk.Level(os.path.join(os.path.dirname(TOOLS), "build", "release", "C1_HongKong", "C1_4.zip"))
        _gp.append(np.array([p for n, sc, p in place_near_post.posts(lv, testcopy.world_positions(lv)) if n == POST][0]))
    return _gp[0]

def main():
    stock = "--stock" in sys.argv
    # guards securing guns ships OFF since playtest 018 (build_mod [Throw] Secure=0; tasks/FIXES.md): the C1_4 storage
    # case fails while it is off, so it only runs when the shipped default is on or by hand (C47_SECURE_TEST=1)
    if r'"Secure=0\n"' in open(os.path.join(TOOLS, "build_mod.py"), encoding="utf-8").read() and os.environ.get("C47_SECURE_TEST") != "1":
        print("SKIP: [Throw] Secure ships off (build_mod.py); C47_SECURE_TEST=1 runs it anyway"); sys.exit(0)
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nSecure=%d\nTapMs=150\nChargeMs=800\nMinCm=300\nMaxCm=1500\nNoiseCm=0\n" % (0 if stock else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick2Key=50\nQuick2=GunBeretta92*,GunHardBaller,-GunSawnOff*,Gun*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=240)
        try:
            def arr(name, n):
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name + b"\x00")))
                return struct.unpack("<%dI" % n, g.p.read(base, 4 * n)) if base else (0,) * n
            sg = lambda: arr(b"c47menu_secure", 24)
            ta = lambda: arr(b"c47menu_throw", 40)
            f32 = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
            in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
            buf = g.remote.alloc(bytes(16))
            def gun():
                par = g.plugin_call(asi, "c47menu_secure_item", (buf,))
                return par, np.array(struct.unpack("<3f", g.p.read(buf, 12)))
            def nm(o):
                try: return g.p.read(g.p.u32(o + 0x34), 40).split(b"\0")[0].decode("latin-1")
                except Exception: return "?"
            logs = []
            take = lambda: logs.extend(l.strip() for l in g.take_log() if "RRSEC" in l or "rror" in l)
            # C1_4 has no limo/intro to skip: the item route of test_holster_key (quick key opens the item menu with
            # the pistol on the bar, a click takes it; QuickTake alone does not take it in a headless game)
            # 47 first goes DIST cm west (-x) of the guard's GuardPoint (20 cm above the floor). South of it (place_near_post's
            # spot) and 3 m north his hand holds an 'OutLine' item and the item menu never opens (probe 2026-12-07);
            # moving him AFTER taking the pistol empties his hand
            g.capture_log(); g.advance(1.5)
            move(g, g.hero(), guard_point() + np.array([-float(DIST), 20.0, 0.0])); g.advance(1.5)
            print("47 moved next to %s (post %s): at %s" % (POST, np.round(guard_point()), np.round(g.hero_pos())))
            for _ in range(3):
                if in_hand(): break
                g.press("two"); settle(g, 2.0); click(g); g.advance(1.5)
                print('  try two: hand %#x' % in_hand())
            print("pistol in hand: %#x; plugin installed %d" % (in_hand(), sg()[0]))
            res["installed"] = sg()[0] == 1
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
            guard = min(others, key=lambda t: abs(float(np.linalg.norm((np.array(g.char_pos(t)) - h)[[0, 2]])) - DIST))
            start = {t_: np.array(g.char_pos(t_)) for t_ in g.characters()}
            post = np.array(g.char_pos(guard)); ggrp = g.p.u32(guard + 0x44)
            hand0 = g.plugin_call(asi, "c47menu_disarm_hand", (guard,)) & 0x7fffffff
            print("guard %#x at %.0f cm, his group %#x, his gun ref %#x" % (guard, np.linalg.norm((post - h)[[0, 2]]), ggrp, hand0))
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
            def heading_err():
                hh = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                want = math.degrees(math.atan2(gp[2] - hh[2], gp[0] - hh[0]))
                return (want - (g.hero_yaw() + off) + 180) % 360 - 180
            for _ in range(40):
                e = heading_err()
                if abs(e) < 2: break
                act(); g.turn(-e * 4, 0); g.step(4)
                if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
            print("heading error %.1f" % heading_err())
            a = ta(); take()
            g.plugin_call(asi, "c47menu_throw_test_lat", (300,))
            g.hold("g", 0.32); g.advance(1.0)
            b = ta()
            print("throw: +%d throws, distance %d cm, target %s" % (b[1] - a[1], b[4], "none" if b[18] == a[18] else hex(b[18])))
            res["one throw, nobody hit"] = b[1] - a[1] == 1 and b[18] == a[18]
            # 1-3: watch the guard
            put_at = post
            seen = {"offer": None, "ack": None, "pick": None, "put": None}
            carried = None; trace = []
            for i in range(300):                     # 150 s: in C1_4 the ack alone took 53 s (a guest got the first offer)
                g.advance(0.5); take(); s = sg(); t = (i + 1) * 0.5
                if s[1] > 0 and s[7] and s[7] != guard:
                    guard = s[7]; ggrp = g.p.u32(guard + 0x44); post = start.get(guard, post)
                    hand0 = g.plugin_call(asi, "c47menu_disarm_hand", (guard,)) & 0x7fffffff
                    print("  the plugin offered it to %#x (%r), not the door guard; post %s" % (guard, nm(ggrp), np.round(post)))
                for k, idx in (("offer", 1), ("ack", 2), ("pick", 3), ("put", 4)):
                    if seen[k] is None and s[idx] > 0: seen[k] = t
                if s[3] > 0 and carried is None:
                    par, p = gun(); carried = (par, p.copy())
                    print("  carried at %.1f s: gun parent %#x %r (his group %#x %r), at %s" % (t, par, nm(par), ggrp, nm(ggrp), np.round(p)))
                if i % 4 == 0 and s[3] > 0 and s[4] == 0:
                    par2, p2 = gun(); print("  carry t=%.1f: gun parent %#x %r at %s; guard at %s" % (t, par2, nm(par2), np.round(p2), np.round(g.char_pos(guard))))
                if i % 4 == 0 and s[3] == 0:
                    par2, p2 = gun(); print("  wait t=%.1f: resting %d offers %d; cand %#x at %s, rejected range %d los %d; guard at %s" % (t, s[11], s[1], s[16], np.round([f32(s[17]), f32(s[18]), f32(s[19])]), s[20], s[21], np.round(g.char_pos(guard))))
                if i % 8 == 0: trace.append((t, np.round(g.char_pos(guard)).tolist()))
                if s[4] > 0:
                    put_at = np.array(g.char_pos(guard)); print('  guard at the put-down %s (his post %s)' % (np.round(put_at), np.round(post))); break
            print("times (s):", seen, "; plugin parent right after the carry %#x" % sg()[8])
            for l in logs: print("   log:", l[:100])
            s = sg()
            print("plugin: offers %d acks %d picks %d (refused %d) puts %d, timeouts %d, nobody answered %d, ignored %d" % (s[1], s[2], s[3], s[5], s[4], s[9], s[12], s[10]))
            res["offered and accepted"] = seen["offer"] is not None and seen["ack"] is not None and any("RRSEC " in l for l in logs)
            res["he picked it up (RRSECPICK, carried under his group)"] = (seen["pick"] is not None and carried is not None
                                                                         and carried[0] == ggrp and any("RRSECPICK" in l for l in logs))
            res["he stored it (RRSECSTORE, RRSECPUT, put down)"] = seen["put"] is not None and any("RRSECSTORE" in l for l in logs) and any("RRSECPUT" in l for l in logs)
            s_ = sg(); print("plugin put-down spot %s" % np.round([f32(s_[13]), f32(s_[14]), f32(s_[15])]))
            par0, p0 = gun(); res["it is put down at the storage spot (within 100 cm in x/z, floor +-40 cm)"] = (float(np.linalg.norm((p0 - np.array(SPOT))[[0, 2]])) < 100 and abs(p0[1] - SPOT[1]) < 40)
            trace_p = [p0.copy()]
            for _ in range(10):
                par, p = gun(); trace_p.append(p.copy()); print("  +%.1fs gun parent %#x at %s" % (0.3 * _, par, np.round(p))); g.advance(0.3)
            g.advance(0.5); take()
            par, p = gun(); gp = np.array(g.char_pos(guard))
            print("secured gun: parent %#x (his group %#x), at %s; guard at %s; post %s" % (par, ggrp, np.round(p), np.round(gp), np.round(post)))
            anc = par
            for _ in range(6):                                   # diag: the parent chain and each one's +8 position
                if not anc: break
                try: print("   parent chain: %#x %r pos %s" % (anc, nm(anc), np.round(struct.unpack("<3f", g.p.read(anc + 8, 12)))))
                except OSError: break
                anc = g.p.u32(anc + 0x44)
            lvl = par != 0 and par != ggrp
            res["the gun is a level item again, not his"] = lvl
            trace_p.append(p.copy()); mv = max(float(np.linalg.norm((q - trace_p[0])[[0, 2]])) for q in trace_p)
            res["it rests: moved <= 30 cm in x/z since the put-down"] = mv <= 30
            res["it did not fall: y within 30 cm of the first reading, above the floor - 20"] = all(abs(q[1] - trace_p[0][1]) <= 30 for q in trace_p) and p[1] > SPOT[1] - 20
            print("gun after put-down: max x/z drift %.1f cm, y %s" % (mv, [round(float(q[1])) for q in trace_p]))
            o1 = sg()[1]
            g.advance(10.0); take()
            s2 = sg()
            hand1 = g.plugin_call(asi, "c47menu_disarm_hand", (guard,)) & 0x7fffffff
            print("10 s later: offers %d -> %d; his own gun ref %#x -> %#x" % (o1, s2[1], hand0, hand1))
            res["no second offer (the secured gun is ignored)"] = s2[1] == o1
            res["his own gun is untouched"] = hand1 == hand0
            # 47 takes it from the storage room (the item is a level item again)
            g.plugin_call(asi, "c47menu_throw_test_pickup"); g.advance(1.0)
            par4, _ = gun(); hg = g.p.u32(g.hero() + 0x44)
            print("47's pickup: gun parent %#x %r (his group %#x %r)" % (par4, nm(par4), hg, nm(hg)))
            res["47 can take it from the storage room afterwards"] = par4 == hg
            g.shot(os.path.join(TOOLS, "test-results", "throw_secure_c14_end.png"))
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    for k, v in res.items(): print("%-58s %s" % (k, "PASS" if v else "FAIL"))
    ok = all(res.values()) and len(res) >= 12
    print("RESULT", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
