"""Automated headless test: the loading curtain (c47menu loadscreen.rs; feature [Menu] LoadScreen=1, default off).

C1_4 straight from its zip, c47menu with LoadScreen=1 and a generated 0.5 s test tone as the track. The API the saves session
calls (here through the test exports c47menu_ls_show / c47menu_ls_hide / c47menu_ls):
1. before: the level is on screen (mean brightness well above black).
2. ls_show: active; the screen is black apart from the spinning pistol bottom right (bright pixels there) and the "Loading" text;
   the level is NOT visible (no flash of it: everything outside the two spots is black).
3. the pistol turns: two shots 0.5 s apart differ in the bottom-right corner.
4. ls_hide: not active, the level is back (mean brightness as before).
The track start and the OpenAL mute are informational (they depend on a sound device / the DSOAL layer): printed from c47menu_ls.
`--stock` = LoadScreen=0 (the exports do nothing: expected FAIL).   exit 0 = pass
"""
import os, time, sys, shutil, struct, math, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]   # lib.rs:722 ls_init
ASI_SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "loadscreen_plugin")
ASI = os.path.join(PLUG, "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results")

def tone(path):
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(11025)
    w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i / 11025 * 2 * math.pi * 220))) for i in range(5500))); w.close()

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI_SRC, ASI)
    tone(os.path.join(PLUG, "track.wav"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nLoadScreen=%d\nLoadScreenTrack=%s\n" % (0 if stock else 1, os.path.join(PLUG, "track.wav")))
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
    call = lambda n: g.plugin_call(ASI, n)
    res = {}
    try:
        g.advance(2.0)
        shot = lambda name: np.asarray(g.shot(os.path.join(OUT, name)).convert("L"), dtype=int)
        a = shot("loadscreen_0.png"); mean0 = a.mean()
        res["1 level visible before"] = mean0 > 25
        call("c47menu_ls_show"); g.advance(0.5)
        st = call("c47menu_ls")
        b = shot("loadscreen_1.png"); h, w = b.shape
        corner = (slice(int(h * 0.70), h), slice(int(w * 0.70), w))
        text = (slice(int(h * 0.10), int(h * 0.35)), slice(int(w * 0.30), int(w * 0.70)))
        rest = b.copy(); rest[corner] = 0; rest[text] = 0
        print("active %d, curtain frames %d, muted %d, track %d; mean outside the spots %.2f, bright pixels in the corner %d" % (
            st & 1, st >> 8 & 0x3fff, st >> 22 & 1, st >> 23 & 1, rest.mean(), int((b[corner] > 120).sum())))
        res["2 active, black outside the spinner + text"] = (st & 1) == 1 and rest.mean() < 3 and int((b[corner] > 120).sum()) > 100
        g.advance(0.5); time.sleep(0.5); g.step(2)        # the spinner runs on the wall clock (GetTickCount): lockstep alone can finish 0.5 s in < 1 turntable frame
        c = shot("loadscreen_2.png")
        cc = c[int(c.shape[0] * 0.70):, int(c.shape[1] * 0.70):]; bb = b[corner]; mh, mw = min(bb.shape[0], cc.shape[0]), min(bb.shape[1], cc.shape[1])
        moved = int((np.abs(bb[:mh, :mw] - cc[:mh, :mw]) > 60).sum()); print("spinner pixels changed between the shots: %d (> 50)" % moved)
        res["3 the pistol turns"] = moved > 50
        call("c47menu_ls_hide"); g.advance(0.5)
        d = shot("loadscreen_3.png")
        res["4 level back after ls_hide"] = (call("c47menu_ls") & 1) == 0 and d.mean() > mean0 * 0.6
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
