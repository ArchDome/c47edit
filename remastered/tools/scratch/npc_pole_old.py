"""test_npc_collision --fixed with another c47menu.asi (npc_pole_old.py PATH): e.g. a build without a fix; per-frame trace of leg B."""
import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); T=os.path.dirname(HERE); sys.path[:0]=[os.path.join(T,"tests"),T,os.path.join(T,"re")]
os.environ["NPCFINE"]="1"
import test_npc_collision as N
N.ASI_SRC=sys.argv[1]; N.PLUG=os.path.join(T,"test-results","npc_plugins_old"); sys.argv=["x","--fixed"]; N.main()
