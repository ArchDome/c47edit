"""Build a C1_4-style test level for script work: drop PSCR entries, replace .sdl files in the zip."""
import sys, os, shutil, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import c47spk as S, pscr

def make(src, dst, drop=(), scripts=None, pscr_bytes=None):
    lv = S.Level(src); c = lv.root.find("RCSP")
    if pscr_bytes is not None: c.maindata = pscr_bytes
    elif drop:
        ver, ents = pscr.split(c.maindata)
        c.maindata = pscr.join(ver, [e for e in ents if not any(e[0].endswith(d) for d in drop)])
    lv.dirty.add(lv.objects[0]); tmp = dst + ".tmp.zip"; lv.save(tmp)
    if scripts:
        zi = zipfile.ZipFile(tmp); t2 = dst + ".tmp2.zip"
        with zipfile.ZipFile(t2, "w") as zo:
            for i in zi.infolist():
                z = zipfile.ZipInfo(i.filename, i.date_time); z.compress_type = i.compress_type
                zo.writestr(z, scripts.get(i.filename, zi.read(i)))
        zi.close(); os.remove(tmp); tmp = t2
    shutil.move(tmp, dst)

def world_positions(lv):
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "mind palace", "tools"))
    from c47_to_glb import obj_matrix
    ppos, pmtx = lv.root.find("SOPP"), lv.root.find("XTMP"); byhoff = {o.hoff: o for o in lv.objects}; W = {}
    def visit(c, PW):
        o = byhoff[c.tag & 0xFFFFFF]; w = obj_matrix(ppos, pmtx, lv.header(o.hoff)) @ PW; W[o.id] = w
        for sc in c.subchunks: visit(sc, w)
    for t in ("PLCP", "TORP"):
        for sc in lv.root.find(t).subchunks: visit(sc, np.identity(4))
    return W

def place_hero(zpath, pos, hero_group="Hero"):
    """Move 47's start (Characters/<hero_group> position) in an existing test zip."""
    import struct
    lv = S.Level(zpath); ppos = lv.root.find("SOPP")
    h = [o for o in lv.objects if o.name == hero_group and o.path == ["Characters"]][0]
    sopp = bytearray(ppos.maindata); off = len(sopp); sopp += struct.pack("<3f", *pos); ppos.maindata = bytes(sopp)
    heads = bytearray(lv.phea.maindata); struct.pack_into("<I", heads, h.hoff + 16, off); lv.phea.maindata = bytes(heads)
    lv.dirty.add(lv.objects[0]); tmp = zpath + ".tmp.zip"; lv.save(tmp); shutil.move(tmp, zpath)
