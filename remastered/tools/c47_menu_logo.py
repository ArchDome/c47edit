"""Shrink/move the main-menu logo swirl (Intro.zip) so its white area stops covering the menu labels.

python c47_menu_logo.py SRC_Intro.zip OUT_Intro.zip --cam-z -360 [--cam-y 0]
Edits the LogoEffect Camera01 position in place (same byte size). A more negative z = camera further
back = smaller swirl. Default camera is z=-314.9.
"""
import argparse, struct, sys, os, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mind palace", "tools"))
from c47_to_glb import load_chunk, read_header

def apply(src, out, cam_z=-360.0, cam_y=None):
    class A: pass
    a = A(); a.src, a.out, a.cam_z, a.cam_y = src, out, cam_z, cam_y
    return _run(a)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--cam-z", type=float, default=-360.0)
    ap.add_argument("--cam-y", type=float, default=None)
    a = ap.parse_args()
    print(_run(a))

def _run(a):
    assert os.path.abspath(a.src) != os.path.abspath(a.out)
    zin = zipfile.ZipFile(a.src)
    raw = zin.read("Pack.SPK"); spk = load_chunk(raw); G = spk.find
    phea, pnam, ppos, prot = G("AEHP"), G("MANP"), G("SOPP"), G("TORP")
    found = []
    def visit(c):
        p = read_header(phea.maindata, c.tag & 0xFFFFFF)
        e = pnam.maindata.index(b"\0", p[2])
        if pnam.maindata[p[2]:e] == b"Camera01": found.append(ppos.maindata[p[4]:p[4] + 12])
        for sc in c.subchunks: visit(sc)
    for sc in prot.subchunks: visit(sc)
    if len(found) != 1 or raw.count(found[0]) != 1: sys.exit("Camera01 position not found uniquely")
    x, y, z = struct.unpack("<3f", found[0])
    new = struct.pack("<3f", x, y if a.cam_y is None else a.cam_y, a.cam_z)
    i = raw.index(found[0]); raw = raw[:i] + new + raw[i + 12:]
    with zipfile.ZipFile(a.out, "w") as zout:
        for info in zin.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zout.writestr(zi, raw if info.filename == "Pack.SPK" else zin.read(info.filename))
    return "Camera01 (%.1f, %.1f, %.1f) -> %s" % (x, y, z, struct.unpack("<3f", new))

if __name__ == "__main__":
    main()
