"""Automated headless test: own_profile games use their private profile from the start, and never the shared Hitman.sav
(Q41; Q12 found every own_profile game had read and written the shared file; Antigravity's review of that fix).

1. Game(None, lock=True, own_profile=True): headless renames HitmanDlc.dlc's "Hitman.sav" to the private rrXXXX.sav at
   the module's LOAD_DLL debug event - mapped, none of its code run (patch_log says "load", not "poll") - and the
   name in the game's memory is the private one. The page is left at PAGE_EXECUTE_READWRITE (0x40): putting the old
   protection back from outside raced with the plugins' own start-up patches (Q41 a).
2. Boot, pick C1_2 in the level list + Enter (the game writes the profile there, probe 12-22): the private file's
   bytes change; the TEST install's Hitman.sav keeps its bytes and mtime through the whole game and close().
3. No game: _patches_done (the end of BOTH start-up paths, lockstep frame 1 and the non-lockstep level / scene-ready
   returns) raises on a patch whose module never mapped; _startup calls it on all three ways out.
4. No game: mutate_plugins (C47_MUTATE ini sabotage) copies a plugin that sits in ANOTHER checkout's
   mod/assets/plugins (or any build/ folder) to headless_runs before writing its ini - never in place (Q41 c:
   c47turn.ini was left in play-c13's plugin folder, 12-22).
`--stock`: C47_PATCH_POLL=1, the old 20 ms start-up poll (expected FAIL: "applied at LOAD_DLL")."""
import hashlib, inspect, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
if "--stock" in sys.argv: os.environ["C47_PATCH_POLL"] = "1"
import headless, mem
import gfx_common as GC

RUN_ALONE = True      # menu clicks (level list)

def state(p):
    return (os.path.getmtime(p), hashlib.md5(open(p, "rb").read()).hexdigest()) if os.path.exists(p) else None

def protect(g, addr):
    m = mem.MEMORY_BASIC_INFORMATION()
    mem.k32.VirtualQueryEx(g.p.h, addr, m, mem.ctypes.sizeof(m))
    return m.Protect

def static_checks(checks):
    # 3. both start-up paths raise on unapplied patches
    g = object.__new__(headless.Game)
    import threading
    g._patch_lock = threading.Lock(); g.patch_log = []
    g.patches = [("nosuch.dll", 0x1234, b"x")]
    class P:
        def modules(self): return {"kernel32.dll": 0x77000000}
    g.p = P()
    try: g._patches_done("frame 1"); raised = False
    except RuntimeError as e: raised = "nosuch.dll" in str(e)
    checks["unapplied patch raises"] = raised
    src = inspect.getsource(headless.Game._startup)
    n = src.count("self._patches_done(")
    print("  _startup ends through _patches_done %d times (lockstep frame 1, level loaded, scene ready)" % n)
    checks["both start-up paths check"] = n == 3
    # 4. mutate_plugins: another checkout's mod/assets/plugins is shared
    w = os.path.join(TOOLS, "test-results", "tmp_own_profile")
    shutil.rmtree(w, ignore_errors=True)
    other = os.path.join(w, "C47-wt", "play-x", "mod", "assets", "plugins"); os.makedirs(other)
    asi = os.path.join(other, "c47turn.asi"); open(asi, "wb").write(b"MZ")
    old = os.environ.get("C47_MUTATE")
    os.environ["C47_MUTATE"] = json.dumps([["ini", "c47turn", "Turn", "Enabled", "0"]])
    try: out = headless.mutate_plugins([asi])
    finally:
        if old is None: os.environ.pop("C47_MUTATE", None)
        else: os.environ["C47_MUTATE"] = old
    moved = os.path.normcase(os.path.dirname(os.path.abspath(out[0]))) != os.path.normcase(other)
    left = sorted(os.listdir(other))
    print("  mutate: plugin in another checkout's mod/assets/plugins -> %s; that folder now holds %s" % (out[0], left))
    checks["mutate copies another checkout's plugin"] = moved and left == ["c47turn.asi"]
    if moved: shutil.rmtree(os.path.dirname(out[0]), ignore_errors=True)
    shutil.rmtree(w, ignore_errors=True)

def main():
    checks = {}
    static_checks(checks)
    sav = os.path.join(headless.GAME, "Hitman.sav"); s0 = state(sav)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True)
    try:
        prv = os.path.join(headless.GAME, g.profile); p0 = state(prv)
        addr = g.p.modules()["hitmandlc.dlc"] + headless.profile_name_rva()
        name = g.p.read(addr, 10); prot = protect(g, addr)
        print("  patch_log %s; in memory %r (private %s); page protection %#x" % (g.patch_log, name, g.profile, prot))
        checks["applied at LOAD_DLL"] = ("hitmandlc.dlc", "load") in g.patch_log
        checks["game uses the private name"] = name == g.profile.encode()
        checks["page left 0x40"] = prot == 0x40
        GC.boot(g); g.menu_start_level("C1_2")
        p1 = state(prv)
        print("  private profile %s -> %s" % (p0 and p0[1][:8], p1 and p1[1][:8]))
        checks["private profile written"] = p0 is not None and p1 is not None and p1[1] != p0[1]
    finally:
        g.close()
    s1 = state(sav)
    print("  shared Hitman.sav before %s after %s" % (s0, s1))
    checks["shared Hitman.sav untouched"] = s0 is not None and s0 == s1
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
