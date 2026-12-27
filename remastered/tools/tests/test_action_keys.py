"""Automated headless test: playtest 004's new keys (session movement) - B drags / drops a body, F is bullet time,
Tab is the dual-wield modifier.
(c47menu keys.rs DragKey / BulletTimeKey / DualKey; c47turn Drag section)

C1_2, shipped plugin set (c47turn + c47menu):
D  the nearest NPC killed (the scripts' Die native), 47 placed 25 cm from the body. B: 47 drags it (state bit
   0x200000), walking back he moves at drag speed (< 150 cm/s; walking back alone ~175); B again: he lets go. 47 put
   5 m away: B takes nothing. A right click while dragging drops him (playtest 006: right mouse drops again) (no body in reach). Dragging again, the run key held 1 s lets go (playtest 007). The laptop never opens on B (stock Hitman.cfg binds B to ShowLaptop).
S  F: the time scale (ZSysInterface +0x398d) goes 1.0 -> 0.1 (the engine's SlowMotion, Scroll Lock), F again -> 1.0.
T  the input manager's own answer to "MultipleSelection" (vfunc 0x24, the query the item menu makes - C47's dual
   wield: hold it and pick two pistols) while Tab is held: true (stock false); with Ctrl held: false (playtest 006: only
Tab picks a second item - Ctrl is the crouch key and no longer reaches the game).
--stock: without the two plugins (expected FAIL).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from pe_util import Bin
MUTATE = [("no_plugin", "c47menu"), ("ini", "c47turn", "Move", "SprintBreaksDrag", "0"), ("ini", "c47menu", "Menu", "BulletTimeKey", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = False
os.environ.setdefault("C47_CRASHLOG", "0")
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
TURN, MENU = os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")
headless.Game.KEYS.setdefault("f", (0x46, 0x21)); headless.Game.KEYS.setdefault("tab", (0x09, 0x0F))
u32 = headless.u32

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[] if stock else [TURN, MENU])
    out = {}
    try:
        g.advance(1.5)
        si = g.sysinterface(); dlc = g.p.modules()["hitmandlc.dlc"]
        hero = g.hero(); st = lambda: g.p.u32(hero + 0x3034)
        drag_cnt = (lambda: struct.unpack("<7I", g.p.read(g.p.modules()["c47turn.asi"] + Bin(TURN).exports["c47turn_drag"] - Bin(TURN).base, 28))) \
            if not stock else (lambda: (0,) * 6)
        # --- T: MultipleSelection key
        im = g.p.u32(si + 0x37b1); q = g.p.u32(g.p.u32(im) + 0x24); name = g.remote.alloc(b"MultipleSelection\0")
        def multi(key):
            g.key_down(key); g.step(3); r = g.remote.call(q, (name, 0), this=im) & 0xff; g.key_up(key); g.step(3); return r
        out["tab"], out["ctrl"] = multi("tab"), multi("ctrl")
        # --- S: F = bullet time
        ts = lambda: struct.unpack("<f", g.p.read(si + 0x398d, 4))[0]
        g.press("f"); g.step(3); s1 = ts(); g.press("f"); g.step(3); s2 = ts()
        out["slowmo"] = (s1, s2)
        # --- D: drag
        h = np.array(g.hero_pos())
        npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        g.remote.call(dlc + (0xfe009c0 - 0x0fcc0000), (), this=npc)   # Die native
        g.advance(3.0)
        body = np.array(g.char_pos(npc))
        m = g.p.read(hero + 0x8c4, 36)
        def place(off):
            bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([off, 10.0, 0.0]))) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
        place(500.0)
        g.press("laptop"); g.step(5); far = (bool(st() & 0x200000), drag_cnt())
        place(25.0)
        g.press("laptop"); g.step(5); on = bool(st() & 0x200000); c_on = drag_cnt()
        p0 = np.array(g.hero_pos()); g.hold("back", 1.0); speed = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        # playtest 006: the right mouse button drops the dragged body again (reverts 005's "B only")
        c = (240 << 16) | 320
        u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); g.advance(1.0)
        rmb = (bool(st() & 0x200000), g.plugin_call(MENU, "c47menu_drag_rmb") if MENU in g.plugin_handles else 0)
        off = bool(st() & 0x200000)
        p0 = np.array(g.hero_pos()); g.hold("back", 1.0); speed2 = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        # playtest 007: holding run while dragging lets go (c47turn [Move] SprintBreaksDrag)
        body = np.array(g.char_pos(npc)); place(25.0)
        g.press("laptop"); g.step(5); redrag = bool(st() & 0x200000)
        g.hold("run", 1.0); g.step(2); out["sprint"] = (redrag, bool(st() & 0x200000), drag_cnt()[6])
        out["drag"] = (far, on, c_on, speed, off, speed2, drag_cnt()); out["rmb"] = rmb
        out["alive"] = g.alive()
    finally:
        g.close()
    print("T MultipleSelection (dual wield) with Tab held: %d, with Ctrl held: %d" % (out["tab"], out["ctrl"]))
    print("S F: time scale %.2f, F again: %.2f" % out["slowmo"])
    far, on, c_on, speed, off, speed2, c_end = out["drag"]
    print("D B 5 m from the body: dragging %s (c47turn counters %s); B at 25 cm: dragging %s (body %.0f cm away, %d dead "
          "bodies seen); walking back %.0f cm/s; B again: dragging %s, walking back %.0f cm/s; counters %s" % (
          far[0], far[1][:4], on, struct.unpack("<f", struct.pack("<I", c_on[5]))[0], c_on[4], speed, off, speed2, c_end[:4]))
    print("D right click while dragging: still dragging %s (right clicks that dropped him %d)" % out["rmb"])
    print("D run held while dragging: dragging before %s, after %s (drags let go by run %d)" % out["sprint"])
    ok = (not out["rmb"][0] and out["rmb"][1] >= 1 and out["tab"] == 1 and out["ctrl"] == 0 and abs(out["slowmo"][0] - 0.1) < 0.01 and out["slowmo"][1] == 1.0
          and not far[0] and on and speed < 150 and not off and speed2 > 150 and out["alive"]
          and out["sprint"][0] and not out["sprint"][1] and out["sprint"][2] >= 1)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
