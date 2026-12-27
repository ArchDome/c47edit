"""Automated test: loads in C3_1 do not leave chairs, showers and swim lanes taken by nobody (plugins/c47menu/src/ss_pure.rs guest_mark).

HotelGuest.sdl marks the seat a guest uses with a scene bool (Chair_01_NN, Shower_01_NN, SwimLaneN) and frees it when he gets up. A load
enters his state again, which takes a NEW seat. save_state.rs kept every changed bool ("RRB_<name>" in the save), so the old seat came
back taken as well, more with every load, and the marks used up the 32 places DentistQuietDead needs.
Real route: at least 3 guests in the restaurant, then 6 times F5 + F9. Read from the game's own scene store after each load:
  chairs taken = guests in the restaurant (one more is allowed: a guest between two states); no seat mark in any save
Then the dentist: every seat mark that was never set is set and freed once (as if guests had used it), DentistQuietDead = 1 is written into
the store (as FritzFuchs.sdl does at a quiet kill), F5, F9: it must still be 1.
python tests/test_saves_hotel_marks.py [--loads N]       exit 0 = pass   (--plugin <c47menu.asi>: another build of the plugin)
--old-save <file.sav>: this save (older plugin, with seat marks in it) is put in place of the first F5's save; it must load, its marks gone.
A plugin that keeps the marks (pt-1226-final f3e0681d) is expected to FAIL.
"""
import os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
RUN_ALONE = True                                    # the real menu route, F5 / F9
SEAT = re.compile(r"(Chair_01_|Shower_01_|SwimLane)\d+$")
def opt(name, default=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

def main():
    import headless, test_checkpoint as tc, test_saves as ts, test_saves_alert as ta, test_saves_all_levels as sal
    asi = opt("--plugin", sal.ASI); loads = int(opt("--loads", "6")); old_save = opt("--old-save"); res = {}
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=900, own_profile=True, plugins=[asi]); call = lambda n, *a: g.plugin_call(asi, n, a)
    say = lambda s: print(s, flush=True)
    vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
    def bools():
        """{name: address of its byte} of the scene bools (save_state.rs bool_walk_at: the store's list, begin 0x3c, next 0x44).
        Only good until the next frame: every SetSceneBool frees the entry and makes a new one (EngineData 0x0ff88b90). Writing to
        addresses kept over frames crashed the game (12-26)."""
        mgr = g.p.u32(g.sysinterface() + 0x59); st = g.remote.call(vf(mgr, 0x30), (), this=mgr); lst = g.p.u32(st + 4)
        tb = g.p.modules()["enginedata.dll"] + 0x37b20; it = g.remote.alloc(bytes(16)); g.remote.call(vf(lst, 0x3c), (it,), this=lst); out = {}
        for _ in range(4096):
            e = g.remote.call(vf(lst, 0x44), (it,), this=lst)
            if not g.p.u32(it) or not e: break
            nl, ty, sz = struct.unpack("<3I", g.p.read(e, 12))
            if sz == 4 and 2 <= nl <= 47 and ty == tb: out[g.p.read(e + 12, nl - 1).decode("latin-1")] = e + 12 + nl
        return out
    def on(b): return {n for n, a in b.items() if g.p.read(a, 1)[0]}
    def seated(): return sum((ta.state(g, t) or "") == "HotelGuest.Restaurant" and not sal.dead(g, t) for t in g.characters())
    def look(what):
        t = [n for n in on(bools()) if SEAT.match(n)]; c, s, l = (sum(n.startswith(p) for n in t) for p in ("Chair", "Shower", "Swim")); k = seated()
        say("  %-14s %2d guests in the restaurant; taken: %2d chairs, %2d showers, %d lanes" % (what, k, c, s, l)); return c - k
    def marks(path):
        with open(path, "rb") as f: return {x.decode() for x in re.findall(rb"RRB_([\x21-\x7e]+)\0", f.read())}
    def save():
        """F5 -> the new save's path (None = no save)."""
        old = {p: os.path.getmtime(p) for p in ts.quick_saves()}
        for _ in range(20):
            g.press("f5"); tc.run(g, 1.5)
            new = [p for p in ts.quick_saves() if old.get(p) != os.path.getmtime(p)]
            if new: return max(new, key=os.path.getmtime)
        return None
    def load():
        n = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9"); tc.run(g, 0.3)
        ok = sal.wait_load(g, call, n, "C3_1", sal.has_laptop("C3_1"), [0])
        if ok: tc.run(g, 8.0)
        return ok
    try:
        sal.to_level(g, sal.ROW["C3_1"], sal.has_laptop("C3_1")); call("c47menu_sv_set_difficulty", 0)
        for _ in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        t0 = g.time()
        while g.time() - t0 < 70 or g.time() - t0 < 150 and seated() < 3: tc.run(g, 2.0)
        res["three guests in the restaurant"] = seated() >= 3
        res["seats right before any load"] = look("before") <= 1
        kept = set(); extra = []
        for i in range(1, loads + 1):
            p = save()
            if not p: res["save %d" % i] = False; return res
            if i == 1 and old_save:
                shutil.copyfile(old_save, p); say("  the older plugin's save put in place: %d seat marks in it" % sum(bool(SEAT.match(m)) for m in marks(p)))
            else: kept |= {m for m in marks(p) if SEAT.match(m)}
            if not load(): res["load %d" % i] = False; return res
            extra.append(look("after load %d" % i))
        say("  chairs taken by nobody after each load: %s; seat marks in the saves: %d" % (extra, len(kept)))
        res["every load came through"] = True; res["no chair taken by nobody"] = max(extra) <= 1; res["no seat mark in a save"] = not kept
        def put(names, v):
            b = bools()                                      # looked up anew, the game stands still until tc.run
            for n in names: g.p.write(b[n], bytes([v]))
            tc.run(g, 0.7)
        b = bools(); taken = on(b); idle = sorted(n for n in b if SEAT.match(n) and n not in taken)
        for v in (1, 0):
            for i in range(0, len(idle), 8): put(idle[i:i + 8], v)       # 16 mirror writes at most per step of the plugin (every 15th frame)
        put(["DentistQuietDead"], 1); tc.run(g, 1.5)
        p = save(); m = marks(p) if p else set(); say("  the dentist: %d bools kept in the save, his is %s" % (len(m), "one of them" if "DentistQuietDead" in m else "NOT one of them"))
        res["the quiet death is in the save"] = "DentistQuietDead" in m
        res["... and back after the load"] = bool(p) and load() and "DentistQuietDead" in on(bools())
        res["the game lives"] = g.alive()
    finally: g.close()
    return res

if __name__ == "__main__":
    r = main()
    for k, v in r.items(): print("  %-34s %s" % (k, "ok" if v else "FAIL"))
    ok = "the game lives" in r and all(r.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
