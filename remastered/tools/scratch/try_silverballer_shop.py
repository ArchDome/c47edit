"""Scratch spike: a separate "GunSilverballer" shop item in the C1_1 laptop.
  - laptop copy: clone the GunHardBaller item group as a new top-level object "GunSilverballer"
    (LocaleID GunSilverballer), pistol mask |= 0x80
  - HitmanDlc.dlc (temporary file patch in the TEST install, restored afterwards): table slot 7 = pistols bit 0x80,
    name -> "GunSilverballer" written over the unused "WARNING TIO KOON ... pItem=NULL" message
Screenshot of the Equipment page -> test-results/silverballer_shop.png"""
import os, sys, struct, shutil, subprocess, copy
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S, pefile

TABLE = 0xfeb63b0; WARN = 0xfee90f8          # VA at HitmanDlc's preferred base

def build_laptop(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_1_Laptop.zip"), p)
    lv = S.Level(p)
    g = [o for o in lv.objects if o.name == "GunHardBaller" and o.classname == "ZITEMGROUPWEAPON"][0]
    dbl = copy.deepcopy(g.dbl)
    i = [k for k, e in enumerate(dbl.entries) if isinstance(e[2], str) and e[2] == "GunHardBaller"]
    for k in i: dbl.entries[k][2] = "GunSilverballer"
    hdr = list(lv.header(g.hoff))
    parent = [o for o in lv.objects if any(sc is g.chunk for sc in o.chunk.subchunks)][0]
    new = lv.insert_object(parent, "GunSilverballer", hdr, dbl, (0.0, 0.0, 0.0), bytes(16))
    o = [x for x in lv.objects if x.name == "StateEquipment"][0]
    names = [e[0] for e in (o.props() if not isinstance(o.props(), dict) else list(o.props().items()))]
    end = names.index("<end ZWINGROUP_StateEquipment>")
    o.dbl.entries[end + 1 + 4][2] |= 0x80; lv.dirty.add(o)
    tmp = p + ".t.zip"; lv.save(tmp); shutil.move(tmp, p)
    print("cloned item id", new.id, "LocaleID entries changed:", len(i))

def patch_dll(dll):
    pe = pefile.PE(dll, fast_load=True); base = pe.OPTIONAL_HEADER.ImageBase
    off = lambda va: pe.get_offset_from_rva(va - base)
    o7, o9, ow = off(TABLE + 24 * 7), off(TABLE + 24 * 9), off(WARN)
    pe.close(); del pe
    d = bytearray(open(dll, "rb").read())
    assert d[ow:ow + 16] == b"WARNING TIO KOON"
    name = b"GunSilverballer\0"; d[ow:ow + len(name)] = name
    d[o7:o7 + 24] = struct.pack("<II", 0x01020080, WARN) + d[o9 + 8:o9 + 24]
    return bytes(d)

def main():
    dll = os.path.join(headless.GAME, "HitmanDlc.dlc"); bak = dll + ".rrbak"
    path, rel = headless.private_level("C1_HongKong")
    data = patch_dll(dll); shutil.copy2(dll, bak)
    try:
        open(dll, "wb").write(data)
        build_laptop(path)
        g = headless.Game(rel.replace("\\", "/"), lock=True)
        try:
            g.capture_log()
            for _ in range(5): g.press("enter"); g.advance(0.7)
            g.shot(os.path.join(TOOLS, "test-results", "silverballer_shop.png"))
            for l in g.take_log():
                if "WARNING" in l or "Silverballer" in l: print("log:", l[-120:])
        finally:
            g.close()
    finally:
        os.replace(bak, dll)
        if os.path.exists(path): os.remove(path)
    fresh = os.path.join(headless.C47, "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")
    print("DLL restored == fresh:", open(dll, "rb").read() == open(fresh, "rb").read())

if __name__ == "__main__":
    main()
