import os, re
def probe(label):
    out = []
    for t in range(1, 10):
        out.append('if (ev.iSoundType == %d) { System.print("RRSND %s t%d"); }' % (t, label, t))
    for lo, hi in [(0, 4), (4, 8), (8, 12), (12, 20), (20, 999)]:
        out.append('if (ev.iSoundType == 6) { if (ev.fDistance >= %d.0) { if (ev.fDistance < %d.0) { System.print("RRSND %s impact %d-%d m"); } } }' % (lo, hi, label, lo, hi))
    return out
def add_all(t, tag):
    nl = "\r\n" if "\r\n" in t else "\n"
    pos = [m.start() for m in re.finditer("Msg_Sound", t)]
    for k, p in reversed(list(enumerate(pos))):
        h = t.find("Handler {", p)
        sw = t.find("switch", p)
        at = h if (h != -1 and h - p < 200) else sw
        e = t.index("\n", at) + 1 if at == h else t.rfind("\n", 0, at) + 1
        line = t[:at].rsplit("\n", 1)[-1]
        ind = "\t" * (line.count("\t") + 1)
        t = t[:e] + "".join(ind + x + nl for x in probe("%s%d" % (tag, k))) + t[e:]
    return t
