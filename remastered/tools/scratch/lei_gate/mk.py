"""Apply the switch to the clean level -> tools/test-results/lei_gate_C1_4.zip (data checks only)."""
import sys, os
T=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,T)
import levelmap as LM, c47lvl as L, rr_lei_gate as G, zipfile
lv=L.open_level(LM.FRESH+r"\C1_HongKong\C1_4.zip"); print(G.apply(lv,"C1_4"),"/ again:",G.apply(lv,"C1_4"))
out=os.path.join(T,"test-results"); os.makedirs(out,exist_ok=True); lv.save(os.path.join(out,"lei_gate_C1_4.zip"))
print(L.open_level(os.path.join(out,"lei_gate_C1_4.zip")).find("RR_LeiGate_LadderFoot"))
