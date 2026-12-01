"""Probe 4: the locale char buffers' surroundings (room to grow?) and an in-place rewrite -> what the menu shows."""
import os, sys, struct, re
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, mem
from test_hold_context import ASI, setup, cs, wall, wheel
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
try:
    g.advance(1.0)
    blobs = []
    for base, size, typ in mem.regions(g.p, 0x4000000):
        try: blobs.append((base, g.p.read(base, size)))
        except OSError: pass
    def find(pat): return [b + m.start() for b, blob in blobs for m in re.finditer(pat, blob)]
    def ptrs(a): return [b + m.start() for b, blob in blobs for m in re.finditer(re.escape(struct.pack("<I", a)), blob)]
    nodes = {}
    for txt in (b"Take clothes", b"Drag"):
        for a in find(rb"\x21\x00\x00\x40\x00{5}" + txt + rb"\x00"):
            t = a + 9; P = [p for p in ptrs(t) if g.p.u32(p + 4) == len(txt)]
            print(txt, hex(t), [hex(p) for p in P], "block:", g.p.read(t - 16, 64).hex())
            if P: nodes[txt] = (t, P[0])
    if b"Take clothes" in nodes:
        t, p = nodes[b"Take clothes"]
        new = b"Take clothes (T)"
        g.p.write(t, new + b"\0"); g.p.write(p + 4, struct.pack("<I", len(new)))
    if b"Drag" in nodes:
        t, p = nodes[b"Drag"]; g.p.write(t, b"Drag (B)\0"); g.p.write(p + 4, struct.pack("<I", 8))
    setup(g); g.step(5)
    cui = g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff
    for _ in range(12):
        if cs(g, cui)["count"] > 0: break
        g.turn(0, 120); g.step(4)
    c = (240 << 16) | 320
    u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
    c_s = g.p.u32(cui + 0xc)
    for st in (-1, 1, 1):
        wheel(g, st); tp = g.p.u32(c_s + 5); print("highlighted %r" % (g.p.cstr(tp, 40) if tp > 0x10000 else ""))
    g.shot().save(os.path.join(TOOLS, "test-results", "ctx_text_probe4.png"))
finally:
    g.close()
