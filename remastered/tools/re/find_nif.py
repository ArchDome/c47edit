"""Find native-interface list entries (25 bytes: alloc byte, char* name, len, cap=0x1f, ptrA, ptrB, flag)."""
import struct, sys
from mem import Proc, regions

def scan(p, names=None, maxregion=32 * 1024 * 1024):
    want = {n: [] for n in (names or [])}; allnames = {}
    for base, size, typ in regions(p):
        if typ != 0x20000 or size > maxregion: continue
        try: d = p.read(base, size)
        except OSError: continue
        i = d.find(b"\x1f\x00\x00\x00", 12)
        while i >= 0:
            ln = struct.unpack_from("<I", d, i - 4)[0]
            if 2 <= ln <= 30:
                sp = struct.unpack_from("<I", d, i - 8)[0]
                try:
                    s = p.read(sp, ln + 1)
                    if s[-1:] == b"\0" and s[:-1].isascii() and s[:-1].replace(b"_", b"").isalnum():
                        nm = s[:-1].decode(); ent = base + i - 12
                        allnames.setdefault(nm, []).append(ent)
                        if nm in want: want[nm].append(ent)
                except OSError: pass
            i = d.find(b"\x1f\x00\x00\x00", i + 1)
    return want, allnames

if __name__ == "__main__":
    p = Proc()
    want, alln = scan(p, sys.argv[1:])
    for n, ents in want.items():
        print(n, len(ents), [hex(e) for e in ents[:6]])
        for e in ents[:3]: print("    ", p.read(e, 25).hex(" "))
    common = sorted(alln.items(), key=lambda kv: -len(kv[1]))[:40]
    print("most common names with this layout:", [(k, len(v)) for k, v in common])
