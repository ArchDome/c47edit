"""Automated headless test: dual pistols with uneven clips - when ONE gun runs dry the reload does not start; 47 keeps
firing the gun that still has bullets, and only when BOTH are empty does a click reload them (both: the right gun,
then the left with its mirrored clip). Playtest 042, owner 12:30: "Hardballer 7 in the left hand, Beretta 15 in the
right: when the Hardballer runs out that shouldn't trigger the reload, keep shooting with the right gun".
(c47menu dual_reload.rs, [Menu] DualReloadBoth; the set-up as test_dual_reload.py: C1_4 with C47's own mirrored reload
clips, giveall, Uzi, Holster, hold Tab + quick key 2 twice = two pistols in hand.)

Case: the clips set to right 6 / left 2 (item +0xed), then one click every 0.8 s. Per click the test prints both clips,
whether the reload action runs (hero +0x75e & 0x400000) and 47's shots (c47menu_shots).
PASS when: the left clip reaches 0 while the right still has rounds, and then
  - no reload action starts while the right gun has rounds, and the left clip stays 0 (no instant refill);
  - the right gun keeps firing: its clip goes down to 0 on the following clicks;
  - with both empty, the next click starts the reload, and in the end both clips are full and the left reload
    played an RR_Mir_ clip (the order of the reload clips, right then left, is printed, not judged);
  - then right 0 / left 5 and the reload KEY: the reload still runs (right gun full again).
`--stock`: DualReloadBoth=0 (prints what the game does).   exit 0 = pass"""
import os, sys, shutil, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_quick_items as Q
import test_dual_quickkeys as D
import test_dual_reload as DR
RUN_ALONE = True
u32 = headless.u32
PLUG = os.path.join(TOOLS, "test-results", "dual_uneven_plugin")
MUTATE = [("ini", "c47menu", "Menu", "DualKeepFiring", "0"), ("ini", "c47menu", "Menu", "DualReloadBoth", "0")]   # 042 change alone; the whole dual reload

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(Q.ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nDualReloadBoth=%d\n" % (0 if stock else 1))
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    _, rel = headless.cached_level("C1_HongKong", DR.build, key=("dual_reload_mir", 1),
                                   depends=[src, os.path.join(TOOLS, "anm_crouch_port.py"), os.path.join(TOOLS, "anm_mirror.py")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
    ok = False
    try:
        g.advance(1.5)
        hero = g.hero(); vt = g.p.u32(hero)
        call = lambda vf, *a: g.remote.call(g.p.u32(vt + vf), a, this=hero)
        def to(want):
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
            return False
        to("SubUzi"); Q.click(g); g.advance(0.8)
        g.press("holster"); Q.settle(g, 1.0)
        g.key_down("map"); g.step(3)
        for _ in range(2):
            g.press("2"); Q.settle(g, 2.0); Q.click(g); g.advance(0.4)
        g.key_up("map"); g.step(3); g.advance(1.5)
        R, L = call(0x78c), call(0x788)
        print("hands", D.hands(g, hero))
        if not R or not L or R == L: print("FAIL: not dual-wielding"); sys.exit(1)
        clip = lambda it: DR.clip(g, it)
        full = (clip(R), clip(L))
        print("full clips right %d left %d" % full)
        active = lambda: struct.unpack_from("<I", g.p.read(hero + 0x75e, 4))[0] & 0x400000 != 0
        shots = (lambda: 0) if stock else (lambda: g.plugin_call(asi, "c47menu_shots") >> 16)
        def cname():
            p = g.p.u32(hero + DR.HERO_CLIP)
            try: return g.p.read(p, 0x50).split(b"\0")[0].decode("latin-1") if p else "-"
            except Exception: return "?"
        g.p.write(R + 0xed, struct.pack("<i", 6)); g.p.write(L + 0xed, struct.pack("<i", 2)); g.advance(0.5)
        c = (240 << 16) | 320
        rows = []; names = []
        for i in range(12):
            s0 = shots()
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            act = False
            for _ in range(8):
                g.advance(0.1); a = active(); act = act or a
                if a and (not names or names[-1] != cname()): names.append(cname())
            r_, l_ = clip(R), clip(L)
            rows.append((r_, l_, act, shots() - s0))
            print("click %2d: right %2d left %2d  reload %s  shots %d" % (i + 1, r_, l_, "RUNS" if act else "-", shots() - s0))
            if act: break
        # let a started reload finish
        for _ in range(160):
            g.advance(0.1)
            if active() and (not names or names[-1] != cname()): names.append(cname())
            if (clip(R), clip(L)) == full and not active(): break
        g.advance(1.0)
        e = (clip(R), clip(L))
        print("end clips right %d left %d (full %s); reload clips played %s" % (e[0], e[1], full, names))
        # the reload KEY still reloads with one gun dry and the other loaded (the fire code's request is the one dropped)
        g.p.write(R + 0xed, struct.pack("<i", 0)); g.p.write(L + 0xed, struct.pack("<i", 5)); g.advance(0.5)
        g.press("reload"); key_act = False
        for _ in range(140):
            g.advance(0.1); key_act = key_act or active()
            if key_act and not active() and clip(R) == full[0]: break
        g.advance(0.5)
        key_end = (clip(R), clip(L))
        print("reload key with right 0 / left 5: reload ran %s, clips after %s" % (key_act, key_end))
        # the click that emptied the left gun, then what followed
        k = next((i for i, (r_, l_, a, s) in enumerate(rows) if l_ == 0), None)
        checks = {}
        checks["left empties while the right has rounds"] = k is not None and rows[k][0] > 0
        after = rows[k:] if k is not None else []
        checks["no reload while the right gun has rounds"] = bool(after) and not any(a for (r_, l_, a, s) in after if r_ > 0)
        checks["left stays empty meanwhile (no instant refill)"] = bool(after) and all(l_ == 0 for (r_, l_, a, s) in after if not a)
        checks["right gun keeps firing down to 0"] = any(r_ == 0 and l_ == 0 for (r_, l_, a, s) in after)
        checks["both empty: a click reloads both"] = bool(rows) and rows[-1][2] and e == full
        if not stock: checks["left reload uses the mirrored clip"] = any(n.startswith("RR_Mir_") for n in names)
        checks["reload key still reloads with one gun dry"] = key_act and key_end[0] == full[0]
        for kk, v in checks.items(): print("%-50s %s" % (kk, "ok" if v else "FAIL"))
        ok = all(checks.values())
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
