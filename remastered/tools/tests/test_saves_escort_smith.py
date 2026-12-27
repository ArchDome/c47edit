"""Automated headless test: C1_4, a save and a load in the middle of two moments that hang on an object's number (scene_ref.rs,
tasks/notes/scene-refs.md): a load builds the level anew, so the old number in the save names nobody.

Real route into C1_4, own profile, no sound. 47 in his suit, god on. He is PUT where the moment happens; everything after that runs by itself.
  escort  47 stands in the VIP corridor's forbidden box; F5 while a guard escorts him (RREscortFollow), F9. PASS: RR_Escorter is the new number of
          a guard who is in an escort state now; when 47 is out of the box it goes to 0 within 30 s; back in the box he is warned again
  smith   47 frees Agent Smith by the real talk; F5 while he runs, F9. PASS: RR_SmithRef is Smith's new number; he is where he was; a guard shoots
          at him; he gets out and is gone, RR_SmithRef 0 again; no guard change until he is out of the front door (needs basement_shift; then it may go on)
python tests/test_saves_escort_smith.py [escort] [smith]     exit 0 = pass
"""
import math, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, place_near_guard, walklib
import test_basement_shift as BS, test_checkpoint as tc, test_saves as ts, test_saves_alert as ta, test_saves_c1_4 as sc

RUN_ALONE = True
MUTATE = [("feature_off", "saves")]
CASES = ("escort", "smith")
GUARD, BOX = "RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2"
OUTSIDE = (-2302.0, 60.0, 4803.0)                  # the balcony walkway (test_no_false_trespass): in no box


class Run:
    def __init__(self):
        shutil.rmtree(ts.SAVES, ignore_errors=True); self.asi = sc.plugin_copy(); sc.ta.ASI = self.asi
        self.g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=[self.asi]); self.log = []; self.hud = []
    def call(self, n, *a): return self.g.plugin_call(self.asi, n, a)
    def level(self):
        g = self.g; sc.to_level(g); self.call("c47menu_sv_set_difficulty", 0); tc.run(g, 5.0); g.cmd("god 1"); g.capture_text(); self.b = BS.Basement(g); self.w = self.b.w
    def wait(self, secs, pred=lambda: False, step=0.25):
        end = self.g.time() + secs
        while self.g.time() < end:
            self.g.advance(step); self.log += [l.strip() for l in self.g.take_log()]; self.hud += [k.rsplit("/", 1)[-1] for _, k, _ in self.g.take_text() if "/Info/RR" in k]
            if pred(): return True
        return False
    def val(self, n): return self.w.scene_int(n)
    def who(self, n):
        """(name, script state) of the character whose number stands in scene int n; None = it names no character."""
        v = self.val(n); o = self.g.obj(v) if v else 0
        for name, t in tc.chars(self.g).items():
            if t == o: return name, (ta.state(self.g, t) or "").split(".")[-1]
        return None
    def reload(self, tag):
        g = self.g; g.press("f5"); tc.run(g, 1.5); n = (self.call("c47menu_sv_dbg") >> 8) & 0xff; self.log += g.take_log(); g.press("f9"); ok = sc.wait_load(g, self.call, n, tag)
        if ok: g._hero = 0; g.advance(1.0); g.cmd("god 1"); self.b.find(); self.log.clear(); self.hud.clear(); g.take_text()
        return ok


def escort(r):
    g = r.g; res = {}; fd, tmp = tempfile.mkstemp(suffix=".zip"); os.close(fd)
    try: _, spot = place_near_guard.run(GUARD, BOX, dst=tmp)
    finally: os.remove(tmp)
    follow = lambda: (r.who("RR_Escorter") or ("", ""))[1] == "RREscortFollow"
    r.w.place(spot); res["a guard escorts him"] = r.wait(60, follow); r.wait(1.0); old, man = r.val("RR_Escorter"), r.who("RR_Escorter"); print("   before the save: %s = %#x, warnings %d" % (man, old, r.val("RR_TrespassWarnings")))
    if not res["a guard escorts him"]: return res
    res["loaded"] = r.reload("escort")
    if not res["loaded"]: return res
    print("   right after the load: %s = %#x, forbidden %d" % (r.who("RR_Escorter"), r.val("RR_Escorter"), r.val("HitmanNotAllowedHere")))
    res["the escorter is a guard of this level, escorting"] = r.wait(5, lambda: "RREscort" in (r.who("RR_Escorter") or ("", ""))[1]); now = r.who("RR_Escorter"); print("   then: %s = %#x" % (now, r.val("RR_Escorter")))
    res["the same man"] = bool(now and man) and now[0] == man[0]
    r.w.place(OUTSIDE); t0 = g.time(); res["free again within 30 s"] = r.wait(30, lambda: r.val("RR_Escorter") == 0); print("   out of the box: free after %.1f s, HUD %s" % (g.time() - t0, r.hud))
    r.wait(12.0); r.hud.clear(); r.w.place(spot); res["the next time he is warned again"] = r.wait(60, lambda: any(k.startswith("RRTrespass") for k in r.hud)); print("   back in the box: HUD %s" % r.hud); return res


def smith(r):
    g, w = r.g, r.w; res = {}; near = lambda: min(tc.chars(g).items(), key=lambda c: math.dist(g.char_pos(c[1]), (1791, -602, 1993)))
    w.place((1850.0, -600.0, 2100.0)); g.advance(1.0); name, t = near(); w.face(g.char_pos(t), tol=10.0); g.press("action"); end = g.time() + 90
    while g.time() < end and not r.val("RR_SmithRef"): g.press("esc"); r.wait(1.0)
    res["Smith runs"] = bool(r.val("RR_SmithRef"))
    if not res["Smith runs"]: return res
    r.wait(20, lambda: math.dist(g.char_pos(t), (1791, -602, 1993)) > 500); old = r.val("RR_SmithRef"); at = g.char_pos(t); print("   before the save: %s, number %#x, at %s" % (name, old, [round(x) for x in at]))
    res["loaded"] = r.reload("smith")
    if not res["loaded"]: return res
    t = tc.chars(g)[name]; print("   right after the load: RR_SmithRef %s = %#x, he is at %s" % (r.who("RR_SmithRef"), r.val("RR_SmithRef"), [round(x) for x in g.char_pos(t)]))
    res["he is where he was (3 m)"] = math.dist(g.char_pos(t), at) < 300
    res["RR_SmithRef is his new number"] = r.wait(5, lambda: (r.who("RR_SmithRef") or ("",))[0] == name); print("   then: RR_SmithRef %s = %#x (%s is %#x), his state %s" % (r.who("RR_SmithRef"), r.val("RR_SmithRef"), name, t, ta.state(g, t))); changes = []; t0 = g.time(); out = None; back = None
    while g.time() - t0 < 300 and not any("RRSMITH gone" in l for l in r.log):
        r.wait(0.5)
        if r.val("RR_SmithRef") and not r.val("RR_SmithOut") and r.val("RR_ShPhase") and g.time() - t0 > 3: changes.append(round(g.time() - t0, 1))
        if out is None and r.val("RR_SmithOut"): out = g.time() - t0
        if back is None and r.val("RR_SmithRef"): back = g.time() - t0; print("   RR_SmithRef came back %.1f s later, he is at %s" % (back, [round(x) for x in g.char_pos(t)]))
    gone = any("RRSMITH gone" in l for l in r.log); shots = sorted({l.split("RRSMITH shoot")[1].strip() for l in r.log if "RRSMITH shoot" in l})
    print("   after the load: shot at by %d guards; out of the front door after %s s; gone after %.0f s; a guard change ran at %s" % (len(shots), out and round(out), g.time() - t0, changes[:5] or "no time"))
    res["a guard shoots at him"] = bool(shots); res["he gets out"] = out is not None; res["he is gone"] = gone; r.wait(1.0); res["RR_SmithRef is 0 again"] = r.val("RR_SmithRef") == 0; res["no guard change meanwhile"] = not changes; return res


def main():
    todo = [a for a in sys.argv[1:] if a in CASES] or CASES; ok = True; BS.plugin()
    for c in todo:
        r = Run()
        try: r.level(); res = {"escort": escort, "smith": smith}[c](r)
        except (walklib.Fail, AssertionError) as e: res = {"ran to the end (%s)" % e: False}
        finally: r.g.close()
        good = bool(res) and all(res.values()); ok &= good
        print("%s %s: %s" % ("ok  " if good else "FAIL", c, "; ".join("%s %s" % (k, "yes" if v else "NO") for k, v in res.items())), flush=True)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
