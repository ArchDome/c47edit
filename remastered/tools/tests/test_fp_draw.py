"""Automated headless test: first person, a drawn gun comes up from below and sinks again (c47menu fp_hands.rs 4.,
ini [Menu] FirstPersonDraw=350 ms, feature first_person_draw; owner 12-09: "drawing a weapon is instant").

C1_4 (not C1_2: its car scene at 27 s locks the item menu), giveall, god 1, invisible 1, a fixed 1/60 s per frame; the silenced Beretta, the Uzi and the AK47, picked in the item menu. Two
games, FirstPersonDraw=0 and 350. The gun's place is measured every frame in the view (cm right / up / ahead of the eye):
  raise    off: it is at the aim place one frame after it is in the hand (> 30 cm in a frame); on: while it is in view no
           frame moves it more than 15 cm, it needs 0.2 - 0.4 s, and it ends in the same place (within 1.5 cm);
  size     how much bigger than in the aim pose the gun is on screen = depth in the aim pose / depth now, of its grip, a
           point 20 cm along the barrel, the hand and a fingertip, over the frames each is in view, raise and lower: at most 1.3 (coordinator 12-24: the first version, a blend from the hip,
           passed the eye at 2.6 times and filled half the picture). Also with the view 40 and 57 degrees up and 40
           down (Beretta, Uzi). No point in view in the aim pose = the check fails, it saw nothing;
  hand     the right hand (47's bone 17) is never in view unless the gun is, and not after the gun is gone;
  lower    Q: on: once out of view the gun never comes back into it (off: the Beretta flashes back just before it is gone;
           a rifle's own clip carries it through the view for longer, that is no return), and it leaves the hand in the
           same frame as without the raise;
  sink     on: 14 frames (0.23 s) after Q goes down nothing of the gun or hand is in view any more, a rifle's either (Q moves
           that to his left hand, another action than putting away: the first swing missed it, 22 frames in view);
  shots    the frame of the first shot after the pick must be THE SAME in both games, for: fire clicked every 2nd frame from
           the pick on, fire held from the pick on, and one press 2, 6 and 12 frames after the gun is in the hand. (Held from
           the pick on = pressed with empty hands: the stock game never shoots then, its latch +0x2f7f waits for a release;
           so that one must be None in both, the others must shoot.)
--old: the second game runs without the raise too (must FAIL). --asi FILE: with another build of c47menu.asi.   exit 0 = pass
"""
import ctypes, os, struct, sys
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import numpy as np
import headless
from test_quick_items import to_row
from test_fp_always_aim import plugin_dir
from pe_util import Bin

RUN_ALONE = False   # (fixed time per frame: other games on the PC change nothing)
MUTATE = [("ini", "c47menu", "Menu", "FirstPersonDraw", "0")]   # tests/mutate.py: the raise must be missed
GUNS = ("GunBeretta92Silenced", "SubUzi", "RifleKalashnikovAK47")
u32 = headless.u32
OLD = "--old" in sys.argv
if "--asi" in sys.argv:                                           # another build of the plugin (red runs)
    import test_fp_always_aim; test_fp_always_aim.ASI = sys.argv[sys.argv.index("--asi") + 1]

MAX_SIZE = 1.3

def in_view(v): return bool(v is not None and v[2] > 2 and abs(v[1]) < 0.9 * v[2] and abs(v[0]) < 1.2 * v[2])   # (a bit wider than the picture)
def size(tr):
    """Biggest on screen against the aim pose. tr: per frame the gun's grip point, a point 20 cm along the barrel, the hand
    and a fingertip in the view; the aim pose = the last frame of the raise. nan = nothing was ever in view."""
    raise_, lower = tr; aim = raise_[-1]
    f = lambda fr: max([a[2] / v[2] for v, a in zip(fr, aim) if in_view(v) and a[2] > 2] or [0.0])
    seen = [i for i, a in enumerate(aim) if in_view(a)]
    return (max(map(f, raise_)), max(map(f, lower))) if seen else (float("nan"),) * 2

def run(tag, ms, tilts=()):
    asi = plugin_dir("draw_" + tag, [("Suspicion", "0"), ("FirstPersonDraw", str(ms))]); res = {}
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[asi], deterministic=1 / 60)
    try:
        g.advance(2); b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        view = base + b.exports["c47menu_fpview"]; dbg = base + b.exports["c47menu_draw"]
        h = g.hero(); mb = g.remote.alloc(bytes(64)); shots = lambda: g.plugin_call(asi, "c47menu_shots", ()) >> 16
        rc = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(rc)); cx, cy = rc.right // 2, rc.bottom // 2
        C = (cy << 16) | cx                                      # (the window's middle: anywhere else a click turns the view - 640x480 and 800x600 both happen)
        down = lambda: u32.PostMessageW(g.hwnd, 0x0201, 1, C); up = lambda: u32.PostMessageW(g.hwnd, 0x0202, 0, C)
        def hand(bone=17):
            s = g.p.u32(h + 0x1f6); m = np.array(struct.unpack("<3f", g.p.read(g.p.u32(s + 0x18) + bone * 0x30, 12)))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x190), (mb, mb + 40), this=h)
            w = np.array(struct.unpack("<9f", g.p.read(mb, 36))).reshape(3, 3); o = np.array(struct.unpack("<3f", g.p.read(mb + 40, 12)))
            return to_view(o + m[2] * w[0] + m[1] * w[1] + m[0] * w[2])
        def to_view(p):
            v = np.array(struct.unpack("<16f", g.p.read(view, 64))); r = v[:9].reshape(3, 3); d = p - v[9:12]
            return np.array([d @ r[2], d @ r[1], d @ r[0]])
        def gun():
            if not g.p.u32(h + 0x75e) & 0x100: return None
            o = g.obj(g.p.u32(h + 0x250))
            if not o: return None
            g.remote.call(g.p.u32(g.p.u32(o) + 0x190), (mb, mb + 40), this=o)
            return to_view(np.array(struct.unpack("<3f", g.p.read(mb + 40, 12))))
        def points():
            """In the view: the gun's grip point, 20 cm along its barrel, hand, fingertip."""
            o = g.obj(g.p.u32(h + 0x250)); g.remote.call(g.p.u32(g.p.u32(o) + 0x190), (mb, mb + 40), this=o)
            m = np.array(struct.unpack("<9f", g.p.read(mb, 36))).reshape(3, 3); at = np.array(struct.unpack("<3f", g.p.read(mb + 40, 12)))
            return [(at, m), hand(), hand(19)]
        def barrel(rows):
            """Grip + matrix -> two points, the barrel = the matrix row nearest the view's direction in the aim pose (last frame)."""
            fwd = np.array(struct.unpack("<3f", g.p.read(view, 12))); m = rows[-1][0][1]; d = m @ fwd; k = int(np.argmax(abs(d))); sg = np.sign(d[k])
            return k, sg
        def pick(gn):
            if gun() is not None: g.press("holster")
            g.advance(3.0); assert gun() is None, "the gun was not put away"
            to_row(g, gn); down(); g.step(1); up()
        def look(target):
            import math
            for _ in range(400):
                now = math.degrees(math.asin(max(-1.0, min(1.0, struct.unpack("<f", g.p.read(view + 4, 4))[0]))))
                if abs(now - target) < 1.0: break
                u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + (-10 if now < target else 10)) & 0xffff) << 16) | cx); g.step(1)
            return now
        def cycle(gn):
            """Draw, 75 frames, Q, 60 frames: the gun's places, and the frames that show the hand without the gun."""
            pick(gn); tr = []; lo = []; bare = []; pts = [[], []]; cam = [[], []]
            def see(i):
                if gun() is not None: pts[i].append(points()); cam[i].append(np.array(struct.unpack("<16f", g.p.read(view, 64))))
            for k in range(75):
                g.step(1); tr.append(gun()); see(0)
                if in_view(hand()) and not in_view(tr[-1]): bare.append(k)
            ax = barrel(pts[0])
            g.key_down("holster")                                 # (from the frame the key goes down on: it is a short move)
            for k in range(66):
                g.step(1); lo.append(gun()); see(1)
                if k == 4: g.key_up("holster")
                if in_view(hand()) and not in_view(lo[-1]): bare.append(100 + k)
            def frame(p, v):
                (at, m), ha, fi = p; r = v[:9].reshape(3, 3); d = at + 20 * ax[1] * m[ax[0]] - v[9:12]
                return [np.array([(at - v[9:12]) @ r[2], (at - v[9:12]) @ r[1], (at - v[9:12]) @ r[0]]), np.array([d @ r[2], d @ r[1], d @ r[0]]), ha, fi]
            return tr, lo, bare, [[frame(p, v) for p, v in zip(pts[i], cam[i])] for i in (0, 1)]
        g.press("f1"); g.advance(1.0)
        for gn in GUNS:
            r = res[gn] = {"shots": {}}
            tr, lo, bare, pv = cycle(gn)
            first = next(i for i, v in enumerate(tr) if v is not None); tr = tr[first:]; r["hand"] = first
            jumps = [float(np.linalg.norm(b - a)) for a, b in zip(tr, tr[1:]) if in_view(a) or in_view(b)]; r["jump"] = max(jumps or [999.0])   # (999: never in view)
            r["end"] = tr[-1]
            r["raise"] = next(i for i in range(len(tr)) if all(np.linalg.norm(v - tr[-1]) < 6.0 for v in tr[i:])) / 60
            r["bare"] = bare; r["up"], r["down"] = size(pv); r["last"] = max([i + 1 for i, fr in enumerate(pv[1]) if any(map(in_view, fr))] or [0])
            r["gone"] = next(i for i, v in enumerate(lo) if v is None)
            vis = [in_view(v) for v in lo[:r["gone"]]]
            r["seen"] = [i for i in range(1, len(vis)) if vis[i] and not vis[i - 1]]; r["vis"] = "".join(".#"[v] for v in vis)
            for what in ("clicks", "held", 2, 6, 12):
                pick(gn); s0 = shots(); got = None; since = None
                for k in range(90):
                    if what == "clicks": (down if k % 2 == 0 else up)()
                    elif what == "held" and k == 1: down()          # (one frame with the button up, or it is no new press)
                    elif since is not None and isinstance(what, int):
                        if since == what: down()
                        if since == what + 3: up()
                    g.step(1)
                    if since is not None: since += 1
                    elif gun() is not None: since = 0
                    if shots() != s0:
                        got = k + 1; assert since is not None, "a shot before the gun was in the hand"
                        break
                up(); g.step(6); r["shots"][what] = got
            print("  %s %s: on screen at most %.2f x its aim size coming up, %.2f x going down; hand without gun in frames %s" % (tag, gn, r["up"], r["down"], bare))
            print("  %s %s: in the hand after %d frames, biggest move in a frame %.1f cm, settled after %.2f s at %s; Q: gone after %d frames, in view %s; first shot in frame %s" % (
                tag, gn, r["hand"], r["jump"], r["raise"], r["end"].round(1), r["gone"], r["vis"], r["shots"]), flush=True)
        res["tilt"] = []
        for want in tilts:                                       # (steep views: Beretta and Uzi)
            at = look(want)
            for gn in GUNS[:2]:
                tr, lo, bare, pv = cycle(gn); up_, dn = size(pv); end = [p.round(1).tolist() for p in pv[0][-1]]
                res["tilt"].append((gn, at, up_, dn))
                print("  %s %s, view %+.0f deg: %.2f x coming up, %.2f x going down, hand without gun %s, aim place %s" % (tag, gn, at, up_, dn, bare, end), flush=True)
        res["dbg"] = struct.unpack("<4f", g.p.read(dbg, 16)); print("  %s: c47menu_draw %s" % (tag, [round(x, 2) for x in res["dbg"]]))
    finally:
        g.close()
    return res

def main():
    a = run("off", 0); b = run("old" if OLD else "on", 0 if OLD else 350, (40, 57, -40)); bad = 0
    def check(what, ok, val):
        nonlocal bad; bad += not ok; print("%s  %s: %s" % ("ok " if ok else "BAD", what, val))
    check("off: the slot is left alone", a["dbg"][3] == 0, a["dbg"][3])
    check("off: the Beretta flashes back into view (the fault is there to see)", a[GUNS[0]]["seen"], a[GUNS[0]]["vis"])
    for gn in GUNS:
        x, y = a[gn], b[gn]
        check(gn + " off: there in one frame (> 30 cm)", x["jump"] > 30, "%.1f cm" % x["jump"])
        check(gn + " on: no frame moves it > 15 cm", y["jump"] <= 15, "%.1f cm" % y["jump"])
        check(gn + " on: never over %.1f x its aim size on screen" % MAX_SIZE, 0 < y["up"] <= MAX_SIZE and y["down"] <= MAX_SIZE, "%.2f up, %.2f down" % (y["up"], y["down"]))
        check(gn + " on: out of view 14 frames after Q", y["last"] <= 14, "%d frames (off: %d)" % (y["last"], x["last"]))
        check(gn + " on: no hand without the gun", not y["bare"], "%s (off: %s)" % (y["bare"], x["bare"]))
        check(gn + " on: raise takes 0.2 - 0.4 s", 0.2 <= y["raise"] <= 0.4, "%.2f s" % y["raise"])
        check(gn + " same place in the end", np.linalg.norm(x["end"] - y["end"]) < 1.5, "%s / %s" % (x["end"].round(1), y["end"].round(1)))
        check(gn + " on: put away without coming back into view", not y["seen"], "%s (off: %s)" % (y["seen"], x["seen"]))
        check(gn + " put away as fast as before", x["gone"] == y["gone"], "%d / %d frames" % (x["gone"], y["gone"]))
        check(gn + " first shot in the same frame", x["shots"] == y["shots"] and all((v is None) == (k == "held") for k, v in x["shots"].items()), "%s / %s" % (x["shots"], y["shots"]))
    for gn, at, u, d in b["tilt"]:
        check("%s on, view %+.0f deg: never over %.1f x" % (gn, at, MAX_SIZE), abs(at) > 35 and u <= MAX_SIZE and d <= MAX_SIZE, "%.2f up, %.2f down" % (u, d))
    print("PASS" if not bad else "FAIL"); sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
