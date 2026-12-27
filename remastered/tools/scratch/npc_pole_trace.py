"""Per-frame trace of test_npc_collision's run leg (B) plus a map of what blocks the guard's box round the pole row.
python npc_pole_trace.py   (# = the 25x50x25 box is blocked, + = only that, W = the thin 6x30x6 'wall' box too)"""
import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); T=os.path.dirname(HERE); sys.path[:0]=[os.path.join(T,"tests"),T,os.path.join(T,"re")]
os.environ["NPCFINE"]="1"
import headless, test_npc_collision as N
close=headless.Game.close
def mapped(g):
    try:
        asi=os.path.join(N.PLUG,"c47menu.asi")
        print("map: rows z 5400..5900 step 25, columns x -1600..-250 step 25")
        for z in range(5400,5901,25):
            print("%5d "%z+"".join(("W" if N.probe(g,asi,x,190.0,z,6.0,30.0,6.0) else "+") if N.probe(g,asi,x,160.0,z,25.0,50.0,25.0) else "." for x in range(-1600,-249,25)),flush=True)
    except Exception as e: print("map failed",repr(e))
    close(g)
headless.Game.close=mapped
sys.argv=["x","--fixed"]; N.main()
