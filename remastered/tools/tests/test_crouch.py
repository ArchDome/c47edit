"""Automated headless test: hold Ctrl = crouch walk (c47menu crouch.rs, [Menu] CrouchKey), separate from the stock
sneak (Space).

Needs the owner's own Hitman: Contracts install (other hitman titles/Hitman Contracts): the crouch clips are ported
from it into a private copy of the test install's C1_2 (tools/anm_crouch_port.py) - without it the test SKIPs
(exit 0, says so). Lockstep, C1_2:
  1. walk forward 2 s (normal walk)
  2. hold Ctrl, walk forward 2 s: sneak speed (< 60 % of the walk), the 5 sneak + 2 turn-in-place slots hold the RR_Crouch_* clips
     (hero vfunc 0x690 lookups), the plugin reports one engaged press
  3. release Ctrl: the sneak slots hold the original sneak clips again, walking is back to full speed
     (over 85 % of the first walk)
  4. (C1_2, both plugins with the test install's shipped inis, as the player: c47turn ContractsSneak / SneakPace,
     c47menu CrouchSlotData=0) Space sneak, walk W 2 s; hold Ctrl, walk 1 s; let go; walk W 2 s. The sneak speed after
     the crouch must be within 10 % of the one before, and the sneak-forward slot (+0x2711) +0x1c (speed, double),
     +0x24 (frames) and +0x28 (root motion) must equal their pre-crouch values (bughunt-c47turn #1: c47turn crouch_slots
     restored the slot only when the stock handle came back, so a Contracts sneak kept the crouch's data, ~37 instead of
     ~133 cm/s). MUTATE c47turn [Move] CrouchReleaseSwap=0 = the old release.
  5. (same game) the load lock (c47menu load_lock.rs) and hold-to-crouch: hold Ctrl, lock (c47menu_lk_bridge, as a load's
     hand-over), Ctrl auto-repeats (swallowed) and is let go while locked (its key-up swallowed too), unlock: the crouch
     must be off (it stayed on: AI read him crouched, the next press was refused - bughunt-menus #5) and the next Ctrl
     press must crouch again. MUTATE env C47_LK_CROUCH_OFF=1 = the unlock's crouch release off.
Screens: test-results/crouch_test_*.png. `--stock`: without the plugin (expected FAIL: Ctrl does nothing; part 4 / 5
skipped). exit 0 = pass"""
import os, shutil, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
sys.path.insert(0, TOOLS)
from anm_crouch_port import CONTRACTS   # "other ioi games" (was "other hitman titles": the test SKIPped since the rename)
MUTATE = [("ini", "c47menu", "Menu", "CrouchKey", "0"), ("ini", "c47turn", "Move", "CrouchReleaseSwap", "0"),
          ("env", "C47_LK_CROUCH_OFF", "1")]
SPEED_TOL = 0.10    # part 4: sneak speed after the crouch within this share of the speed before
OUT = os.path.join(TOOLS, "test-results")
SLOTS = {0x1001: ("Sneak_Ambient", "RR_Crouch_Ambient"), 0x2711: ("Sneak_Forward*", "RR_Crouch_Forward"),
         0x27b5: ("Sneak_Backward*", "RR_Crouch_Backwards"), 0x2859: ("Sneak_Left*", "RR_Crouch_Strafe_Left"),
         0x28fd: ("Sneak_Right*", "RR_Crouch_Strafe_Right"),
         0x20a9: (None, "RR_Crouch_Turn90_Left"), 0x214d: (None, "RR_Crouch_Turn90_Right")}   # turn in place: original = whatever was there

def build(path):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, path], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(path): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])

def release_part(rel):
    """Parts 4 and 5 (see the docstring). Returns {check: ok}."""
    from test_fp_jitter import plugin_set
    plugins, tmp = plugin_set(None)                  # c47turn + c47menu with the test install's shipped inis (temp copy)
    menu = [p for p in plugins if p.lower().endswith("c47menu.asi")][0]
    g = headless.Game(rel, lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    checks = {}
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        call = lambda n, *a: g.plugin_call(menu, n, a)
        if os.environ.get("C47_LK_CROUCH_OFF") == "1":
            call("c47menu_lk_bridge", 2); print("MUTATE applied: env C47_LK_CROUCH_OFF=1 (the unlock's crouch release off)")
        name = lambda a: g.p.cstr(a, 30) if a > 0x10000 else "-"
        def slot():
            b = g.p.read(h + 0x2711, 0xa4)
            return {"clip": name(struct.unpack_from("<I", b, 0)[0]), "speed": struct.unpack_from("<d", b, 0x1c)[0],
                    "frames": struct.unpack_from("<I", b, 0x24)[0], "rm": struct.unpack_from("<3f", b, 0x28)}
        def walk(secs):                               # cm/s over a W hold (the same start-up in every walk)
            p0 = np.array(g.hero_pos()); g.hold("forward", secs)
            return float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])) / secs
        # ---- part 4: Space sneak -> Ctrl crouch -> release -> sneak
        g.press("sneak"); g.step(5)
        v1 = walk(2.0); s1 = slot()
        g.key_down("ctrl"); g.step(3); vc = walk(1.0); sc = slot()
        g.key_up("ctrl"); g.step(3); s2 = slot()
        v2 = walk(2.0); s3 = slot()
        g.shot(os.path.join(OUT, "crouch_test_4_sneak_after.png"))
        for tag, x in (("sneak before Ctrl", s1), ("Ctrl held", sc), ("just let go", s2), ("sneak after", s3)):
            print("  slot 0x2711 %-17s %-22s +0x1c %.4f  frames %3d  root motion (%.1f, %.1f, %.1f)"
                  % (tag, x["clip"], x["speed"], x["frames"], *x["rm"]))
        same = lambda a, b: a["clip"] == b["clip"] and abs(a["speed"] - b["speed"]) < 1e-6 * max(1.0, abs(b["speed"])) \
            and a["frames"] == b["frames"] and max(abs(p - q) for p, q in zip(a["rm"], b["rm"])) < 0.01
        print("  sneak %.1f cm/s before Ctrl, crouch %.1f cm/s, sneak %.1f cm/s after (%+.1f %%, tolerance %.0f %%)"
              % (v1, vc, v2, 100 * (v2 - v1) / max(v1, 1e-3), 100 * SPEED_TOL))
        checks["4: Space sneak plays Contracts' sneak (RR_Sneak_Forward)"] = s1["clip"].startswith("RR_Sneak")
        checks["4: Ctrl crouches (RR_Crouch_Forward, slower)"] = sc["clip"] == "RR_Crouch_Forward" and vc < 0.6 * v1
        checks["4: after the crouch, sneak slot +0x1c / +0x24 / +0x28 as before"] = same(s2, s1) and same(s3, s1)
        checks["4: after the crouch, sneak speed as before"] = abs(v2 - v1) <= SPEED_TOL * v1
        # ---- part 5: Ctrl held through a load lock, let go while locked
        g.press("sneak"); g.step(5)                    # sneak off again (plain walk), as before part 4
        crouch_on = lambda: (call("c47menu_crouch") >> 24) & 1
        locked = lambda: call("c47menu_lk_state") & 1
        def wait(want, frames=200):
            for _ in range(frames):
                if locked() == want: return True
                g.step(1); time.sleep(0.01)
            return locked() == want
        g.key_down("ctrl"); g.step(3); on1 = crouch_on(); clip1 = name(g.p.u32(h + 0x2711))
        rel0 = call("c47menu_lk_bridge", 9)
        from pe_util import Bin                        # load_lock's counters (c47menu_lk): [4] locks begun, [5] keys re-sent
        b = Bin(menu); lk_addr = g.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_lk"]
        lkc = lambda: struct.unpack("<8I", g.p.read(lk_addr, 32))
        k0 = lkc()
        def lstep(n):                                  # frames under the lock: the bridge (3 s of wall time) kept fresh,
            for _ in range(n): call("c47menu_lk_bridge", 1); g.step(1)    # or a slow frame let it drop in between
        call("c47menu_lk_bridge", 1); got_lock = wait(1)
        sw0 = call("c47menu_lk_state") >> 8
        for _ in range(3):                             # the held key's auto-repeat (a real keyboard's): swallowed
            call("c47menu_lk_bridge", 1); headless.u32.PostMessageW(g.hwnd, 0x0100, 0x11, 1 | (0x1D << 16) | (1 << 30)); lstep(2)
        swallowed = call("c47menu_lk_probe", 0x11) & 1
        call("c47menu_lk_bridge", 1); g.key_up("ctrl"); lstep(3)
        still_locked = locked(); on_locked = crouch_on(); lk_mid = (call("c47menu_lk_state") >> 8) - sw0
        k1 = lkc(); print("  lock counters: locks begun %d, keys re-sent %d (one lock = 1 / 0)" % (k1[4] - k0[4], k1[5] - k0[5]))
        call("c47menu_lk_bridge", 0); unlocked = wait(0); g.step(5)
        on2 = crouch_on(); clip2 = name(g.p.u32(h + 0x2711)); rel1 = call("c47menu_lk_bridge", 9)
        g.key_down("ctrl"); g.step(3); on3 = crouch_on(); clip3 = name(g.p.u32(h + 0x2711))
        g.key_up("ctrl"); g.step(3)
        print("  lock: Ctrl held -> crouch %d (%s); locked %s, repeat swallowed %d, key-up while locked %d (crouch then %d,"
              " %d messages swallowed); unlocked %s ->"
              " crouch %d (%s), release posts %d; next Ctrl press -> crouch %d (%s)"
              % (on1, clip1, got_lock, swallowed, still_locked, on_locked, lk_mid, unlocked, on2, clip2, rel1 - rel0, on3, clip3))
        # the bug's set-up: the 3 repeats AND the key-up swallowed (4), so the crouch is still on under the lock
        checks["5: lock on with Ctrl held, its repeat and key-up swallowed"] = on1 == 1 and got_lock and swallowed == 1 \
            and still_locked == 1 and lk_mid == 4 and on_locked == 1
        checks["5: unlocked: crouch off, sneak clip back"] = unlocked and on2 == 0 and not clip2.startswith("RR_Crouch")
        checks["5: next Ctrl press crouches"] = on3 == 1 and clip3 == "RR_Crouch_Forward"
    finally:
        g.close()
        if tmp: shutil.rmtree(tmp, ignore_errors=True)
    return checks

def main():
    stock = "--stock" in sys.argv
    if not os.path.exists(CONTRACTS):
        print("SKIP: no Hitman: Contracts install to port the crouch clips from (%s)" % CONTRACTS); sys.exit(0)
    path, rel = headless.cached_level("C1_HongKong", build, key=("crouch", 1),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        look = lambda nm: g.remote.call(g.p.u32(g.p.u32(h) + 0x690), (g.remote.alloc(nm.encode() + b"\0"),), this=h)
        want = {off: look(cr) for off, (sn, cr) in SLOTS.items()}
        def walk(tag):
            p0 = np.array(g.hero_pos()); g.hold("forward", 2.0); g.advance(0.3); g.shot(os.path.join(OUT, "crouch_test_%s.png" % tag))
            return float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        def slots(): return {off: g.p.u32(h + off) for off in SLOTS}
        d_walk = walk("1_walk")
        before = slots()
        g.key_down("ctrl"); g.step(3)
        held = slots(); d_crouch = walk("2_crouch")
        g.key_up("ctrl"); g.step(3)
        after = slots(); d_after = walk("3_released")
        dbg = 0 if stock else g.plugin_call(ASI, "c47menu_crouch")
    finally:
        g.close()
    crouch_slots = all(held[o] == want[o] and want[o] for o in SLOTS)
    restored = all(after[o] == before[o] for o in SLOTS)
    # C4_1: the engine's own lookup (hero vfunc 0x690) can't find 47's clips there after set-up - the plugin walks his
    # clip array instead; check Ctrl puts the crouch clip (by name: records hold it inline) in the sneak-forward slot
    lv4 = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    def build4(path):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), lv4, path], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(path): raise RuntimeError("anm_crouch_port failed (C4_1)")
    path4, rel4 = headless.cached_level("C4_ColombianRainForest", build4, key=("crouch", 1),
        depends=[lv4, os.path.join(TOOLS, "anm_crouch_port.py")])
    g = headless.Game(rel4.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        g.key_down("ctrl"); g.step(3); c4 = g.p.cstr(g.p.u32(h + 0x2711), 30); g.key_up("ctrl"); g.step(3)
    finally:
        g.close()
    print("C4_1: Ctrl puts %r in the sneak-forward slot" % c4)
    engaged = (dbg >> 8) & 0xff                    # CROUCH_DBG: presses | engaged << 8 (one Ctrl press in this game)
    ok = crouch_slots and restored and d_crouch < 0.6 * d_walk and d_after > 0.85 * d_walk and c4 == "RR_Crouch_Forward" and engaged == 1
    print("walk %.0f cm; Ctrl held: %.0f cm, crouch clips in the sneak + turn slots %s; released: %.0f cm, original clips back %s; plugin %#x"
          % (d_walk, d_crouch, crouch_slots, d_after, restored, dbg))
    if not stock:
        checks = release_part(rel.replace("\\", "/"))
        for k, v in checks.items(): print("  %s %s" % ("ok  " if v else "FAIL", k))
        ok = ok and len(checks) == 7 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
