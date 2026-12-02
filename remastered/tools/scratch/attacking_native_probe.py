"""Probe (007, health box in a fight without shots): where is the script native Ctrl.AttackingTarget? In a running
headless C1_2: find the string in the loaded modules, then the dwords that point at it (the natives' name -> function
table), and print the neighbouring dwords (likely the function pointer)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, mem
import numpy as np

g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(1.0)
    mods = g.p.modules()
    hits = []
    for name, base in mods.items():
        try:
            pe = base + g.p.u32(base + 0x3c); size = g.p.u32(pe + 0x50)
            img = g.p.read(base, size)
        except OSError:
            continue
        for s in (b"AttackingTarget\0", b"IsAttackingTarget\0"):
            i = img.find(s)
            while i >= 0:
                hits.append((name, base, base + i, s)); i = img.find(s, i + 1)
    for name, base, a, s in hits:
        print("string %s in %s at %#x (rva %#x)" % (s, name, a, a - base))
        pat = struct.pack("<I", a)
        for n2, b2 in mods.items():
            try:
                pe = b2 + g.p.u32(b2 + 0x3c); size = g.p.u32(pe + 0x50); img = g.p.read(b2, size)
            except OSError: continue
            j = img.find(pat)
            while j >= 0:
                ctx = struct.unpack("<8I", img[j - 12:j + 20]) if j >= 12 else ()
                op = img[j - 1] if j else 0
                print("  ref in %s rva %#x (byte before %#x) around: %s" % (n2, j, op, " ".join("%08x" % v for v in ctx)))
                j = img.find(pat, j + 1)
finally:
    g.close()
