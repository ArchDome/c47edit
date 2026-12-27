"""Repeat-throw soak (playtest 020 crash F, tasks/notes/soak-playthrough.md): many throws of mixed items near guards,
some right before / after F5 and F9, with throw on (c47menu [Throw] Enabled=1, KnifeFlight / Sound as the install).

Each level (default C5_1 then C1_2, a fresh muted game each): for --throws rounds (default 20, so 40 in all) 47 takes
the next item of his inventory (giveall: toys, books, lamps, knives, guns...) and throws it from his level-start spot
(no teleport: see Home; the log names the nearest guard and his distance) (c47menu_throw_hold, 60-1500 ms: under TapMs is the stock drop).
Then 47 picks the last thrown item back up (c47menu_throw_test_pickup) so the inventory never runs dry. Mixed in
(seeded): F5 just before the throw, F5 while the item is in the air, F9 right after the release (at most --loads per
level, default 3: loads are slow after the 3rd-4th, bug A). Checks: the game never dies; 47 is still in the level;
every F9 finishes (the soak helpers' load checks); a remote call that times out happens only while the game still
runs frames. 47 is never teleported; when he is off the floor he goes back to the start spot, and a step / F5 is skipped if that fails.
A crash prints the exception, registers and the raw stack (module + offset), which the soak's one-line report lacked.

python tests/test_throw_repeat.py [--seed N] [--levels C5_1,C1_2] [--throws N] [--loads N]
--stock: [Throw] Enabled=0 (only the stock G drop; the plugin's throw is off) - the baseline.
Muted, off-screen, posted window messages only. RUN_ALONE (about 6-10 min per level). Exit 0 = PASS.
"""
import os, random, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ.setdefault("C47_CRASHLOG", "1")
import test_playthrough_messy as M          # soak helpers: plugin ini, level entry, inventory, placing 47, loads
import headless
tc, ts = M.tc, M.ts

RUN_ALONE = True
SEED = int(M.arg("--seed", "20"))
LEVELS = M.arg("--levels", "C5_1,C1_2").split(",")
THROWS = int(M.arg("--throws", "20"))
LOADS = int(M.arg("--loads", "3"))
STOCK = "--stock" in sys.argv
# a crash soak: the throw off only turns the C1_2 "items really left the hand" check red (the crash checks pass anyway)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
SKIP = ("Ammo", "Binoculars", "Key", "Group")      # pools and the items that are no items in hand

def crash_detail(g):
    """The last real exception the debugger thread caught: code, address, registers, stack (module + offset)."""
    ev = [e for e in (getattr(g, "_crash", None) or []) if isinstance(e, dict) and "addr" in e]
    if not ev: return "no exception recorded"
    e = ([x for x in ev if x.get("code") == 0xc0000005 and x["addr"] < 0x10000] or [x for x in ev if x["addr"] < 0x7fff0000] or ev)[-1]
    mods = sorted((b, n) for n, b in (e.get("modules") or getattr(g, "_modmap", None) or {}).items())
    def where(a):
        for b, n in reversed(mods):
            if b <= a < b + 0x800000: return "%s+%#x" % (n, a - b)
        return "%08x" % a
    regs = e.get("regs", {})
    r = " ".join("%s=%s" % (k, where(v) if isinstance(v, int) else v) for k, v in regs.items() if not k.startswith("["))
    st = [where(v) for v in e.get("stack", [])[:48]]
    return "exception %08x at %s; %s; [esi]/[eax]/[edi] %s; stack %s" % (e["code"], where(e["addr"]), r,
           {k: [hex(x) for x in v[:6]] for k, v in regs.items() if k.startswith("[")}, st)

def crashed(g):
    """The game died or the debugger thread caught an exception in it (the process may not have exited yet)."""
    # (the debugger also sees first-chance exceptions the game handles: only an access violation executing near 0 counts)
    return not g.alive() or any(isinstance(e, dict) and e.get("code") == 0xc0000005 and e.get("addr", 1 << 20) < 0x10000
                                for e in (getattr(g, "_crash", None) or []))

def ta(g):
    """c47menu_throw counters (throw_any.rs dbg): [0] taps sent, [1] throws, [2] refused, [48] last 'why'."""
    import struct
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    base = g.remote.call(k, (g.plugin_handles[M.ASI], g.remote.alloc(b"c47menu_throw\x00")))
    return struct.unpack("<64I", g.p.read(base, 256)) if base else (0,) * 64

def items(g):
    return [(w, nm) for w, nm, _ in M.inv(g) if not nm.startswith(SKIP) and not M.is_pool(nm)]

def y47(g):
    return float(g.hero_pos()[1])

class Home:
    """47's level-start spot (on the floor: the level put him there, no teleport). The test never teleports him
    anywhere else; he throws from where he stands. Ship runs e441140 / d6e9a84, seed 20: every save made after the
    test's teleport beside a guard (TS.place_live, hero vfunc 0x5a0) - both mid-level saves loaded - put 47 ~2 m under the floor (C5_1 #17 y -28 ->
    -1158, C1_2 #4 y -48 -> -2078), every later teleport dropped him to that depth again, F5 saved him there (he lay
    still, so the falling check passed) and the #9 F9 of that save never finished (47 falling to y -333252). The first
    F9 (the level-start save, no teleport before it) loaded fine both times."""
    def __init__(self, g): self.pos = tuple(float(v) for v in g.hero_pos()); self.y = self.pos[1]

def on_floor(g, home):
    """47 at the home height (within 150 cm) and not falling. Else back to the home spot once and checked again."""
    if y47(g) > home.y - 150.0 and steady(g): return True
    M.R.log("note", "47 off the floor (y %.0f, home y %.0f): back to the home spot" % (y47(g), home.y))
    try: M.TS.place_live(g, home.pos, 0.0); tc.run(g, 1.0)
    except Exception as e: M.R.log("note", "home: %r" % e)
    ok = y47(g) > home.y - 150.0 and steady(g)
    if not ok: M.R.log("note", "47 still off the floor (y %.0f): this step's throw / F5 / F9 skipped" % y47(g))
    return ok

def steady(g):
    """47 is not falling (< 20 cm lower after 0.15 s): F5 is only pressed then (a falling 47 is saved mid-fall)."""
    a = y47(g); tc.run(g, 0.15); return a - y47(g) < 20.0

def guard_remote(g, out):
    """A remote call that times out (inject.py: 60 s): note whether the game still runs frames (lockstep step, plain
    memory writes, no remote thread) and retry once. Ship run e441140 C5_1 #2: the trivial export
    c47menu_throw_test_pickup timed out right after a throw. A remote thread waits while every game thread is suspended
    (inject.py _run), so a suspended thread holding a lock the new thread needs (the loader lock: DLL_THREAD_ATTACH)
    stalls it to the timeout - the harness, not the game - if the game's frames still run. A frozen game fails."""
    orig = g.remote.call
    def call(*a, **k):
        try: return orig(*a, **k)
        except TimeoutError:
            try: g.step(1, timeout=10); runs = True
            except Exception: runs = False
            out.append(runs)
            M.R.log("note", "remote call timed out; the game still runs frames: %s%s" % (runs, ", retrying" if runs else ""))
            if not runs: raise
            time.sleep(1.0)
            return orig(*a, **k)
    g.remote.call = call

def play(lv, rng, res):
    M.R.level = lv; M.R.step = 0
    M.write_plugin(lv)
    if STOCK:
        p = os.path.join(M.PLUG, "c47menu.ini"); t = open(p, encoding="latin-1").read()
        open(p, "w", encoding="latin-1").write(M.ini_set(t, [("Throw", "Enabled", "0")]))
    shutil_saves()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[M.ASI], cmds=["giveall"])
    c = M.Ctx(g); c.level = lv; c.saved_fire = False; c.spotted_at = 0.0
    stop = M.keep_alive(c)
    stalls = []; guard_remote(g, stalls); fails0 = len(M.R.fails); unsaved = skipped = under = 0
    thrown, loads, saves, names = 0, 0, 0, set(); last = (0,) * 64
    try:
        M.enter_level(c)
        tc.run(g, 1.0); home = Home(g)
        if not steady(g): M.R.log("note", "47 not steady at the level start (y %.0f)" % y47(g))
        g.press("f5"); tc.run(g, 1.5)
        for M.R.step in range(1, THROWS + 1):
            have = items(g)
            if not have: M.R.log("note", "no item to throw"); break
            w, nm = have[(M.R.step - 1) % len(have)]
            M.R.log("take", "%s (wrapper %#x, model vtable %#x)" % (nm, w, g.p.u32(g.p.u32(w + 0x70)) if g.p.u32(w + 0x70) else 0))
            M.use_item(g, w); tc.run(g, 0.8)
            nm2, t = M.guard_victim(c, rng)
            dist = rng.uniform(300, 700)         # (drawn as before, unused: keeps seed 20's item / mode sequence)
            if t:
                try: nm2 = "%s (%.0f cm)" % (nm2, float(M.np.linalg.norm(M.al.pos(g, t) - M.np.array(g.hero_pos()))))
                except Exception: pass
            if not on_floor(g, home): skipped += 1; continue
            ms = rng.choice([60, 120, rng.randint(300, 1500), rng.randint(300, 1500)])
            mode = rng.choices(["plain", "F5 before", "F5 in air", "F9 after"], [5, 2, 2, 1 if loads < LOADS else 0])[0]
            if mode == "F5 before":
                if on_floor(g, home): g.press("f5"); tc.run(g, rng.uniform(0.0, 0.3)); saves += 1
                else: unsaved += 1
            c.call("c47menu_throw_hold", ms)
            if mode == "F5 in air":
                tc.run(g, rng.uniform(0.45, 0.9))
                if on_floor(g, home): g.press("f5"); saves += 1
                else: unsaved += 1
            if mode == "F9 after":
                tc.run(g, rng.uniform(0.0, 0.6))
                loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
                t0 = time.time(); g.press("f9"); tc.run(g, 0.3); loads += 1
                M.wait_after_trigger(c, loads0, "F9 after a throw", t0); M.new_world(g)
                if g.alive() and y47(g) < home.y - 150.0:
                    under += 1; M.R.log("note", "after the F9 47 is at y %.0f, home y %.0f (the save was made on the floor)" % (y47(g), home.y))
            else:
                tc.run(g, rng.uniform(1.5, 3.0))
            thrown += 1; names.add(nm)
            d = ta(g) if not crashed(g) else (0,) * 64
            M.R.log("throw", "%s near %s, held %d ms, %s; 47 at y %.0f; in hand now %r; plugin taps %d throws %d refused %d (last why %d)" % (
                    nm, nm2, ms, mode, y47(g), M.held(g)[0], d[0], d[1], d[2], d[48]))
            last = d
            if mode != "F9 after": c.call("c47menu_throw_test_pickup"); tc.run(g, 2.0)
            if crashed(g): raise M.GameGone()
            g._hero = 0; g.hero()                            # 47 still in the object table (raises if not)
    except M.GameGone: pass
    except Exception as e:
        time.sleep(3.0)                                      # a crash: the debugger thread may still hold the process
        if not crashed(g): M.R.log("test error", repr(e)); res["%s: no test error" % lv] = False
    finally:
        alive = not crashed(g)
        if not alive: M.R.log("crash", crash_detail(g))
        stop()
        try: g.close()
        except Exception: pass
        shutil_saves()
    res["%s: the game never died (%d throws, %d F5, %d F9)" % (lv, thrown, saves, loads)] = alive
    res["%s: %d+ throws done" % (lv, THROWS)] = thrown >= THROWS
    bad = M.R.fails[fails0:]                 # the soak helpers' failed checks (a load that never finished...)
    res["%s: no failed load check (%d)%s" % (lv, len(bad), "".join("; step %d %s: %s" % (f["step"], f["check"], f["detail"][:160])
        for f in bad))] = not bad
    res["%s: no frozen game (%d remote-call timeouts, game frames still ran)" % (lv, len(stalls))] = all(stalls)
    res["%s: no load put 47 under the floor (%d; steps skipped off the floor %d, F5 skipped %d)" % (lv, under, skipped, unsaved)] = not under
    M.R.log("level", "%s: %d throws of %d different items %s; the plugin threw %d, tapped %d, refused %d" % (
            lv, thrown, len(names), sorted(names), last[1], last[0], last[2]))
    if lv != "C5_1":                     # C5_1's take-outs do not happen (47 keeps his empty hand there): mostly refusals
        res["%s: items really left the hand (plugin throws + taps >= half)" % lv] = last[0] + last[1] >= THROWS // 2

def shutil_saves():
    import shutil; shutil.rmtree(ts.SAVES, ignore_errors=True)

def main():
    res = {}; os.makedirs(M.OUT, exist_ok=True)
    rng = random.Random(SEED)
    for lv in LEVELS:
        play(lv, random.Random(rng.randrange(1 << 30)), res)
    for k, v in res.items(): print("%-6s %s" % ("ok" if v else "FAIL", k))
    ok = all(res.values()) and len(res) >= 2 * len(LEVELS)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
