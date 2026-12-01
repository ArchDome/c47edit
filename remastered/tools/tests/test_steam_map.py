"""Test (static, no game): Steam build support. Every engine address the mod uses (plugins/, test_signatures, rr_*.py,
build_mod.py) has a matching place in the Steam DLLs (tools/re/steam_map.py --check: in a shift run, bytes around it
equal apart from relocated pointers / call displacements), and plugins/common/build_map.rs is what the generator
writes from the two clean installs today (regenerate: python tools/re/steam_map.py).
Needs the clean Steam copy next to GOG's (Hitman Codename 47 STEAM FRESH or env C47_STEAM); without it: SKIP = pass.
exit 0 = pass"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "re"))
import steam_map as M
if not (os.path.isdir(M.STEAM) and os.path.isdir(M.GOG)):
    print("SKIP: no Steam copy at", M.STEAM); sys.exit(0)
mods = M.load()
bad = M.check(mods)
tmp = os.path.join(tempfile.gettempdir() if not os.path.isdir(r"J:\GameDev") else os.path.dirname(M.REPO), "build_map.check.rs")
M.write(mods, tmp)
fresh = open(tmp, encoding="utf-8").read(); os.remove(tmp)
cur = open(M.OUT, encoding="utf-8").read() if os.path.exists(M.OUT) else ""
stale = fresh != cur
print("build_map.rs", "STALE (run python tools/re/steam_map.py)" if stale else "up to date")
print("PASS" if not bad and not stale else "FAIL")
sys.exit(1 if bad or stale else 0)
