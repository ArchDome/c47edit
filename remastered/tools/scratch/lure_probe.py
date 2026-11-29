"""Scratch: which sound events reach guards, from how far? C1_2 copy, 47 placed DIST cm from the door guard, Guard.sdl's
main Msg_Sound handler prints every event (RRSND <type> <distance bucket> <owner is 47>). 47 (first person, gun out)
walks a bit, looks down and fires a silenced shot into the street, then a loud shot.
python scratch/lure_probe.py [DIST=600] [--visible]"""
import os, re, subprocess, sys, zipfile
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_small_talk
from headless import u32, wintypes, ctypes

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
POST = "RedDragonMember#door0"
DIST = float(next((a for a in sys.argv[1:] if not a.startswith("-")), 600))

PROBE = """				// probe
				int rrb; rrb = 0;
				if (ev.fDistance > 2.0) { rrb = 2; }
				if (ev.fDistance > 4.0) { rrb = 4; }
				if (ev.fDistance > 6.0) { rrb = 6; }
				if (ev.fDistance > 8.0) { rrb = 8; }
				if (ev.fDistance > 12.0) { rrb = 12; }
				if (ev.fDistance > 20.0) { rrb = 20; }
				int rrh; rrh = 0;
				if (ev.rOwner == iRefHitman) { rrh = 1; }
				System.print("RRSND " # ev.iSoundType # " " # rrb # " " # rrh);
"""

def add_probe(path):
    z = zipfile.ZipFile(path)
    m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
    t = z.read(m).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"
    h = list(rr_small_talk.MAIN_HANDLER.finditer(t))[-1].start()
    k = t.index("bool musthandle = false;", h); k = t.index("\n", k) + 1
    t = t[:k] + PROBE.replace("\n", nl) + t[k:]
    testcopy.make(path, path, drop=("",), scripts={m: t.encode("latin-1")})

def main():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", str(DIST), "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
        add_probe(p)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    path, rel = headless.cached_level("C1_HongKong", build, key=("lure_probe", POST, DIST, PROBE),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.abspath(__file__)])
    try:
        cmds = ["god 1", "giveall"] + ([] if "--visible" in sys.argv else ["invisible 1"])
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=cmds, plugins=[ASI])
        try:
            g.capture_log(); g.advance(2)
            print("scripts compiled:", g.scripts)
            r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
            def phase(tag):
                lines = [l for l in g.take_log() if "RRSND" in l]
                cnt = Counter(l[l.index("RRSND"):].strip() for l in lines)
                print("%-22s %s" % (tag, ", ".join("%s x%d" % kv for kv in sorted(cnt.items())) or "-"))
            phase("start")
            g.press("4"); g.advance(1.5)                 # quick key: silenced pistol
            g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.0)
            phase("drew pistol")
            g.hold("forward", 1.5); g.advance(0.5); phase("walked 1.5 s")
            g.turn(0, 270); g.step(10)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
            phase("silenced shot")
            g.press("6"); g.advance(1.5); g.take_log()   # quick key: SMG (loud)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
            phase("loud shot")
            g.shot(os.path.join(TOOLS, "test-results", "lure_probe.png"))
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
