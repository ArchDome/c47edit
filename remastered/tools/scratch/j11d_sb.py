def go(p,rs):
    b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
    for a,c in rs: assert s.count(a)==1,a; s=s.replace(a,c)
    open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
go("tools/tests/test_scene_budget_static.py",[
('PROBE_EXCEPTION = ("rr_dummy_shoots.py", "PROBE_LINE = ", "RR_CourseRun")\n','''PROBE_EXCEPTION = ("rr_dummy_shoots.py", "PROBE_LINE = ", "RR_CourseRun")

# One level's own (join 11d): Boris' quiet way patches guard.sdl too, but only C2_2's copy of it, and sleeping_bomb.rs does nothing until
# that script has set RR_QwSleep. So their names count on C2_2 only (one_level() proves both; else they would count everywhere).
ONE_LEVEL = {"rr_quiet_way.py": "C2_2", "sleeping_bomb.rs": "C2_2"}

def one_level():
    """{label: ok}: build_mod.py puts rr_quiet_way into C2_2 only; the plugin half stops first thing without its script's word."""
    b, s = read(os.path.join(ROOT, "tools", "build_mod.py")), read(os.path.join(SRC, "sleeping_bomb.rs"))
    use = [m.start() for m in re.finditer(r"import rr_quiet_way\\b", b)]
    gate = [b.rfind("\\n    if ", 0, i) for i in use]
    fr = s[s.find("fn sb_frame"):]
    first = re.search(r"set_scene_\\w+\\(", fr)
    stop = re.search(r'let mode = scene_int\\(nv, b"RR_QwSleep\\\\0"\\);\\s*if mode == 0 \\|\\|[^{]*\\{ return; \\}', fr)
    setters = [os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "tools", "rr_*.py")) if re.search(r'SetScene\\w+\\s*\\(\\s*"RR_QwSleep"', script_text(p))]
    return {"one level's own: build_mod.py patches rr_quiet_way into C2_2 only": len(use) == 1 and all(b[g:].startswith('\\n    if tag == "C2_2" and ') for g in gate)
                and re.search(r'"rr_quiet_way": \\{"C2_2": \\([^)]*\\)\\}', b) is not None,
            "one level's own: sleeping_bomb.rs writes nothing without RR_QwSleep, which only rr_quiet_way.py sets": bool(stop and first) and stop.end() < first.start() and setters == ["rr_quiet_way.py"]}

'''),
('lvs = LEVELS   # patches a shared script: every mission\n','''lvs = LEVELS   # patches a shared script: every mission
        if os.path.basename(p) in ONE_LEVEL: lvs = [ONE_LEVEL[os.path.basename(p)]]
'''),
("        names = set(si) | oi | extra | allplug\n",'''        here = set().union(*(ns for f, ns in plug.items() if ONE_LEVEL.get(f, lv) == lv))
        names = set(si) | oi | extra | here
'''),
('    if "--strict" in sys.argv: checks[','    checks.update(one_level())\n    if "--strict" in sys.argv: checks['),
])
go("tools/tests/test_words_par_static.py",[
("""'b"No best time yet (target "' in cp, "2: the maze course says TARGET MET and 'No best time yet (target ...'")""",
 """'b"No best time yet (computed target "' in cp, "2: the maze course says TARGET MET and 'No best time yet (computed target ...'")"""),
('"No best time yet (target ..."','"No best time yet (computed target ..." (a2-course-par: the time is worked out from the level, nobody has run it)')])
