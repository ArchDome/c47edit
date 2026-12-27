"""Headless game test of extras that were never on in a playtest (all-on job, 2026-12-25). Needs an install built WITH them
(env C47_GAME = a preset install; the switches are read from the levels themselves).

python tests/test_extras_in_game.py furniture | witness | talk [--stock]
  furniture  C1_4 Restaurant1: 47 shoots a table and a chair from 1.6 m (first person, his own bullets). Each must turn into
             loose pieces (new QRigidBody bodies near it) that end at floor height (< 120 cm over the prop's origin).
             Pictures before / 0.5 s / 6 s after: test-results/extras_furniture_*.png.
  witness    C1_4 street: 47 in a Red Dragon outfit comes into a walking civilian's view at 4 m: gun in the pocket -> nothing;
             gun in hand -> he reports ("RRWITNESS armed" in the script log) and runs.
  talk       C1_2: the door guard's remark to 47 plays with a talk animation, no script error; 8 pictures of his face, 0.35 s
             apart (test-results/extras_talk_*.png: the mouth is judged by eye).
env C47_LEVEL: another C1_4.zip for furniture / witness.
--stock: the clean GOG level (expected FAIL).   exit 0 = pass"""
import re, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [TOOLS, os.path.join(TOOLS, "re"), HERE]
import headless, shutil
import numpy as np
import c47spk as S, testcopy
import test_checkpoint as tc
from test_quick_items import to_row, in_hand
from test_glass_gravity import find_bodies
from c47_tex_context import hero_place

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
OUT = os.path.join(TOOLS, "test-results"); u32 = headless.u32
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
SRC = FRESH if STOCK else os.environ.get("C47_LEVEL") or os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")

def click(g):
    """At the window's CENTRE: any other spot turns the view (the first version shot over the table)."""
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)

def start(cmds):
    path, rel = headless.private_level("C1_HongKong"); shutil.copyfile(SRC, path)
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=cmds, timeout=200, plugins=[] if STOCK else [tc.ASI])
    g.capture_log(); return g, path

def take(g, name):
    to_row(g, name); click(g); g.advance(1.5); print("in hand:", in_hand(g, g.hero()))

def furniture():
    lv = S.Level(SRC); W = testcopy.world_positions(lv); checks = {}
    room = "C1-4_Restaurant1"
    props = [(o.name, W[o.id][3, :3]) for o in lv.objects if o.path and room in o.path and o.path[0] != "<clip>" and o.name.startswith(("Table01", "Chair"))]
    mid = np.mean([p for _, p in props], axis=0); print("%d tables / chairs in %s, middle %s" % (len(props), room, mid.round()))
    g, path = start(["god 1", "invisible 1", "giveall"])
    try:
        g.advance(3); dlc = g.p.modules()["hitmandlc.dlc"]
        kinds = (("Vase01_00", 430),) if "--vase" in sys.argv else (("Table01", 430), ("Chair", 520))      # --vase: how the game's own breakable things do it
        g.advance(2); take(g, "GunBeretta92Silenced")          # before he is moved
        for kind, pitch in kinds:
            if kind == "Vase01_00": props = [(o.name, W[o.id][3, :3]) for o in lv.objects if o.name == kind and o.dbl.entries[0][2].startswith("ZSTDOBJ_Sh")]; mid = props[0][1] + np.array([100.0, 0, 0])
            name, pos = min((x for x in props if x[0].startswith(kind)), key=lambda x: np.linalg.norm(x[1] - mid))
            d = mid - pos; d[1] = 0; d = d / np.linalg.norm(d) if np.linalg.norm(d) > 1 else np.array([1.0, 0, 0])
            hero_place(g, tuple(pos + d * 160 + np.array([0, 20, 0])), (-d[0], -d[2])); g.advance(1)
            print("%s at %s, 47 at %s" % (name, pos.round(), np.round(g.hero_pos())))
            g.press("f1"); g.advance(1); g.turn(0, pitch); g.step(6)
            # the pieces are in memory from the start (hidden, in the prop's place): "broken" = pieces near it that moved
            def at(b):
                try: return np.array(struct.unpack("<3f", g.p.read(g.p.u32(b + 8) + 8, 12)))
                except OSError: return None
            old = {b: p for b in find_bodies(g, dlc) for p in [at(b)] if p is not None and np.linalg.norm(p - pos) < 400}
            def moved():
                now = {b: at(b) for b in set(find_bodies(g, dlc))}
                return [b for b, p in now.items() if p is not None and np.linalg.norm(p - pos) < 400 and (b not in old or np.linalg.norm(p - old[b]) > 2)]
            allb = {b: at(b) for b in find_bodies(g, dlc)}; print("%d bodies within 4 m before, %d in all" % (len(old), len(allb))); g.shot(os.path.join(OUT, "extras_furniture_%s_0.png" % kind)); shots = 0; new = []
            while shots < 8 and not new:
                click(g); shots += 1; g.advance(0.5); new = moved()
            g.shot(os.path.join(OUT, "extras_furniture_%s_1.png" % kind)); g.advance(6)
            g.shot(os.path.join(OUT, "extras_furniture_%s_2.png" % kind))
            new = moved(); end = [at(b) for b in new]
            for b in find_bodies(g, dlc):
                nm = tc._name(g, g.p.u32(b + 8)); q = at(b); q0 = allb.get(b)
                if nm.startswith((name + "_P", "Vase01_P")) and (q is None or q0 is None or "--vase" not in sys.argv or np.linalg.norm(q - q0) > 1 or b not in allb): print("   piece %s: %s awake %d, geom flags %#x, body %s" % (nm, at(b), g.p.read(b + 0xe0, 1)[0], g.p.u32(g.p.u32(b + 8) + 0x3c),
                    [round(v, 1) if abs(v) < 1e5 else "." for v in struct.unpack("<20f", g.p.read(b + 0x0c, 80))]))
                q = at(b); q0 = allb.get(b)
                if q is not None and (q0 is None or np.linalg.norm(q - q0) > 1): print("   body %x %s: %s -> %s, awake %d" % (b, tc._name(g, g.p.u32(b + 8)), None if q0 is None else q0.round(), q.round(), g.p.read(b + 0xe0, 1)[0]))
            hero_place(g, tuple(pos + d * 330 + np.array([0, 20, 0])), (-d[0], -d[2])); g.turn(0, -190); g.step(6); g.shot(os.path.join(OUT, "extras_furniture_%s_3.png" % kind))
            near = [e for e in end if np.linalg.norm(e[[0, 2]] - pos[[0, 2]]) < 400]
            print("%s: %d shots, %d new pieces, at the end (from the prop): %s" % (name, shots, len(new), [tuple((e - pos).round().astype(int)) for e in end]))
            checks["%s breaks" % kind] = len(new) >= 4      # every piece of it (4 or 5), not only the one the bullet hit
            checks["%s pieces lie low and near" % kind] = len(near) == len(end) >= 4 and all(-140 < e[1] - pos[1] < 140 for e in near)
            g.press("f1"); g.advance(1)
        checks["alive"] = g.alive()
    finally:
        g.close(); os.path.exists(path) and os.remove(path)
    return checks

def saveload():
    """furniture_break and saves: the real way into the install's own C1_4 (needs the feature in it), a table shot, F5, F9; then the same again.
    After a load the table must either stand whole or be broken, and a whole one must break again; the game must live."""
    import test_saves_c1_4 as SC, test_saves as ts
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); W = testcopy.world_positions(lv); checks = {}
    o = next(o for o in lv.objects if o.name == "Table01_00" and o.path[0] != "<clip>" and "C1-4_Restaurant1" in o.path); pos = W[o.id][3, :3]
    chairs = [W[c.id][3, :3] for c in lv.objects if c.name.startswith("Chair") and c.path and "C1-4_Restaurant1" in c.path and c.path[0] != "<clip>"]; mid = np.mean(chairs, axis=0)
    checks["the install's table can break"] = o.dbl.entries[0][2] == "ZSTDOBJ_Shatter 0"
    shutil.rmtree(ts.SAVES, ignore_errors=True); asi = SC.plugin_copy()
    g = headless.Game(None, cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=240, own_profile=True, plugins=[asi]); call = lambda name, *a: g.plugin_call(asi, name, a)
    try:
        SC.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); dlc = g.p.modules()["hitmandlc.dlc"]
        d = mid - pos; d[1] = 0; d /= np.linalg.norm(d)
        def pieces():
            out = []
            for b in find_bodies(g, dlc):
                try:
                    if tc._name(g, g.p.u32(b + 8)).startswith("Table01_00_P"): out.append(np.array(struct.unpack("<3f", g.p.read(g.p.u32(b + 8) + 8, 12))))
                except OSError: pass
            return [q for q in out if np.linalg.norm(q - pos) < 400]
        def safe(): [g.cmd(c) for c in ("god 1", "invisible 1", "giveall")]; hold(3.0)      # 47 has no bullets on this way in, and the guests' guards shoot
        def hold(secs):
            """time passes and nobody can kill him: god mode does not outlive a load, and the men who saw the shot are still there after it"""
            for _ in range(int(secs / 0.25)):
                g.p.write(g.hero() + 0x3024, struct.pack("<2i", 150, 1000000)); tc.run(g, 0.25)
        def stand(): hero_place(g, tuple(pos + d * 160 + np.array([0, 20, 0])), (-d[0], -d[2])); hold(1.0)
        def shoot():
            try: held = in_hand(g, g.hero())
            except OSError: held = "-"
            if "Beretta" not in held: take(g, "GunBeretta92Silenced")      # (a load gives it back into his hand)
            g.press("f1"); g.advance(1); g.turn(0, 430); g.step(6)
            for k in range(8):
                click(g); hold(0.75)
                if len(pieces()) >= 4: break
            hold(5.0); g.press("f1"); g.advance(0.5); return len(pieces())
        whole = "--whole" in sys.argv                              # the same saves and loads without a shot: what is the furniture's fault?
        def state(tag):
            """47 there, his health, what the game said about scenes since the last look"""
            seen = [l.split(")")[-1].strip()[:90] for l in g.take_log() if re.search("cene|ission|utSeq|FullScreen", l)]
            try: g._hero = 0; h = g.hero(); s = "47 at %s, health %d, armour %d" % (np.round(g.hero_pos()), *struct.unpack("<2i", g.p.read(h + 0x3024, 8))); there = True
            except (RuntimeError, OSError) as e: s = "NO 47 (%s)" % e; there = False
            print("%s: %s; alive %s; %d pieces; log %s" % (tag, s, g.alive(), len(pieces()), seen[-8:]), flush=True); return there
        safe(); stand()
        if not whole: n = shoot(); print("shot: %d pieces" % n); checks["broken before the save"] = n >= 4
        state("before the save")
        for k in (1, 2, 3):
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.press("f5"); tc.run(g, 1.5); checks["%d: saved" % k] = len(ts.quick_saves()) >= 1
            g.take_log(); g.press("f9"); checks["%d: loaded" % k] = SC.wait_load(g, call, loads0, "load %d" % k); g._hero = 0
            checks["%d: 47 there" % k] = state("load %d" % k)
            try: safe(); checks["%d: 47 there" % k] &= state("load %d, 3 s later" % k)
            except (RuntimeError, OSError) as e: checks["%d: 47 there" % k] = False; print("  %s" % e)
            g.shot(os.path.join(OUT, "extras_saveload_%s%d.png" % ("whole" if whole else "broken", k)))
            if not checks["%d: 47 there" % k]: tc.run(g, 5.0); state("5 s on"); break
            if not whole:
                stand()
                try: n = shoot()
                except (RuntimeError, OSError, ValueError) as e: print("  no shot after the load: %s" % e); n = -1
                print("load %d: a new shot: %d pieces" % (k, n)); checks["%d: the table breaks again" % k] = n >= 4
            hold(10.0); checks["%d: 47 there 10 s on" % k] = state("load %d, 10 s on" % k)
        checks["alive"] = g.alive()
    finally: g.close()
    return checks

def script(g, t):
    if t is None: return "(nobody)"
    try: vm = g.p.u32(t + 0xa43); return g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else ""
    except OSError: return ""

def witness():
    import test_suspicion_disguise as SD
    import zipfile
    if not STOCK and not any(n.endswith("Std/Pedestrian.sdl") for n in zipfile.ZipFile(SRC).namelist()):
        print("witness: NOT TESTED, this level has no walking civilians (features street_civilians / witness_reports are off)"); return {}
    g, path = start(["god 1", "giveall"]); checks = {}
    try:
        g.advance(5); civ = [t for t in g.characters() if t != g.hero() and script(g, t).startswith("Pedestrian.") and not tc_dead(g, t)]
        print("walking civilians:", [(SD.name_of(g, t), tuple(int(v) for v in g.char_pos(t))) for t in civ]); home = g.hero_pos()
        SD.dress(g, "RedDragonMember"); print("47 wears", SD.outfit(g, g.hero()))
        def meet(t, dist):
            """47 comes into view `dist` cm from him, on each side in turn (the event is "47 came into view": away in between)."""
            hits = 0; states = set()
            for a in range(4):
                hero_place(g, (home[0], home[1] + 10, home[2]), (1.0, 0.0)); g.advance(1.0); g.take_log()
                f = np.array([np.cos(a * np.pi / 2), 0, np.sin(a * np.pi / 2)]); c = np.array(g.char_pos(t))
                hero_place(g, tuple(c + f * dist + np.array([0, 10.0, 0])), (-f[0], -f[2]))
                for _ in range(5): g.advance(0.4); hits += sum("RRWITNESS armed" in l for l in g.take_log()); states.add(script(g, t))
                if hits: break
            print("  %s from %d cm, outfit %s, holding %s: %d reports, his script %s" % (SD.name_of(g, t), dist, SD.outfit(g, g.hero()), in_hand(g, g.hero()), hits, sorted(states)))
            return hits
        checks["staged: civilians found"] = len(civ) >= 3
        checks["empty hands: nothing"] = all(meet(t, 400) == 0 for t in civ[:2])
        take(g, "GunBeretta92Silenced"); n = 0; t = None
        for t in civ:
            n = meet(t, 400)
            if n: break
        g.shot(os.path.join(OUT, "extras_witness.png")); g.advance(3); print("  3 s later:", script(g, t)); checks["armed at 4 m: reported"] = n >= 1
        checks["and he runs"] = "RunToSafe" in script(g, t) or "Safe" in script(g, t)
        checks["alive"] = g.alive()
    finally:
        g.close(); os.path.exists(path) and os.remove(path)
    return checks

def talk():
    """talk_anims: the C1_2 door guard's remark (test_small_talk's spot) with 47 in first person in front of him."""
    import subprocess
    src = os.path.join(os.path.dirname(FRESH) if STOCK else os.path.join(headless.GAME, "C1_HongKong"), "C1_2.zip"); tool = os.path.join(TOOLS, "re", "place_near_post.py")
    n = sum(t.count(b'TrackLinkObj.PlayAnim("UB_Talking0') for t in (lambda z: [z.read(m) for m in z.namelist() if m.lower().endswith(".sdl")])(__import__("zipfile").ZipFile(src)))
    print("%d lines with a talk animation in C1_2" % n); checks = {"the level has talk animations": n > 0}
    path, rel = headless.private_level("C1_HongKong")
    subprocess.run([sys.executable, tool, "C1_HongKong/C1_2.zip", "RedDragonMember#door0", "--dist", "230", "--dx", "0", "--dz", "-1", "--src", src, "--out", path], check=True, capture_output=True)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[] if STOCK else [tc.ASI], timeout=200)
    try:
        g.capture_log(); g.advance(1); h = np.array(g.hero_pos())
        guard = min((t for t in g.characters() if t != g.hero()), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        def face():
            f = np.array(g.char_pos(guard)) - np.array(g.hero_pos()); f[1] = 0; f /= np.linalg.norm(f)
            hero_place(g, tuple(np.array(g.char_pos(guard)) - f * 130 + np.array([0, 5.0, 0])), (f[0], f[2]))
        face(); g.press("f1"); said = []; errs = []
        for _ in range(100):
            g.advance(0.25); ls = g.take_log(); said += [l.strip() for l in ls if "RRSAY" in l]; errs += [l.strip() for l in ls if "rror" in l and "locate actor B" not in l]   # (every line spoken by one man alone says that)
            if said: break
        face(); g.step(2)
        for k in range(8): g.shot(os.path.join(OUT, "extras_talk_%d.png" % k)); g.advance(0.35)
        print("said:", said, "errors:", errs[:4]); g.advance(4)
        checks["he speaks"] = bool(said); checks["no script errors"] = not errs; checks["alive"] = g.alive()
    finally:
        g.close(); os.path.exists(path) and os.remove(path)
    return checks

CASES = ["furniture", "witness", "talk"]
def tc_dead(g, t): return g.p.read(t + 0x76e, 1)[0] == 1

def main():
    which = [a for a in sys.argv[1:] if a in CASES + ["saveload"]] or CASES
    ok = True
    for w in which:
        for k, v in globals()[w]().items(): print("%-9s %-36s %s" % (w, k, "ok" if v else "FAIL")); ok = ok and v
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
