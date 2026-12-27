"""geo.py stock|mod id... : world bounds, flags, vertices of meshes."""
import sys, os
T=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,T)
import levelmap as LM, numpy as np
z=os.path.join(T,"test-results","lei_gate_C1_4.zip") if sys.argv[1]=="new" else (LM.FRESH if sys.argv[1]=="stock" else r"J:\GameDev\C47\build\release")+r"\C1_HongKong\C1_4.zip"
lev=LM.Level(z)
if __name__=="__main__":
    print([a for a in dir(lev) if a[0]!="_"])
