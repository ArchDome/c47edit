"""Automated headless test: a guard's remark (rr_small_talk RRBark) does not break another man's camera dialog with 47.

All scripts share one set of dialog actors. RRBark called Dialog.SetActorA(guard) / SetActorB(0) also while 47 was in a
dialog: the other man's Dialog.Leave then ran on an empty actor B ("Irregular runtime error", found 12-24 with the C5_1
SWAT yell, tasks/notes/triage-data-1224.md).

C1_3 test copy of the test install's level (god 1, no plugins). Test-only script lines, for the timing alone:
  bartender: 20 s after his first Waiting he starts his own key dialog with 47 (the state StartDialog leads to);
  Guard.sdl RRBarkPoll: the first guard who polls while a dialog is open (scene int HitmanDisabled) remarks on 47, through
    the shipped RRBark state. In play this needs 47 within 2.5 m of that guard for 3 s.
Expected: the dialog runs and ends, a remark was due during it, no script errors, 47 has his controls back.
`--old`: RRBark as it was before the fix (no dialog check) = expected FAIL.
`--quiet`: no remark at all: the dialog alone (control run).
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS); HERE = os.path.join(TOOLS, "tests")
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy

OLD = "--old" in sys.argv; QUIET = "--quiet" in sys.argv
MUTATE = [("const", "OLD", True)]
LEVEL = os.path.join("C1_HongKong", "C1_3.zip")
CHECK = re.compile(r"\t\t// not into a dialog of 47's.*?\n\t\t\}\n", re.S)     # rr_small_talk's dialog check in RRBark

def one(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)

def build(p):
    src = os.path.join(headless.GAME, LEVEL); z = zipfile.ZipFile(src); sw = {}
    def ed(base, fn):
        n = [x for x in z.namelist() if x.replace("\\", "/").lower().endswith("/" + base)]; assert len(n) == 1, n
        t = z.read(n[0]).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"
        sw[n[0]] = fn(t.replace("\r\n", "\n")).replace("\n", nl).encode("latin-1")
    def bar(t):
        t = one(t, "\tstate Waiting()\n\t{\n", '\tstate Waiting()\n\t{\n\t\tif (Com.GetSceneInt("RRT_Dlg") == 0) {   // TEST\n'
                '\t\t\tCom.SetSceneInt("RRT_Dlg", 1);\n\t\t\tsleep(20.0);\n\t\t\tSystem.print("RRT dialog starts");\n'
                "\t\t\tbDontSwitchState = true;\n\t\t\tswitchState(ServiceHitmanWithKey);\n\t\t}\n")
        return one(t, "\tstate DialogEnd()\n\t{\n", '\tstate DialogEnd()\n\t{\n\t\tSystem.print("RRT dialog ended");\n')
    def guard(t):
        if OLD: t, n = CHECK.subn("", t); assert n == 1 or "SetActorB(0);       // no second" in t, "RRBark"
        if QUIET: return t
        return one(t, "\tfunction RRBarkPoll() {\n", '\tfunction RRBarkPoll() {\n'
                   '\t\tif (Com.GetSceneInt("HitmanDisabled") != 0 && Com.GetSceneInt("RRT_Bark") == 0 && Com.GetSceneInt("RRT_Dlg") == 1) {   // TEST\n'
                   '\t\t\tCom.SetSceneInt("RRT_Bark", 1);\n\t\t\tSystem.print("RRT remark due");\n'
                   '\t\t\tsRRBark = "AllLevels/GuardsChinese/Repel/1G";\n\t\t\tswitchAbsDerivedState(RRBark);\n\t\t}\n')
    ed("c1_3_asianbartender.sdl", bar); ed("guard.sdl", guard)
    testcopy.make(src, p, drop=("",), scripts=sw)

def main():
    path, rel = headless.cached_level("C1_HongKong", build, key=("bark_in_dialog", 2, OLD, QUIET),
                                      depends=[os.path.join(headless.GAME, LEVEL), __file__])
    logs = []; res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[], timeout=150)
        try:
            g.capture_log(); end = None
            for i in range(240):
                g.advance(0.5)
                for l in g.take_log():
                    logs.append(l.strip())
                    if "RRT " in l or "RRSAY" in l or "RRBARK" in l or ("rror" in l and "Unable to locate" not in l):
                        print("   %6.1f %s" % (g.time(), l.strip()[:160]))
                    if "RRT dialog ended" in l: end = g.time()
                if i == 12: g.press("esc")                       # an intro still running
                if end is not None and g.time() > end + 8.0: break
            has = lambda s: any(s in l for l in logs)
            res["the dialog ran to its end"] = has("RRT dialog starts") and end is not None
            res["a remark was due during it" if not QUIET else "no remark"] = has("RRT remark due") != QUIET
            res["no script errors"] = not any("rror" in l and "Unable to locate" not in l and "DialogScript.cpp" not in l for l in logs)
            p0 = g.hero_pos(); g.hold("forward", 1.0); p1 = g.hero_pos()     # controls back: he walks
            d = sum((a - b) ** 2 for a, b in zip(p0, p1)) ** 0.5
            print("47 walks %.0f cm after it" % d); res["47 can walk after it"] = d > 30
            res["alive"] = g.alive()
        finally: g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
    print(res); ok = len(res) == 5 and all(res.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main()
