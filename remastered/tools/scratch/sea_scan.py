"""Scratch: list C1_4 objects near the sea walk (1300,*,8300) with position y and Background. read-only."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
lv = S.Level(os.path.join(FRESH, "C1_HongKong", "C1_4.zip"))
sp = lv.root.find("SOPP").maindata
R = float(sys.argv[1]) if len(sys.argv) > 1 else 6000
for o in lv.objects:
    pass
    try: p = struct.unpack_from("<3f", sp, lv.header(o.hoff)[4])
    except Exception: continue
    if abs(p[0]-1300) < R and 8000 < p[2] < 11000 and -1000 < p[1] < -400:
        try: bg = o.get("Background")
        except Exception: bg = "?"
        n = sum(1 for x in lv.objects if x.dbloff == o.dbloff)
        print("%-12s %-45s %-22s bg=%s share=%d pos=%d,%d,%d" % (o.classname, o.name, "/".join(o.path[-2:])[-30:], bg, n, *p))
