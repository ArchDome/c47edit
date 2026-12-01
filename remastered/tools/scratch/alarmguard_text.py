"""compile_member.py helper: the BUILT C1_4_AlarmGuard.sdl (TEST install)."""
import os, zipfile
def text():
    z = zipfile.ZipFile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "Hitman Codename 47 TEST", "C1_HongKong", "C1_4.zip"))
    m = "Scripts/C1_HongKong/C1_4_AlarmGuard.sdl"
    return m, z.read(m).decode("latin-1")
