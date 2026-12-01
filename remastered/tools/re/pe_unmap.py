"""Turn a memory image from pe_memdump.py back into a PE file Ghidra's PE loader reads (sections, entry point, and
the import table if the unpacker restored it): every section's file offset/size becomes its memory address/size, so
the mapped image IS the file. Owner asked 2026-11-30 (Blood Money in Ghidra). Output stays next to the dump (local,
git-ignored, never uploaded).

python re/pe_unmap.py <dump .bin> <out .exe>
"""
import struct, sys

def main():
    src, out = sys.argv[1], sys.argv[2]
    d = bytearray(open(src, "rb").read())
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    assert d[pe:pe + 4] == b"PE\0\0", "no PE header at the image start"
    nsec = struct.unpack_from("<H", d, pe + 6)[0]; opt = struct.unpack_from("<H", d, pe + 20)[0]
    sec = pe + 24 + opt
    struct.pack_into("<I", d, pe + 24 + 36, 0x1000)                 # FileAlignment = SectionAlignment layout
    for i in range(nsec):
        o = sec + i * 40
        name = bytes(d[o:o + 8]).rstrip(b"\0").decode("latin-1")
        vsize, va = struct.unpack_from("<II", d, o + 8)
        size = min(vsize, max(0, len(d) - va))
        struct.pack_into("<II", d, o + 16, size, va)                  # SizeOfRawData, PointerToRawData
        print("%-8s va %08x size %08x" % (name, va, size))
    # import directory: keep it only if it points at readable names (PECompact usually restores the original one)
    imp_rva, imp_size = struct.unpack_from("<II", d, pe + 24 + 104)
    ok = 0 < imp_rva < len(d) - 20
    if ok:
        name_rva = struct.unpack_from("<I", d, imp_rva + 12)[0]
        ok = 0 < name_rva < len(d) and d[name_rva:name_rva + 4].isascii() and d[name_rva:name_rva + 4].isalpha()
    if not ok:
        struct.pack_into("<II", d, pe + 24 + 104, 0, 0)
    print("import directory", "kept at %08x" % imp_rva if ok else "dropped (not restored)")
    struct.pack_into("<II", d, pe + 24 + 128, 0, 0)                 # no relocations: loaded at the dump's base
    open(out, "wb").write(d)
    print("wrote", out)

if __name__ == "__main__":
    main()
