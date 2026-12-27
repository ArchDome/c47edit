"""Make the owner's 043 Scenarios saves in a COPY of the playtest folder (never the folder itself).
C47_GAME = the copy.  python make.py fp|leehong|jungle|hospital ...   -> out/<name>.sav .bmp .json + pictures"""
import glob, math, os, shutil, struct, sys
ROOT = r"J:\GameDev\C47"; T = os.path.join(ROOT, "tools")
sys.path[:0] = [os.path.join(T, "re"), T, os.path.join(T, "tests")]
import numpy as np
import headless, test_checkpoint as tc, test_saves as ts
from test_suspicion import place
from test_suspicion_disguise import dress, outfit
from test_c5_swat_search import world_spots
assert os.path.normcase(headless.GAME) == os.path.normcase(r"J:\GameDev\C47\build\Hitman Codename 47 TEST"), headless.GAME
ASI = os.path.join(headless.GAME, "scripts", "c47menu.asi")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); os.makedirs(OUT, exist_ok=True)
LV = dict(fp="C1_4", leehong="C1_4", jungle="C4_1", hospital="C5_1")
def name(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return "?"
def state(g, t):
    try:
        vm = g.p.u32(t + 0xa43); return g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else ""
    except OSError: return ""
def people(g):
    ts_ = []
    for t in g.characters():
        try:
            if t != g.hero() and not g.p.read(t + 0x76e, 1)[0]: ts_.append(t)
        except OSError: pass
    return [(name(g, t), t, np.array(p, float)) for t, p in zip(ts_, world_spots(g, ts_)) if np.all(np.isfinite(p)) and abs(p[1]) < 1e5]
hd = lambda a, b: math.hypot(a[0] - b[0], a[2] - b[2])
deg = lambda a, b: math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
def me(g): g._hero = 0; return np.array(struct.unpack("<3f", g.p.read(g.hero() + 0x8e8, 12)), float)
def near(g, r=2500):
    p = me(g)
    for d, n, dy, s in sorted((round(hd(q, p)), n, round(q[1] - p[1]), state(g, t)) for n, t, q in people(g))[:12]:
        if d < r: print("    %5d cm dy %5d %-28s %s" % (d, dy, n, s))
def hot(g): return [(n, state(g, t)) for n, t, p in people(g) if any(k in state(g, t) for k in ("Attack", "Hunt", "Alert", "Crime"))]
def go(which):
    lv = LV[which]; print("==", which, lv, flush=True)
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    try:
        g.capture_log(); g.menu_start_level(lv)
        sc = [l for l in g.take_log() if "cene" in l]
        if not any(l.rstrip().endswith("\\" + lv) for l in sc): print("  WRONG LEVEL", [l.rstrip()[-45:] for l in sc][-5:]); return False
        g.press("esc"); g.advance(8.0)
        if lv in ("C5_1", "C4_1"):
            for i in range(3):
                g.shot(os.path.join(OUT, which + "_intro%d.png" % i), blank_ok=True)
                if lv == "C5_1" and i < 2: g.press("esc")
                g.advance(5.0); print("  +", i, "47 at", me(g).round(), "menu", (call("c47menu_sv_state") >> 1) & 1)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 3.0)
        print("  47 at", me(g).round(), "wears", outfit(g, g.hero()), "has", [(n, k) for _, n, k in tc.inventory(g)])
        if which == "leehong": place(g, (-365, 135, 2790), None)
        if which == "jungle":
            men = [(n, t, p) for n, t, p in people(g) if "ColumbianPairedGuard" in state(g, t)]
            best = None
            for i, (n, t, p) in enumerate(men):
                mates = [q for m, u, q in men if u != t and hd(p, q) < 400]
                if len(mates) != 1: continue
                mid = (p + mates[0]) / 2
                for a in range(0, 360, 30):
                    s = mid + 1500 * np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
                    others = [hd(s, q) for m, u, q in people(g) if hd(q, mid) > 400]
                    k = min(others)
                    if best is None or k > best[0]: best = (k, s, mid)
            print("  pair at", best[2].round(), "spot", best[1].round(), "next soldier", round(best[0]))
            place(g, (best[1][0], best[2][1] + 150, best[1][2]), deg(best[1], best[2]))
        if which == "hospital":
            dress(g, "Sanitarium"); g.advance(0.5)
            P0 = np.array([931.0, 600.0, 2138.0])
            fl = sorted((hd(p, P0), n, t, p) for n, t, p in people(g) if abs(p[1] - 600) < 250 and "SWAT" not in n)
            print("  same floor:", [(round(d), n, p.round().tolist()) for d, n, t, p in fl[:8]])
            c = next((x for x in fl if x[0] > 400), None)
            if c is None: print("  nobody to stand by"); return False
            v = (P0 - c[3]); v[1] = 0; v /= np.linalg.norm(v); s = c[3] + v * 130
            place(g, (s[0], c[3][1] + 60, s[2]), deg(s, P0))
        tc.run(g, 5.0)
        print("  after placing: 47 at", me(g).round(), "wears", outfit(g, g.hero()), "health", struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0], "hot", hot(g))
        near(g)
        f0 = call("c47menu_sv_dbg") & 0xff
        for k in range(12):
            g.press("f5"); tc.run(g, 1.5)
            if (call("c47menu_sv_dbg") & 0xff) > f0: break
            print("  F5 not taken: blocked", call("c47menu_sv_blocked"), "msg", hex(call("c47menu_sv_msg")), "f5", call("c47menu_sv_f5"), "err", hex(call("c47menu_sv_err")), [(n, state(g, t)) for n, t, p in people(g)][:6]) if k % 3 == 0 else None
            tc.run(g, 3.0)
        g.shot(os.path.join(OUT, which + "_made.png"), blank_ok=True)
        fs = ts.quick_saves()
        print("  saves:", [os.path.basename(f) for f in fs])
        if not fs: return False
        for f in glob.glob(fs[0][:-3] + "*"): shutil.copy2(f, os.path.join(OUT, which + os.path.splitext(f)[1]))
        return True
    finally: g.close()
if __name__ == "__main__":
    r = {}
    for w in sys.argv[1:]:
        try: r[w] = go(w)
        except Exception:
            import traceback; traceback.print_exc(); r[w] = False
    print("RESULT", r)
