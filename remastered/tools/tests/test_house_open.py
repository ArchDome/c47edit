"""Automated headless test: Lee Hong's house stays open after his death (feature house_stays_open, tools/rr_house_open.py;
owner, 2026-12-25). Needs a TEST install built with the feature.

static (always, alone with `--static`): in the built C1_4 (or, before a build has it, the clean level with the patch put in) neither the
  guard leader nor C1_4_AlarmGuard locks the door or says so, the guards are warned as before, and no script of the level locks
  anything else on his death.
game: the real route into C1_4, 47 god + invisible beside the front double door (one of five DDoor_01), inside the house. The door is
  tried as a player does it: walk up to it, action key.
  1. Lee Hong lives: the door opens.
  2. a guard who has found a body reaches the house (his own state RunWarnLee): the door still opens, no "Locked".
  3. saved and loaded: it opens.
  4. Lee Hong dies: the door opens at once; again 60 s later (stock locked it 20 to 30 s after his death).
  5. saved 60 s after his death and loaded: it opens; another guard runs to the house: it still opens.
"""
import glob, math, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import rr_house_open as H

STATIC = "--static" in sys.argv;
RUN_ALONE = True
MUTATE = [("feature_off", "house_stays_open")]
ROOT = os.path.dirname(TOOLS)
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
BUILT = os.path.join(ROOT, "build", "Hitman Codename 47 TEST", "C1_HongKong", "C1_4.zip")
DOOR = "DDoor_01"
INSIDE = (0.0, 232.0, 11010.0)            # in the hall, 1.6 m behind the double door, on its middle line
VTS = (0x0feb0320, 0x0feb0370, 0x0feb0450)            # Doors.cpp vtables (test_doors_stay_open.py)


def code(t): return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", t.replace("\r\n", "\n"), flags=re.S))


def static_checks():
    z = zipfile.ZipFile(BUILT if os.path.exists(BUILT) else FRESH); read = z.read
    have = b"RRHOUSE" in read(H.ALARM)
    print("static: %s" % ("the built level" if have else "the patch put into the level's own scripts (this build has it not yet)"))
    new = {n: read(n) for n in (H.LEADER, H.ALARM)} if have else H.patch(read)
    lead, alarm = (code(new[n].decode("latin-1")) for n in (H.LEADER, H.ALARM)); out = []
    ck = lambda n, ok: out.append((n, bool(ok)))
    ck("the leader locks nothing", "ProtectStart" not in lead)
    ck("the guards still get GoLookForTriadLeader", 'SendSharedMsg("GoLookForTriadLeader")' in lead)
    run = re.search(r"state RunWarnLee\(\).*?\n\tstate ", alarm, re.S).group(0)
    ck("the alarm guard locks nothing and says so nowhere", "ProtectDoor(" not in run and "bLockedDoor = true" not in alarm and "HQHasBeenLocked" not in alarm)
    ck("he still calls the others to their posts", 'SendSharedMsg("C1_4StandTense")' in run)
    bad = []
    for n in z.namelist():
        if not n.lower().endswith(".sdl") or not os.path.basename(n).startswith("C1_4") or n in new: continue
        t = code(read(n).decode("latin-1"))
        for m in re.finditer(r"ActorDead:(.*?)(?:\n\t\t[A-Za-z_]+:|\Z)", t, re.S):
            if "TriadLeader" in m.group(1) and re.search(r"ProtectDoor|ProtectStart|ForceLock|LockDoor", m.group(1)): bad.append(n)
    ck("no other script locks a door when he dies %s" % bad, not bad)
    return out


def main():
    checks = dict(static_checks())
    if not STATIC and all(checks.values()): game(checks)
    for k, v in checks.items(): print("  %-75s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and (STATIC or len(checks) >= 14); print("PASS" if ok else "FAIL"); return 0 if ok else 1


def game(checks):
    import shutil
    import numpy as np, headless
    import test_checkpoint as tc, test_saves as ts, test_saves_alert as ta, test_saves_c1_4 as t4, mansion_watch as W
    sys.path.insert(0, os.path.join(TOOLS, "scratch")); from clip_scan_regions import regions
    from test_suspicion import place
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    call = lambda name, *a: g.plugin_call(tc.ASI, name, a)

    def door():
        """The double door's object (a fresh one after every load)."""
        p = g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        want = np.array([v + rb for v in VTS], dtype="<u4")            # by its place too: five doors of the level are called DDoor_01
        for base, size in regions(p.h):
            try: b = p.read(base, size)
            except OSError: continue
            for i in np.nonzero(np.isin(np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4"), want))[0]:
                d = base + 4 * int(i)
                try:
                    if p.u32(d + 0x7d) <= 3 and p.cstr(p.u32(p.u32(d + 0x91) + 0x34), 48) == DOOR and abs(struct.unpack("<f", p.read(d + 0x29, 4))[0] - 10844) < 60: return d
                except OSError: pass
        raise RuntimeError("no door object " + DOOR)

    def tough():
        """The guards inside the house shoot him, "god 1" does not hold against a volley: a dead 47 saves nothing and the level ends."""
        h = g.hero() + 0x3024; was = struct.unpack("<i", g.p.read(h, 4))[0]; g.p.write(h, struct.pack("<i", 30000)); return was

    def tried(secs=2.0):
        """47 at the door presses action: (it opened, "Locked" was shown). Then away, until it has shut itself again."""
        print("    health", tough()); d = door(); place(g, INSIDE, -90.0); g.advance(0.5); g.take_text()       # -90 = towards -z, the door
        q = np.array(g.hero_pos())                              # up to the door until it stops him: from 85 cm the key does nothing
        for _ in range(20):
            g.hold("forward", 0.2); g.advance(0.1); p, q = q, np.array(g.hero_pos())
            if np.linalg.norm(q - p) < 2.0: break
        g.press("action"); end = g.time() + secs; opened = False
        while g.time() < end: g.advance(0.1); opened |= g.p.u32(d + 0x7d) in (0, 1, 2)
        locked = any("locked" in k.lower() for _, k, _ in g.take_text())
        place(g, (INSIDE[0], INSIDE[1], INSIDE[2] + 400.0), 90.0); end = g.time() + 20
        while g.time() < end and g.p.u32(d + 0x7d) != 3: g.advance(0.5)
        return opened, locked

    def lee_dies():
        t = W.guards(g)["LeeHong"]; die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        c = bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
        g.game_thread_call(g.remote.alloc(c), 0); g.step(1); g.advance(1.0); return bool(g.p.read(t + 0x76e, 1)[0])

    def warns():
        """A guard of the C1_4_AlarmGuard family runs to the house (he starts beside it) and is given time to lock it."""
        for n, t in sorted(tc.chars(g).items()):
            st = ta.state(g, t) or ""
            if re.match(r"C1_4_(PatrolRedDragon|PatrolBodyGuard|RedDragonGuard)\.", st) and not g.p.read(t + 0x76e, 1)[0]:
                tc.move(g, t, (1000.0, 2.0, 7600.0)); g.advance(0.5)
                ta.set_state(g, t, "C1_4_AlarmGuard.RunWarnLee"); end = g.time() + 40; seen = False
                last = ""; told = False; g.take_log()
                while g.time() < end:
                    tough(); g.advance(0.5); s = ta.state(g, t) or ""; seen |= s.endswith("RunWarnLee"); told |= any("RRHOUSE warned" in l for l in g.take_log())
                    if s != last: print("    %.1f %s at %s" % (g.time(), s, np.array(g.char_pos(t)).round().astype(int).tolist())); last = s
                    if told and not s.endswith("RunWarnLee"): break
                print("  %s ran to the house: %s, warned them: %s" % (n, seen, told)); return seen and told
        return False

    def reload(tag):
        tough(); g.take_text(); g.press("f5")
        for _ in range(4): tc.run(g, 0.5); print("  F5: message %d, blocked %#x, state %#x, falling %d, 47 at %s" % (call("c47menu_sv_msg"), call("c47menu_sv_blocked"), call("c47menu_sv_state"), call("c47menu_sv_falling"), np.array(g.hero_pos()).round()))
        tc.run(g, 2.0); print("  saves: %s, texts %s" % ([os.path.basename(f) for f in glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)], sorted({t[1] for t in g.take_text()})[:8])); loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9")
        ok = t4.wait_load(g, call, loads0, tag); checks[tag + ": load done"] = ok
        if not ok: raise StopIteration
        g._hero = 0; g.advance(1.0); g.cmd("god 1"); g.cmd("invisible 1"); tough(); g.advance(11.0)

    def expect(name, want):
        r = tried(); print("  %s: opened %s, Locked shown %s" % (name, *r)); checks[name] = r == want
    OPEN = (True, False)
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.capture_text(); g.capture_log(); g.cmd("god 1"); g.cmd("invisible 1"); g.advance(1.0)
        expect("1 Lee Hong lives: the front door opens", OPEN)
        checks["2 a guard runs to the house and warns them"] = warns(); g.advance(1.0)
        expect("2 it still opens", OPEN)
        reload("3 saved after that"); expect("3 it opens after the load", OPEN)
        checks["4 Lee Hong is dead"] = lee_dies(); expect("4 the front door opens at once", OPEN)
        g.take_log()
        for _ in range(60):
            tough(); g.advance(1.0)
            for l in g.take_log():
                if re.search("died|ission|erminate|Push Scene", l): print("     ", l.strip()[-110:])
        expect("4 it opens 60 s after his death", OPEN)
        reload("5 saved after his death"); expect("5 it opens after the load", OPEN)
        warns(); g.advance(12.0); expect("5 another guard has been there, it opens", OPEN)
    except StopIteration: pass
    except RuntimeError:                                    # the level is gone: say what the game said last
        print("  alive %s" % g.alive())
        for l in g.take_log()[-40:]: print("      ", l.strip()[-160:])
        g.shot(os.path.join(TOOLS, "test-results", "house_lost.png"), blank_ok=True); raise
    finally: g.close()


if __name__ == "__main__": sys.exit(main())
