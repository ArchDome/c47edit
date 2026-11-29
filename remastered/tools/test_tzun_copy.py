"""Test-only: C1_4 copy with 47 placed in Tzun's HQ patrol, other HQ guards sent away, optional debug script."""
import sys, struct, shutil, zipfile, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "mind palace", "tools"))
from c47_to_glb import obj_matrix
import c47spk as S
debug = "--debug" in sys.argv; disguise = None
import os as _os
_H = _os.path.dirname(_os.path.abspath(__file__))
src = _os.path.join(_H, "..", "build", "release", "C1_HongKong", "C1_4.zip")
dst = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else _os.path.join(_H, "..", "build", "Hitman Codename 47 TEST", "C1_HongKong", "C1_4.zip")
lv = S.Level(src); ppos, pmtx = lv.root.find("SOPP"), lv.root.find("XTMP"); byhoff = {o.hoff: o for o in lv.objects}; W = {}
def visit(c, PW):
    o = byhoff[c.tag & 0xFFFFFF]; w = obj_matrix(ppos, pmtx, lv.header(o.hoff)) @ PW; W[o.id] = w
    for sc in c.subchunks: visit(sc, w)
for t in ("PLCP", "TORP"):
    for sc in lv.root.find(t).subchunks: visit(sc, np.identity(4))
P = lambda n: W[[x for x in lv.objects if x.name == n][0].id][3, :3]
def script_params(o):
    for e in o.dbl.entries:
        if e[0] == S.T_SCRIPT and len(e[2].entries) > 2:
            sd = e[2]; names = [d.split("=")[0].split()[-1] for d in sd.entries[1][2].split(";") if d.strip()]
            return sd, {n: i + 2 for i, n in enumerate(names)}
    return None, {}
far = [x for x in lv.objects if x.name == "CutSequence01Objects"][0]
hero = [x for x in lv.objects if x.name == "Hero" and x.path == ["Characters"]][0]
zc = P("PosHQ_Zun1"); moved = []
for o in lv.objects:
    if o.path[:1] != ["Characters"] or o.classname != "ZTRACKLNKOBJ" or o.path[-1:] == ["ZunTheBodyguard"]: continue
    if any(k in o.path[-1] for k in ("Ptrl", "Bsmt")): continue
    sd, idx = script_params(o)
    if "GuardPoint" not in idx: continue
    e = sd.entries[idx["GuardPoint"]]; g = lv.byid.get(e[2])
    if g and np.linalg.norm(W[g.id][3, [0, 2]] - zc[[0, 2]]) < 3000:
        e[2] = far.id; lv.dirty.add(o); moved.append(o.path[-1])
p1, p2 = P("PosHQ_Zun1"), P("PosHQ_Zun2"); target = p1 + (p2 - p1) * 0.5 + np.array([0, 20.0, 0])
sopp = bytearray(ppos.maindata); off = len(sopp); sopp += struct.pack("<3f", *target); ppos.maindata = bytes(sopp)
heads = bytearray(lv.phea.maindata); struct.pack_into("<I", heads, hero.hoff + 16, off); lv.phea.maindata = bytes(heads)
if "--nozun" in sys.argv:
    import pscr
    c = lv.root.find("RCSP"); ver, ents = pscr.split(c.maindata)
    c.maindata = pscr.join(ver, [e for e in ents if not e[0].endswith("C1_4_Zun.sdl")])
    lv.dirty.add(lv.objects[0]); print("PSCR without C1_4_Zun.sdl:", len(ents) - 1, "entries")
if "--nopscr" in sys.argv:
    lv.root.subchunks = [c for c in lv.root.subchunks if c.tag != S.tag("RCSP")]
    lv.dirty.add(lv.objects[0])
lv.save(dst + ".tmp.zip"); shutil.move(dst + ".tmp.zip", dst)
if debug:
    s = open("../mod/assets/scripts/C1_4_Zun.sdl", "rb").read().decode("latin-1"); nl = "\r\n" if "\r\n" in s else "\n"
    def ins(after, line):
        global s
        assert s.count(after) == 1, after; s = s.replace(after, after + nl + line)
    ins("		string sSuit = TrackLinkObj.GetSuit( iRefHitman );", '		ip.uprintf( "ZUN check suit=" # sSuit );')
    ins("	state ZunWarn()" + nl + "	{", '		ip.uprintf( "ZUN WARN " # iZunWarnings );')
    ins("		ObjectVisible: " + nl + "		{", '			ip.uprintf( "ZUN ObjectVisible" );')
    ins("		TrackLinkObj.SetDmgMult( fArmL, fArmR, fLegL, fLegR, fTorso, fHead );", '		ip.uprintf( "ZUN RR script loaded" );')
    zi = zipfile.ZipFile(dst); tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w") as zo:
        for i in zi.infolist():
            z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type
            zo.writestr(z, s.encode("latin-1") if i.filename == "Scripts/C1_HongKong/C1_4_Zun.sdl" else zi.read(i))
    zi.close(); shutil.move(tmp, dst)
if "--suit" in sys.argv:
    # test only: make Tzun's checks see 47 in another suit (his GetSuit line), e.g. --suit RedDragon_Test
    suit = sys.argv[sys.argv.index("--suit") + 1]; member = "Scripts/C1_HongKong/C1_4_Zun.sdl"
    zi = zipfile.ZipFile(dst); s2 = zi.read(member).decode("latin-1")
    line = "string sSuit = TrackLinkObj.GetSuit( iRefHitman );"; assert s2.count(line) == 1
    s2 = s2.replace(line, 'string sSuit = "%s";' % suit); tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w") as zo:
        for i in zi.infolist():
            z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type
            zo.writestr(z, s2.encode("latin-1") if i.filename == member else zi.read(i))
    zi.close(); shutil.move(tmp, dst); print("Tzun sees suit:", suit)
print("test copy: moved %d guards, debug=%s" % (len(moved), debug))
