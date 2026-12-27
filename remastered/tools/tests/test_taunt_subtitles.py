"""Automated headless test: a speaker's in-world line (RRSpeech, rr_free_speech.py) and the subtitle on the screen, with
C4_3's drug lord, whom 47 shoots while he talks (feature druglord_taunts). Real hit messages (c47menu_disarm_test_hit).

  1. his own line: hit -> taunt 2 (RRSAY .../2/1DL) -> hit again in mid-line. He talks on (his script ignores hits while he
     talks, as the original does), so the subtitle must stay up as long as the line, and go when it is over.
     Before 2026-12-24 every hit and every shot took it off while the voice went on.
  2. another speaker's line: somebody else's line is up (RR_SubOwner = 47) and he waits for his turn. A hit on him must
     not take that line off. The state as the guards have it (without keep_line).
UNFIX / --stock: the state as it was before: expected FAIL.
"""
import os, re, sys, shutil, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(TOOLS, "re"), TOOLS]
import headless, testcopy, rr_free_speech as F
from test_subtitle_clear import subtitle_window, SHOWN

UNFIX = "--stock" in sys.argv
MUTATE = [("const", "UNFIX", True)]
CH = "C4_ColombianRainForest"
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

def build(p, case):
    src = os.path.join(headless.GAME, CH, "C4_3.zip")
    clean = zipfile.ZipFile(os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", CH, "C4_3.zip"))
    n = [m for m in clean.namelist() if m.replace("\\", "/").lower().endswith("/druglord.sdl")][0]
    t = clean.read(n).decode("latin-1"); clean.close(); nl = "\r\n" if "\r\n" in t else "\n"
    t, k = F.transform(t, full=True, **({} if UNFIX or case == 2 else {"keep_line": True})); assert k == 3
    if UNFIX and hasattr(F, "OWN_OFF"): t = t.replace(F.OWN_OFF, "Dialog.RemoveText();")
    t = t.replace("\r\n", "\n"); a = "\t\tSetStartState(WaitForCutSeq);\n"; assert t.count(a) == 1
    t = t.replace(a, "\t\tbHitmanEntered = true;\n\t\tSetStartState(RRTest);\n")
    a = "\tstate WaitForCutSeq()\n"; assert t.count(a) == 1
    body = '\t\tPlayAnimLoop("Sit_on_chair_01");\n\t\twhile (1) { sleep(1.0); }\n' if case == 1 else (
        '\t\tsleep(6.0);\n\t\tDialog.SetActorA(TrackLinkObj.Ref());\n\t\tDialog.SetActorB(0);\n'
        '\t\tCom.SetSceneInt("RR_SubOwner", iRefHitman);\n\t\tfloat fRRTestU = System.GetTime() + 8.0;\n'
        '\t\tCom.SetSceneFloat("RR_SpeechUntil", fRRTestU);\n\t\tDialog.ShowText("C4_3/Druglord/9/1DL");\n'
        '\t\tSystem.print("RRTEST other line up");\n\t\tDialogPrefix = "C4_3/Druglord/2/";\n\t\tbDialogMode = true;\n\t\tswitchState(RRSpeech);\n')
    t = t.replace(a, "\tstate RRTest()\n\t{\n" + body + "\t}\n\n" + a)
    a = "\t\tSE_ProjectileHit:\n\t\t{\n\t\t\tif(!bDialogMode)\n"; assert t.count(a) == 1
    t = t.replace(a, "\t\tSE_ProjectileHit:\n\t\t{\n\t\t\tSystem.print(\"RRTEST hit, talks \" # bDialogMode # \" damage \" # ev.Damage);\n\t\t\tif(!bDialogMode)\n")
    testcopy.make(src, p, scripts={n: t.replace("\n", nl).encode("latin-1")})

def run(case):
    path, rel = headless.private_level(CH); build(path, case)
    import test_hunt_ai as T
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[T.ASI])
    try:
        g.capture_log(); log = []; seen = []
        sub = subtitle_window(g); up = lambda: bool(g.p.u32(sub + 0x3c) & SHOWN)
        def adv(s):
            for _ in range(int(s / 0.1)):
                g.advance(0.1); seen.append((round(g.time(), 1), up())); log.extend(l.strip() for l in g.take_log())
        said = lambda s: [l for l in log if s in l]
        for _ in range(20):                       # 47 is put in place some time after the start
            g.advance(0.5); g._hero = 0
            if any(abs(v) > 1 for v in g.hero_pos()): break
        man = [t for t in g.characters() if (T.name_of(g, t) or "").lower().startswith("drug_lord")]   # not ColumbianSoldier_02#druglordoffice
        check("%d: the drug lord is there, all scripts compiled" % case, man, "%s scripts, 47 at %s" % (g.scripts, [round(v) for v in g.hero_pos()]))
        if not man: print([T.name_of(g, t) for t in g.characters()]); return
        man = man[0]
        # 47 beside his chair (HitByWeapon taunts only while 47 is in the office: z < -20400)
        p = g.char_pos(man); T.place(g, (p[0] + 150, p[1] + 60, p[2])); g.advance(1.0)
        check("%d: 47 is in the office" % case, g.hero_pos()[2] < -20400 and T.hdist(g.hero_pos(), p) < 500)
        print("   he sits at %s, 47 at %s" % ([round(v) for v in p], [round(v) for v in g.hero_pos()]))
        def hit():
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            call = lambda n, a: g.remote.call(g.remote.call(k, (g.plugin_handles[T.ASI], g.remote.alloc(n + b"\0"))), a)
            # a gun somebody holds (he has none himself)
            ref = next((r for t in g.characters() if g.p.u32(t + 0x7d2) for r in [call(b"c47menu_disarm_gunref", (t,))] if r), 0)
            r = call(b"c47menu_disarm_test_hit", (man, ref, 0))
            print("   gun group %#x, his own answer %#x, message %#x, returned %d" % (ref, call(b"c47menu_disarm_gunref", (man,)), g.p.u32(man + 0x899), r))
            return r
        if case == 1:
            adv(3.0); hit()
            for _ in range(30):
                adv(0.1)
                if said("Druglord/2/1DL"): break
            check("1: a hit brings taunt 2", said("Druglord/2/1DL"), str(said("hmpos")[-1:]))
            adv(0.6); check("1: its subtitle is up", up())
            hit(); adv(0.6)
            check("1: the second hit reached his script in mid-line", said("RRTEST hit, talks 1"))
            check("1: hit in mid-line: the subtitle stays", up() and not said("RRSAY C4_3/Druglord/3"))
            adv(20.0); check("1: it goes when the lines are over", not up(), str([(a, u) for (a, u), (_, v) in zip(seen[1:], seen) if u != v]))
        else:
            for _ in range(120):
                adv(0.1)
                if said("RRTEST other"): break
            check("2: another speaker's line is up", said("RRTEST other")); adv(1.0); check("2: subtitle up", up())
            hit(); adv(0.6)
            check("2: the hit reached his script while he waits", said("RRTEST hit, talks 1"))
            check("2: a hit on the waiting man leaves the other's line up", up() and not said("RRSAY"))
            adv(10.0); check("2: then he says his own", said("Druglord/2/1DL"))
        check("%d: game alive" % case, g.alive())
        if not ok: print("\n".join("   log: " + l for l in log if "Unresolvable" not in l))
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    for c in (1, 2): run(c)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
