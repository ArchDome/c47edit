"""RE probe (camera modes spec): strings in HitmanDlc.dlc matching the arguments, with their code references."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
from pe_util import Bin

b = Bin(os.path.join(r"J:\GameDev\C47\build\Hitman Codename 47 TEST", "HitmanDlc.dlc"))
for pat in sys.argv[1:]:
    seen = set()
    for m in re.finditer(re.escape(pat.encode()), b.data):
        s = m.start()
        while s > 0 and 32 <= b.data[s - 1] < 127: s -= 1
        if s in seen: continue
        seen.add(s)
        va = b.base + s
        print("%#x %r  refs %s" % (va, b.cstr(va), [hex(x) for x in b.xrefs(va)][:6]))
