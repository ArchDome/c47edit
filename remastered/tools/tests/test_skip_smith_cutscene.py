"""Automated headless test: Esc skips C1_4's free-the-CIA-agent cut sequence (switch skip_smith_cutscene,
tools/rr_skip_cutscene.py: the list's MustFinish 1 -> 0, so the engine's own DropCutSequence action - Esc - ends it).

Test copy of the built C1_4 (the patch applied here if the build has it off; `--stock` = MustFinish forced back to 1):
the CIA agent's WaitForHitman state starts PlayCutSequence after 5 s (test only - skips 47 walking in and the dialog),
prints when it starts and when CutSequence_End comes back. Esc is pressed 4 s in.
Fixed: CutSequence_End within 1.5 s of Esc (a full viewing is ~19 s), the agent goes on to Leaving as after a full
viewing (he runs off: moves > 2 m) and 47 walks again (> 0.5 m in 1 s, trying forward / back / left / right). Printed, not judged: how far 47 stands from where a full
viewing leaves him (the skip keeps his pose of that moment - the final frame isn't played; ~0.4 m at 4 s).
`--esc SECS` presses Esc at another moment.
Stock: Esc does nothing, the sequence runs its full ~19 s.
"""
import os, sys, shutil, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_skip_cutscene
import c47spk as S
import numpy as np

MEMBER = "Scripts/C1_HongKong/C1_4_CIAAgent.sdl"
CELL = np.array([1791.0, -602.0, 1993.0])
NATURAL_END_HERO = np.array([1803.5, -586.4, 1894.1])      # 47 after a full viewing (scratch/cutseq_probe.py)
OLD_WAIT = "\t\tTrackLinkObj.SetMovementControl( 0 );\n\t\t// WaitforEvent( CheckInsideEnter );\n\t\tSwitchState( DoNothing );"
NEW_WAIT = "\t\tSleep(5.0);\n\t\tSystem.print(\"RRCS start\");\n\t\tSwitchState( PlayCutSequence );"
OLD_END = "\t\tbFree = true;\n"
NEW_END = "\t\tbFree = true;\n\t\tSystem.print(\"RRCS end\");\n"
PLUGINS = [os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", n) for n in ("c47hud.asi", "c47turn.asi", "c47menu.asi")]
STOCK = "--stock" in sys.argv   # MustFinish forced back to 1 on the test copy (works on a build with the switch on)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
ESC_AT = float(sys.argv[sys.argv.index("--esc") + 1]) if "--esc" in sys.argv else 4.0

def build(p, stock):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    lv = S.Level(src)
    if stock:
        o = [o for o in lv.objects if o.name == rr_skip_cutscene.LIST_NAME and o.path == rr_skip_cutscene.LIST_PATH][0]
        o.dbl.entries[rr_skip_cutscene._flags(o)][2] = 1; lv.dirty.add(o)
    else:
        rr_skip_cutscene.apply(lv)
    lv.dirty.add(lv.objects[0]); tmp = p + ".lv.zip"; lv.save(tmp)
    z = zipfile.ZipFile(tmp); t = z.read(MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"
    for a, b in ((OLD_WAIT, NEW_WAIT), (OLD_END, NEW_END)):
        a, b = a.replace("\n", nl), b.replace("\n", nl)
        assert a in t, "CIA agent script not as expected"
        t = t.replace(a, b, 1)
    testcopy.make(tmp, p, drop=("",), scripts={MEMBER: t.encode("latin-1")}); os.remove(tmp)

def main():
    stock = STOCK
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("skip_smith_cutscene", stock, NEW_WAIT, NEW_END),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_skip_cutscene.py")])
    ok = False
    try:
        # with the shipped plugins (c47menu handles Esc on the laptop / its menus - must not swallow it here); c47menu last
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=PLUGINS)
        try:
            g.capture_log(); g.advance(0.5)
            agent = min(g.characters(), key=lambda c: np.linalg.norm(np.array(g.char_pos(c)) - CELL))
            t0 = t_esc = t_end = None
            while g.time() < 40.0 and t_end is None:
                g.advance(0.1)
                for l in g.take_log():
                    if "RRCS start" in l: t0 = g.time()
                    if "RRCS end" in l: t_end = g.time()
                if t0 is not None and t_esc is None and g.time() - t0 >= ESC_AT:
                    g.press("esc"); t_esc = g.time()
            a0 = np.array(g.char_pos(agent))
            g.advance(3.0)
            ran = float(np.linalg.norm((np.array(g.char_pos(agent)) - a0)[[0, 2]]))
            hero = np.array(g.hero_pos()); walked = 0.0
            for key in ("forward", "back", "left", "right"):   # free to move: 1 s each way until one gets him > 0.5 m
                p0 = np.array(g.hero_pos()); g.hold(key, 1.0); g.advance(0.3)      # (a wall or the agent may block one)
                walked = max(walked, float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])))
                if walked > 50: break
            off = float(np.linalg.norm((hero - NATURAL_END_HERO)[[0, 2]]))
            took = (t_end - t_esc) if (t_end and t_esc) else None
            print("%s: sequence started %s, Esc at +%.1f s, CutSequence_End %s s after Esc (whole sequence %s s); "
                  "agent ran %.0f cm in 3 s; 47 %.0f cm from the full-viewing end spot, walked %.0f cm"
                  % ("stock" if stock else "fixed", t0 is not None, ESC_AT, None if took is None else round(took, 2),
                     None if (t_end is None or t0 is None) else round(t_end - t0, 2), ran, off, walked))
            if stock:
                ok = t_end is not None and took is not None and took < 1.5
            else:
                ok = took is not None and took < 1.5 and ran > 200 and walked > 50
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
