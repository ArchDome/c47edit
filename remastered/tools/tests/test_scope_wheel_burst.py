"""Automated headless test: a long fast wheel scroll is ONE scope input (playtest 004: "a long fast wheel scroll gives
jittery zoom sounds / camera"; c47menu camera.rs scope_wheel, session movement).

Set-up of test_scope_zoom (C1_2, c47menu, the game's Binoculars key (scan 6) / the R93's scope).
  binoculars: 8 notches up, one every frame (a fast flick): the zoom must keep going in afterwards (before: every
    notch toggled start / stop - 8 notches = stopped again, with 8 zoom sounds). Then 4 messages of delta -30 (a
    fine-step wheel = one notch down, before: 4 toggles): the zoom stops (one notch = stop while zooming).
  sniper scope: 6 notches up in 6 frames -> exactly one level closer (before: queued up to 4 levels).
Pass = binocular zoom still falling 0.5 s after the flick, then holding after the fine-step notch; sniper level 1.
--stock: without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "re"))
import headless
import test_scope_zoom as Z
RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Menu", "ScopeWheel", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def post(g, delta, n, frames=1):
    for _ in range(n):
        headless.u32.PostMessageW(g.hwnd, 0x020A, (delta & 0xffff) << 16, 0); g.step(frames)

def binoculars(g, zoom, wheel, walk):
    up = Z.binoculars_up(g)
    z0 = zoom()[0]
    post(g, 120, 8); z1 = zoom()[0]; g.advance(0.5); z2 = zoom()[0]
    post(g, -30, 4); g.step(2); z3 = zoom()[0]; g.advance(0.5); z4 = zoom()[0]
    print("binoculars: zoom %.3f; 8 fast notches up -> %.3f, 0.5 s later %.3f; 4 x delta -30 -> %.3f, 0.5 s later %.3f"
          % (z0, z1, z2, z3, z4))
    return up and z0 == z0 and z1 < z0 and z2 < z1 - 0.05 and abs(z4 - z3) < 0.002

def sniper(g, zoom, wheel, walk):
    given = Z.give(g, "RifleR93Tactical"); g.advance(1.0)
    g.press("six"); g.advance(1.5)
    g.press("x"); g.advance(1.0)
    headless.u32.PostMessageW(g.hwnd, 0x0201, 1, 0); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, 0)
    g.advance(1.5)
    l0 = zoom()[1]
    post(g, 120, 6); g.advance(1.0); l1 = zoom()[1]
    print("sniper: R93 given %s; level %d; 6 fast notches up -> level %d" % (given, l0, l1))
    return l0 == 0 and l1 == 1

def main():
    stock = "--stock" in sys.argv
    a = Z.run(["god 1", "invisible 1", "giveall"], stock, binoculars)
    b = Z.run(["god 1", "invisible 1"], stock, sniper)
    ok = a and b
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
