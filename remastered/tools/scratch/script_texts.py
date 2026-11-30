"""Patched script texts for tools/scratch/compile_member.py (module:function -> (member, text))."""
import os, sys, zipfile
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, T)

def smith():
    import rr_smith_escape
    z = zipfile.ZipFile(os.path.join(T, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
    t = z.read(rr_smith_escape.MEMBER).decode("latin-1"); z.close()
    return rr_smith_escape.MEMBER, rr_smith_escape.patch_text(t)
