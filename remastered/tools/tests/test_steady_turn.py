"""In game (lockstep, C1_4): the c47turn plugin stops 47 swaying while he turns on the spot, and he still walks.
Loads mod/assets/plugins/c47turn.asi like the ASI loader does, checks the HitmanDlc patch site now jumps to the
plugin's stub, then: turn key held 48 frames -> max drift of 47's position (stock game: ~8 cm loop), forward held
30 frames -> distance walked.  --stock runs without the plugin for comparison (expected FAIL).  exit 0 = pass"""
import math, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(C47, "mod", "assets", "plugins", "c47turn.asi")
SITE = 0xfde358f - 0xfcc0000
# tests/mutate.py: the sway fix (c47turn lib.rs, site 0xfde358f) has no ini key (SteadyHead only adds the standing pose);
# no plugin_call here, so no_plugin is the feature-off
MUTATE = [("no_plugin", "c47turn")]

def main():
    stock = "--stock" in sys.argv
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=120,
                          plugins=[] if stock else [ASI])
        try:
            g.advance(2)
            patched = g.p.read(g.p.modules()["hitmandlc.dlc"] + SITE, 1) == b"\xe9"
            p0 = g.hero_pos(); pts = []
            g.key_down("turnleft")
            for _ in range(48): g.step(1); pts.append(g.hero_pos())
            g.key_up("turnleft"); g.step(10)
            drift = max(math.dist((p[0], p[2]), (p0[0], p0[2])) for p in pts)
            s0 = g.hero_pos(); g.key_down("forward"); g.step(30); g.key_up("forward"); g.step(10); s1 = g.hero_pos()
            walk = math.dist((s0[0], s0[2]), (s1[0], s1[2]))
        finally:
            g.close()
    finally:
        try: os.remove(path)
        except OSError: pass
    # < 1 cm: with SteadyHead (standing pose while turning) ~0.6 cm, without it ~0.01 cm; stock ~8 cm
    ok = patched and drift < 1.0 and walk > 100          # judged in every mode (was `stock or ...`: --stock passed by construction)
    print("%s: patched %s, turn-in-place drift %.2f cm, walked %.1f cm in 30 frames; %s" % (
        "stock" if stock else "c47turn", patched, drift, walk, "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
