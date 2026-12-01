"""Scratch probe (patdowns): what does MSG_REMOVEWEAPONSFROMINVENTORY take from 47? (C1_3's FrontDoorGuard sends it
after Frisk_Search.) Test copy of the built C1_4: PimpDaddy's script starts in RRProbe, gives 47 items, prints what
47 carries (Item.GetRef per name), sends the message, prints again.
python tools/scratch/patdown_probe.py
"""
import os, sys, zipfile, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, subprocess

MEMBER = "Scripts/C1_HongKong/C1_4_Pimp.sdl"
NAMES = ["CloseCombatPianoWire", "GunBeretta92", "GunHardBaller", "GunBeretta92_Silenced", "CloseCombatKnifeKitchen",
         "CloseCombatChineseSword", "BrothelInvitation", "Binoculars", "SuitcaseSniper", "RifleKalashnikovAK47", "SubUzi",
         "AmmoPistol", "Compass", "KevlarVest"]
GIVE = ["GunBeretta92", "CloseCombatKnifeKitchen", "BrothelInvitation", "CloseCombatPianoWire"]

def carry_fn():
    lines = ["\tfunction RRProbeCarry(string sRRWhen)", "\t{", "\t\tstring sRRC = sRRWhen;"]
    for n in NAMES:
        lines.append('\t\tif (Item.GetRef(iRefHitman, "%s")) {\n\t\t\tsRRC = sRRC # " %s";\n\t\t}' % (n, n))
    lines += ['\t\tif (TrackLinkObj.DoesObjectCarryWeapon(iRefHitman)) {\n\t\t\tsRRC = sRRC # " [weapon? yes]";\n\t\t}',
              '\t\tSystem.print("RRPROBE " # sRRC);', "\t}", ""]
    return "\n".join(lines) + "\n"

GIVE += ["Binoculars", "SuitcaseSniper", "BottleFoodpoison"]
NAMES += ["BottleFoodpoison"]

def state():
    s = ["\tstate RRProbe()", "\t{", "\t\tint rRRi;", "\t\tint rRRw;", "\t\tint rRRg;", "\t\tint rRRme;", "\t\tsleep(3.0);", '\t\tRRProbeCarry("start");']
    for n in GIVE:
        s += ['\t\trRRi = Item.CreateItem("%s");' % n, "\t\tItem.SetOwner(iRefHitman, rRRi);"]
        if n == "CloseCombatPianoWire": s += ["\t\trRRw = rRRi;"]
        if n == "GunBeretta92": s += ["\t\trRRg = rRRi;"]
    s += ["\t\tsleep(1.0);", '\t\tRRProbeCarry("given");',
          '\t\trRRw = Item.GetRef(iRefHitman, "CloseCombatKnifeKitchen");', '\t\tSystem.print("RRPROBE knife ref " # rRRw);',
          "\t\trRRme = GeomObj.Ref();", "\t\tItem.TransferItem(iRefHitman, rRRme, rRRw);",
          "\t\tsleep(0.5);", '\t\tRRProbeCarry("transferred");',
          "\t\tItem.SetOwner(0, rRRg);", "\t\tsleep(0.5);", '\t\tRRProbeCarry("unowned");',
          '\t\trRRi = Item.GetRef(iRefHitman, "GunHardBaller");', '\t\tSystem.print("RRPROBE hb ref " # rRRi);', "\t\tItem.DestroyItem(rRRi);",
          "\t\tsleep(1.0);", '\t\tRRProbeCarry("perItem");',
          '\t\tSystem.print("RRPROBE owners knife " # Item.GetOwner(rRRw) # " beretta " # Item.GetOwner(rRRg) # " hero " # iRefHitman # " me " # TrackLinkObj.Ref());',
          "\t\tSwitchState(Guard);", "\t}", ""]
    return "\n".join(s) + "\n"

def text(src):
    t = zipfile.ZipFile(src).read(MEMBER).decode("latin-1").replace("\r\n", "\n")
    t = t.replace("\t\tSetStartState(Guard);\n", "\t\tSetStartState(RRProbe);\n", 1)
    i = t.index("\tfunction OnDead()"); t = t[:i] + carry_fn() + t[i:]
    i = t.index("\tstate WarnHitman()"); t = t[:i] + state() + t[i:]
    return t.replace("\n", "\r\n")

def build(p):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    tool = os.path.join(TOOLS, "re", "place_near_post.py")
    r = subprocess.run([sys.executable, tool, "C1_HongKong/C1_4.zip", "PimpDaddy", "--dist", "600", "--out", p], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    testcopy.make(p, p, drop=("C1_4_Pimp.sdl",), scripts={MEMBER: text(src).encode("latin-1")})

def main():
    path, rel = headless.private_level("C1_HongKong"); build(path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
    try:
        g.capture_log(); g.advance(10.0)
        for l in g.take_log():
            print(l.strip()[:200])
    finally:
        g.close(); os.remove(path)

if __name__ == "__main__":
    main()

def script_text():
    return MEMBER, text(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
