"""Remastered and Restored: the banana for the banana cheat (owner idea 2026-12-12: "swap all berettas in a level (the
player and the guards) with a banana. You can try to aim and shoot it, but no damage is done, only a pew sound";
feature `banana_cheat`, default off; c47menu cheats.rs does the swap at run time).

Every mission level with a Beretta 92 gets a hidden clone of its item group, RR_Banana, whose model is
mod/assets/models/Banana.glb (tools/make_banana.py) - never sold, never handed out: it only makes the engine load the
banana mesh. In game the cheat copies the banana model's mesh fields over every Beretta92 model object's (and puts
them back when it is typed again).

python rr_banana.py LEVEL.zip OUT.zip
"""
import os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M
import rr_new_pistols as N
import c47_glb as G
from c47_transplant import find_by_suffix

SRC, NEW = "GunBeretta92", "RR_Banana"
GLB = os.path.join(os.path.dirname(HERE), "mod", "assets", "models", "Banana.glb")

def apply_zip(src, out, log=print):
    lv = S.Level(src)
    g = N.item_group(lv, SRC)
    if g is None or any(o.name == NEW for o in lv.objects):
        if src != out: shutil.copy2(src, out)
        return ""
    before = M.mesh_hash(M.mesh_raw(lv, find_by_suffix(lv, SRC + "/Beretta92")))
    lv.clone_subtree(g, NEW)
    lv.dirty.add(lv.objects[0])
    tmp = os.path.join(os.path.dirname(os.path.abspath(out)), "_rr_banana_%d.zip" % os.getpid())
    lv.save(tmp)
    try:
        G.apply(tmp, out, [(NEW + "/Beretta92", GLB, None)], log=lambda *a: None)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    chk = S.Level(out)                                  # the Beretta itself must keep its own mesh
    if M.mesh_hash(M.mesh_raw(chk, find_by_suffix(chk, SRC + "/Beretta92"))) != before:
        raise SystemExit("rr_banana: the Beretta92 mesh changed in %s" % src)
    return "banana (hidden %s)" % NEW

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    print(apply_zip(sys.argv[1], sys.argv[2]) or "nothing to do")
