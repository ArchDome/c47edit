"""Live smoke test for feature derringer_sounds: C1_4 (a Derringer level) and C3_1, built with the new sound objects and
cloned Derringer states, start headless; 47 gets every weapon (giveall) and fires 3 times; the game keeps running
(the engine parsed the new Pack.WAV / SPK). Sound itself can't be heard headless (see test_extra_sounds.py).
Each level booted must really carry the feature (audit 2026-12-21: the boot alone passed with derringer_sounds off):
the Derringer's PosBox_MuzzleExit plays RR_DR_Shot (test_extra_sounds.state_sound) - read from the zip before the boot.
`--stock` (or tests/mutate.py's const STOCK): the clean install's levels, booted from a private copy (expected FAIL).
python tests/test_derringer_live.py   exit 0 = pass
"""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import c47spk as S
import rr_sd_sounds as R
from test_extra_sounds import state_sound, names_of, FRESH
RUN_ALONE = False
MUTATE = [("const", "STOCK", True)]
STOCK = "--stock" in sys.argv
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def muzzle_sound(zpath):
    """The sound name the Derringer's muzzle state plays in this level zip (None: no Derringer / no sound)."""
    lv = S.Level(zpath)
    r = state_sound(lv, "GunDerringer", "PosBox_MuzzleExit")
    if not r: return None
    _, types, sndr = R.audio(lv)
    return {i: n for i, n, m in R.parse(types["SNDC"], 5)}.get(r[1])

def main():
    ok = True
    for lvl in ("C1_HongKong/C1_4.zip", "C3_BudapestHotel/C3_1.zip"):
        priv = None
        if STOCK:
            chapter, name = lvl.split("/")
            priv, rel = headless.private_level(chapter)
            shutil.copy2(glob.glob(os.path.join(FRESH, chapter, name))[0], priv)
            boot, zpath = rel.replace("\\", "/"), priv
        else:
            boot, zpath = lvl, os.path.join(headless.GAME, *lvl.split("/"))
        try:
            snd = muzzle_sound(zpath)
            g = headless.Game(boot, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
            try:
                g.advance(2.0)
                for _ in range(3):
                    headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
                    headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(0.7)
                g.advance(1.0); alive = g.hero() != 0
            finally:
                g.close()
        finally:
            if priv and os.path.exists(priv): os.remove(priv)
        has = snd == "RR_DR_Shot"
        print("  %s: Derringer muzzle sound %r (want RR_DR_Shot) %s; running after 3 shots: %s"
              % (lvl, snd, "ok" if has else "FAIL", alive))
        ok = ok and alive and has
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
if __name__ == "__main__":
    main()
