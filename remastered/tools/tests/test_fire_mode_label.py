"""Automated headless test: the fire-mode label (feature c47menu firemode.rs; owner's FIXES "Fire mode (X): ... the
weapon name shows (semi-auto) / (auto)").

C1_2, giveall, the UZI in hand (quick key 3). The game's own X (ToggleWeaponMode) flips the item's mode field
item+0xfe (2 = auto, 1 = semi-auto; tasks/notes/re-weapons.md). Judged by the export c47menu_fm:
[0] label frames drawn, [2] mode, [3] the gun's Operation, [5] last label (1 "(auto)", 2 "(semi-auto)").
PASS: the UZI's Operation is 2 or 3; holding fire gives > 3 shots in 1.5 s with the "(auto)" label drawn; after X
the mode is 1, one shot per pull and "(semi-auto)" drawn; after X again auto and "(auto)" again; and the click
(export c47menu_fm_click) asked for on at least 2 of the X presses (whether PlaySoundA started it is only printed:
headless may have no audio device).
`--stock`: without the plugin (expected to FAIL: no label).   exit 0 = pass
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
for k, v in {"three": (0x33, 0x04), "x": (0x58, 0x2d)}.items(): headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        if stock: print("no c47menu: no label"); return
        from pe_util import Bin
        b = Bin(ASI); base = g.p.modules()["c47menu.asi"] - b.base
        fm = lambda: struct.unpack("<6i", g.p.read(base + b.exports["c47menu_fm"], 24))
        click = lambda down: headless.u32.PostMessageW(g.hwnd, 0x0201 if down else 0x0202, 1 if down else 0, (240 << 16) | 320)
        shots = lambda: g.plugin_call(ASI, "c47menu_shots") >> 16
        g.press("three")
        end = time.time() + 2.0
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.0); click(True); g.step(2); click(False); g.advance(2.0)       # draw the gun
        def burst():
            s0, f0 = shots(), fm()[0]
            click(True); g.advance(1.5); click(False); g.advance(1.0)
            return shots() - s0, fm()[0] - f0, fm()
        res = []
        for i in range(3):
            n, frames, f = burst()
            print("pass %d: mode %d, Operation %d, %d shots in 1.5 s, label %s drawn %d frames"
                  % (i, f[2], f[3], n, {1: "(auto)", 2: "(semi-auto)"}.get(f[5], "-"), frames))
            res.append((f[2], f[3], n, f[5], frames))
            g.press("x"); g.advance(1.0)
        a, s, a2 = res
        # the click (FireModeClick=1, the default): one asked for per X on the gun (3 X presses above)
        c = g.plugin_call(ASI, "c47menu_fm_click")
        tries, played = c & 0xffff, (c >> 16) & 0x7fff
        print("click: %d asked for, %d started by PlaySoundA%s" % (tries, played, " (owner's wav)" if c >> 31 else ""))
        ok = (a[1] in (2, 3) and a[0] == 2 and a[2] > 3 and a[3] == 1 and a[4] > 0
              and s[0] == 1 and s[2] == 1 and s[3] == 2 and s[4] > 0
              and a2[0] == 2 and a2[2] > 3 and a2[3] == 1 and a2[4] > 0
              and tries >= 2)
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
