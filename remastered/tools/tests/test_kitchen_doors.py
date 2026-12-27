"""Automated headless test: C1_4's kitchen back-exit doors are never locked (mod/features.ini [levels]
kitchen_doors_open, tools/rr_kitchen_doors.py; owner, playtest 009).

What the clean game does (read 12-24 in the clean C1_4_Lei.sdl): Lei's StartingPoint - at level start - calls
ProtectDoor(refDoor1..3), which sends "ProtectStart" to the three doors with Lei as their protector; only the end of
her CutSeq_Ladder sends "ProtectEnd". A protected door refuses 47 and sends ProtectDoorOpen to Lei, who shows
"AllLevels/Info/Locked". So the doors are locked from the start until the ladder sequence (not only while it plays, as
rr_kitchen_doors.py's docstring says). The fix empties ProtectDoor. The three doors are refDoor1..3 in Lei's script
parameters: C1-4_Backyard/Door_Storage_01..03 in the 12-23 build.

Static (always, and alone with `--static`; skipped when the switch is off): the built C1_4's Lei script has the fix
(rr_kitchen_doors.NEW's "ProtectDoor skipped") and its ProtectDoor function sends no "ProtectStart".
Live: a test copy of the built C1_4 (the fix applied here when the build has it off; `--stock` = the build's script
with only this fix undone, expected FAIL). Test-only lines in Lei's StartingPoint, right after her three ProtectDoor
calls: Sleep 3 s, then for each door N its world position ("RRKD doorN at x y z", GetObjectPos) and IsDoorLocked
(information only: its meaning is not known), then "RRKD probe". Her ProtectDoorOpen handler also prints
"RRKD ProtectDoorOpen". god + invisible, no plugins, muted. The test finds the three door objects in memory (the
Doors.cpp vtable heap scan of test_doors_stay_open.py; status +0x7d: 0/1 opening/open, 2/3 closing/closed) by name.
Then, as a player does it, for each door: 47 is put ~1 m from it facing it (the first of four sides where he stands
at the door's floor) at points along the wall (GetObjectPos is the pivot), walks up until he gets no closer and
presses action; the door's status is read every 0.1 s for 2 s; the first try that opens it or gets a refusal counts.
"Locked" text lookups are counted (capture_text).
PASS: the static checks; the probe ran with the 3 positions; the 3 kitchen doors were found, closed at the probe, and
each opened (status 0/1/2 seen) after 47's action; 0 "RRKD ProtectDoorOpen" lines; 0 "Locked" lookups.
`--stock` must show the refusals (ProtectDoorOpen / "Locked", doors shut): that is the proof the probe reaches Lei's
protection at all. (Its first version, 12-24, sent "OpenDoor" from Lei's script: no door moved even with the fix and
no refusal either, so it proved nothing.)
About 2-3 minutes (one C1_4 load). Not RUN_ALONE: no menus, no mouse, private level copy.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "scratch")); sys.path.insert(0, TOOLS)
import configparser
import rr_kitchen_doors as K

C47 = os.path.dirname(TOOLS)
REL = os.path.join(C47, "build", "release")
MEMBER = K.MEMBER
STOCK = "--stock" in sys.argv          # the build's Lei script with the fix undone: a module switch for mutate.py
STATIC_ONLY = "--static" in sys.argv
MUTATE = [("const", "STOCK", True)]
VTS = (0x0feb0320, 0x0feb0370, 0x0feb0450)            # Doors.cpp vtables (test_doors_stay_open.py)
DOOR_NAMES = ("Door_Storage_01", "Door_Storage_02", "Door_Storage_03")
PROBE_AT = "\t\tProtectDoor( refDoor3 );\n"
LOCKED_OLD = '\t\t\tTrackLinkObj.DisplayInfo( "AllLevels/Info/Locked", 1, 0.0, 0.0, 0.0 );\n'
LOCKED_NEW = '\t\t\tSystem.print("RRKD ProtectDoorOpen");\n' + LOCKED_OLD
WAIT = 40.0
OPEN_WINDOW = 2.0

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def probe_text():
    t = "\t\t// test_kitchen_doors.py (test copy only): where the kitchen doors are\n\t\tSleep(3.0);\n"
    for n in (1, 2, 3):
        t += ("\t\tVector vRRKD%d = TrackLinkObj.GetObjectPos(refDoor%d);\n"
              "\t\tfloat fRRKDx%d = vRRKD%d.fx;\n\t\tfloat fRRKDy%d = vRRKD%d.fy;\n\t\tfloat fRRKDz%d = vRRKD%d.fz;\n"
              "\t\tSystem.print(\"RRKD door%d at \" # fRRKDx%d # \" \" # fRRKDy%d # \" \" # fRRKDz%d);\n"
              "\t\tint iRRKD%d = TrackLinkObj.IsDoorLocked(refDoor%d);\n"
              "\t\tif (iRRKD%d)\n\t\t{\n\t\t\tSystem.print(\"RRKD door%d IsDoorLocked nonzero\");\n\t\t}\n"
              "\t\telse\n\t\t{\n\t\t\tSystem.print(\"RRKD door%d IsDoorLocked 0\");\n\t\t}\n").replace("%d", str(n))
    return t + "\t\tSystem.print(\"RRKD probe\");\n"

def protect_body(t):
    """The text of Lei's ProtectDoor function (up to UnprotectDoor)."""
    i = t.find("function ProtectDoor("); j = t.find("function UnprotectDoor(", i)
    return t[i:j] if i >= 0 and j > i else None

def static_checks():
    """[(name, ok, extra)] on the built release's Lei script."""
    t = zipfile.ZipFile(os.path.join(REL, "C1_HongKong", "C1_4.zip")).read(MEMBER).decode("latin-1").replace("\r\n", "\n")
    body = protect_body(t)
    return [("the built Lei script has the fix (\"ProtectDoor skipped\")", "ProtectDoor skipped" in t, ""),
            ("her ProtectDoor sends no ProtectStart", body is not None and '"ProtectStart"' not in body,
             "" if body is not None else "(ProtectDoor not found)")]

def source(stock):
    import headless
    z = zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); t = z.read(MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    fixed = "ProtectDoor skipped" in t
    if not stock and not fixed: t = K.patch_text(t)
    if stock and fixed:                                # undo only this fix: the clean ProtectDoor line back
        assert t.count(K.NEW) == 1, "rr_kitchen_doors.NEW not found once in the built script"
        t = t.replace(K.NEW, K.OLD)
    assert t.count(PROBE_AT) == 1 and t.count(LOCKED_OLD) == 1, "Lei's StartingPoint / ProtectDoorOpen not as expected"
    t = t.replace(PROBE_AT, PROBE_AT + probe_text()).replace(LOCKED_OLD, LOCKED_NEW)
    return t.replace("\n", nl)

def build(p, stock):
    import headless, testcopy
    testcopy.make(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p, drop=("",), scripts={MEMBER: source(stock).encode("latin-1")})

def doors(g):
    """{name: door object address} for the kitchen doors (Doors.cpp vtable heap scan)."""
    import numpy as np
    from clip_scan_regions import regions
    p = g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    want = np.array([v + rb for v in VTS], dtype="<u4"); out = {}
    for base, size in regions(p.h):
        try: b = p.read(base, size)
        except OSError: continue
        a = np.frombuffer(b[: len(b) // 4 * 4], dtype="<u4")
        for i in np.nonzero(np.isin(a, want))[0]:
            d = base + 4 * int(i)
            try:
                st = p.u32(d + 0x7d); geo = p.u32(d + 0x91); nm = p.cstr(p.u32(geo + 0x34), 48)
            except OSError: continue
            m = re.search(r"Storage_0([123])$", nm or "")      # Door_Storage_0N (its group is "Dooor_Storage_0N")
            if st <= 3 and m: out.setdefault(DOOR_NAMES[int(m.group(1)) - 1], d)
    return out

def run(stock):
    import headless, math
    import numpy as np
    from test_suspicion import place
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("kitchen_doors", 2, stock, source(stock)),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_kitchen_doors.py")])
    r = dict(probe=None, at={}, tried={}, opened={}, start={}, found={}, protect=0, locked_text=0, islocked=[], spots={})
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=300, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log(); g.capture_text(); g.advance(0.5)
            def pump():
                for l in g.take_log():
                    if "RRKD" not in l: continue
                    s = l.strip()
                    m = re.search(r"RRKD door(\d) at (\S+) (\S+) (\S+)", s)
                    if m: r["at"][DOOR_NAMES[int(m.group(1)) - 1]] = np.array([float(m.group(k)) for k in (2, 3, 4)])
                    elif "RRKD probe" in s and r["probe"] is None: r["probe"] = g.time()
                    elif "ProtectDoorOpen" in s: r["protect"] += 1
                    elif "IsDoorLocked" in s: r["islocked"].append(s[s.find("RRKD"):])
            while r["probe"] is None and g.time() < WAIT:
                g.advance(0.25); pump()
            if r["probe"] is None: return r
            r["found"] = doors(g); r["start"] = {n: g.p.u32(d + 0x7d) for n, d in r["found"].items()}
            for nm in DOOR_NAMES:
                d, at = r["found"].get(nm), r["at"].get(nm)
                if d is None or at is None: continue
                r["opened"][nm] = None; tries = 0
                # GetObjectPos is the door's pivot, not the middle of its panel: try each side and points along the wall
                # (up to 60 cm either way), walk up until 47 stops getting closer, press action. Done at the first try
                # where the door opens or Lei is told it was tried (ProtectDoorOpen / "Locked" = the refusal).
                for dx, dz in ((100, 0), (-100, 0), (0, 100), (0, -100)):
                    for lat in (0, 30, -30, 60, -60):
                        aim = at + (np.array([0.0, 0.0, lat]) if dx else np.array([lat, 0.0, 0.0]))
                        spot = aim + np.array([dx, 0.0, dz])
                        place(g, spot, math.degrees(math.atan2(-dz, -dx))); g.advance(0.5)
                        h = np.array(g.hero_pos())
                        if np.linalg.norm((h - spot)[[0, 2]]) > 40 or abs(h[1] - at[1]) > 120: continue
                        tries += 1; best = 1e9
                        for k in range(16):                                     # walk up until he stops getting closer
                            g.hold("forward", 0.2); g.advance(0.1)
                            dnow = float(np.linalg.norm((np.array(g.hero_pos()) - aim)[[0, 2]]))
                            if dnow > best - 2: break
                            best = dnow
                        p0, l0 = r["protect"], sum(1 for t, k, s in g.take_text() if "locked" in k.lower())
                        r["locked_text"] += l0
                        g.press("action"); t1 = g.time() + OPEN_WINDOW
                        while g.time() < t1:
                            g.advance(0.1)
                            st = g.p.u32(d + 0x7d)
                            if st in (0, 1, 2) and r["opened"][nm] is None: r["opened"][nm] = (round(g.time() - t1 + OPEN_WINDOW, 1), st)
                        pump(); lt = sum(1 for t, k, s in g.take_text() if "locked" in k.lower()); r["locked_text"] += lt
                        refused = r["protect"] > p0 or lt > 0
                        r["tried"][nm] = (tries, (dx, dz, lat), round(best))
                        if r["opened"][nm] or refused:
                            r["spots"][nm] = "refused" if refused else "opened"; break
                    if nm in r["spots"]: break
            r["locked_text"] += sum(1 for t, k, s in g.take_text() if "locked" in k.lower())
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return r

def main():
    ok = True
    if on("kitchen_doors_open") and not STOCK:
        for name, good, extra in static_checks():
            print("%-4s static: %s %s" % ("ok" if good else "FAIL", name, extra)); ok &= good
    else: print("static: skipped (%s)" % ("--stock" if STOCK else "kitchen_doors_open = no: the live part applies the fix itself"))
    if STATIC_ONLY:
        print("PASS (static only)" if ok else "FAIL (static only)"); return 0 if ok else 1
    r = run(STOCK)
    print("probe at %s s; kitchen doors found: %s; status at the probe: %s" % (None if r["probe"] is None else round(r["probe"], 1),
          sorted(r["found"]), r["start"]))
    print("IsDoorLocked (information only): %s" % r["islocked"])
    for nm in DOOR_NAMES:
        print("  %-16s pivot at %s; %s; (tries, last try's (side x, side z, along the wall), closest cm): %s -> %s" % (nm,
              None if nm not in r["at"] else [round(float(v)) for v in r["at"][nm]], r["spots"].get(nm, "no reaction"), r["tried"].get(nm, "-"),
              "opened %.1f s later (status %d)" % r["opened"][nm] if r["opened"].get(nm) else "stayed closed"))
    print("RRKD ProtectDoorOpen lines (Lei told a protected door was tried): %d; \"Locked\" text lookups: %d" % (r["protect"], r["locked_text"]))
    live = (r["probe"] is not None and len(r["at"]) == 3 and len(r["found"]) == 3 and all(s == 3 for s in r["start"].values())
            and all(r["opened"].get(n) for n in DOOR_NAMES) and r["protect"] == 0 and r["locked_text"] == 0)
    ok = ok and live
    print("%s (%s): %d of 3 kitchen doors opened for 47, %d refusals" % ("PASS" if ok else "FAIL", "stock" if STOCK else "fixed",
          sum(1 for n in DOOR_NAMES if r["opened"].get(n)), r["protect"]))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
