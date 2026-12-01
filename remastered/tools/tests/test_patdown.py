"""Automated headless test: C1_4 brothel door patdown (switch brothel_patdown, tools/rr_patdown.py).

Test copy of the built C1_4 with 47 placed 4.5 m in front of PimpDaddy's post on the street side. The copy's
C1_4_Pimp.sdl is the clean source + rr_patdown (`--stock`: the clean source) + test hooks: a first state that gives
47 the scenario's items (Item.CreateItem + Item.SetOwner), and "RRTEST carry ..." prints of what 47 carries
(Item.GetRef per item = the engine's inventory) whenever the pimp (re)starts guarding. For the disguise run the
script's GetSuit line reads "BodyGuard_Test" (as test_enforcer does).
  A. invitation + Beretta + kitchen knife + fibre wire (and the stock Hardballer), 47 walks into the pimp's box and
     waits: he asks (RRSAY Frisk/2), searches (Frisk_Search + Frisk_Search_Ok play), takes Beretta, Hardballer and
     knife, the wire and invitation stay; then 47 opens the door and walks in (> 1 m past the door).
  B. same items, 47 walks away when asked: "RRPAT refused", 47 keeps everything, the door stays locked (no
     "RRPAT door open"; walking back to it would get him asked again).
  C. guard disguise, no invitation: waved through ("RRPAT disguise"), no search, keeps everything, walks in.
Also static: rr_patdown.CONFISCATE = every weapon item of the level except the fibre wire, + the sniper case.
`--stock` (expected FAIL): no search - the invitation opens the door with nothing taken, the disguise gets the
hostile lines.
"""
import os, re, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy, rr_patdown
import numpy as np

PIMP = "PimpDaddy"
POST = np.array([3269.0, 0.0, 1770.0]); DOOR = np.array([3300.0, 155.0, 1670.0]); BOX = np.array([3300.0, 100.0, 1800.0])
INSIDE = DOOR + (DOOR - BOX) * 3                  # a point 4 m behind the door, inside the brothel
OUTSIDE = BOX + (BOX - DOOR) * 4
FRESH = os.path.join(TOOLS, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
CARRY = ["CloseCombatPianoWire", "GunHardBaller", "GunBeretta92", "CloseCombatKnifeKitchen", "BrothelInvitation"]
SCEN = {"accept": ["BrothelInvitation", "GunBeretta92", "CloseCombatKnifeKitchen", "CloseCombatPianoWire"],
        "walk_away": ["BrothelInvitation", "GunBeretta92", "CloseCombatKnifeKitchen", "CloseCombatPianoWire"],
        "disguise": ["GunBeretta92", "CloseCombatKnifeKitchen", "CloseCombatPianoWire"]}
SUIT_LINE = "string sRRSuit = TrackLinkObj.GetSuit(iRefHitman);"

def hooks(t, scen):
    give = "".join('\t\trRRTi = Item.CreateItem("%s");\n\t\tItem.SetOwner(iRefHitman, rRRTi);\n' % n for n in SCEN[scen])
    carry = "".join('\t\tif (Item.GetRef(iRefHitman, "%s")) {\n\t\t\tsRRC = sRRC # " %s";\n\t\t}\n' % (n, n) for n in CARRY)
    fn = ("\t// TEST ONLY (test_patdown.py)\n\tfunction RRTestCarry(string sRRWhen)\n\t{\n\t\tstring sRRC = sRRWhen;\n%s"
          '\t\tSystem.print("RRTEST carry " # sRRC);\n\t}\n\n' % carry)
    st = ("\t// TEST ONLY (test_patdown.py)\n\tstate RRTestGive()\n\t{\n\t\tint rRRTi;\n\t\tsleep(0.5);\n%s\t\tsleep(0.5);\n"
          '\t\tSystem.print("RRTEST given");\n\t\tSwitchState(Guard);\n\t}\n\n' % give)
    assert t.count("\t\tSetStartState(Guard);\n") == 1
    t = t.replace("\t\tSetStartState(Guard);\n", "\t\tSetStartState(RRTestGive);\n")
    i = t.index("\tfunction OnDead()"); t = t[:i] + fn + t[i:]
    t = t.replace("\tfunction OnBeginGuard() {\n", '\tfunction OnBeginGuard() {\n\t\tRRTestCarry("guard");\n', 1)
    i = t.index("\tstate WarnHitman()"); t = t[:i] + st + t[i:]
    if scen == "disguise" and SUIT_LINE in t:
        t = t.replace(SUIT_LINE, 'string sRRSuit = "BodyGuard_Test";')   # test only: 47 looks like one of Lee Hong's men
    if scen == "disguise" and SUIT_LINE not in t and "BodyGuard_Test" not in t:
        pass                                     # --stock: the stock pimp never looks at suits
    return t

def pimp_text(stock, scen):
    z = zipfile.ZipFile(FRESH); t = z.read(rr_patdown.MEMBER).decode("latin-1").replace("\r\n", "\n"); z.close()
    if not stock: t = rr_patdown.patch_text(t)
    return hooks(t, scen).replace("\n", "\r\n")

def script_text():          # for tools/scratch/compile_member.py
    return rr_patdown.MEMBER, pimp_text(False, "disguise")

def build(p, stock, scen):
    tool = os.path.join(TOOLS, "re", "place_near_post.py")
    r = subprocess.run([sys.executable, tool, "C1_HongKong/C1_4.zip", PIMP, "--dist", "450", "--dx", "0", "--dz", "1",
                        "--out", p], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    testcopy.make(p, p, drop=("C1_4_Pimp.sdl",), scripts={rr_patdown.MEMBER: pimp_text(stock, scen).encode("latin-1")})

def static_check():
    import c47spk as S
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    weapons = set(o.name for o in lv.objects if o.classname == "ZITEMGROUPWEAPON")
    want = (weapons - {rr_patdown.WIRE}) | {"SuitcaseSniper"}
    got = set(rr_patdown.CONFISCATE)
    print("static: level weapons %d, confiscate list %d, missing %s, extra %s"
          % (len(weapons), len(got), sorted(want - got), sorted(got - want)))
    return want == got and rr_patdown.WIRE not in got

def run(rel, scen):
    from test_door_guard import Walker
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
    res = {"log": []}
    try:
        g.capture_log(); g.advance(2.0)
        w = Walker(g)
        def pump():
            for l in g.take_log():
                m = re.search(r"(RRSAY \S+|RRPAT [^\r\n]*|RRTEST [^\r\n]*|DialogRun[^\r\n]*)", l)
                if m: res["log"].append((round(g.time(), 2), m.group(1).strip()))
        def has(s): return [x for x in res["log"] if s in x[1]]
        def asked(): return has("RRPAT ask") or has("RRPAT disguise") or has("RRSAY C1_4/Dialogs_1/Pimp") or has("DialogRun")
        pump(); w.face(BOX)
        for k in range(40):                       # walk into his box until he reacts
            if not asked(): g.hold("forward", 0.25)
            g.advance(0.25); pump()
            if asked(): break
        res["box_dist"] = float(np.linalg.norm((np.array(g.hero_pos()) - BOX)[[0, 2]]))
        if scen == "walk_away":
            for k in range(20):                   # wait for his question, then go
                g.advance(0.25); pump()
                if has("RRSAY " + rr_patdown.LINE_ASK) or has("DialogRun") or has("RRSAY C1_4"): break
            w.face(OUTSIDE); g.hold("forward", 3.0)
            for k in range(24): g.advance(0.5); pump()
        else:
            for k in range(60):                   # stand still while he talks / searches
                g.advance(0.5); pump()
                if has("RRPAT done") or has("RRPAT disguise") and k > 8 or has("RRPAT refused"): break
                if (has("DialogRun") or has("RRSAY C1_4")) and not has("RRPAT") and k > 16: break   # stock
            for k in range(8): g.advance(0.5); pump()
        res["past_door"] = float("nan")
        if scen == "walk_away":           # back at the door he would (rightly) ask again: judged by "RRPAT door open" instead
            pump(); res["hud"] = [k for t, k, s in g.take_text() if "RRPatdown" in k or "Pimp" in k or "Info/" in k]
            return res
        # try the door: walk up against it (the action key opens it only from ~35 cm), open it, walk on
        tl = [c for c in g.characters() if np.linalg.norm((np.array(g.char_pos(c)) - POST)[[0, 2]]) < 400]
        def where(tag):
            h = np.array(g.hero_pos()); s = "%s: 47 %s (%.0f cm from the door)" % (tag, np.round(h[[0, 2]]), np.linalg.norm((h - DOOR)[[0, 2]]))
            if tl: s += ", pimp %s" % np.round(np.array(g.char_pos(tl[0]))[[0, 2]])
            res.setdefault("where", []).append(s)
        w.face(DOOR)
        for k in range(16):
            if np.linalg.norm((np.array(g.hero_pos()) - DOOR)[[0, 2]]) < 90: break
            g.hold("forward", 0.25); g.advance(0.1)
        where("at the door"); w.face(INSIDE)
        for k in range(8): g.hold("forward", 0.5); g.advance(0.1)
        g.advance(1.0); pump(); where("walked into it")
        if np.dot((np.array(g.hero_pos()) - DOOR)[[0, 2]], (INSIDE - DOOR)[[0, 2]]) < 0:
            g.press("action"); g.advance(1.5); w.face(INSIDE)
            for k in range(8): g.hold("forward", 0.5); g.advance(0.1)
            g.advance(1.0); pump(); where("pressed action")
        p = np.array(g.hero_pos()); n = (INSIDE - DOOR)[[0, 2]]; n = n / np.linalg.norm(n)
        res["past_door"] = float(np.dot((p - DOOR)[[0, 2]], n))
        res["hud"] = [k for t, k, s in g.take_text() if "RRPatdown" in k or "Pimp" in k or "Info/" in k]
    finally:
        g.close()
    return res

def carry_after(res):
    c = [x[1] for x in res["log"] if x[1].startswith("RRTEST carry")]
    return set(c[-1].split()[3:]) if c else None

def judge(scen, res):
    L = [x[1] for x in res["log"]]; c = carry_after(res)
    searched = any(l.startswith("RRPAT search") for l in L)
    anims = [l for l in L if l.startswith("RRPAT anim")]
    anim_ok = len(anims) == 2 and all(l.split()[3] != "0" and float(l.split()[4]) > 0.5 for l in anims)
    inside = res["past_door"] > 100.0; shut = not any(l.startswith("RRPAT door open") for l in L)
    if scen == "accept":
        ok = (any(rr_patdown.LINE_ASK in l for l in L) and searched and anim_ok and c is not None
              and {"CloseCombatPianoWire", "BrothelInvitation"} <= c and not c & {"GunBeretta92", "GunHardBaller", "CloseCombatKnifeKitchen"}
              and "C1_4/Info/RRPatdownTaken" in res["hud"] and inside)
    elif scen == "walk_away":
        ok = (any(l.startswith("RRPAT refused") for l in L) and not searched and c is not None
              and set(CARRY) <= c and shut)
    else:
        ok = (any(l.startswith("RRPAT disguise") for l in L) and not searched and c is not None
              and {"CloseCombatPianoWire", "GunBeretta92", "CloseCombatKnifeKitchen"} <= c and inside)
    print("%-9s %s: 47 %.0f cm from the box when he reacted, %.0f cm past the door; carries %s; anims %s\n   log %s\n   HUD %s"
          % (scen, "ok" if ok else "WRONG", res["box_dist"], res["past_door"], sorted(c) if c is not None else None,
             anims, res["log"], res["hud"]))
    print("   " + "; ".join(res.get("where", [])))
    return ok

def main():
    stock = "--stock" in sys.argv
    only = [a for a in sys.argv[1:] if a in SCEN]
    ok = static_check()
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    for scen in (only or list(SCEN)):
        path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock, scen), key=("patdown", stock, scen, pimp_text(stock, scen)),
            depends=[src, os.path.join(TOOLS, "re", "place_near_post.py")])
        try:
            ok = judge(scen, run(rel, scen)) and ok
        finally:
            if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
