"""Static test (no game, instant): rr_free_speech.transform (guards speak their warnings in the world; used by free speech,
the door / gate guards, trespass, small talk, waiter chat and others), on tiny made-up scripts (no game file is read).

  1. every switchState(DialogRun) / switchAbsDerivedState( DialogRun ) call (any case, spaces inside the brackets) becomes
     RRSpeech, and the count is returned; DialogRunIdx / DialogRunX and other states are left alone;
  2. the RRSpeech state (STATE, or STATE_FULL with full=True) is put in once, at the start of the line of the LAST
     script-level handleEvent (one tab in), not before a state's own (two tabs in) handler;
  3. a CRLF script gets the state with CRLF line ends, an LF script with LF;
  4. a script with no DialogRun call is returned unchanged with 0; running transform again on its own output changes
     nothing (no call left to switch, so no second state);
  5. a script with a DialogRun call but no script-level handleEvent stops the build (AssertionError), not a silent skip.
exit 0 = every check passes
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_free_speech as F

def script(calls, nl="\n", handler=True):
    t = ("class Guard01 extends Guard {\n\tint iRefThis;\n\n"
         "\tstate Warn()\n\t{\n" + "".join("\t\t%s;\n" % c for c in calls) +
         "\t\thandleEvent(inevent ev) {\n\t\t\tUnknownEvent: { parentHandler(); }\n\t\t}\n\t}\n\n"
         "\tstate Idle()\n\t{\n\t\tsleep(1.0);\n\t}\n\n")
    if handler:
        t += "\tHandleEvent(inevent ev) {\n\t\tUnknownEvent: { parentHandler(); }\n\t}\n"
    return (t + "}\n").replace("\n", nl)

def main():
    checks = {}
    calls = ["switchState(DialogRun)", "switchAbsDerivedState( DialogRun )", "SWITCHSTATE(dialogrun)",
             "switchState(DialogRunIdx)", "switchState(Guard)", "x = DialogRun"]
    t = script(calls)
    out, n = F.transform(t)
    body = out.replace(F.STATE, "")
    checks["3 DialogRun calls switched, count 3"] = n == 3 and body.count("RRSpeech") == 3 and body.count("SWITCHSTATE(RRSpeech)") == 1
    checks["call spacing / case kept around the new name"] = ("switchAbsDerivedState( RRSpeech )" in out
                                                              and "switchState(RRSpeech)" in out)
    checks["DialogRunIdx, other states and a plain DialogRun word left alone"] = (
        "switchState(DialogRunIdx)" in out and "switchState(Guard)" in out and "x = DialogRun;" in out)
    checks["the state is added once"] = out.count("state RRSpeech()") == 1 and out.count(F.STATE) == 1
    i = out.index(F.STATE)
    checks["right before the script-level HandleEvent, at a line start"] = (
        out[i + len(F.STATE):].startswith("\tHandleEvent(inevent ev)") and out[i - 1] == "\n")
    checks["not before the state's own handler"] = out.index("\t\thandleEvent(inevent ev)") < i
    checks["nothing else changed"] = out.replace(F.STATE, "").replace("RRSpeech", "DialogRun").replace(
        "dialogrun", "DialogRun") == t.replace("dialogrun", "DialogRun")
    again, n2 = F.transform(out)
    checks["transform of its own output: unchanged, 0"] = again == out and n2 == 0

    full, nf = F.transform(t, full=True)
    checks["full=True puts STATE_FULL in instead"] = nf == 3 and F.STATE_FULL in full and F.STATE not in full

    tc = script(calls, "\r\n")
    oc, nc = F.transform(tc)
    checks["CRLF script: state in with CRLF, no lone LF"] = (nc == 3 and F.STATE.replace("\n", "\r\n") in oc
                                                            and oc.count("\n") == oc.count("\r\n"))
    checks["LF script: no CR added"] = "\r" not in out

    plain = script(["switchState(Guard)"])
    checks["no DialogRun call: unchanged, 0"] = F.transform(plain) == (plain, 0)
    checks["no DialogRun call and no handler: unchanged, 0 (no assert)"] = F.transform(
        script(["sleep(1.0)"], handler=False)) == (script(["sleep(1.0)"], handler=False), 0)

    two = script(["switchState(DialogRun)"])[:-2] + "\thandleEvent(inevent ev) {\n\t}\n}\n"   # a second one before the class ends
    o2, _ = F.transform(two)
    j = o2.index(F.STATE)
    checks["two script-level handlers: before the LAST one"] = (o2[j + len(F.STATE):].startswith("\thandleEvent(inevent ev) {\n\t}\n}")
                                                                 and o2.count("\tHandleEvent(") == 1)

    try:
        F.transform(script(["switchState(DialogRun)"], handler=False)); raised = False
    except AssertionError:
        raised = True
    checks["DialogRun call without a script-level handler: AssertionError"] = raised

    checks["every target is an .sdl"] = all(f.lower().endswith(".sdl") for v in F.TARGETS.values() for f in v)

    for k, v in checks.items(): print("%-70s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
