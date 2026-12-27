"""Package out/* as scenarios and load each from the main menu's list, as the owner will."""
import json, subprocess
from make import *
import test_saves_main_menu_load as mm, test_saves_all_levels as al
HAND = "--hand" in sys.argv
Q = dict(fp=("1_first_person_walk", "First person: does the view jump or jitter?"),
         leehong=("2_lee_hong_guards", "Hunted in here: do guards keep out of walls?"),
         jungle=("3_jungle_two_guards", "Shoot one guard: does the other react?"),
         hospital=("4_hospital_id_check", "Orderly: stand still near SWAT. ID check fair?"))
SC = os.path.join(OUT, "Scenarios"); SG = os.path.join(ts.SAVES, "Scenarios")
def pack():
    os.makedirs(SC, exist_ok=True)
    for w, (n, q) in Q.items():
        for e in (".sav", ".bmp"): shutil.copy2(os.path.join(OUT, w + e), os.path.join(SC, n + e))
        d = json.load(open(os.path.join(OUT, w + ".json"), encoding="utf-8", errors="replace"))
        d["save"]["mission"] = LV[w]
        json.dump(dict({"question": q, "mission": LV[w]}, **d), open(os.path.join(SC, n + ".json"), "w", encoding="utf-8"), ensure_ascii=True)
def try_(w, everything=False):
    shutil.rmtree(ts.SAVES, ignore_errors=True); os.makedirs(SG)
    if "--noprof" not in sys.argv:
        os.makedirs(os.path.join(ts.SAVES, "Kim_Bo_Kastekniv~f2ff"))
        open(os.path.join(ts.SAVES, "profiles.ini"), "w").write("[Last]\nKey=Kim_Bo_Kastekniv~f2ff\n")
    for n, _ in ([Q[w]] if not everything else Q.values()):
        for e in (".sav", ".bmp", ".json"): shutil.copy2(os.path.join(SC, n + e), SG)
    want = json.load(open(os.path.join(OUT, w + ".json"), encoding="utf-8", errors="replace"))["state"]["hero"]
    print("== load", w, "expect", want["pos"], want["outfit"], flush=True)
    turn = os.path.join(headless.GAME, "scripts", "c47turn.asi")
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI, turn])
    call = lambda n, *a: g.plugin_call(ASI, n, a) or 0
    try:
        g.capture_log(); mm.to_main_menu(g); buf = g.remote.alloc(b"\0" * 16); call("c47menu_sm_state", buf)
        btn = struct.unpack("<4I", g.p.read(buf, 16))[0]
        o = [b for b in mm.intro_buttons(g, g.p.u32(btn + 0x44)) if b[0] == mm.SM_ID][0]
        g.menu_click(*g.menu_px(o[1] + o[3], o[2] + o[4])); g.advance(1.0)
        st = lambda: (lambda v: dict(up=v & 1, rows=(v >> 16) & 0xff, level=(v >> 24) & 3))(call("c47menu_sv_state"))
        print("  list", st())
        g.press("enter"); tc.run(g, 0.7); print("  scenarios", st())
        if everything:
            for i in range(4): g.shot(os.path.join(OUT, "list_%d.png" % i)); g.press("arrowdown"); tc.run(g, 0.4)
            return True
        g.take_log(); g.press("enter"); tc.run(g, 0.5)
        if HAND:                         # the owner's way round the profile page: click the name, then Ok
            tc.run(g, 6.0); g.shot(os.path.join(OUT, w + "_profile.png"), blank_ok=True)
            g.menu_click(170, 208); tc.run(g, 1.0); g.menu_click(617, 408); tc.run(g, 1.0)
            g.shot(os.path.join(OUT, w + "_after_ok.png"), blank_ok=True)
        ok = al.wait_load(g, call, 0, LV[w], al.has_laptop(LV[w]), [0])
        if not ok: print("  msg", hex(call("c47menu_sv_msg")), "err", hex(call("c47menu_sv_err"))); g.shot(os.path.join(OUT, w + "_fail.png"), blank_ok=True); return False
        tc.run(g, 1.5); p = me(g); hp = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        print("  saves folder", [x for x in os.listdir(ts.SAVES)], open(os.path.join(ts.SAVES, "profiles.ini")).read().split()); print("  loaded: 47 at", p.round(), "wears", outfit(g, g.hero()), "health", hp, "off by %.0f cm" % np.linalg.norm(p - np.array(want["pos"])))
        g.shot(os.path.join(OUT, w + "_loaded.png"))
        good = np.linalg.norm(p - np.array(want["pos"])) < 100 and hp > 0
        near(g, 2000) if w == "jungle" else None
        for i in range(20 if w == "hospital" else 6):
            tc.run(g, 5.0); [print("   log", l.strip()[-110:]) for l in g.take_log() if "RRSWAT id" in l]
            sw = [(n, state(g, t)) for n, t, q in people(g) if "SWAT" in n]
            hp = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
            print("  +%d s game %.0f health %d hot %s swat %s" % (5 * i + 5, g.time(), hp, hot(g)[:4], sw[:3]))
        return bool(good and hp > 0 and g.alive())
    finally: g.close()
if __name__ != "__main__": sys.argv = sys.argv[:1] + ["none"]
pack(); r = {}
for w in [] if sys.argv[1:] == ["none"] else ([a for a in sys.argv[1:] if a[0] != "-"] or list(Q)):
    try: r[w] = try_("fp", True) if w == "list" else try_(w)
    except Exception:
        import traceback; traceback.print_exc(); r[w] = False
print("LOADED", r)
