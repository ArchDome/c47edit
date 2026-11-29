"""PSCR (precompiled script store) helpers. Layout from gsc.dll GetPrecompileBlock / load:
u32 total_size, f32 version (0.5), u32 count, then count x (C-string file name, compiled image)."""
import struct
BS = bytes([92])  # backslash

def names(d):
    out = []; i = d.find(b"Scripts" + BS)
    while i >= 0:
        e = d.find(b"\0", i)
        if d[i:e].lower().endswith(b".sdl"): out.append((i, d[i - 1], d[i:e].decode("latin-1")))
        i = d.find(b"Scripts" + BS, i + 1)
    return out

def split(d):
    size, ver, count = struct.unpack_from("<IfI", d, 0)
    ns = names(d); assert len(ns) == count, (len(ns), count)
    offs = [o for o, _, _ in ns] + [len(d)]
    return ver, [(ns[i][2], d[offs[i]:offs[i + 1]]) for i in range(count)]

def join(ver, entries):
    body = b"".join(e for _, e in entries)
    return struct.pack("<IfI", 12 + len(body), ver, len(entries)) + body
