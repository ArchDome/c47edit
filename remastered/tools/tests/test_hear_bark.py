"""Automated headless test: a guard who goes to look at a noise says "what was that?" first, once per noise (feature
`hear_bark`, tools/rr_hear_bark.py on top of rr_coin's Guard.sdl case 21).

Static: the TEST install's Sounds/Speech/English.idx has the three AllLevels_GuardsHear_Interest_nG.wav entries and
Setup/locale.zip's resources.xml the GuardsHear/Interest subtitles (build_mod with hear_bark on and the owner's Blood
Money audio present).
Live: test_coin's C1_2 copy (47 12 m from the door guard), its Guard.sdl patched with rr_coin + rr_hear_bark,
"invisible 1" (no guard sees 47), god mode, muted, lockstep. The coin (coin.rs, Y; the same Msg_Sound 21 a thrown
item's landing sends) thrown twice, ~28 s apart (the guards back at their posts): for each landing at least one guard walks over (RRCOIN in the script
log) and exactly one RRHEARBARK AllLevels/GuardsHear/Interest/<n>G line is printed (the first guard to react speaks,
the others keep quiet). No script errors in the log.
--stock: Guard.sdl with rr_coin only -> expected FAIL (no bark).
"""
import math, os, re, shutil, struct, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
from headless import u32
import numpy as np
import rr_coin, rr_hear_bark
from test_coin import POST, DIST

STOCK = "--stock" in sys.argv   # Guard.sdl with rr_coin only (no bark): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True                # as test_coin (its level and key timing)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "hear_bark_plugins")

def build_level(stock):
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", str(DIST), "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
        z = zipfile.ZipFile(p); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
        t = z.read(m).decode("latin-1"); z.close()
        t = rr_coin.patch_guard(t)
        if not stock: t = rr_hear_bark.patch_guard(t)
        testcopy.make(p, p, drop=("",), scripts={m: t.encode("latin-1")})
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("hear_bark", stock, POST, DIST, rr_coin.COIN, rr_hear_bark.FUNCTION),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.join(TOOLS, "rr_coin.py"),
                 os.path.join(TOOLS, "rr_hear_bark.py")])

def main():
    stock = STOCK
    res = {}
    sp = os.path.join(headless.GAME, "Sounds", "Speech", "English.idx")
    idx = open(sp, "rb").read().decode("latin-1") if os.path.exists(sp) else ""
    have = [rr_hear_bark.entry_name(r) for r, _, _ in rr_hear_bark.LINES if rr_hear_bark.entry_name(r) in idx]
    x = zipfile.ZipFile(os.path.join(headless.GAME, "Setup", "locale.zip")).read("resources.xml")
    print("speech entries %s; subtitles %s" % (have, b'<folder id="GuardsHear">' in x))
    res["speech + subtitles in the test install"] = len(have) == len(rr_hear_bark.LINES) and b'<folder id="GuardsHear">' in x
    path, rel = build_level(stock)
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Coin]\nEnabled=1\nKey=89\nThrowCm=600\nRadiusCm=1500\nFlightMs=700\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi], timeout=150)
        try:
            g.KEYS["y"] = (0x59, 0x15)
            g.capture_log(); g.advance(2)
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
            guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
            def heading_err():
                hp = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                want = math.degrees(math.atan2(gp[2] - hp[2], gp[0] - hp[0]))
                return (want - (g.hero_yaw() + off) + 180) % 360 - 180
            for _ in range(40):
                e = heading_err()
                if abs(e) < 3: break
                act(); g.turn(-e * 4, 0); g.step(4)
                if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
            g.take_log()
            errs, rounds = [], []
            for i in range(2):
                if i: g.advance(20.0); g.take_log()    # they stay tense ~10 s at the spot, then go back (idle again)
                g.press("y")
                lines = []
                for _ in range(16):
                    g.advance(0.5); lines += g.take_log()
                errs += [l.strip() for l in lines if "rror" in l]
                coin = sum(1 for l in lines if l.strip().endswith("RRCOIN"))
                barks = [re.search(r"RRHEARBARK (\S+)", l).group(1) for l in lines if "RRHEARBARK" in l]
                print("coin %d: guards walking over %d, barks %s" % (i + 1, coin, barks))
                rounds.append((coin, barks))
            res["each landing: a guard walks over"] = all(c >= 1 for c, _ in rounds)
            res["each landing: exactly one guard says a hear line"] = all(len(b) == 1 and b[0].startswith(rr_hear_bark.PREFIX) for _, b in rounds)
            if errs: print("script errors:", errs[:5])
            res["no script errors"] = not errs
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) == 5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
