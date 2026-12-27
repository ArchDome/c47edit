"""Automated headless test: hold E = the context menu, the wheel scrolls it, releasing E chooses (c47menu ctx_hold.rs;
playtest 004; playtest 005: the wheel only, no W/S). The right mouse button keeps working.

C1_2, lockstep, c47menu: the nearest NPC is killed (Die native), 47 is put 70 cm from the body facing it (test_disguise_
noskip's recipe) and the view is tilted down until the context menu has entries ([CrossHairSelection +0x15] > 0;
measured: "Pick up UZI / Take clothes / Cancel"). Checks, read from the game's memory (CUI +0xc = CrossHairSelection,
byte +4 = open, +5 = the highlighted entry's text, hero +0x4c = item in hand):
  1. E held 0.6 s -> the menu is open
  2. a wheel notch down then up while it is open -> the highlighted text changes and comes back; 47 stays (< 5 cm)
  3. the wheel to "Take clothes", then E released -> the menu closes and 47 changes into the guard's clothes
  4. the right mouse button still opens it (stock path)
  5. a quick E tap (released at once) does not open it and does the default action (something changes: the item in
     hand, the outfit or what the crosshair offers)
`--stock`: no plugin (expected to FAIL: E never opens the menu).
"""
import math, os, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("ini", "c47menu", "Menu", "HoldContext", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = "timing"              # the hold time is wall-clock (worker)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
u32 = headless.u32

def setup(g):
    g.advance(1.5)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc)
    g.advance(3.0)
    body = np.array(g.char_pos(npc))
    m = g.p.read(hero + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([70.0, 10.0, 0.0]))) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
    p0 = np.array(g.hero_pos()); g.hold("back", 0.2); dd = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
    def he():
        hp = np.array(g.hero_pos()); return (math.degrees(math.atan2(body[2] - hp[2], body[0] - hp[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
    for _ in range(60):
        e = he()
        if abs(e) < 3: break
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        g.turn(-e * 4, 0); g.step(4)
        if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
    return body, off                     # take_menu_lock (Q60) faces 47 onto the body itself

def dress(g):
    """47's outfit name (player vfunc 0x508, as test_checkpoint reads it)."""
    h = g.hero(); r = g.remote.call(g.p.u32(g.p.u32(h) + 0x508), (), this=h)
    return g.p.cstr(r, 80) if r else None

def cs(g, cui):
    c = g.p.u32(cui + 0xc)
    t = g.p.u32(c + 5)
    return {"open": g.p.read(c + 4, 1)[0], "count": struct.unpack("<i", g.p.read(c + 0x15, 4))[0],
            "text": g.p.cstr(t, 40) if t > 0x10000 else ""}

def wheel(g, notches):
    """Posted wheel notches (+ = up = the previous entry) at the window centre."""
    for _ in range(abs(notches)):
        d = 120 if notches > 0 else -120
        u32.PostMessageW(g.hwnd, 0x020A, (d & 0xffff) << 16, (240 << 16) | 320); wall(g, 0.2)

def wall(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.015)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False; chk = {}
    try:
        setup(g); g.step(5)
        # CUI: through the plugin's export, or (stock) found the same way the plugin does - not needed: stock fails at 1
        cui = (g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff) if not stock else 0
        if not cui: raise SystemExit("no CUI (stock run): FAIL")
        for _ in range(12):
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 120); g.step(4)
        s0 = cs(g, cui); print("menu available:", s0)
        p0 = np.array(g.hero_pos())
        g.key_down("action"); wall(g, 0.6)
        s1 = cs(g, cui); chk["1 E held -> open"] = s1["open"] == 1
        wheel(g, -1); s2 = cs(g, cui)
        wheel(g, 1); s3 = cs(g, cui)
        moved = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        print("open: %s; after wheel down: %r; after wheel up: %r; 47 moved %.1f cm" % (s1, s2["text"], s3["text"], moved))
        chk["2 wheel scrolls, 47 stays"] = s2["text"] != s3["text"] and s2["open"] == 1 and s3["open"] == 1 and moved < 5
        # here only "Take clothes" and "Cancel" can be highlighted ("Pick up UZI" never is - the game's own wheel
        # toggles between the two as well, scratch/ctx_wheel2.py): step to "Take clothes" and release E there
        for _ in range(3):
            if cs(g, cui)["text"].lower().startswith("take"): break
            wheel(g, 1)
        s3b = cs(g, cui); suit0 = dress(g)
        g.key_up("action"); wall(g, 0.5); g.advance(4.0)
        s4 = cs(g, cui); cnt = g.plugin_call(ASI, "c47menu_hold_ctx")
        suit1 = dress(g)
        print("highlighted before release: %r; 47 wore %r, now %r" % (s3b["text"], suit0, suit1))
        print("E released: %s; counter opens %d taps %d steps %d picks %d" % (s4, cnt & 0xff, (cnt >> 8) & 0xff, (cnt >> 16) & 0xff, cnt >> 24))
        chk["3 release chooses"] = (s4["open"] == 0 and (cnt >> 24) >= 1 and s3b["text"].lower().startswith("take")
                                    and suit1 != suit0)
        wall(g, 1.0)
        for _ in range(12):                                  # the target may have changed (picked up / clothes)
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 60); g.step(4)
        c = (240 << 16) | 320
        u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
        s5 = cs(g, cui); chk["4 right mouse still opens"] = s5["open"] == 1 or s5["count"] == 0
        print("right click:", s5)
        if s5["open"] == 1:
            u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
        for _ in range(12):
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 60); g.step(4)
        it0 = g.p.u32(g.hero() + 0x4c); d0 = dress(g); a0 = cs(g, cui)
        g.key_down("action"); g.step(1); g.key_up("action"); wall(g, 0.5); g.advance(3.0)
        s6 = cs(g, cui); cnt2 = g.plugin_call(ASI, "c47menu_hold_ctx")
        it1 = g.p.u32(g.hero() + 0x4c); d1 = dress(g)
        # playtest 005: the tap must DO the default action (the game missed an E down + up posted in one go)
        chk["5 tap = default action, no menu"] = s6["open"] == 0 and (it1 != it0 or d1 != d0 or s6["count"] != a0["count"])
        print("tap: before %s, after %s, taps passed on %d; item in hand %#x -> %#x, outfit %r -> %r" % (
            a0, s6, (cnt2 >> 8) & 0xff, it0, it1, d0, d1))
        for k, v in chk.items(): print("  %-28s %s" % (k, "ok" if v else "FAIL"))
        ok = all(chk.values()) and len(chk) == 5 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
