"""Automated headless test: the plugins load through the REAL Ultimate ASI Loader, like a player's install.

The loader is the widescreen fix's dsound.dll, pulled in by the game's Sound.dll - headless runs normally leave Sound.dll
out (so every other plugin test injects the .asi files itself). Here: sound on, nothing injected. Pass = the loader
brought in c47hud, c47menu, c47turn (and h1w) from scripts\\, V switches the camera to first person (camera within
40 cm of 47 horizontally), and quick key 2 + a click puts a pistol in 47's hand (held Item object hero +0x4c -> +0x70 mesh name;
read from memory only - plugin exports are not called, a remote call between key presses disturbs lockstep input).
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

headless.Game.KEYS.setdefault("two", (0x32, 0x03))

RUN_ALONE = True      # Sound.dll: 3+ instances with sound crash
SKIP = ""             # an install script the loader maps but never starts (headless.SKIP_SCRIPTS; nothing renamed)
# tests/mutate.py (audit batch 9): c47menu mapped but dead -> V and quick key 2 must fail. The loader itself has no switch
MUTATE = [("const", "SKIP", "c47menu.asi")]

def main():
    ok = False
    if SKIP: headless.SKIP_SCRIPTS.add(SKIP)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], sound=True)
    try:
        g.advance(2)
        mods = {k.lower() for k in g.p.modules()}
        want = ["c47hud.asi", "c47menu.asi", "c47turn.asi", "h1w.asi"]
        loaded = {w: w in mods for w in want}
        print("loaded by the ASI loader:", ", ".join("%s %s" % (w, "yes" if v else "NO") for w, v in loaded.items()),
              "| dsound.dll", "yes" if "dsound.dll" in mods else "NO")
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        def gap():
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            return float(np.linalg.norm((c - h)[[0, 2]]))
        stock = gap()
        g.press("f1"); g.advance(2.0)
        first = gap()
        g.press("f1"); g.advance(1.5)                      # back to the third-person view
        hero = g.hero()
        g.press("two")                                     # quick key 2 = pistols: the item menu opens on one
        end = time.time() + 2.0
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.0)
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)      # the click takes it
        headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        end = time.time() + 1.0
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(2.5)
        it = g.p.u32(hero + 0x4c)
        held = g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
        print("camera to 47: classic %.0f cm, after V V %.0f cm; quick key 2 + click -> %s" % (stock, first, held))
        ok = all(loaded.values()) and stock > 100 and first < 40 and ("Beretta" in held or "Hardballer" in held)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
