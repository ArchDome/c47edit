"""Disassemble a clean-install DLL at a preferred-base VA: python tools/scratch/dis.py 0xfde7f00 [count] [dll]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

va = int(sys.argv[1], 16); n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
dll = sys.argv[3] if len(sys.argv) > 3 else "HitmanDlc.dlc"
print("\n".join(Bin(os.path.join(headless.GAME, dll)).dis(va, n)))
