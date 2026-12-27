"""Automated headless test: the drag key finds a body whose group hangs under a room that is not at the world origin
(c47turn nearest_body; a3-agfix, Antigravity 12-25 item 4).

C1_4 has rooms under CenterRoom @ (2000, 550, 800): a character group's +8 is his spot INSIDE that room, ~22 m from
where he is. c47turn took that +8 for the body's place, so the B key found no body there (c47turn_drag[3] = "no body
in reach") with 47 standing on it. Now it asks the engine (vfunc 0x190, as c47menu sedative::world_spot).
C1_4 (level start, no route), c47turn + c47menu, god + invisible:
  1. AsianBodyguard_sf_strg_HallRoomCorr4 (under CenterRoom; its +8 is > 10 m from its world spot, else the case
     proves nothing) dies the scripts' way (Die native); 47 is put 40 cm from its WORLD spot.
  2. B (DragKey): a drag starts (c47turn_drag[1] + 1, 47's state bit 0x200000), the body taken is within reach.
  3. B again lets go. A control on the open floor: the same with a lobby guard whose +8 is his world spot.
--asi-turn PATH: another c47turn.asi (main's = before the fix: expected FAIL at 2).   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from pe_util import Bin

MUTATE = [("no_plugin", "c47turn")]          # tests/mutate.py: no drag key at all -> red at 2
RUN_ALONE = False
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
TURN = sys.argv[sys.argv.index("--asi-turn") + 1] if "--asi-turn" in sys.argv else os.path.join(PL, "c47turn.asi")
MENU = os.path.join(PL, "c47menu.asi")
ROOMED = "AsianBodyguard_sf_strg_HallRoomCorr4"
DIE = 0xfe009c0 - 0x0fcc0000                  # HitmanDlc: the scripts' Die native (this = the character)

def world(g, t):
    """vfunc 0x190(&matrix, &pos): the character's world spot."""
    m = g.remote.alloc(bytes(64)); q = g.remote.alloc(bytes(16))
    g.remote.call(g.p.u32(g.p.u32(t) + 0x190), (m, q), this=t)
    return np.array(struct.unpack("<3f", g.p.read(q, 12)))

def local(g, t):
    return np.array(struct.unpack("<3f", g.p.read(g.p.u32(t + 0x44) + 8, 12)))

def name(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return ""

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[TURN, MENU])
    checks = {}
    try:
        g.advance(3.0)
        dlc = g.p.modules()["hitmandlc.dlc"]; hero = g.hero(); st = lambda: g.p.u32(hero + 0x3034)
        base = g.p.modules()["c47turn.asi"]; b = Bin(TURN)
        drag_cnt = lambda: struct.unpack("<7I", g.p.read(base + b.exports["c47turn_drag"] - b.base, 28))
        cs = {name(g, t): t for t in g.characters() if t != hero}
        hp = np.array(g.hero_pos())
        # the control: the nearest living character whose +8 IS his world spot (open floor, no room offset)
        # (not the second character called "Hero" in this level: the Die call on him crashes the game, in 044 too)
        plain = sorted((float(np.linalg.norm((world(g, t) - hp)[[0, 2]])), n) for n, t in cs.items()
                       if n not in (ROOMED, "Hero") and float(np.linalg.norm(world(g, t) - local(g, t))) < 1.0)
        cases = [("roomed " + ROOMED, cs.get(ROOMED))] + ([("control " + plain[0][1], cs[plain[0][1]])] if plain else [])
        m47 = g.p.read(hero + 0x8c4, 36)
        for tag, t in cases:
            if not t: checks["%s: in the level" % tag] = False; continue
            g.remote.call(dlc + DIE, (), this=t); g.advance(3.0)
            w, l = world(g, t), local(g, t)
            off = float(np.linalg.norm((w - l)[[0, 2]]))
            dead = g.p.read(t + 0x76e, 1)[0]
            print("  %s: world %s, group +8 %s (%.0f cm apart), dead flag %d" % (tag, w.round(), l.round(), off, dead))
            if tag.startswith("roomed"): checks["%s: +8 is not his world spot (> 10 m: the case proves something)" % tag] = off > 1000.0
            checks["%s: dead (flag +0x76e = 1)" % tag] = dead == 1
            for tries in range(3):                                   # a teleport can miss
                bm = g.remote.alloc(m47 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(w + np.array([40.0, 10.0, 0.0]))) + bytes(4))
                g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(1.0)
                d47 = float(np.linalg.norm((np.array(g.hero_pos()) - w)[[0, 2]]))
                if d47 < 120.0: break
            print("  %s: 47 %.0f cm from the body" % (tag, d47))
            c0 = drag_cnt()
            g.press("laptop"); g.step(5); g.advance(0.5)          # B = DragKey (c47menu keys.rs -> c47turn)
            c1 = drag_cnt(); dragging = bool(st() & 0x200000)
            took = struct.unpack("<f", struct.pack("<I", c1[5]))[0]
            print("  %s: B -> presses %d->%d, drags %d->%d, no body %d->%d, dragging %s, distance taken %.0f cm"
                  % (tag, c0[0], c1[0], c0[1], c1[1], c0[3], c1[3], dragging, took))
            checks["%s: B starts a drag" % tag] = c1[1] == c0[1] + 1 and dragging
            checks["%s: the body taken is within reach (< 160 cm)" % tag] = c1[1] == c0[1] + 1 and took < 160.0
            g.press("laptop"); g.step(5); g.advance(0.5)
            checks["%s: B again lets go" % tag] = not (st() & 0x200000)
            g.advance(1.0)
    finally:
        g.close()
    for k, v in checks.items(): print("  %s %s" % ("ok  " if v else "FAIL", k))
    ok = bool(checks) and all(checks.values()) and len(checks) >= 6
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
