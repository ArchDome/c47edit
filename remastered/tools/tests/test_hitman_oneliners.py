"""Automated headless test: 47's cut combat one-liners (feature hitman_oneliners, tools/rr_hitman_oneliners.py).

Static: every mission level's Guard.sdl in the release has RRQuip + the AttackTarget / SE_ProjectileHit hooks, and no
precompiled PSCR entry is left for a script that includes Guard.sdl.
Live: dinner test copy (tools/test_dinner_copy.py --clear 0 --quips): 47 in his suit next to Lee Hong at dinner;
Tzun warns twice and attacks (tests/test_dinner.py). With the chances set to 1, his AttackTarget must make 47 say an
OnelineFight line (script log RRSAY AllLevels/Hitman/OnelineFight/<n>H, n 1..18), and no second quip within 40 s
(the cooldown). No script errors. Not covered (needs 47 to shoot): the after-kill quip - the log line
"RRQUIPKILL <owner> <hitman>" shows whether SE_ProjectileHit's owner is 47 (playtest item).
"""
import glob, os, re, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, c47spk as S

STOCK = "--stock" in sys.argv   # the static part reads the clean install's levels (feature off): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
LVL = os.path.join(C47, "build", "release", "C1_HongKong", "C1_4.zip")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for z in sorted(glob.glob(os.path.join(REL, "C*", "C?_?.zip"))):
        zi = zipfile.ZipFile(z); sdl = [n for n in zi.namelist() if n.lower().endswith(".sdl")]
        g = [n for n in sdl if os.path.basename(n).lower() == "guard.sdl"]
        if not g: continue
        t = zi.read(g[0]).decode("latin-1")
        hooked = "function RRQuip(" in t and '"OnelineFight"' in t and '"OnelineAfterFight"' in t and "SE_ProjectileHit: {" in t
        inc = {os.path.basename(n).lower(): [os.path.basename(m.replace(chr(92), "/")).lower()
               for m in re.findall(r'#include\s+"([^"]+)"', zi.read(n).decode("latin-1"))] for n in sdl}
        def is_guard(b, seen=()):
            return b == "guard.sdl" or any(is_guard(i, seen + (b,)) for i in inc.get(b, []) if i not in seen)
        ver, ents = pscr.split(S.Level(z).root.find("RCSP").maindata)
        left = [e[0] for e in ents if is_guard(e[0].replace(chr(92), "/").split("/")[-1].lower())]
        check("%s Guard.sdl hooked, no precompiled guard scripts" % os.path.basename(z), hooked and not left, ", ".join(left[:3]))

def live():
    tool = os.path.join(TOOLS, "test_dinner_copy.py"); args = ["--clear", "0", "--quips"]
    path, rel = headless.cached_level("C1_HongKong", lambda p: subprocess.run(
        [sys.executable, tool] + args + ["--out", p], cwd=TOOLS, check=True, capture_output=True), key=("oneliners", args),
        depends=[LVL, tool, os.path.join(TOOLS, "rr_hitman_oneliners.py"), __file__])
    quips = []; kills = []; errs = []; hud = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(300):                                  # up to 150 s of game time: the dinner fight picks its targets at random (a guard turns on 47 at 54-62 s in 5 of 8 runs, 2026-12-19; not within 90 s in the others)
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get("QUIP_DEBUG"): print(l)
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (AllLevels/Hitman/\S+)", l)
                    if m: quips.append((float(m.group(1)), m.group(2)))
                    m = re.search(r"RRQUIPKILL (-?\d+) (-?\d+)", l)
                    if m: kills.append((int(m.group(1)), int(m.group(2))))
                    if "rror" in l and "Unable to locate actor" not in l: errs.append(l)   # SetActorX(0) on our one-actor lines (harmless, by design)
                for tm, key, txt in g.take_text():
                    k = key.rsplit("/", 1)[-1]
                    if k.startswith("Zun"): hud.append((round(tm, 1), k))
                if quips and quips[-1][0] - quips[0][0] > 40.0: break
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("Tzun HUD:", hud); print("47 quips:", quips); print("kill hooks (owner, hitman):", kills)
    check("Tzun attacked (ZunAttacks)", any(k == "ZunAttacks" for _, k in hud))
    fight = [q for q in quips if "/OnelineFight/" in q[1]]
    check("47 said an OnelineFight line", bool(fight))
    check("its number is 1..18", all(1 <= int(re.search(r"/(\d+)H$", q[1]).group(1)) <= 18 for q in fight))
    gaps = [b[0] - a[0] for a, b in zip(quips, quips[1:])]
    check("quips at least 40 s apart (cooldown)", all(gp >= 40.0 for gp in gaps), str(gaps))
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
