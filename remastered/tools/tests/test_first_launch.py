"""Automated headless test: the FIRST launch of a fresh install copy survives start-up (playtests 016, 016b, 017 all
crashed on their first launch, with no crash file; a second or third launch worked).

Cause (Windows event log 1000, 2026-12-06): c47gfx sysi (+0x7b5e / +0x7b8e) read HitmanDlc's g_pSysInterface import
slot before the loader had bound it, and c47menu write (+0x4b87a) faulted right after VirtualProtect. The plugins'
module() found a DLL in the PEB list as soon as it was MAPPED, before the loader bound its imports and restored page
protection - a race the cold first launch of new files (slow loads, virus scan) loses. Fix: module() returns a game DLL
only once the loader has called its DllMain (LDR entry Flags bit 19), and sysi checks the slot.

Each round: a fresh copy of the test install (new files, never loaded, like make_playtest's new folder: copied, not
linked), the shipped plugins copied in fresh too, then the first launch (C1_2, muted, off-screen) runs 15 s of game time.
`python tests/test_first_launch.py [rounds=2] [--stock]`   --stock = the plugins built from main (J:\\GameDev\\C47
mod/assets/plugins, before the fix). Pass = every first launch alive. The copies are deleted afterwards.
Needs ~0.5 GB free on J: per round while it runs.
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True                    # start-up timing: no other games
NAMES = ["c47gfx.asi", "c47menu.asi", "c47turn.asi", "c47hud.asi"]

def main():
    stock = "--stock" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rounds = int(args[0]) if args else 2
    src_plugins = os.path.join(r"J:\GameDev\C47" if stock else ROOT, "mod", "assets", "plugins")
    base = os.path.join(ROOT, "build", "first_launch")
    src = headless.GAME                                  # the test install (each round copies it, not the last copy)
    results = []
    for r in range(rounds):
        dest = os.path.join(base, "copy%d_%d" % (r, int(time.time())))
        t0 = time.time()
        shutil.copytree(src, dest)
        pdir = os.path.join(dest, "_plugins"); os.makedirs(pdir)
        plugins = []
        for n in NAMES:
            p = os.path.join(src_plugins, n)
            if os.path.exists(p): shutil.copy2(p, os.path.join(pdir, n)); plugins.append(os.path.join(pdir, n))
        print("round %d: fresh copy in %.0f s, plugins %s" % (r + 1, time.time() - t0, [os.path.basename(p) for p in plugins]))
        headless.GAME = dest
        alive = False; why = ""
        try:
            g = headless.Game("C1_HongKong/C1_2.zip", lock=True, plugins=plugins, timeout=150)
            try:
                g.advance(15); alive = g.alive()
            finally:
                g.close()
        except Exception as e:
            why = "%s: %s" % (type(e).__name__, str(e)[:120])
        print("round %d: first launch %s %s" % (r + 1, "ALIVE" if alive else "DIED", why))
        results.append(alive)
        for _ in range(10):
            try: shutil.rmtree(dest); break
            except OSError: time.sleep(1)
    ok = all(results) and len(results) == rounds
    print("first launches alive: %d / %d" % (sum(results), rounds))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
