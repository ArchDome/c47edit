"""Scratch: enforcer test copy + prints in ValidateAttack / RREnforcerSees; positions of 47 and the guard."""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy, test_enforcer as T
import numpy as np

def build(p):
    T.build(p)
    s = zipfile.ZipFile(p).read(T.MEMBER).decode("latin-1")
    s = s.replace("	function int ValidateAttack(int rObject) {", '	function int ValidateAttack(int rObject) {\n		System.print("RRVA");', 1)
    s = s.replace("		float fRRNow = System.GetTime();", '		float fRRNow = System.GetTime();\n		System.print("RRSEE");', 1)
    s = s.replace("	function RREnforcerPoll()\n	{", '	function RREnforcerPoll()\n	{\n		System.print("RRPOLL");\n		if (bHitmanVisible) { System.print("RRVIS"); }', 1)
    s = s.replace("	function RREnforcerPoll()\r\n	{", '	function RREnforcerPoll()\r\n	{\r\n		System.print("RRPOLL");\r\n		if (bHitmanVisible) { System.print("RRVIS"); }', 1)
    s = s.replace("	state RunRoute()", '	state RunRoute()\n	{\n		System.print("RRROUTE");\n		SwitchState(RunRoute2);\n	}\n	state RunRoute2()', 1) if False else s
    testcopy.make(p, p, scripts={T.MEMBER: s.encode("latin-1")})

path, rel = headless.private_level("C1_HongKong")
build(path)
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
    try:
        g.capture_log(); print("scripts", g.scripts)
        chars = g.characters()
        for k in range(10):
            g.advance(1.0)
            logs = g.take_log()
            h = np.array(g.hero_pos())
            near = sorted((float(np.linalg.norm(np.array(g.char_pos(c)) - h)), c) for c in chars)[:2]
            print("t%d 47 %s nearest %s  VA %d SEE %d POLL %d VIS %d hud %s" % (k, np.round(h), [round(d) for d, c in near],
                  sum("RRVA" in l for l in logs), sum("RRSEE" in l for l in logs), sum("RRPOLL" in l for l in logs), sum("RRVIS" in l for l in logs), [x[1].rsplit("/", 1)[-1] for x in g.take_text()][-3:]))
    finally:
        g.close()
finally:
    os.remove(path)
