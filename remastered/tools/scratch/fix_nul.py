"""Scratch: shell heredocs turn a written backslash-zero into a real NUL byte; put the two characters back.
usage: python fix_nul.py <file>..."""
import sys
for p in sys.argv[1:]:
    s = open(p, "rb").read()
    n = s.count(b"\x00")
    open(p, "wb").write(s.replace(b"\x00", b"\\0"))
    print(p, "NUL bytes fixed:", n)
