"""Static (no game, ~2 s): the skip-unchanged shortcut of run_all / ship (tests/testdeps.py) and ship.py's resume
state. Checks that a change to a plugin's source, its .asi, a level's built files or a test's imports changes the
fingerprint of exactly the tests that use it, that menu tests depend on every level, and that a stale or failed
pass is never trusted.
python tests/test_testdeps.py        (--stock: nothing to compare, PASS)
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import testdeps as T

def main():
    bad = []
    def check(ok, what):
        print(("ok    " if ok else "FAIL  ") + what)
        if not ok: bad.append(what)
    # scratch on J: (tools/test-results), never C:
    tmp = os.path.join(TOOLS, "test-results", "tmp_testdeps"); shutil.rmtree(tmp, ignore_errors=True)
    rel = os.path.join(tmp, "release"); os.makedirs(os.path.join(rel, "C1_HongKong")); os.makedirs(os.path.join(rel, "C4_ColombianRainForest"))
    os.makedirs(os.path.join(rel, "scripts"))
    def put(p, s):
        with open(os.path.join(rel, p), "w") as f: f.write(s)
    put("C1_HongKong/C1_2.zip", "a"); put("C4_ColombianRainForest/C4_3.zip", "b"); put("Intro.zip", "c")
    put("scripts/c47menu.asi", "built"); put("BUILD_LOG.txt", "log 1")
    T.RELEASE = rel; T.HASH_CACHE = os.path.join(tmp, "hash_cache.json")
    try:
        d = T.deps("tests/test_free_look.py")
        check(any(p.endswith("headless.py") for p in d["py"]), "free_look imports headless (transitively)")
        check("c47menu" in d["plugins"] and d["levels"] == ["C1_2"], "free_look: c47menu, level C1_2 (%s, %s)" % (d["plugins"], d["levels"]))
        check(T.deps("tests/test_menu_keys.py")["levels"] is None, "a menu test depends on every level")
        check(T.deps("tests/test_remote_agent.py")["always"] is not None, "test_remote_agent always runs")
        check(T.deps("re/smoke.py")["levels"] is None and len(T.deps("re/smoke.py")["plugins"]) == len(T.PLUGINS),
              "smoke: every level and plugin")

        real_file = T.Hasher.file
        def fps(override=None):
            T.Hasher.file = (lambda self, p: override(p) or real_file(self, p)) if override else real_file
            T._direct_cache.clear()
            F = T.Fingerprints()
            out = {t: F.of(t)[0] for t in ("tests/test_free_look.py", "tests/test_fence.py", "tests/test_body_blame.py")}
            T.Hasher.file = real_file
            return out
        base = fps()
        check(base == fps(), "fingerprints are stable")
        menu = fps(lambda p: "x" if os.sep + "c47menu" + os.sep in p and os.sep + "plugins" + os.sep in p else None)
        check(menu["tests/test_free_look.py"] != base["tests/test_free_look.py"], "c47menu source change -> free_look re-runs")
        check(menu["tests/test_body_blame.py"] == base["tests/test_body_blame.py"], "c47menu source change -> body_blame (no plugin) skips")
        asi = fps(lambda p: "x" if p.endswith("c47menu.asi") and os.sep + "assets" + os.sep in p else None)
        check(asi["tests/test_free_look.py"] != base["tests/test_free_look.py"], "rebuilt c47menu.asi -> free_look re-runs")
        lv = fps(lambda p: "x" if p.endswith("C4_3.zip") else None)
        check(lv["tests/test_fence.py"] != base["tests/test_fence.py"], "C4_3 built files change -> fence (C4_3) re-runs")
        check(lv["tests/test_free_look.py"] == base["tests/test_free_look.py"], "C4_3 change -> free_look (C1_2) skips")
        sh = fps(lambda p: "x" if p.endswith("Intro.zip") else None)
        check(all(sh[k] != base[k] for k in base), "a shared built file change -> every test re-runs")
        log = fps(lambda p: "x" if p.endswith("BUILD_LOG.txt") or p.endswith(os.path.join("scripts", "c47menu.asi")) and "release" in p else None)
        check(log == base, "BUILD_LOG.txt / release scripts/*.asi are not inputs (the plugin hash stands for the .asi)")
        hl = fps(lambda p: "x" if p.endswith("headless.py") else None)
        check(all(hl[k] != base[k] for k in base), "headless.py change -> every game test re-runs")

        fp = base["tests/test_free_look.py"]
        now = {"tests/test_free_look.py": {"fp": fp, "t": time.time()}}
        old = {"tests/test_free_look.py": {"fp": fp, "t": time.time() - (T.MAX_AGE_DAYS + 1) * 86400}}
        check(T.unchanged_since_pass(now, "tests/test_free_look.py", fp), "a recent pass with the same inputs skips")
        check(not T.unchanged_since_pass(old, "tests/test_free_look.py", fp), "a pass older than C47_SKIP_MAX_DAYS runs again")
        check(not T.unchanged_since_pass(now, "tests/test_free_look.py", "other"), "changed inputs run again")
        check(not T.unchanged_since_pass({}, "tests/test_free_look.py", fp), "no recorded pass runs")
        check(not T.unchanged_since_pass(now, "tests/test_free_look.py", None), "always-run (no fingerprint) runs")

        import ship
        ship.STATE = os.path.join(tmp, "ship_state.json")
        ship.save_state("tree1", ["plugins", "build"])
        check(ship.load_state("tree1") == ["plugins", "build"] and ship.load_state("tree2") == [],
              "ship resume state: same tree resumes, another tree starts over")
        th = ship.tree_hash()
        check(bool(th) and th == ship.tree_hash(), "ship tree hash is stable (%s)" % th)
    finally:
        T.Hasher.file = real_file if "real_file" in dir() else T.Hasher.file
        shutil.rmtree(tmp, ignore_errors=True)
    print("FAIL: " + "; ".join(bad) if bad else "PASS")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
