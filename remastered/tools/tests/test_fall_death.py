"""Automated headless test: 47 falls to his death and is seen in his own death scene (owner, playtest 044, C2_1: "this was a fall from a height
and for some reason 47 isn't in the death cutscene"). Real route, own profile; 47 is put in the air and falls (over 5 m kills on touch-down).
The engine kills him with health 150 left (hero vfunc 0x920 from the ground code), so all that asks "health <= 0" missed the death.
  1. he dies, and his health reads 0 a frame later;
  2. the scene: he lies in it (dark suit in the picture 6 to 12 s after the death), no FOCUS bar;
  3. with a save the respawn offer comes after about 4 s, one offer, one jingle, one death, and Enter loads the save.
python tests/test_fall_death.py [C2_1] [C1_2] [third] [first] [shot]     (shot = a normal death as control)      exit 0 = pass.
--one (with --watch): one picture, 8 s after the death. --watch: no judging, a picture and the hero's state every second for 16 s (test-results/fall_death/). --wait=S: seconds in the level before he dies (4); --stock: no plugin; --direct: the level without menu and laptop (the original's menu list is another one). --tag=X. C47_ASI."""
import glob, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(TOOLS, "re"), TOOLS]
import numpy as np
from PIL import Image
import headless, test_checkpoint as tc, test_saves as ts, test_saves_c1_4 as t4, test_saves_all_levels as al
from test_death_wait import kill

RUN_ALONE = True
ASI = os.environ.get("C47_ASI", tc.ASI)
OUT = os.path.join(TOOLS, "test-results", "fall_death")
AIR = {"C2_1": (21028.0, 2052.0, 1927.0), "C1_4": (-800.0, 1034.0, -5800.0)}                 # the owner's fall (no floor there in the original); elsewhere, --stock and --start: 9 m over where 47 starts

def suit(png):
    """Share of the picture that is 47's dark suit: the middle right part, under the lines of text at the top (their black outline once passed
    for him), right of the mission's numbers. The room is white, the blood red: only he has large near-black areas there."""
    a = np.asarray(Image.open(png).convert("RGB")).astype(int); h, w = a.shape[:2]; a = a[int(h * .30):int(h * .85), int(w * .25):]
    return float((a.max(axis=2) < 60).mean())

def one(level, view, watch=False, stock=False, tag="new", shot=False):
    res = {}; plug = os.path.join(OUT, "plug_" + tag); os.makedirs(plug, exist_ok=True); asi = os.path.join(plug, "c47menu.asi")
    if not stock:
        shutil.copy2(ASI, asi); ini = os.path.join(headless.GAME, "scripts", "c47menu.ini")
        if os.path.exists(ini): shutil.copy2(ini, os.path.join(plug, "c47menu.ini"))
        for x in [x[6:] for x in sys.argv if x.startswith("--ini=")]:  # --ini=Section.Key=Value (c47menu.ini)
            import ctypes; k, v = x.split("=", 1); ctypes.windll.kernel32.WritePrivateProfileStringW(k.split(".")[0], k.split(".")[1], v, os.path.join(plug, "c47menu.ini"))
    shutil.rmtree(ts.SAVES, ignore_errors=True); name = "%s_%s_%s" % (tag, level, "shot" if shot else view)
    direct = "--direct" in sys.argv; folder = {"C1": "C1_HongKong", "C2": "C2_RotterdamHarbor", "C3": "C3_BudapestHotel", "C4": "C4_ColombianRainForest", "C5": "C5_Sanitarium"}.get(level[:2])
    g = headless.Game("%s/%s.zip" % (folder, level) if direct else None, lock=True, timeout=600, own_profile=True, plugins=[] if stock else [asi]); call = lambda n, *a: g.plugin_call(asi, n, a)
    i32 = lambda a: struct.unpack("<i", g.p.read(a, 4))[0]
    hp = lambda: i32(g.hero() + 0x3024)
    def tree():                                      # his groups and the groups drawn now (flag +0x3c bit 0x2000, sphere/box at +0x14 / +0x20)
        out = []; f3 = lambda a: "(%.0f, %.0f, %.0f)" % struct.unpack("<3f", g.p.read(a, 12))
        def line(o): return "%s fl %08x at %s box %s +- %s" % (g.p.cstr(g.p.u32(o + 0x34), 40), g.p.u32(o + 0x3c), f3(o + 8), f3(o + 0x14), f3(o + 0x20))
        try:
            o = g.p.u32(g.hero() + 0x44); top = o
            while o: out.append("      his: " + line(o)); top = o; o = g.p.u32(o + 0x44)
            def kids(o, d):
                k = g.p.u32(o + 0x70); n = 0
                while k and n < 4000:
                    n += 1; name = g.p.cstr(g.p.u32(k + 0x34), 40)
                    if g.p.u32(k + 0x3c) & 0x2000 or "Fall_Back" in name or "ying" in name or "Backdrop" in name:
                        out.append("      " + "  " * d + line(k))
                        if d < 3 and len(out) < 90 and g.p.u32(k + 0x3c) & 0x2000 and g.p.u32(k) in groups: kids(k, d + 1)
                    k = g.p.u32(k + 0x48)
            groups = set(); o = g.p.u32(g.hero() + 0x44)
            while o: groups.add(g.p.u32(o)); o = g.p.u32(o + 0x44)
            kids(top, 1)
        except Exception as e: out.append("      tree: %s" % e)
        return "\n".join(out)
    def look():
        try:
            h = g.hero(); gr = g.p.u32(h + 0x44); r = lambda o: "(%.0f, %.0f, %.0f)" % struct.unpack("<3f", g.p.read(h + o, 12))
            try: room = g.p.cstr(g.p.u32(gr + 0x34), 40)
            except Exception: room = "?"
            up = []
            while g.p.u32(gr + 0x44) and len(up) < 4: gr = g.p.u32(gr + 0x44); up.append(g.p.cstr(g.p.u32(gr + 0x34), 30))
            sk = g.p.u32(h + 0x1f6); arr = g.p.u32(sk + 0x18); an = g.p.u32(sk + 0x28); v = lambda x: "(%.0f, %.0f, %.0f)" % struct.unpack("<3f", g.p.read(x, 12))
            try: clip = g.p.read(g.p.u32(an + 0x7c), 0x60).hex()[:160] if an else "-"
            except Exception: clip = "?"
            return "health %d state %08x show %08x c1 %d world %s at %s in %s < %s; bones 0 %s 8 %s; anim %s" % (hp(), g.p.u32(h + 0x3034), g.p.u32(h + 0x3c), g.p.read(h + 0xc1, 1)[0], al.wpos(g, h), r(0x8e8), room, " < ".join(up), v(arr), v(arr + 8 * 48), clip)
        except Exception as e: return "no 47 (%s: %s)" % (type(e).__name__, e)
    try:
        if direct: g.capture_log(); g.advance(5.0)
        elif level == "C1_2": tc.to_mission(g)
        elif level == "C1_4": t4.to_level(g)
        else: al.to_level(g, al.ROW[level], al.has_laptop(level))
        if level == "C1_1" and not stock and not direct:                # an opening scene, then the laptop: a kill before the mission has begun ends the game
            for _ in range(8):
                if any(g.hero_pos()): break
                g.briefing_power(); g.advance(6.0)
        end = g.time() + 30
        while g.time() < end and not any(g.hero_pos()): g.advance(0.5)
        if level == "C1_2" and not stock and not direct: tc.wait_limo(g)
        g.advance(next((float(x[7:]) for x in sys.argv if x.startswith("--wait=")), 4.0))
        if not stock:
            call("c47menu_sv_set_difficulty", 1); g.press("f5"); g.advance(4.0); res["the quicksave is made"] = len(glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)) > 0
        spot = np.array(g.hero_pos())
        if view == "first": g.press("f1"); g.advance(1.5)
        print("%s: %s" % (name, look()), flush=True); g.take_log(); loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff if not stock else 0; j0 = call("c47menu_death_music") & 0xff if not stock else 0; holds = lambda: call("c47menu_death") >> 16 & 0xff; k0 = holds() if not stock else 0; again = 0
        if watch: print(tree(), flush=True)
        if watch: print("      his item message ids +0x2f8..: %s" % (struct.unpack("<8I", g.p.read(g.hero() + 0x2f8, 32)),), flush=True)
        if shot: kill(g)
        else: tc.move(g, g.hero(), (not stock and "--start" not in sys.argv and AIR.get(level)) or (spot[0], spot[1] + 900.0, spot[2]))
        dead = None; t = 0.0
        while t < 6.0 and dead is None:
            g.advance(0.1); t += 0.1
            if any("Hitman died" in l for l in g.take_log()): dead = t
        g.advance(0.1); h0 = hp(); print("   died after %s s; %s" % (dead, look()), flush=True); res["he dies"] = dead is not None; res["his health reads 0"] = h0 <= 0
        if dead is None: return res
        dark = []; offer = None
        if "--one" in sys.argv: g.advance(7.0)                        # a survey: one picture 8 s after the death
        for s in range(8, 9) if "--one" in sys.argv else range(1, 27 if stock else 17 if watch else 13):
            g.advance(1.0); again += sum("Hitman died" in l for l in g.take_log()); p = os.path.join(OUT, "%s_%02d.png" % (name, s)); g.shot(p, blank_ok=True); d = suit(p); dark.append(d)
            if offer is None and not stock and call("c47menu_death") >> 8 & 1: offer = s
            if watch and s in (4, 8): print(tree(), flush=True)
            if watch and s in (2, 8):
                try: open(os.path.join(OUT, "%s_%02d.hero" % (name, s)), "wb").write(struct.pack("<I", g.hero()) + g.p.read(g.hero(), 0x3040))
                except Exception as e: print("   no dump: %s" % e)
            print("   %2d suit %.3f offer %s; %s" % (s, d, offer, look()), flush=True)
        if watch: return res
        res["he is in the scene"] = max(dark[5:12]) > 0.04
        res["the respawn offer after about 4 s"] = offer is not None and 3 <= offer <= 7
        res["one jingle"] = call("c47menu_death_music") & 0xff == j0 + 1
        res["one death, one offer"] = again == 0 and holds() == k0 + 1
        t4.LEVEL = level; g.take_log(); g.press("enter"); ok = t4.wait_load(g, call, loads0, "enter"); g._hero = 0; g.advance(1.0); d = float(np.linalg.norm(np.array(g.hero_pos()) - spot))
        print("   after Enter: %s, %.0f cm from the save" % (look(), d)); res["Enter loads the save: he lives, at its spot"] = bool(ok) and hp() > 0 and d < 60
        g.advance(5.0); res["5 s later still"] = hp() > 0 and not call("c47menu_death") >> 8 & 1
    finally: g.close()
    return res

def main():
    os.makedirs(OUT, exist_ok=True); a = sys.argv[1:]; w = "--watch" in a; s = "--stock" in a; tag = next((x[6:] for x in a if x.startswith("--tag=")), "stock" if s else "new")
    lv = [x for x in a if x in al.ROW] or ["C2_1", "C1_2"]; how = [x for x in a if x in ("third", "first", "shot")] or ["first", "third", "shot"]; good = True
    for l in lv:
        for v in how:
            if "--one" in a:
                try: one(l, "third", w, s, tag, v == "shot")
                except Exception as e: good = False; print("%s: %s: %s" % (l, type(e).__name__, e), flush=True)
                continue
            r = one(l, "first" if v == "shot" and not s else v if v != "shot" else "third", w, s, tag, v == "shot"); ok = w or bool(r) and all(r.values()); good &= ok
            print("%s %s %s: %s" % ("ok  " if ok else "FAIL", l, v, "; ".join("%s %s" % (k, "yes" if x else "NO") for k, x in r.items())), flush=True)
    print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)

if __name__ == "__main__": main()
