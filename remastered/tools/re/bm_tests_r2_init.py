import bmlib, math; bm=bmlib.BM(p); ke=bmlib.KeyEvents(bm); ms=bmlib.Mouse(bm)
exec(open(r'J:\GameDev\HBM-shots\bmtests.py').read()); exec(open(r'J:\GameDev\HBM-shots\r2.py').read())
while not bm.hitman(): time.sleep(2)
time.sleep(12)
p.write(0x99b344, b'\x01')
bmlib.remote_async(bm, bmlib.GIVE_ALL); time.sleep(4); time.sleep(0.5)
G=[]
for a in bm.find_objects(0x795334):
    try: q=bmlib.wpos(bm,a)
    except OSError: continue
    if p.u32(a+0x900)==1: G.append((a,q))
POOL=[]
for a,q in G:
    if all(math.dist(q,q2)>2500 for _,q2 in POOL): POOL.append((a,q))
print('held', held(), 'pool', [hex(a) for a,q in POOL])
