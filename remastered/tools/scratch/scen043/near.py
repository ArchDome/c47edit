import re
import load as L
from load import *
P0 = np.array([931.0, 600.0, 2138.0])
def swats(g): return [(round(hd(q, me(g))), round(q[1]), n[-3:], state(g, t)[5:]) for n, t, q in sorted(people(g), key=lambda x: hd(x[2], me(g))) if "SWAT" in n]
def watch(g, secs, tag):
    seen = []
    for i in range(int(secs / 5)):
        tc.run(g, 5.0); new = [l.strip().split("]")[-1][-100:] for l in g.take_log() if "RRSWAT id" in l]; seen += new
        if i % 3 == 0 or new: print("  %s +%d s: 47 %s swat %s %s" % (tag, 5 * i + 5, me(g).round().tolist(), swats(g)[:3], new), flush=True)
        if any("iddone" in l for l in seen): break
    return seen
def hosp():
    """Save in the orderly's clothes in the corridor BEFORE the raid; out/hospital.*"""
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI]); call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    try:
        g.capture_log(); g.menu_start_level("C5_1"); g.press("esc"); g.advance(8.0); g.press("esc"); g.advance(5.0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 3.0); dress(g, "Sanitarium"); g.advance(0.5)
        c = min((x for x in people(g) if x[0] == "SP_East"), key=lambda x: hd(x[2], P0))
        v = P0 - c[2]; v[1] = 0; v /= np.linalg.norm(v); s = c[2] + v * 200
        place(g, (s[0], c[2][1] + 40, s[2]), deg(s, P0)); tc.run(g, 4.0)
        print("HOSP 47 at", me(g).round(), "wears", outfit(g, g.hero()), "hot", hot(g), "swat", swats(g)[:4]); near(g, 1500)
        f0 = call("c47menu_sv_dbg") & 0xff
        for k in range(12):
            g.press("f5"); tc.run(g, 1.5)
            if (call("c47menu_sv_dbg") & 0xff) > f0: break
            print("  F5 refused, blocked", call("c47menu_sv_blocked")); tc.run(g, 3.0)
        fs = ts.quick_saves(); g.shot(os.path.join(OUT, "hospital_made.png"), blank_ok=True)
        for f in glob.glob(fs[0][:-3] + "*"): shutil.copy2(f, os.path.join(OUT, "hospital" + os.path.splitext(f)[1]))
        print("  saved at", me(g).round(), "swat", swats(g)[:3])
        # control, no load: walk into the trigger and see if the raid and the check come
        place(g, P0, 0.0); return watch(g, 110, "no load")
    finally: g.close()
def noprof():
    shutil.rmtree(ts.SAVES, ignore_errors=True); os.makedirs(SG)
    for e in (".sav", ".bmp", ".json"): shutil.copy2(os.path.join(SC, Q["fp"][0] + e), SG)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI]); call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    def list_and_enter(tag):
        buf = g.remote.alloc(b"\0" * 16); call("c47menu_sm_state", buf); btn = struct.unpack("<4I", g.p.read(buf, 16))[0]
        o = [b for b in mm.intro_buttons(g, g.p.u32(btn + 0x44)) if b[0] == mm.SM_ID][0]
        g.menu_click(*g.menu_px(o[1] + o[3], o[2] + o[4])); g.advance(1.0); g.shot(os.path.join(OUT, "noprof_%s_list.png" % tag), blank_ok=True)
        g.press("enter"); tc.run(g, 0.7); g.take_log(); g.press("enter")
    try:
        g.capture_log(); mm.to_main_menu(g); list_and_enter("a"); t0 = time.time(); loaded = False
        while time.time() - t0 < 100:
            tc.run(g, 10.0); s = call("c47menu_sv_state") >> 28; e = call("c47menu_sv_err")
            print("  noprof +%d s phase %d err %#x loads %d" % (time.time() - t0, s, e, (call("c47menu_sv_dbg") >> 8) & 0xff), flush=True)
            g.shot(os.path.join(OUT, "noprof_%03d.png" % (time.time() - t0)), blank_ok=True)
            loaded = ((call("c47menu_sv_dbg") >> 8) & 0xff) > 0
            if loaded or (s == 0 and e): break
        print("  NOPROF first try loaded:", loaded, "profiles.ini", os.path.exists(os.path.join(ts.SAVES, "profiles.ini")) and open(os.path.join(ts.SAVES, "profiles.ini")).read().split())
        print("  scenes", [l.strip()[-50:] for l in g.take_log() if "cene" in l][-5:])
    finally: g.close()

import time
def after(folder, walk, tag):
    shutil.rmtree(ts.SAVES, ignore_errors=True); os.makedirs(SG); os.makedirs(os.path.join(ts.SAVES, "Kim_Bo_Kastekniv~f2ff"))
    open(os.path.join(ts.SAVES, "profiles.ini"), "w").write("[Last]\nKey=Kim_Bo_Kastekniv~f2ff\n")
    for e in (".sav", ".bmp", ".json"): shutil.copy2(os.path.join(folder, Q["hospital"][0] + e), SG)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI]); call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    try:
        g.capture_log(); mm.to_main_menu(g); buf = g.remote.alloc(b"\0" * 16); call("c47menu_sm_state", buf); btn = struct.unpack("<4I", g.p.read(buf, 16))[0]
        o = [b for b in mm.intro_buttons(g, g.p.u32(btn + 0x44)) if b[0] == mm.SM_ID][0]
        g.menu_click(*g.menu_px(o[1] + o[3], o[2] + o[4])); g.advance(1.0); g.press("enter"); tc.run(g, 0.7); g.take_log(); g.press("enter"); tc.run(g, 0.5)
        ok = al.wait_load(g, call, 0, "C5_1", True, [0]); tc.run(g, 1.5)
        print("==", tag, "loaded", ok, "47", me(g).round(), "wears", outfit(g, g.hero()), "swat", swats(g)[:3], flush=True)
        g.shot(os.path.join(OUT, tag + ".png"))
        if walk: place(g, P0, 0.0)
        seen = []; done = False; trail = {}
        for i in range(60):
            tc.run(g, 3.0); new = [l.strip().split("]")[-1][-80:] for l in g.take_log() if "RRSWAT id" in l]; seen += new
            sw = [(hd(q, me(g)), n, q, state(g, t)) for n, t, q in people(g) if "SWAT" in n and ("Sweep" in state(g, t) or "MoveHot" in state(g, t) or "RRId" in state(g, t))]
            if new: print("  +%d s" % (3 * i), new, flush=True)
            if any("iddone" in l for l in seen): done = True; break
            for d, n, q, s_ in sw: trail.setdefault(n, []).append(q)
            if not 400 < me(g)[1] < 1200 and not -100 < me(g)[1] < 400: print("  47 fell, stop"); break
            if sw and not any("idgo" in l for l in seen) and i % 4 == 0:
                d, n, q, s_ = min(sw, key=lambda x: x[0])
                old = [r for r in trail[n] if 250 < hd(r, q) < 900 and abs(r[1] - q[1]) < 60]
                if d > 700 and old:
                    r = old[-1]; place(g, (r[0], r[1] + 15, r[2]), None); tc.run(g, 0.5); print("  stood", round(hd(r, q)), "cm from", n[-3:], "47 at", me(g).round().tolist(), flush=True)
        print("  end: hot", hot(g), "alive", g.alive(), "health", struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0])
        return seen
    finally: g.close()
if __name__ == "__main__":
    for a in ((SC, True, "near_squad"),):
        try: r = after(*a); print(a[2], "CHECK CAME" if any("iddone" in l for l in r) else "NO CHECK", flush=True)
        except Exception:
            import traceback; traceback.print_exc()
