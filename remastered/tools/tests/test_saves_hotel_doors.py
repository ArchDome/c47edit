"""Automated headless test: every door of a big level survives a save / load, and saves without the later doors still load
(c47menu saves.rs, doors; review-1224 finding 1).

C3_1 (the hotel) has 241 doors; a save held the first 128 in heap order. Its rooms are copies: 156 doors share name + local
place with another one, and the heap order is another one in every copy of the level, so a load also gave doors the state of
other rooms' doors (31 of the 64 locks moved with nothing touched). Real route into C3_1 (level list row 8), Easy, no sound,
god mode. The test finds the doors itself (heap scan for their Doors.cpp vtables, geometry in the engine's object table) and
tells them apart by the names of the groups they hang under, so it also judges builds that know only 128.
  1. Among the first 128 and among the later ones: a locked door is unlocked and opened, a closed one opened, a closed
     one locked. F5, F9. Expected: all six as they were at the save, every other door too.
  2. The same save cut down to the format of before 12-24 (the door block at the end and its two tail words taken out) is
     loaded by F9. Expected: every door as those builds left it - the level's first 128 in heap order take the first saved
     entry of their name + place (old_rule), all others stay as in the fresh level.
[Saves] AllDoors=0 = the old way: red at "later doors as saved" / "no lock moved" / "the file holds every door".
Prints the save's size and the longest frame around F5 (the save's own frame).
Env HOTEL_ASI=<a c47menu.asi>: another build. HOTEL_KEEP=<dir>: the saves are copied there. HOTEL_LOAD=<a .sav of this
level>: that file is loaded in step 2 in place of the cut-down one (a save another build made), same expectations.
HOTEL_BODY=1: a character dies before the save, so the file has ragdoll poses before the door block.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
from test_saves_doors import door_state, open_door

RUN_ALONE = True      # real menu route + wall-clock plugin logic
# mutate.py: ALL_DOORS 0 -> a private plugin copy with [Saves] AllDoors=0; saves off = no file at F5 -> red at "saved"
MUTATE = [("const", "ALL_DOORS", 0), ("feature_off", "saves")]
ALL_DOORS = 1
ASI = os.environ.get("HOTEL_ASI") or tc.ASI
LEVEL = "C3_1"
OLD = 128                                                    # doors in the block every save has
VTS = [0x0feb0320 - 0x0fcc0000, 0x0feb0370 - 0x0fcc0000, 0x0feb0450 - 0x0fcc0000]

def objects(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    return set(raw[(raw != 0) & (raw != 0xffffffff)].tolist())

def scan(g):
    """[(door, (name, x, y, z, the groups it hangs under))] in heap order, as saves.rs doors_scan finds them (private
    read-write memory)."""
    dlc = g.p.modules()["hitmandlc.dlc"]; vts = np.array([dlc + v for v in VTS], dtype="<u4"); objs = objects(g); out = []
    for base, size, kind in mem.regions(g.p):
        if kind != 0x20000: continue
        try: b = g.p.read(base, size)
        except OSError: continue
        for i in np.nonzero(np.isin(np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4"), vts))[0]:
            d = base + 4 * int(i)
            try:
                if g.p.u32(d + 0x7d) > 3: continue
                geo = g.p.u32(d + 0x91)
                if geo not in objs: continue
                path = []; o = geo
                for _ in range(8):
                    try: o = g.p.u32(o + 0x44); path.append(g.p.cstr(g.p.u32(o + 0x34), 96))
                    except OSError: break
                out.append((d, (g.p.cstr(g.p.u32(geo + 0x34), 48),) + tuple(round(v) for v in struct.unpack("<3f", g.p.read(geo + 8, 12))) + ("/".join(path),)))
            except OSError: pass
    return out

def old_rule(order, entries, fresh):
    """The doors' state after a load by a build before 12-24: `order` = the level's doors in heap order. A door no saved entry
    goes to and that somebody had walked through when `fresh` was read is left out (right after a load it is still shut)."""
    out = {k: v for k, v in fresh.items() if not v[0]}; used = set()
    for k in order[:OLD]:
        j = next((j for j, (nm, p, _) in enumerate(entries) if j not in used and nm == k[0] and all(abs(a - b) < 1.6 for a, b in zip(p, k[1:4]))), None)
        if j is not None: used.add(j); out[k] = entries[j][2]
    return out

def show(g, d):
    nm, st, lk = door_state(g, d); return (st <= 1, bool(lk))         # (open, locked)

def layout(b):
    """(offset of the tail, offset where the parts of the format before 12-24 end) of a save file."""
    h = struct.unpack_from("<6I", b, 0); ck, live, nl, nd, dsz, ni, isz, nsc = struct.unpack_from("<8I", b, 40)
    t = 72 + ck + live + dsz + isz + 128 * 56
    sp = struct.unpack_from("<8I", b, t + 16)
    assert h[1] == 6 and sp[0] == 0x58453734, "not the save layout this test knows"
    return t, t + 48 + 160 * struct.unpack_from("<I", b, t + 12)[0] + sp[1] + (sp[4] if sp[3] else 0)

def to_old(b):
    """The save as a build before 12-24 wrote it."""
    t, end = layout(b); b = bytearray(b[:end]); b[t + 16 + 24:t + 48] = bytes(8); return bytes(b)

def pick(ds, uniq, st):
    """Three doors: a locked closed one, two unlocked closed ones."""
    lk = [k for d, k in ds if k in uniq and st[k] == (False, True)]; un = [k for d, k in ds if k in uniq and st[k] == (False, False)]
    a = lk[:1] or un[2:3]
    if not a or len(un) < 2: raise RuntimeError("no doors to work on: %d locked, %d unlocked" % (len(lk), len(un)))
    return [a[0], un[0], un[1]]

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    asi = ASI
    if not ALL_DOORS:                                         # the switch is read from the ini next to the plugin
        d = os.path.join(TOOLS, "test-results", "saves_hotel_plugin"); os.makedirs(d, exist_ok=True)
        asi = shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
        with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Saves]\nAllDoors=0\n")
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    checks = {}
    def load(tag):
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks[tag + ": load done"] = al.wait_load(g, call, loads0, LEVEL, al.has_laptop(LEVEL), [0])
        if not checks[tag + ": load done"]: raise RuntimeError("no load (error %d)" % call("c47menu_sv_err"))
        ds = scan(g); st = {k: show(g, d) for d, k in ds}
        dbg = call("c47menu_sv_doors")
        print("%s: %d doors; plugin: found %d, opened %d, closed %d, locks %d" % (tag, len(ds), dbg & 0xff, dbg >> 8 & 0xff, dbg >> 16 & 0xff, dbg >> 24))
        return ds, st
    try:
        al.to_level(g, al.ROW[LEVEL], al.has_laptop(LEVEL))
        call("c47menu_sv_set_difficulty", 0); tc.run(g, 5.0)
        ds = scan(g); uniq = {k for _, k in ds}; place = {k[:4] for k in uniq}
        fresh = {k: show(g, d) for d, k in ds}; at = dict(ds and [(k, d) for d, k in ds])
        print("%d doors, %d told apart by their groups, %d different names + places; open %d, locked %d" % (len(ds), len(uniq), len(place),
              sum(o for o, _ in fresh.values()), sum(l for _, l in fresh.values())))
        if len(ds) <= OLD: raise RuntimeError("%s should have more than %d doors" % (LEVEL, OLD))
        first, later = pick(ds[:OLD], uniq, fresh), pick(ds[OLD:], uniq, fresh)
        for p in (first, later):
            g.p.write(at[p[0]] + 0x1d, b"\0"); open_door(g, at[p[0]]); open_door(g, at[p[1]]); g.p.write(at[p[2]] + 0x1d, b"\x01")
        if os.environ.get("HOTEL_BODY"):
            import test_saves_ragdoll as rag
            hp = np.array(g.hero_pos()); cs = [t for t in tc.chars(g).values() if al.skeleton(g, t) and al.dead(g, t) is False]
            rag.ragdoll_kill(g, min(cs, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp)), (0.0, 0.0, 300.0)); tc.run(g, 8.0)
        tc.run(g, 3.0)
        want = {k: show(g, d) for d, k in ds}
        for nm, p in (("first %d" % OLD, first), ("later", later)):
            for k in p: print("  %-9s %-28s fresh %s -> at the save %s" % (nm, k[0], fresh[k], want[k]))
        if len(uniq) != len(ds): raise RuntimeError("two doors with the same groups")
        checks["the doors were changed"] = all(want[p[0]] == (True, False) and want[p[1]][0] and want[p[2]][1] for p in (first, later))
        frames = []
        for i in range(30):                                  # a scene refuses the save: again
            g.key_down("f5")
            for _ in range(5): t0 = time.perf_counter(); g.step(1); frames.append(time.perf_counter() - t0)
            g.key_up("f5")
            for _ in range(5): t0 = time.perf_counter(); g.step(1); frames.append(time.perf_counter() - t0)
            tc.run(g, 1.0)
            if ts.quick_saves(): break
            frames = []
        sv = ts.quick_saves(); checks["saved"] = len(sv) == 1
        if not sv: raise RuntimeError("no save")
        raw = open(sv[0], "rb").read(); t, end = layout(raw)
        held, more = struct.unpack_from("<I", raw, 52)[0], struct.unpack_from("<I", raw, t + 16 + 28)[0]
        print("the save: %d bytes (%d before the later doors), %d doors in the old block, %d in the new one; longest frame around F5 %.0f ms, the others' median %.0f ms"
              % (len(raw), end, held, more, 1000 * max(frames), 1000 * sorted(frames)[len(frames) // 2]))
        print("  ragdoll poses in the file: %s" % bool(struct.unpack_from("<I", raw, t + 28)[0]))
        want = {k: show(g, d) for d, k in ds}
        checks["the file holds every door"] = held == OLD and more == len(ds)
        if os.environ.get("HOTEL_KEEP"): shutil.copy2(sv[0], os.environ["HOTEL_KEEP"])
        ds1, st1 = load("load 1")
        for k in first + later: print("  %-28s saved %s, now %s" % (k[0], want[k], st1.get(k)))
        checks["first %d doors as saved" % OLD] = all(st1.get(k) == want[k] for k in first)
        checks["later doors as saved"] = all(st1.get(k) == want[k] for k in later)
        moved = [k for k in uniq if k in st1 and st1[k][1] != want[k][1]]; swung = [k for k in uniq if k not in st1 or st1[k][0] != want[k][0]]
        print("  locks that differ from the save: %d of %d; open / closed: %d %s" % (len(moved), len(uniq), len(swung), [k[0] for k in swung][:8]))
        checks["no lock moved"] = not moved
        checks["no door swung"] = len(swung) <= 3                 # a guard may walk through one meanwhile
        # the same save without the later doors
        other = os.environ.get("HOTEL_LOAD")
        old = open(other, "rb").read() if other else to_old(raw)
        checks["the old format has no later doors"] = bool(other) or len(old) == end and struct.unpack_from("<2I", old, t + 40) == (0, 0)
        # the head of this save: slot + time, so F9 takes the file for the one it replaces
        if other: old = raw[:40] + old[40:]
        for f in ts.quick_saves(): open(f, "wb").write(old)
        ds2, st2 = load("old save")
        t0 = 72 + sum(struct.unpack_from("<2I", old, 40)); n0 = struct.unpack_from("<I", old, 52)[0]
        entries = []
        for i in range(n0):
            e = old[t0 + 68 * i:t0 + 68 * i + 68]; s2, l2 = struct.unpack_from("<2I", e, 60)
            entries.append((e[:48].split(b"\0")[0].decode("latin-1"), struct.unpack_from("<3f", e, 48), (s2 <= 1, bool(l2))))
        exp = old_rule([k for _, k in ds2], entries, fresh)
        locks = [k for k in exp if st2.get(k, (0, None))[1] != exp[k][1]]; swung = [k for k in exp if st2.get(k, (None, 0))[0] != exp[k][0]]
        print("  %d doors in the file; by the old rule %d doors are not as in the fresh level; not as the old rule says: locks %d, open / closed %d %s"
              % (n0, sum(exp[k] != fresh[k] for k in exp), len(locks), len(swung), [k[0] for k in swung][:8]))
        n128 = {k: i for i, (_, k) in enumerate(ds2)}
        for k in sorted(set(locks + swung), key=lambda k: n128.get(k, 999)): print("    #%3d %s: fresh %s, by the old rule %s, now %s" % (n128.get(k, -1), k, fresh[k], exp[k], st2.get(k)))
        checks["old save: locks as before 12-24"] = not locks and any(exp[k][1] != fresh[k][1] for k in exp)
        checks["old save: doors open as before 12-24"] = len(swung) <= 3 and any(exp[k][0] and not fresh[k][0] for k in exp)
        checks["game alive at the end"] = g.alive()
    except (OSError, RuntimeError, TimeoutError, AssertionError) as e:
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-50s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 13 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
