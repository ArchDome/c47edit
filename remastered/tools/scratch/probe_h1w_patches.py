"""Scratch (a2, draw distance): which bytes h1w.asi (widescreen fix) patches in HitmanDlc / RenderOpenGL / hitman.exe:
diff each module's code in a running game (C1_4, h1w loaded) against its file on disk. Prints runs of changed bytes
with a disassembly of the patched and the original code.   python scratch/probe_h1w_patches.py
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, pefile, capstone
import test_checkpoint as tc

def main():
    d = os.path.join(TOOLS, "test-results", "h1w_patches"); os.makedirs(d, exist_ok=True)
    h1w = os.path.join(d, "h1w.asi"); shutil.copy2(os.path.join(C47, "mod", "setup", "scripts", "h1w.asi"), h1w)
    open(os.path.join(d, "h47.ini"), "w", newline="").write("[MAIN]\r\n\r\nWidth = 1280\r\nHeight = 720\r\n\r\n[MISC]\r\n\r\nDraw_Distance = 15.0\r\n")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=200, res="1280x720", cmds=["god 1"], plugins=[h1w])
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    try:
        tc.run(g, 3.0)
        mods = g.p.modules()
        for name in ("hitmandlc.dlc", "renderopengl.dll", "hitman.exe", "enginedata.dll", "system.dll"):
            base = mods.get(name)
            if not base: print(name, "not loaded"); continue
            path = os.path.join(headless.GAME, name)
            cand = [f for f in os.listdir(headless.GAME) if f.lower() == name]
            if not cand: print(name, "file not found"); continue
            pe = pefile.PE(os.path.join(headless.GAME, cand[0]), fast_load=True)
            pref = pe.OPTIONAL_HEADER.ImageBase
            for s in pe.sections:
                if not s.Characteristics & 0x20000000: continue           # executable sections only
                rva, n = s.VirtualAddress, min(s.Misc_VirtualSize, s.SizeOfRawData)
                disk = bytearray(pe.get_data(rva, n))
                if base != pref:                                          # relocations: apply the base delta to disk bytes
                    pe2 = pefile.PE(os.path.join(headless.GAME, cand[0])); pe2.relocate_image(base)
                    disk = bytearray(pe2.get_data(rva, n))
                live = g.p.read(base + rva, n)
                i = 0
                while i < n:
                    if live[i] != disk[i]:
                        j = i
                        while j < n and (live[j] != disk[j] or (j + 1 < n and live[j + 1] != disk[j + 1]) or (j + 2 < n and live[j + 2] != disk[j + 2])): j += 1
                        a = base + rva + i
                        print("%s +%#x (%#x, pref %#x): %d bytes  live %s  disk %s" % (name, rva + i, a, pref + rva + i, j - i, live[i:j].hex(), bytes(disk[i:j]).hex()))
                        lo = max(0, i - 8)
                        for tag, buf in (("live", live), ("disk", bytes(disk))):
                            print("   ", tag, "; ".join("%s %s" % (x.mnemonic, x.op_str) for x in md.disasm(buf[lo:j + 12], base + rva + lo)))
                        i = j
                    i += 1
    finally:
        g.close()

if __name__ == "__main__":
    main()
