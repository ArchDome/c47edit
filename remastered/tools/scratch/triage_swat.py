"""Run a c5 swat test with every log line (time-stamped) teed to test-results/triage_<tag>.txt. argv: TAG [test args]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(T, "re"), T, os.path.join(T, "tests")]
tag = sys.argv.pop(1)
import headless
f = open(os.path.join(T, "test-results", "triage_%s.txt" % tag), "w", encoding="utf-8")
old = headless.Game.take_log
def take(self, *a, **k):
    r = old(self, *a, **k)
    if "spy" in V:
        if not hasattr(self, "spy"): spy(self)
        elif getattr(self, "spy_n", None) is not None: spy_read(self)
    for l in r: f.write("%7.1f %s\n" % (self.time(), l.strip()))
    f.flush(); return r
headless.Game.take_log = take
import struct
P = lambda v: struct.pack("<I", v & 0xffffffff)
def spy(g):
    """current script (GSCDll run loop 0fbf6582..6591) + a vectored exception handler logging code, eip, script, stack"""
    m = g.p.modules(); b = m["gsc.dll"]; k = b + 0x6582; data = g.remote.alloc(bytes(0x8000)); g.spy = data
    depth, stk, n, log = data, data + 0x10, data + 4, data + 0x1000
    def jmp(at, to): return b"\xe9" + P(to - at - 5)
    def put(code_fn, at, size, back):
        c = g.remote.alloc(bytes(128)); body = code_fn(); body += jmp(c + len(body), back)
        g.p.write(c, body); g.p.write(at, (jmp(at, c) + b"\x90" * 16)[:size])
    put(lambda: b"\x8b\x0d" + P(depth) + b"\x83\xe1\x3f\x89\x34\x8d" + P(stk) + b"\xff\x05" + P(depth) + b"\x8b\x8e\x95\0\0\0\x8b\x01", b + 0x6582, 8, b + 0x658a)
    put(lambda: b"\xff\x0d" + P(depth) + b"\x8b\x4d\xf4\x5f\x5e", b + 0x6591, 5, b + 0x6596)
    # handler(EXCEPTION_POINTERS*): rec = code, eip, script, esp, ecx, eax, + 26 dwords from the stack
    h = (b"\x56\x57\x53\x8b\x44\x24\x10\x8b\x10\x8b\x58\x04"          # eax=ptrs edx=rec ebx=ctx
         b"\x8b\x3d" + P(n) + b"\x83\xff\x40\x73\x5c\xff\x05" + P(n) + b"\xc1\xe7\x07\x81\xc7" + P(log)
         + b"\x8b\x02\x89\x07\x8b\x83\xb8\0\0\0\x89\x47\x04"
         + b"\x8b\x0d" + P(depth) + b"\x49\x83\xe1\x3f\x8b\x04\x8d" + P(stk) + b"\x89\x47\x08"
         + b"\x8b\xb3\xc4\0\0\0\x89\x77\x0c\x8b\x83\xac\0\0\0\x89\x47\x10\x8b\x83\xb0\0\0\0\x89\x47\x14"
         + b"\x83\xc7\x18\xb9\x1a\0\0\0\xfc\xf3\xa5")
    j = h.index(b"\x73\x5c"); h = h[:j + 1] + bytes([len(h) - j - 2]) + h[j + 2:]
    h += b"\x5b\x5f\x5e\x33\xc0\xc2\x04\0"
    kk = m["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    f = g.remote.call(kk, (m["kernel32.dll"], g.remote.alloc(b"AddVectoredExceptionHandler\0")))
    print("spy: AddVectoredExceptionHandler ->", hex(g.remote.call(f, (1, g.remote.alloc(h))) or 0)); g.spy_n = 0
def spy_read(g):
    n = min(g.p.u32(g.spy + 4), 64); mods = sorted((v, k) for k, v in g.p.modules().items())
    def where(a):
        c = [(v, k) for v, k in mods if v <= a < v + 0x1000000]
        return "%s+%x" % (c[-1][1], a - c[-1][0]) if c else "%x" % a
    for i in range(g.spy_n, n):
        r = struct.unpack("<32I", g.p.read(g.spy + 0x1000 + 128 * i, 128)); s = r[2]; txt = []
        try:
            o = g.p.read(s, 0xc0)
            for q in range(0, 0xb8):
                v = struct.unpack_from("<I", o, q)[0]
                try: t = g.p.read(v, 48).split(b"\0")[0]
                except Exception: continue
                if len(t) > 5 and all(32 <= ch < 127 for ch in t): txt.append("%x=%s" % (q, t.decode()))
        except Exception as e: txt.append(repr(e))
        print("SPY t=%.1f code %x eip %s script %x ecx %x eax %x %s stack %s" % (g.time(), r[0], where(r[1]), s, r[4], r[5], txt[:8], [where(v) for v in r[6:]]))
    g.spy_n = n
import test_c5_swat_search as M, testcopy, re, zipfile
V = os.environ.get("V", "").split(",")
mk = testcopy.make
def make(src, dst, drop=("",), scripts=None, **k):
    z = zipfile.ZipFile(src); sw = dict(scripts or {})
    def ed(base, fn):
        n = [x for x in z.namelist() if x.lower().endswith("/" + base)][0]
        t = (sw.get(n) or z.read(n)).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"
        t2 = fn(t.replace("\r\n", "\n")); assert t2 != t.replace("\r\n", "\n"), base
        sw[n] = t2.replace("\n", nl).encode("latin-1")
    if "noprint" not in V:
        def tr(tag):
            def f(t):
                c = [0]
                def r(m):
                    c[0] += 1; k = "%s%d %s" % (tag, c[0], re.sub(r'[^A-Za-z.= ]', "", m.group(2))[:40])
                    return '%sSystem.print("TRI > %s " # iRefThis);\n%s%s\n%sSystem.print("TRI < %s " # iRefThis);\n' % (m.group(1), k, m.group(1), m.group(2), m.group(1), k)
                a = t.index("state DialogRun()") if tag == "being" else 0
                return t[:a] + re.sub(r"(?m)^([ \t]+)((?:fTime = |fRRTime = |WaitForNifEvent\(DLG_ENTER, )?Dialog\.(?:Enter|EnterToggle|ToggleCamera|Leave|ShowText|RemoveText|RequestEnter|SetActorA|SetActorB)\(.*;)[ \t]*\n", r, t[a:])
            return f
        ed("being.sdl", tr("being")); ed("profass.sdl", tr("prof")); ed("swatbase.sdl", tr("say"))
    if "noyell" in V: ed("swatmember.sdl", lambda t: t.replace("RRSay(", "//RRSay("))
    if "nowalkie" in V: ed("swatactivate.sdl", lambda t: t.replace("Dialog.OneLiner(", "//Dialog.OneLiner("))
    if "nowalkieblock" in V: ed("swatactivate.sdl", lambda t: re.sub(r"(?m)^.*(RRSAY|OneLiner|fRRSwNow).*\n(?:\t+sleep\(\d\.\d\);\n)?", "", t))
    return mk(src, dst, drop=drop, scripts=sw, **k)
testcopy.make = make
cl = headless.cached_level
headless.cached_level = lambda c, b, key, depends=(): cl(c, b, key=(key, V, open(__file__).read()), depends=depends)
r = M.run(); print(r); print("PASS" if r and all(r.values()) and len(r) >= 6 else "FAIL")
