"""Automated headless test: c47menu undoes the widescreen fix's draw-distance patch (playtest 022 F12 010-014: the building
at the end of C1_4's street missing until 47 turns; tasks/notes/re-draw-distance.md).

h1w.asi (mod/setup/scripts, third party) turns HitmanDlc 0xfce4ec2 `mov eax, [ebp+0x18a]` (high dword of the camera's Far
double) into `push <h47 Draw_Distance float bits>; nop` (+ the push at +0xb into a nop): the renderer's far = 8192 cm for
the shipped 6.0, whatever c47menu's DrawDistance makes the camera's Far. c47menu (first_person.rs h1w_undo) puts the 7 bytes
back on the game thread (once; it then stays as it is).
C1_4 with h1w + the shipped h47.ini (6.0) + c47menu (DrawDistance=250) at 1280x720; 47 at the F12 010 spot, first person
(F1), yaw 010:
  1. c47menu_h1w_undo = 1 and the site holds the original bytes;
  2. shot 'undone', then the test writes h1w's bytes back (the playtest 022 state) and shoots 'h1w': the street end
     differs (the apartment block drawn vs cut at 82 m).
Frame time (lockstep, best of 3 x 60 frames) with / without the undo; `--fps <level zip>` = only that, at the level start.
Screens: test-results/h1w_dd/{undone,h1w}.png.   exit 0 = pass
"""
import os, sys, math, struct, shutil, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc

MUTATE = [("no_plugin", "c47menu")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
# (not [Menu] DrawDistance=100: first_person.rs h1w_undo puts the bytes back whatever DrawDistance says. Not FirstPerson=0
#  either since a3-camkeys: fp_record and h1w_undo now run whatever FirstPerson says, so that mutant survived; a3-review 12-24)
RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "h1w_dd")
SETUP = os.path.join(C47, "mod", "setup", "scripts")
MENU = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
POS, YAW = (-190.1, -6.0, -175.3), -177.7
SITE_PREF, DLC_PREF = 0x0fce4ec2, 0x0fcc0000
ORIG = bytes.fromhex("8b858a010000")

def place(g, pos, yaw):
    h = g.hero(); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    bm = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c) + bytes(16))
    bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)

def frame_ms(g):
    best = 1e9
    for _ in range(3):
        t0 = time.time(); g.step(60); best = min(best, (time.time() - t0) / 60 * 1000)
    return best

def game(level, res="1280x720"):
    d = os.path.join(OUT, "plug"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    menu = os.path.join(d, "c47menu.asi"); shutil.copy2(MENU, menu)
    open(os.path.join(d, "c47menu.ini"), "w", newline="").write("[Menu]\r\nDrawDistance=250\r\n")
    h1w = os.path.join(d, "h1w.asi"); shutil.copy2(os.path.join(SETUP, "h1w.asi"), h1w)
    shutil.copy2(os.path.join(SETUP, "h47.ini"), os.path.join(d, "h47.ini"))
    return headless.Game(level, lock=True, timeout=300, res=res, cmds=["god 1", "invisible 1"], plugins=[menu, h1w]), menu

def site(g):
    return g.p.modules()["hitmandlc.dlc"] + (SITE_PREF - DLC_PREF)

def redo_h1w(g, saved):
    """Put h1w's bytes back (the reference without the undo): 6 bytes + the nop at +0xb."""
    a = site(g); g.p.write(a, saved[:6]); g.p.write(a + 11, saved[6:])

def fps_only(level):
    g, menu = game(level)
    try:
        tc.run(g, 3.0)
        for _ in range(20):                                   # the first gameplay camera set undoes it (intros: later)
            st = g.plugin_call(menu, "c47menu_h1w_undo")
            if st: break
            tc.run(g, 1.0)
        ms_undo = frame_ms(g)
        a = site(g)
        g.p.write(a, b"\x68\x00\x00\xc0\x40\x90"); g.p.write(a + 11, b"\x90")   # h1w's patch for the shipped 6.0
        ms_h1w = frame_ms(g)
    finally: g.close()
    print("%s: undo state %d; frame time with h1w's 82 m far %.2f ms, undone (camera Far x DrawDistance 250) %.2f ms" % (level, st, ms_h1w, ms_undo))

def main():
    os.makedirs(OUT, exist_ok=True)
    if "--fps" in sys.argv: fps_only(sys.argv[sys.argv.index("--fps") + 1]); return
    res = {}
    g, menu = game("C1_HongKong/C1_4.zip")
    try:
        tc.run(g, 3.0); place(g, POS, YAW); tc.run(g, 1.0)
        g.press("f1"); tc.run(g, 2.0); place(g, POS, YAW); tc.run(g, 1.5)
        st = g.plugin_call(menu, "c47menu_h1w_undo")
        a = site(g); now = g.p.read(a, 12)
        print("c47menu_h1w_undo %d; HitmanDlc site bytes %s (+0xb %02x)" % (st, now[:6].hex(), now[11]))
        res["h1w patch undone"] = st == 1 and now[:6] == ORIG and now[11] == 0x50
        p1 = os.path.join(OUT, "undone.png"); g.shot(p1); ms_undo = frame_ms(g)
        # the reference: h1w's bytes again (shipped 6.0 = float 0x40c00000), same spot, same frame state
        g.p.write(a, b"\x68\x00\x00\xc0\x40\x90"); g.p.write(a + 11, b"\x90"); tc.run(g, 1.0)
        p0 = os.path.join(OUT, "h1w.png"); g.shot(p0); ms_h1w = frame_ms(g)
        res["alive"] = g.alive()
    finally: g.close()
    new = np.asarray(Image.open(p1).convert("RGB"), dtype=float); old = np.asarray(Image.open(p0).convert("RGB"), dtype=float)
    h, w = new.shape[:2]
    box = (slice(int(h * 0.28), int(h * 0.48)), slice(int(w * 0.40), int(w * 0.60)))
    diff = float(np.abs(new[box] - old[box]).mean())
    print("street end: undone vs h1w's 82 m far differ by %.1f; frame time %.2f (h1w) -> %.2f ms (undone)" % (diff, ms_h1w, ms_undo))
    res["far block drawn"] = diff > 6.0
    for k, v in res.items(): print("%-18s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
