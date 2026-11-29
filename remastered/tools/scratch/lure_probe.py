"""Scratch: which sound events reach guards, from how far? C1_2 copy, 47 placed DIST cm from the door guard, Guard.sdl's
main Msg_Sound handler prints every event (RRSND <type> <distance bucket> <owner is 47>). 47 (first person, gun out)
walks a bit, looks down and fires a silenced shot into the street, then a loud shot.
python scratch/lure_probe.py [DIST=600] [--visible]"""
import os, re, subprocess, sys, zipfile
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_small_talk
sys.path.insert(0, os.path.join(TOOLS, 'tests'))
from test_quick_items import settle
from headless import u32, wintypes, ctypes

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
POST = "RedDragonMember#door0"
DIST = float(next((a for a in sys.argv[1:] if not a.startswith("-")), 600))

PROBE = """				// probe
				if (ev.iSoundType == 1) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t1 d0-2"); } } }
				if (ev.iSoundType == 1) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t1 d2-4"); } } }
				if (ev.iSoundType == 1) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t1 d4-6"); } } }
				if (ev.iSoundType == 1) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t1 d6-8"); } } }
				if (ev.iSoundType == 1) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t1 d8-12"); } } }
				if (ev.iSoundType == 1) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t1 d12-20"); } } }
				if (ev.iSoundType == 1) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t1 d20-999"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t2 d0-2"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t2 d2-4"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t2 d4-6"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t2 d6-8"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t2 d8-12"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t2 d12-20"); } } }
				if (ev.iSoundType == 2) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t2 d20-999"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t3 d0-2"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t3 d2-4"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t3 d4-6"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t3 d6-8"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t3 d8-12"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t3 d12-20"); } } }
				if (ev.iSoundType == 3) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t3 d20-999"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t4 d0-2"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t4 d2-4"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t4 d4-6"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t4 d6-8"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t4 d8-12"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t4 d12-20"); } } }
				if (ev.iSoundType == 4) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t4 d20-999"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t5 d0-2"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t5 d2-4"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t5 d4-6"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t5 d6-8"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t5 d8-12"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t5 d12-20"); } } }
				if (ev.iSoundType == 5) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t5 d20-999"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t6 d0-2"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t6 d2-4"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t6 d4-6"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t6 d6-8"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t6 d8-12"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t6 d12-20"); } } }
				if (ev.iSoundType == 6) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t6 d20-999"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t7 d0-2"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t7 d2-4"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t7 d4-6"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t7 d6-8"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t7 d8-12"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t7 d12-20"); } } }
				if (ev.iSoundType == 7) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t7 d20-999"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t8 d0-2"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t8 d2-4"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t8 d4-6"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t8 d6-8"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t8 d8-12"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t8 d12-20"); } } }
				if (ev.iSoundType == 8) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t8 d20-999"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 0.0) { if (ev.fDistance < 2.0) { System.print("RRSND t9 d0-2"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 2.0) { if (ev.fDistance < 4.0) { System.print("RRSND t9 d2-4"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 4.0) { if (ev.fDistance < 6.0) { System.print("RRSND t9 d4-6"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 6.0) { if (ev.fDistance < 8.0) { System.print("RRSND t9 d6-8"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 8.0) { if (ev.fDistance < 12.0) { System.print("RRSND t9 d8-12"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 12.0) { if (ev.fDistance < 20.0) { System.print("RRSND t9 d12-20"); } } }
				if (ev.iSoundType == 9) { if (ev.fDistance >= 20.0) { if (ev.fDistance < 999.0) { System.print("RRSND t9 d20-999"); } } }
"""

def add_probe(path):
    from lure_probe_patch import add_all
    z = zipfile.ZipFile(path); scripts = {}
    for m in z.namelist():
        bn = os.path.basename(m).lower()
        if bn in ("guard.sdl", "man.sdl"):
            scripts[m] = add_all(z.read(m).decode("latin-1"), bn[0].upper()).encode("latin-1")
    z.close()
    testcopy.make(path, path, drop=("",), scripts=scripts)

def main():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", str(DIST), "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
        add_probe(p)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    path, rel = headless.cached_level("C1_HongKong", build, key=("lure_probe2", POST, DIST, open(os.path.join(HERE, "lure_probe_patch.py")).read()),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.abspath(__file__)])
    try:
        cmds = ["god 1", "giveall"] + ([] if "--visible" in sys.argv else ["invisible 1"])
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=cmds, plugins=[ASI], sound=True)
        try:
            g.capture_log(); g.advance(2)
            print("scripts compiled:", g.scripts)
            r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            def phase(tag):
                allx = g.take_log(); lines = [l for l in allx if "RRSND" in l]
                if "--all" in sys.argv:
                    for l in allx[-15:]: print("     |", l.strip()[:110])
                cnt = Counter(l[l.index("RRSND") + 6:].strip() for l in lines)
                print("%-22s %s" % (tag, ", ".join("%s x%d" % kv for kv in sorted(cnt.items())) or "-"))
            phase("start")
            g.press("4"); settle(g, 2.0)                 # quick key: silenced pistol
            g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.0)
            phase("drew pistol")
            g.hold("forward", 1.5); g.advance(0.5); phase("walked 1.5 s")
            g.turn(0, 270); g.step(10)
            act(); u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(30); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
            phase("silenced shot")
            g.press("6"); settle(g, 2.0); g.take_log()   # quick key: SMG (loud)
            act(); u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(10); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
            phase("loud shot")
            g.shot(os.path.join(TOOLS, "test-results", "lure_probe.png"))
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
