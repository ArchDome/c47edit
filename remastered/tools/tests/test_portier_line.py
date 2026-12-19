"""Automated test: the orderly's "Go across the operating theater..." line (C5_1 SP_Portier, Information/4G) plays out
(rr_portier_line.py, switch portier_line; playtest 040: the voice was cut at once).

Live (headless, muted, real input via the walklib walk of C5_1: start -> counter -> lobby): the patched script prints
"RRPORTIER <line> start <seconds>" when Dialog.ShowText starts the line and "RRPORTIER <line> end" when the state
removes it again. Judged: the 4G line was held for at least ~its length (the ShowText value, >= 3 s) between start and
end, game time. Stock (portier_line=no, with RR_PORTIER_PROBE prints only): the gap is ~0 s - expected FAIL.
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import walklib

ALL = []
def main():
    lv = walklib.Level("C5_1")
    import headless
    g = headless.Game("C5_Sanitarium/C5_1.zip", cmds=["god 1"], lock=True, timeout=300)
    call = lambda *a: 0
    got = []
    g.capture_log()
    adv = g.advance
    def adv2(secs, *a, **k):
        r = adv(secs, *a, **k)
        for l in g.take_log():
            ALL.append(l)
            m = re.search(r"\[\s*([\d.]+)\] : ((?:RRPORTIER|steeldoor|gotolobby|WaitZone).*)", l)
            if m: got.append((float(m.group(1)), m.group(2).strip())); print("  log", got[-1], flush=True)
        return r
    g.advance = adv2
    w = walklib.Walk(g, call, lv.zip)
    ok = False
    try:
        import struct
        def put(pos):                       # hero to pos (test_blend_in.put_char), then one forward step so the triggers update
            t = g.hero()
            bm = g.remote.alloc(g.p.read(t + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t)
            adv2(0.3)
        def at(name):
            p = w.where(name); return (float(p[0]), float(p[1]) + 20.0, float(p[2]))
        adv2(3.0); g.press("esc"); adv2(3.0); g._hero = 0; adv2(5.0)
        print("chars", len(g.characters()))
        print("portier state", repr(w.state("SP_Portier")), "hero", g.hero_pos(), flush=True)
        put(at("TriggerCounter"))
        for i in range(40):
            adv2(3.0)
            if any("gotolobby" in x[1] for x in got): break
        put(at("TriggerSteelDoor")); adv2(3.0)
        for nm in ("TriggerZone2", "TriggerZone3-1"):
            for i in range(10):
                put(at(nm)); adv2(1.0)
            print("  after", nm, repr(w.state("SP_Portier")), flush=True)
        adv2(30.0)
        adv2(5.0)
        st = {}
        for tm, txt in got:
            m = re.match(r"RRPORTIER (\w+) (start|end)\s*([\d.]*)", txt)
            if m: st.setdefault(m.group(1), {})[m.group(2)] = (tm, m.group(3))
        for k, v in st.items():
            if "start" in v and "end" in v:
                print("line %s: shown %.1f s (ShowText length %s s)" % (k, v["end"][0] - v["start"][0], v["start"][1]))
        v = st.get("4G", {})
        ok = "start" in v and "end" in v and v["end"][0] - v["start"][0] >= 3.0
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
