"""Automated headless test: holding Left Alt charges 47's jump, the release jumps (c47menu jump.rs; owner 2026-12-23:
"enabling ip_debug 1 and then holding j allows 47 to jump! Lets add this to the game. Lets bind jump to left alt";
042 feedback: "the jump height is controlled by holding down J, you see 47 bending his knees, and the longer you hold
J, the deeper he bends. Please bring that to Left Alt").

The jump is the engine's own (hero update 0x0fde9c60, the debug action "Jump" = VK_J); while the key is held the
plugin answers "held" for the engine's query, so the engine charges [hero +0x2f66] and bends the knees by it (legs
= (1 - charge) x length, 0x0fdeb6d0); the release jumps with the charge reached (tasks/notes/jump-key.md).
C1_2 lockstep with c47menu, god mode, ip_debug stays OFF: test_crouch's private copy with the crouch clips ported from
Contracts (else the plain C1_2 and part 6 is skipped, said so). Crouch depth = the charge while held (the bend's only
input) and how far 47's height (+0x8ec) sinks.
1. A short hold (4 frames) and a long hold (30 frames): during the hold the charge rises frame by frame (the bend gets
   deeper), the long hold reaches >= 0.45 (90 % of the engine's full 0.5); no jump while held; after the release
   the long one rises >= 200 cm, the short one at least 15 cm but >= 80 cm less; both land within 10 cm in < 2.5 s,
   health unchanged, one jump each (c47menu_jump[2]).
2. Held again at the top of a jump: refused ("in the air"), no rise above the first jump.
3. Held 1.5 s: the charge stays full, the release still jumps (>= 200 cm).
4. Alt + Tab (Alt down 10 frames, Tab down, focus lost, Alt up): no jump, the charge is dropped.
5. The console open: Left Alt does nothing (no press counted).
6. Crouched (CrouchKey Ctrl held): refused (reason 4), no rise.
7. Running forward: a hold jumps (>= 100 cm) and he keeps moving (>= 100 cm across the ground during the jump).
8. ip_debug is still 0 (the engine's other debug keys stay off).
9. The game clock goes back mid-hold (a load / restart starts it again; Antigravity review of ba3056b3): held on, the
   charge restarts from 0 and stays in 0..0.5 (before: negative, the legs stretched); released in that same update, no
   jump from the stale hold.
Screenshots: tools/test-results/jump_stand.png / jump_bent.png (standing, full bend) for eyes.
MUTATE: [Menu] JumpKey=0 -> no stub (red at 1); JumpPower=20 -> the long hold stays low (red at 1); ASI_FROM =
the 042 build (tap = full jump at once, no charge: tools/test-results/jump_charge/tap) -> red at 1.
`--stock` = without c47menu (expected FAIL).
"""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
import test_crouch as tcr

MUTATE = [("feature_off", "jump"), ("ini", "c47menu", "Menu", "JumpPower", "20"),
          ("const", "ASI_FROM", "jump_charge/tap/c47menu.asi")]   # (a literal: mutate.py parses it)
ASI_FROM = ""                         # "" = the built plugin; else a path under tools/test-results (a sabotage build)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results")
u32 = headless.u32
FULL_MIN_CM = 200                     # a full charge's rise (the engine's full jump: ~234 cm)
GAP_CM = 80                           # a short hold rises at least this much less than a long one
headless.Game.KEYS.setdefault("ctrl", (0x11, 0x1d))

def alt(g, down):
    lp = 1 | (0x38 << 16) | (1 << 29) | (0 if down else (3 << 30))
    u32.PostMessageW(g.hwnd, 0x0104 if down else 0x0105, 0x12, lp)

def main():
    stock = "--stock" in sys.argv
    asi = os.path.join(OUT, ASI_FROM) if ASI_FROM else ASI
    ini = os.path.join(os.path.dirname(ASI), "c47menu.ini")
    if ASI_FROM and os.path.exists(ini):  # the plugin's ini sits next to it: the built one's
        import shutil
        shutil.copy2(ini, os.path.join(os.path.dirname(asi), "c47menu.ini"))
    print("c47menu.asi:", asi)
    crouch_level = os.path.exists(tcr.CONTRACTS)
    if crouch_level:
        _, rel = headless.cached_level("C1_HongKong", tcr.build, key=("crouch", 1),
            depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
        rel = rel.replace("\\", "/")
    else:
        rel = "C1_HongKong/C1_2.zip"
    g = headless.Game(rel, lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [asi])
    res = {}
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        jd, nj = None, 8
        if not stock:
            b = Bin(asi); jd = g.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_jump"]
            nj = 12 if not ASI_FROM else 8
        def jdbg(): return struct.unpack("<%dI" % nj, g.p.read(jd, 4 * nj)) + (0,) * (12 - nj) if jd else (0,) * 12
        h = g.hero
        def y(): return struct.unpack("<f", g.p.read(h() + 0x8ec, 4))[0]
        def charge(): return struct.unpack("<d", g.p.read(h() + 0x2f66, 8))[0]
        def xz(): x, _, z = g.hero_pos(); return x, z
        def st(): return struct.unpack("<I", g.p.read(h() + 0x3034, 4))[0]
        def hp(): return struct.unpack("<i", g.p.read(h() + 0x3024, 4))[0]
        def watch(n):
            ys = []
            for _ in range(n): g.step(1); ys.append(y())
            return ys
        def hold(frames, shots=False):
            """Left Alt held `frames` updates, then released: (charges while held, heights while held, heights after).
            A focus change from another test window (crowded PC) cancels a hold on purpose (Alt+Tab): once more then."""
            for attempt in range(2):
                c0 = jdbg()[6]
                alt(g, True); cs, hs = [], []
                for i in range(frames):
                    g.step(1); cs.append(charge()); hs.append(y())
                    if shots and i == frames - 1: g.shot().save(os.path.join(OUT, "jump_bent.png"))
                alt(g, False); after = watch(75)
                if not jd or jdbg()[6] == c0 or attempt: return cs, hs, after
                print("   (hold cancelled by a focus change, again)")
                u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0007, 0, 0); g.step(30)
        def cut(): return g.plugin_call(asi, "c47menu_cutscene") & 0xffff if not stock else 0
        def no_cutscene(frames=3000):
            """C1_2's own cutscene (the car, about 40 s in: 47 has no control) plays in the middle of this test since
            the holds take longer: wait until its frame count stops (the plugin refuses jumps meanwhile - reason 1)."""
            n0, still, i = cut(), 0, 0
            while still < 15 and i < frames:
                g.step(1); i += 1
                n = cut(); still = still + 1 if n == n0 else 0; n0 = n
            return i
        def landed(ys, y0): return next((i for i in range(len(ys) - 1, 0, -1) if abs(ys[i] - y0) > 10), 0) + 1
        # 1. short and long holds
        g.step(10); g.shot().save(os.path.join(OUT, "jump_stand.png"))
        out = {}
        for name, frames in (("short", 4), ("long", 30)):
            y0, hp0, d0 = y(), hp(), jdbg()
            cs, hs, after = hold(frames, shots=name == "long")
            d1 = jdbg()
            # the rise from the bottom of the bend (the jump itself; from standing height it is that much less)
            rise, land = max(after) - min(hs), landed(after, y0)
            out[name] = dict(cs=cs, sink=y0 - min(hs), held_rise=max(hs) - y0, rise=rise, land=land, end=after[-1] - y0,
                             hp=(hp0, hp()), jumps=d1[2] - d0[2], st=st(), last=d1[8])
            print("1. %s hold (%d frames): charge while held %s, height sank %.1f cm (rose %.1f while held); released ->"
                  " rise %.1f from the bend (%+.1f from standing), settled after %d frames at %+.1f, hp %d -> %d, state %08x, jumps +%d (charge %d)" % (
                  name, frames, [round(c, 3) for c in cs], out[name]["sink"], out[name]["held_rise"], rise, max(after) - y0, land,
                  out[name]["end"], hp0, hp(), st(), d1[2] - d0[2], d1[8]))
            g.step(30)
        s, l = out["short"], out["long"]
        grows = all(b >= a - 1e-6 for a, b in zip(l["cs"], l["cs"][1:])) and l["cs"][-1] > l["cs"][0] + 0.2
        res["1. the charge (knee bend) grows while held"] = grows and l["cs"][-1] >= 0.45 and max(s["cs"]) < l["cs"][-1] - 0.1
        res["1. no jump while held"] = s["held_rise"] < 5 and l["held_rise"] < 5
        res["1. long hold jumps >= %d cm" % FULL_MIN_CM] = l["rise"] >= FULL_MIN_CM
        res["1. short hold jumps lower (>= 15, %d cm less)" % GAP_CM] = 15 <= s["rise"] <= l["rise"] - GAP_CM
        res["1. both land (10 cm, < 2.5 s), unhurt, on the ground"] = all(
            abs(o["end"]) < 10 and o["land"] < 75 and o["hp"][0] == o["hp"][1] and o["st"] & 0xa000 == 0 for o in (s, l))
        res["1. one jump each"] = s["jumps"] == 1 and l["jumps"] == 1
        d1 = jdbg()
        # 2. held again at the top of a jump
        y0 = y()
        alt(g, True)
        for _ in range(30): g.step(1)
        alt(g, False); ys = watch(8)
        alt(g, True); ys2 = []
        for _ in range(5): g.step(1); ys2.append(y())
        alt(g, False); ys2 += watch(60)
        d2 = jdbg()
        print("2. held at +%.1f (state %08x): later peak +%.1f, refusals %d (last %d); dbg %s" % (
            max(ys) - y0, st(), max(ys2) - y0, d2[3] - d1[3], d2[4], d2))
        res["2. no jump in mid-air"] = max(ys + ys2) - y0 <= l["rise"] + 5 and d2[2] - d1[2] == 1 and d2[3] > d1[3] and d2[4] == 5
        g.step(30)
        # 3. held 1.5 s
        y0 = y(); cs, hs, after = hold(45)
        d3 = jdbg()
        print("3. held 1.5 s: charge at the end %.3f, rise %.1f from the bend, jumps +%d; dbg %s" % (cs[-1], max(after) - min(hs), d3[2] - d2[2], d3))
        res["3. a long hold stays charged and jumps"] = cs[-1] >= 0.45 and max(after) - min(hs) >= FULL_MIN_CM and d3[2] - d2[2] == 1
        g.step(30)
        # 4. Alt + Tab
        y0 = y()
        alt(g, True); g.step(10); c_held = charge()
        u32.PostMessageW(g.hwnd, 0x0104, 0x09, 1 | (0x0f << 16) | (1 << 29)); g.step(1)
        u32.PostMessageW(g.hwnd, 0x0008, 0, 0); g.step(1)                         # WM_KILLFOCUS
        u32.PostMessageW(g.hwnd, 0x0105, 0x09, 1 | (0x0f << 16) | (1 << 29) | (3 << 30)); alt(g, False)
        ys = watch(30); c_after = charge()
        u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0007, 0, 0); g.step(2)   # back: active, focus
        d4 = jdbg()
        print("4. Alt+Tab: charge %.3f -> %.3f, peak +%.1f, jumps +%d, cancelled +%d" % (
            c_held, c_after, max(ys) - y0, d4[2] - d3[2], d4[6] - d3[6]))
        res["4. Alt+Tab does not jump"] = max(ys) - y0 < 20 and d4[2] == d3[2] and c_after == 0.0
        # 5. console
        y0 = y(); g.press("tilde"); g.step(3); alt(g, True); g.step(10); alt(g, False); ys = watch(30)
        g.press("tilde"); g.step(3)
        d5 = jdbg()
        print("5. console: peak +%.1f, presses +%d" % (max(ys) - y0, d5[1] - d4[1]))
        res["5. not with the console open"] = max(ys) - y0 < 20 and d5[1] == d4[1] and d5[2] == d4[2]
        # 6. crouched
        waited = no_cutscene(); print("   waited %d frames for the cutscene to end (frames counted %d)" % (waited, cut()))
        # (wait until the mod's crouch is really on - c47menu_crouch >> 24 - a busy machine once judged him not yet
        # crouched; one more Ctrl press if it never engages)
        def crouched(): return (g.plugin_call(asi, "c47menu_crouch") >> 24) & 1 if not stock else 0
        g.key_down("ctrl"); g.step(20)
        for tries in range(2):
            for _ in range(60):
                if crouched(): break
                g.step(1)
            if crouched() or stock: break
            g.key_up("ctrl"); g.step(5); g.key_down("ctrl"); g.step(20)
        g.step(10); y0 = y()
        print("   crouch export after Ctrl down %08x (crouched %d)" % (g.plugin_call(asi, "c47menu_crouch") if not stock else 0, crouched()))
        cs, hs, after = hold(20); g.key_up("ctrl"); g.step(20)
        d6 = jdbg()
        print("6. crouched: charge %.3f, peak +%.1f, refusals +%d (last %d); dbg %s" % (
            max(cs), max(hs + after) - y0, d6[3] - d5[3], d6[4], d6))
        if crouch_level:
            res["6. not while crouched"] = max(hs + after) - y0 < 20 and d6[2] == d5[2] and d6[4] == 4
        else:
            print("6. SKIPPED: no Contracts install for the crouch clips (%s)" % tcr.CONTRACTS)
        # 7. running
        waited = no_cutscene(); print("   waited %d frames for the cutscene to end (frames counted %d)" % (waited, cut()))
        g.key_down("forward"); g.step(20)
        y0 = y(); p0 = xz(); cs, hs, after = hold(15); p1 = xz(); g.key_up("forward"); g.step(20)
        d7 = jdbg()
        moved = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        print("7. running: charge %.3f, peak +%.1f, moved %.0f cm, jumps +%d; dbg %s" % (max(cs), max(after) - y0, moved, d7[2] - d6[2], d7))
        res["7. running jump"] = max(after) - y0 >= 100 and moved >= 100 and d7[2] - d6[2] == 1
        # 8. the debug keys stay off
        si = g.sysinterface()
        dbgf = struct.unpack("<f", g.p.read(si + 0xa75, 4))[0]
        print("8. ip_debug %.1f, stub runs %d, hp %d" % (dbgf, jdbg()[7], hp()))
        res["8. ip_debug still off"] = dbgf == 0.0
        # 9. the game clock goes back mid-hold
        g.step(30)
        # (the engine rewrites its clock every frame, so the test moves the hold's start instead: [11] = &JP_T0)
        def back(sec):
            a = jdbg()[11]
            if a: g.p.write(a, struct.pack("<d", struct.unpack("<d", g.p.read(a, 8))[0] + sec))
        y0 = y(); alt(g, True); g.step(10); c_before = charge()
        back(100.0); cs = []
        for _ in range(8): g.step(1); cs.append(charge())
        alt(g, False); after = watch(75)
        print("9. clock back 100 s while held: charge %.3f before, then %s, released -> peak +%.1f" % (
            c_before, [round(c, 3) for c in cs], max(after) - y0))
        res["9. clock back: charge stays 0..0.5, charges again, jumps"] = (
            all(0.0 <= c <= 0.5 for c in cs) and cs[-1] >= 0.4 and max(after) - y0 >= 100)
        g.step(30); y0 = y(); j0 = jdbg()[2]; alt(g, True); g.step(10); back(100.0); alt(g, False); after = watch(40)
        print("   clock back and released at once: peak +%.1f, jumps +%d, charge %.3f" % (max(after) - y0, jdbg()[2] - j0, charge()))
        res["9. clock back + release: no jump from the old hold"] = max(after) - y0 < 20 and jdbg()[2] == j0
        res["alive"] = g.alive() and hp() > 0
    except Exception as e:
        print("error:", e); res["ran"] = False
    finally:
        g.close()
    for k, v in res.items(): print("%-60s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
