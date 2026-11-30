"""Scratch: dig through the later Glacier games' code (owner's copies; H2SA / BM = decompressed memory images from
re/pe_memdump.py, Contracts = its exe). Per game: class names (RTTI ?AV...), engine messages (MSG_*), console
commands / debug switches, ini keys; overlap with C47 (HitmanDlc + system + EngineData). Prints counts + samples."""
import os, re, sys
C47 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OT = os.path.join(C47, "other hitman titles")
GAMES = {"H2SA": os.path.join(OT, "_dumps", "hitman2_mem.bin"),
         "Contracts": os.path.join(OT, "Hitman Contracts", "HitmanContracts.exe"),
         "BloodMoney": os.path.join(OT, "_dumps", "HitmanBloodMoney_mem.bin")}
STR = re.compile(rb"[ -~]{4,}")
def strs(p): return set(m.decode("latin-1") for m in STR.findall(open(p, "rb").read()))
c47 = set()
for f in ("HitmanDlc.dlc", "system.dll", "EngineData.dll"):
    c47 |= strs(os.path.join(C47, "Hitman Codename 47 GOG FRESH", f))
want = sys.argv[1:] or ["summary"]
for g, p in GAMES.items():
    s = strs(p)
    cls = sorted(x[3:-2] for x in s if x.startswith(".?AV") and x.endswith("@@"))
    msgs = sorted(x for x in s if re.fullmatch(r"MSG_[A-Z0-9_]+", x))
    new_msgs = [m for m in msgs if m not in c47]
    cons = sorted(x for x in s if re.fullmatch(r"(?i)(ip_|cl_|r_|g_|debug|god|giveall|invisible|infammo|timemultiplier)[A-Za-z0-9_]*", x))
    print("== %s: %d strings, %d classes, %d MSG_ (%d not in C47), console-ish %d" % (g, len(s), len(cls), len(msgs), len(new_msgs), len(cons)))
    for kw in want:
        if kw == "summary":
            print("   console-ish:", cons[:40])
            print("   new MSG_ sample:", new_msgs[:40])
        else:
            hits = sorted(x for x in s if re.search(kw, x, re.I))
            print("   /%s/ (%d): %s" % (kw, len(hits), hits[:60]))
