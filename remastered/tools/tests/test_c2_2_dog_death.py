"""Headless test (Q27, playtest 041 crash_121419): C2_2, a Doberman bites 47 (health 28, as in the record) to death, the
mission ends (death camera, Accept -> Terminatelevel -> Execute Pop Scene) - and the scene teardown must not crash on a
geom whose extension link is stale (c47menu geom_guard.rs, ini [Menu] GeomGuard).

The owner's crash: AV at HitmanDlc+0x9f710 in the ZGEOM base destructor 0x0fd5f6d0 while the scene tree was deleted,
[[geom+0x50]+0xc] = 0x42380000 (46.0): a ZSTDOBJ whose +0x50 extension block was not its own any more (same fault as
playtest 018). What leaves the stale link is NOT known (headless dog deaths, shots + casings, the owner's quick keys all
tore down clean - tasks/notes/sw-crash-c22.md), so this test plants the record's state: after 47's death, one static
ZSTDOBJ of the live scene (one without an extension of its own) gets a 0x20-byte block whose controller slot (+0xc) holds
0x42380000, exactly what the owner's game read. Then the end runs.
  Real menu route into C2_2 (level list -> laptop -> Start), plugins c47menu / c47turn / c47hud / c47gfx from this
  checkout's mod/assets/plugins with the TEST install's inis (the owner's settings: WaitAfterDeath=1, DeathCamSecs=4).
  PASS = before the plant the live scene's geoms are all consistent (geom_ext_check: 0 problems), 47 dies with Doberman
  lines in the log, "Terminatelevel" runs, the game is alive 8 s after it and pushed C2_2's laptop, and the guard dropped
  exactly 1 link (the planted one: no false positives in the whole teardown).
  mutate: [Menu] GeomGuard=0 = the game's own destructor -> the game dies at HitmanDlc+0x9f710 (the owner's crash).
usage: python test_c2_2_dog_death.py
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ.setdefault("C47_CRASHLOG", "1")        # close() prints where a dead game crashed (module + offset)
import headless
import geom_ext_check
from test_c2_2_water_walk import place

MUTATE = [("ini", "c47menu", "Menu", "GeomGuard", "0")]
SPOT = (-4214.8, 830.0, 20575.3)      # 47 stood here when Doberman2 went Idle > AttackHitman (041 session log gt 395-397)
HP = 28                               # his health when the bites began (041: hit 38 -> 28 at gt 399.5)
VT_ZSTDOBJ = 0x0fec46c8               # the class the owner's teardown died in (deleting dtor 0x0fd83740)
STALE = 0x42380000                    # [ext+0xc] in crash_121419 (eax at the fault)
PLUG = os.path.join(TOOLS, "test-results", "c2_2_dog_death_plugins")

def plugins():
    src = os.path.join(ROOT, "mod", "assets", "plugins")
    if not os.path.exists(os.path.join(src, "c47menu.asi")):
        import worktree_setup; src = os.path.join(worktree_setup.main_checkout(), "mod", "assets", "plugins")
    shutil.rmtree(PLUG, ignore_errors=True); os.makedirs(PLUG)
    scripts = os.path.join(headless.GAME, "scripts")
    names = ("c47menu", "c47turn", "c47hud", "c47gfx")
    for n in names:
        shutil.copy2(os.path.join(src, n + ".asi"), PLUG)
        if os.path.exists(os.path.join(scripts, n + ".ini")): shutil.copy2(os.path.join(scripts, n + ".ini"), PLUG)
    return [os.path.join(PLUG, n + ".asi") for n in names]

def victim(g):
    """A static ZSTDOBJ in the live scene tree without an extension block of its own (deepest-first walk)."""
    p = g.p; d = p.modules()["hitmandlc.dlc"]; vt = d + (VT_ZSTDOBJ - 0x0fcc0000)
    si = g.sysinterface(); root = p.u32(p.u32(si + 0x59) + 0x10a)
    stack = [root]; seen = set()
    while stack:
        o = stack.pop()
        if o in seen: continue
        seen.add(o)
        try:
            if p.u32(o) == vt and p.u32(o + 0x50) == 0 and p.u32(o + 0x44) != root:
                nm = p.read(p.u32(o + 0x34), 40).split(b"\0")[0].decode("latin-1", "replace")
                return o, nm
            c = p.u32(o + 0x74)
            if c and p.u32(c + 0x44) == o:
                while c: stack.append(c); c = p.u32(c + 0x4c)
        except OSError: pass
    return 0, ""

def main():
    asi = plugins()
    print("plugins:", [os.path.basename(a) for a in asi], "inis from", os.path.join(headless.GAME, "scripts"))
    g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=asi)
    res = {}
    try:
        g.capture_log()
        log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
        g.menu_start_level("C2_2"); g.menu_click(503, 413); g.advance(10); log()
        hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        gg = lambda: g.plugin_call(asi[0], "c47menu_geom_guard")
        r = geom_ext_check.check(g)
        print("in C2_2: scene geoms %d, with an extension %d, with a controller %d, problems %d; guard installed %d"
              % (r["geoms"], r["with_ext"], r["with_ctrl"], len(r["problems"]), gg() & 1))
        for pr in r["problems"][:5]: print("   ", pr)
        res["guard installed"] = gg() & 1 == 1
        res["live scene consistent (no stale links before the plant)"] = r["geoms"] > 1000 and not r["problems"]
        for _ in range(10): place(g, SPOT, 0.0); g.advance(0.2)
        g.p.write(g.hero() + 0x3024, struct.pack("<i", HP))
        print("47 at", [round(v) for v in g.hero_pos()], "health", hp())
        dog = 0; died = None; t = 0.0
        while t < 60.0 and g.alive():
            g.advance(0.5); t += 0.5
            for l in log():
                if "Doberman" in l and "Unresolvable" not in l: dog += 1; print("  %5.1f %s" % (t, l[:110]))
            if hp() <= 0: died = t; break
        print("died after %s s (dog lines %d)" % (died, dog))
        res["a Doberman killed 47"] = died is not None and dog > 0
        ended = None; alive = False; laptop = False; drops0 = drops1 = 0
        if died is not None and g.alive():
            o, nm = victim(g)
            fake = g.remote.alloc(struct.pack("<8I", 0, 0, 0, STALE, 0, 0, 0, 0))
            drops0 = gg() >> 8 & 0xff
            if o: g.p.write(o + 0x50, struct.pack("<I", fake))
            print("planted the record's stale link on ZSTDOBJ %#x %r: +0x50 -> %#x ([+0xc] = %#x)" % (o, nm, fake, STALE))
            res["a victim geom found"] = o != 0
            t = 0.0; lost = False
            try:
                while t < 30.0 and g.alive():
                    g.advance(0.5); t += 0.5
                    if t in (1.0, 2.0, 3.0): g.press("enter")        # cut the camera, then Accept the held end
                    for l in log():
                        if any(k in l for k in ("Terminatelevel", "Pop Scene", "Push Scene")): print("  +%4.1f %s" % (t, l[:110]))
                        if "Terminatelevel" in l and ended is None: ended = t
                        if "C2_2_Laptop" in l: laptop = True
                    if ended is not None and t >= ended + 8: break
            except Exception as e:                                   # the game died mid-step (the owner's crash)
                print("  +%4.1f game lost during the teardown: %s: %s" % (t, type(e).__name__, e)); lost = True
            if lost:                                                 # let it finish dying so close() can say where (CRASHLOG)
                import time; t1 = time.time() + 10
                while g.alive() and time.time() < t1: time.sleep(0.2)
            alive = not lost and g.alive()
            if alive:
                try: drops1 = gg() >> 8 & 0xff
                except Exception as e: print("guard counter unreadable (game dying?):", e); alive = False
            print("Terminatelevel at %s s after the death; game alive %s; laptop pushed %s; guard drops %d -> %d"
                  % (ended, alive, laptop, drops0, drops1))
        res["the mission ended (Terminatelevel)"] = ended is not None
        res["the game survived the teardown, laptop up"] = alive and laptop
        res["the guard dropped exactly the planted link"] = alive and drops1 - drops0 == 1
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
    ok = all(res.values())
    for k, v in res.items(): print("%-4s %s" % ("ok" if v else "FAIL", k))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
