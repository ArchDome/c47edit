"""Per built level: scripts whose in-world lines empty dialog actor B (SetActorB(0)) or wipe text, ours vs stock, and the scripts that open a camera dialog."""
import glob, os, re, sys, zipfile
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(R, "build", "release"); F = os.path.join(R, "Hitman Codename 47 GOG FRESH")
def sdl(p):
    z = zipfile.ZipFile(p); return {n.replace("\\", "/").split("/")[-1].lower(): z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".sdl")}
strip = lambda t: re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", t, flags=re.S))
for p in sorted(glob.glob(os.path.join(B, "C*", "*.zip"))):
    rel = os.path.relpath(p, B); q = os.path.join(F, rel)
    if not os.path.exists(q) or "laptop" in rel.lower(): continue
    a = {k: strip(v) for k, v in sdl(p).items()}; b = {k: strip(v) for k, v in sdl(q).items()}
    zero = lambda t: len(re.findall(r"SetActorB\s*\(\s*0\s*\)", t))
    ours = {k: re.findall(r"(?:function|state)\s+(?:\w+\s+)?(RR\w+)\s*\(", v) for k, v in a.items() if zero(v) > zero(b.get(k, ""))}
    who = {k: [f for f in v if re.search(r"(?:function|state)\s+(?:\w+\s+)?%s\s*\((?:(?!\n\t\}).)*?SetActorB\s*\(\s*0" % f, a[k], re.S)] for k, v in ours.items()}
    stock = [k for k, v in b.items() if zero(v)]
    dia = sorted(k for k, v in a.items() if k != "being.sdl" and re.search(r"State\s*\(\s*DialogRun\s*\)|Dialog\.Enter", v, re.I))
    if ours or stock: print("%s\n  ours  %s\n  stock %s\n  camera dialogs %s" % (rel, who, stock, dia))
